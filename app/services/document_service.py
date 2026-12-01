"""
Document Service for Irium Document Intelligence.
Coordinates document validation, parsing, semantic chunking, SQLite/FTS5 persistence,
and retrieval for grounded question answering.
"""

import uuid
import asyncio
import os
import re
import tempfile
from typing import Dict, Any, List, Optional
from datetime import datetime
from app.core import logger, settings
from app.documents.validator import document_validator, DocumentValidationError
from app.documents.parser import document_parser
from app.services.document_store import document_store
from app.services.document_embeddings import document_embedding_service


class DocumentService:
    """Coordinates file ingestion, chunking, storage, and contextual retrieval."""

    def __init__(self):
        self.chunk_size = 1800
        self.chunk_overlap = 200

    async def ingest_file(
        self,
        filename: str,
        content: bytes,
        session_id: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Validate, parse, chunk, and index an uploaded document.
        
        Args:
            filename: Original filename
            content: Raw file bytes
            session_id: Optional conversation/session ID
            user_id: Optional user identifier
            
        Returns:
            Dict containing ingestion summary, document_id, page_count, and text.
        """
        # 1. Validate file
        val_info = document_validator.validate_file(filename, content)
        file_ext = val_info["file_ext"]
        page_count = val_info["page_count"]

        # 2. Generate unique document ID
        document_id = f"doc_{uuid.uuid4().hex[:12]}"
        temp_path = None

        try:
            # 3. Save to temporary file for parser
            with tempfile.NamedTemporaryFile(delete=False, suffix=f".{file_ext}") as tmp:
                tmp.write(content)
                temp_path = tmp.name

            # 4. Parse document
            logger.info(f"Ingesting file {filename} (id: {document_id}, session: {session_id})")
            parsed = await asyncio.to_thread(document_parser.parse, temp_path, file_ext)

            full_text = parsed.get("text_content", "")
            pages_data = parsed.get("pages", [])
            metadata = parsed.get("metadata", {})

            # Ensure page count matches parsed if available
            actual_pages = metadata.get("total_pages", page_count or 1)

            # 5. Semantic Chunking
            chunks = self._create_chunks(document_id, filename, pages_data, full_text)

            # 6. Save in SQLite document store
            document_store.save_document(
                document_id=document_id,
                filename=filename,
                file_type=file_ext,
                page_count=actual_pages,
                size_bytes=len(content),
                full_text=full_text,
                metadata=metadata,
                session_id=session_id,
                user_id=user_id
            )

            # 7. Create local ONNX embeddings. If model loading fails, chunks
            # are still indexed in FTS5 and keyword retrieval remains available.
            embeddings = await asyncio.to_thread(
                document_embedding_service.embed_documents,
                [chunk["content"] for chunk in chunks],
            )
            for chunk, embedding in zip(chunks, embeddings):
                chunk["embedding"] = embedding

            # 8. Persist chunks in both BM25 and dense-vector indexes.
            saved = document_store.save_chunks(
                document_id=document_id,
                chunks=chunks,
                session_id=session_id,
                filename=filename
            )
            if not saved:
                raise RuntimeError("Document chunks could not be indexed.")

            logger.info(
                f"Ingestion complete: {filename} ({document_id}) -> "
                f"{actual_pages} pages, {len(chunks)} chunks indexed"
            )

            return {
                "document_id": document_id,
                "filename": filename,
                "file_type": file_ext,
                "page_count": actual_pages,
                "size_bytes": len(content),
                "chunks_count": len(chunks),
                "text_content": full_text,
                "metadata": metadata
            }

        finally:
            if temp_path and os.path.exists(temp_path):
                try:
                    os.unlink(temp_path)
                except Exception:
                    pass

    def _create_chunks(
        self,
        document_id: str,
        filename: str,
        pages_data: List[Dict[str, Any]],
        full_text: str
    ) -> List[Dict[str, Any]]:
        """Create page-aware chunks without splitting headings or Markdown tables."""
        chunks: List[Dict[str, Any]] = []
        pages = pages_data or [{"page_number": 1, "text": full_text}]
        for page_info in pages:
            page_number = int(page_info.get("page_number", 1) or 1)
            page_text = (page_info.get("text") or "").strip()
            if not page_text:
                continue

            blocks = [block.strip() for block in re.split(r"\n\s*\n", page_text) if block.strip()]
            current: List[str] = []
            current_size = 0
            section_heading = ""

            def emit():
                nonlocal current, current_size
                if not current:
                    return
                content = "\n\n".join(current).strip()
                if content:
                    # Carry the active section heading into continuation chunks.
                    if section_heading and section_heading.casefold() not in content.casefold():
                        content = f"Section: {section_heading}\\n\\n{content}"
                    index = sum(1 for item in chunks if item["page_number"] == page_number)
                    chunks.append({
                        "chunk_id": f"{document_id}_p{page_number}_c{index}",
                        "document_id": document_id,
                        "filename": filename,
                        "page_number": page_number,
                        "chunk_index": index,
                        "content": content,
                        "metadata": {
                            "page_number": page_number,
                            "filename": filename,
                            "section_heading": section_heading,
                            "structure_aware": bool(page_info.get("structure_aware")),
                            "is_image": bool(page_info.get("is_image")),
                            "is_scanned": bool(page_info.get("is_scanned")),
                        },
                    })
                current = []
                current_size = 0

            for block in blocks:
                is_heading = bool(re.match(r"^#{1,6}\s+", block))
                is_table = block.count("|") >= 2 and ("---" in block or "\n" in block)
                if is_heading:
                    if current:
                        emit()
                    section_heading = re.sub(r"^#{1,6}\s+", "", block).strip()
                    current.append(block)
                    current_size = len(block)
                    continue

                # Keep a complete table together, even when it is larger than the target.
                if current and current_size + len(block) + 2 > self.chunk_size:
                    previous = current[-1] if current else ""
                    emit()
                    if previous and len(previous) <= self.chunk_overlap and not is_table:
                        current = [previous]
                        current_size = len(previous)
                current.append(block)
                current_size += len(block) + 2
                if is_table:
                    emit()

            emit()

        if not chunks and full_text.strip():
            chunks.append({
                "chunk_id": f"{document_id}_p1_c0",
                "document_id": document_id,
                "filename": filename,
                "page_number": 1,
                "chunk_index": 0,
                "content": full_text[:self.chunk_size],
                "metadata": {"page_number": 1, "filename": filename},
            })
        return chunks

    async def retrieve_context(
        self,
        query: str,
        session_id: Optional[str] = None,
        document_id: Optional[str] = None,
        top_k: int = 6
    ) -> Dict[str, Any]:
        """
        Retrieve relevant chunks and construct grounded context for a query.
        Detects specific page references in the query (e.g., 'page 5').
        """
        # Detect page number reference in the user's question
        page_ref_match = re.search(r"\bpage\s+(\d+)\b", query, re.IGNORECASE)
        page_number = int(page_ref_match.group(1)) if page_ref_match else None

        query_embedding = await asyncio.to_thread(document_embedding_service.embed_query, query)
        chunks = await asyncio.to_thread(
            document_store.search_chunks,
            query=query,
            session_id=session_id,
            document_id=document_id,
            page_number=page_number,
            top_k=top_k,
            query_embedding=query_embedding,
        )

        # Do not inject weakly related chunks into a general question. Exact page
        # requests are explicit; otherwise require either semantic confidence or
        # strong lexical coverage of the question.
        query_terms = {
            token.lower() for token in re.findall(r"\b[a-zA-Z0-9]{3,}\b", query)
            if token.lower() not in {
                "what", "when", "where", "which", "who", "how", "the", "and",
                "for", "from", "with", "about", "this", "that", "does", "was",
                "were", "are", "can", "you", "file", "document",
            }
        }
        best_similarity = max(
            (float(chunk.get("similarity", -1.0)) for chunk in chunks),
            default=-1.0,
        )
        retrieved_text = " ".join(chunk.get("content", "") for chunk in chunks).lower()
        lexical_coverage = (
            sum(1 for term in query_terms if term in retrieved_text) / len(query_terms)
            if query_terms else 0.0
        )
        evidence_relevant = (
            page_number is not None
            or best_similarity >= settings.DOCUMENT_MIN_VECTOR_SIMILARITY
            or lexical_coverage >= 0.65
        )
        if not evidence_relevant:
            logger.info(
                "Document retrieval rejected low-relevance evidence "
                f"(best_similarity={best_similarity:.3f}, lexical_coverage={lexical_coverage:.2f})"
            )
            chunks = []

        formatted_sections = []
        source_pages = set()
        source_docs = set()

        for chunk in chunks:
            p_num = chunk.get("page_number", 1)
            fname = chunk.get("filename", "Document")
            source_pages.add(p_num)
            source_docs.add(fname)
            formatted_sections.append(
                f"--- [Document: {fname} | Page: {p_num}] ---\n{chunk.get('content', '')}"
            )

        context_text = "\n\n".join(formatted_sections)

        return {
            "context_text": context_text,
            "chunks": chunks,
            "source_pages": sorted(list(source_pages)),
            "source_docs": sorted(list(source_docs)),
            "targeted_page": page_number,
            "evidence_relevant": evidence_relevant,
            "best_similarity": best_similarity,
            "lexical_coverage": lexical_coverage,
        }

    def get_session_documents(self, session_id: str) -> List[Dict[str, Any]]:
        """Get all active documents associated with a session."""
        return document_store.get_session_documents(session_id)


document_service = DocumentService()
