"""
Persistent Document Store for Irium Document Intelligence.
Stores uploaded documents, chunked text, and page metadata in data/documents.db.
Provides fast FTS5 BM25 retrieval, session isolation, and chunk indexing.
"""

import sqlite3
from contextlib import contextmanager
import json
import re
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from app.core import logger, settings

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)
DB_PATH = DATA_DIR / "documents.db"


class DocumentStore:
    """Manages document metadata, full texts, chunks, and FTS5 retrieval."""

    @contextmanager
    def _connection(self):
        """Open a SQLite connection and always commit/rollback and close it.

        sqlite3.Connection's context manager handles transactions but does not
        close the connection. Explicit cleanup is important on Windows, where
        an open handle prevents temporary database files from being deleted.
        """
        conn = sqlite3.connect(self.db_path)
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = str(db_path or DB_PATH)
        self._init_db()

    def _init_db(self):
        """Create documents and chunks tables with FTS5 search index."""
        try:
            with self._connection() as conn:
                cursor = conn.cursor()
                # Documents metadata table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS documents (
                        document_id TEXT PRIMARY KEY,
                        session_id TEXT,
                        user_id TEXT,
                        filename TEXT NOT NULL,
                        file_type TEXT NOT NULL,
                        page_count INTEGER NOT NULL,
                        size_bytes INTEGER NOT NULL,
                        full_text TEXT,
                        metadata TEXT,
                        created_at TEXT NOT NULL
                    )
                """)

                # Chunks table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS document_chunks (
                        chunk_id TEXT PRIMARY KEY,
                        document_id TEXT NOT NULL,
                        session_id TEXT,
                        filename TEXT NOT NULL,
                        page_number INTEGER NOT NULL,
                        chunk_index INTEGER NOT NULL,
                        content TEXT NOT NULL,
                        metadata TEXT,
                        embedding BLOB,
                        created_at TEXT NOT NULL,
                        FOREIGN KEY (document_id) REFERENCES documents(document_id) ON DELETE CASCADE
                    )
                """)

                cursor.execute("CREATE INDEX IF NOT EXISTS idx_doc_session ON documents(session_id)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_chunk_doc ON document_chunks(document_id, page_number)")
                # Backward-compatible migration for existing documents.db files.
                columns = {row[1] for row in cursor.execute("PRAGMA table_info(document_chunks)")}
                if "embedding" not in columns:
                    cursor.execute("ALTER TABLE document_chunks ADD COLUMN embedding BLOB")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_chunk_session ON document_chunks(session_id)")

                # FTS5 Full-Text Search Virtual Table
                cursor.execute("""
                    CREATE VIRTUAL TABLE IF NOT EXISTS document_chunks_fts USING fts5(
                        chunk_id UNINDEXED,
                        document_id UNINDEXED,
                        session_id UNINDEXED,
                        page_number UNINDEXED,
                        content
                    )
                """)
                conn.commit()
            logger.info(f"DocumentStore initialized at: {self.db_path}")
        except Exception as e:
            logger.error(f"Failed to initialize DocumentStore: {e}")
            raise

    def save_document(
        self,
        document_id: str,
        filename: str,
        file_type: str,
        page_count: int,
        size_bytes: int,
        full_text: str,
        metadata: Dict[str, Any],
        session_id: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> bool:
        """Save a processed document record."""
        try:
            now = datetime.now(timezone.utc).isoformat()
            with self._connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT OR REPLACE INTO documents (
                        document_id, session_id, user_id, filename,
                        file_type, page_count, size_bytes, full_text,
                        metadata, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    document_id,
                    session_id,
                    user_id,
                    filename,
                    file_type,
                    page_count,
                    size_bytes,
                    full_text,
                    json.dumps(metadata),
                    now
                ))
                conn.commit()
            return True
        except Exception as e:
            logger.error(f"Failed to save document {document_id}: {e}")
            return False

    def save_chunks(
        self,
        document_id: str,
        chunks: List[Dict[str, Any]],
        session_id: Optional[str] = None,
        filename: Optional[str] = None
    ) -> bool:
        """Save document chunks and index them into FTS5."""
        try:
            now = datetime.now(timezone.utc).isoformat()
            with self._connection() as conn:
                cursor = conn.cursor()

                for chunk in chunks:
                    chunk_id = chunk["chunk_id"]
                    page_number = chunk.get("page_number", 1)
                    chunk_index = chunk.get("chunk_index", 0)
                    content = chunk.get("content", "")
                    meta = json.dumps(chunk.get("metadata", {}))

                    # Insert chunk
                    embedding = chunk.get("embedding")
                    cursor.execute("""
                        INSERT OR REPLACE INTO document_chunks (
                            chunk_id, document_id, session_id, filename,
                            page_number, chunk_index, content, metadata, embedding, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        chunk_id, document_id, session_id, filename or "",
                        page_number, chunk_index, content, meta, embedding, now
                    ))

                    # FTS5 is not a foreign-key table; remove stale rows on re-index.
                    cursor.execute("DELETE FROM document_chunks_fts WHERE chunk_id = ?", (chunk_id,))
                    cursor.execute("""
                        INSERT INTO document_chunks_fts (
                            chunk_id, document_id, session_id, page_number, content
                        ) VALUES (?, ?, ?, ?, ?)
                    """, (chunk_id, document_id, session_id, page_number, content))

                conn.commit()
            logger.info(f"Saved and indexed {len(chunks)} chunks for document {document_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to save chunks for document {document_id}: {e}")
            return False

    def get_document(self, document_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a document by ID."""
        try:
            with self._connection() as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM documents WHERE document_id = ?", (document_id,))
                row = cursor.fetchone()
                if not row:
                    return None
                return dict(row)
        except Exception as e:
            logger.error(f"Failed to get document {document_id}: {e}")
            return None

    def get_session_documents(self, session_id: str) -> List[Dict[str, Any]]:
        """Retrieve all documents uploaded in a chat session."""
        try:
            with self._connection() as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT document_id, session_id, filename, file_type,
                           page_count, size_bytes, created_at, metadata
                    FROM documents
                    WHERE session_id = ?
                    ORDER BY created_at DESC
                """, (session_id,))
                return [dict(r) for r in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Failed to get documents for session {session_id}: {e}")
            return []

    def get_all_chunks_for_document(self, document_id: str) -> List[Dict[str, Any]]:
        """Retrieve all chunks for a document in sequential order."""
        try:
            with self._connection() as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT chunk_id, document_id, filename, page_number, chunk_index, content
                    FROM document_chunks
                    WHERE document_id = ?
                    ORDER BY page_number ASC, chunk_index ASC
                """, (document_id,))
                return [dict(r) for r in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Failed to get chunks for document {document_id}: {e}")
            return []

    def search_chunks(
        self,
        query: str,
        session_id: Optional[str] = None,
        document_id: Optional[str] = None,
        page_number: Optional[int] = None,
        top_k: int = 6,
        query_embedding: Optional[bytes] = None,
    ) -> List[Dict[str, Any]]:
        """
        Hybrid retrieval: FTS5 BM25 + exact cosine similarity, fused with RRF.
        Embeddings are stored as float32 BLOBs so no external vector database is
        required for the current single-instance deployment.
        """
        import numpy as np

        filters = []
        params: List[Any] = []
        if document_id:
            filters.append("c.document_id = ?")
            params.append(document_id)
        elif session_id:
            filters.append("c.session_id = ?")
            params.append(session_id)
        if page_number is not None:
            filters.append("c.page_number = ?")
            params.append(page_number)
        where_clause = (" AND " + " AND ".join(filters)) if filters else ""
        candidate_k = max(top_k * 4, settings.DOCUMENT_HYBRID_CANDIDATES)

        # A direct page request is an explicit location constraint, not a semantic
        # ranking task. Preserve the page's natural reading order.
        if page_number is not None:
            try:
                with self._connection() as conn:
                    conn.row_factory = sqlite3.Row
                    cursor = conn.cursor()
                    sql = """
                        SELECT chunk_id, document_id, filename, page_number, content
                        FROM document_chunks c WHERE c.page_number = ?
                    """
                    page_params: List[Any] = [page_number]
                    if document_id:
                        sql += " AND c.document_id = ?"
                        page_params.append(document_id)
                    elif session_id:
                        sql += " AND c.session_id = ?"
                        page_params.append(session_id)
                    sql += " ORDER BY c.chunk_index ASC LIMIT ?"
                    page_params.append(top_k)
                    cursor.execute(sql, page_params)
                    page_rows = [dict(row) for row in cursor.fetchall()]
                    if page_rows:
                        for row in page_rows:
                            row["retrieval_method"] = "page"
                        return page_rows
            except sqlite3.Error as exc:
                logger.warning("Page-specific retrieval failed; continuing with hybrid search: %s", exc)

        bm25_rows: List[Dict[str, Any]] = []
        vector_rows: List[Dict[str, Any]] = []

        try:
            with self._connection() as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()

                clean_query = self._sanitize_fts_query(query)
                if clean_query:
                    try:
                        cursor.execute(
                            """
                            SELECT c.chunk_id, c.document_id, c.filename, c.page_number,
                                   c.content, f.rank
                            FROM document_chunks_fts f
                            JOIN document_chunks c ON f.chunk_id = c.chunk_id
                            WHERE document_chunks_fts MATCH ?
                            """ + where_clause + " ORDER BY f.rank LIMIT ?",
                            [clean_query, *params, candidate_k],
                        )
                        bm25_rows = [dict(row) for row in cursor.fetchall()]
                    except sqlite3.Error as exc:
                        logger.warning("BM25 retrieval failed; using lexical fallback: %s", exc)

                if not bm25_rows:
                    bm25_rows = self._fallback_term_search(
                        query, session_id=session_id, document_id=document_id,
                        top_k=candidate_k, page_number=page_number,
                    )

                if query_embedding:
                    cursor.execute(
                        """
                        SELECT c.chunk_id, c.document_id, c.filename, c.page_number,
                               c.content, c.embedding
                        FROM document_chunks c
                        WHERE c.embedding IS NOT NULL
                        """ + where_clause + " LIMIT 5000",
                        params,
                    )
                    query_vector = np.frombuffer(query_embedding, dtype=np.float32)
                    query_norm = float(np.linalg.norm(query_vector))
                    if query_norm > 0:
                        scored = []
                        for row in cursor.fetchall():
                            item = dict(row)
                            raw_vector = item.pop("embedding", None)
                            if not raw_vector:
                                continue
                            vector = np.frombuffer(raw_vector, dtype=np.float32)
                            if vector.shape != query_vector.shape:
                                continue
                            denominator = query_norm * float(np.linalg.norm(vector))
                            if denominator == 0:
                                continue
                            similarity = float(np.dot(query_vector, vector) / denominator)
                            item["similarity"] = similarity
                            scored.append(item)
                        scored.sort(key=lambda item: item["similarity"], reverse=True)
                        vector_rows = scored[:candidate_k]

        except Exception as exc:
            logger.exception("Hybrid document retrieval failed: %s", exc)
            return self._fallback_term_search(
                query, session_id=session_id, document_id=document_id,
                top_k=top_k, page_number=page_number,
            )

        # Reciprocal Rank Fusion is robust to incomparable BM25/cosine score scales.
        fused: Dict[str, Dict[str, Any]] = {}
        rrf_k = settings.DOCUMENT_RRF_K
        for rank, item in enumerate(bm25_rows, start=1):
            chunk_id = item["chunk_id"]
            fused[chunk_id] = {**item, "rrf_score": 1.0 / (rrf_k + rank), "retrieval_methods": ["bm25"]}
        for rank, item in enumerate(vector_rows, start=1):
            chunk_id = item["chunk_id"]
            if chunk_id not in fused:
                fused[chunk_id] = {**item, "rrf_score": 0.0, "retrieval_methods": []}
            fused[chunk_id]["rrf_score"] += 1.0 / (rrf_k + rank)
            fused[chunk_id]["retrieval_methods"].append("dense")
            if "similarity" in item:
                fused[chunk_id]["similarity"] = item["similarity"]

        ranked = sorted(fused.values(), key=lambda item: item["rrf_score"], reverse=True)
        for item in ranked:
            item["retrieval_method"] = "+".join(item.pop("retrieval_methods", []))
        return ranked[:top_k]

    def _sanitize_fts_query(self, query: str) -> str:
        """Extract alphanumeric words and join with OR for broad fuzzy match."""
        tokens = re.findall(r"\b[A-Za-z0-9_\-\$₹%]{2,}\b", query)
        if not tokens:
            return ""
        # Filter out common stop words
        stopwords = {"what", "when", "where", "which", "who", "whom", "this", "that", "these", "those",
                     "is", "are", "was", "were", "be", "been", "being", "have", "has", "had", "does", "did",
                     "the", "and", "or", "for", "from", "with", "about", "into", "through", "during", "after"}
        meaningful = [t for t in tokens if t.lower() not in stopwords]
        if not meaningful:
            meaningful = tokens
        return " OR ".join(f'"{t}"' for t in meaningful[:8])

    def _fallback_term_search(
        self,
        query: str,
        session_id: Optional[str] = None,
        document_id: Optional[str] = None,
        top_k: int = 6,
        page_number: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Fallback keyword scanner for chunks."""
        try:
            tokens = [t.lower() for t in re.findall(r"\b\w{3,}\b", query)]
            with self._connection() as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                sql = "SELECT chunk_id, document_id, filename, page_number, content FROM document_chunks WHERE 1=1"
                params = []
                if document_id:
                    sql += " AND document_id = ?"
                    params.append(document_id)
                elif session_id:
                    sql += " AND session_id = ?"
                    params.append(session_id)
                if page_number is not None:
                    sql += " AND page_number = ?"
                    params.append(page_number)
                sql += " LIMIT 5000"
                cursor.execute(sql, params)
                all_chunks = [dict(r) for r in cursor.fetchall()]

            # Score each chunk by term hits
            scored = []
            for chunk in all_chunks:
                text_lower = chunk["content"].lower()
                score = sum(1 for t in tokens if t in text_lower)
                if score > 0:
                    scored.append((score, chunk))

            scored.sort(key=lambda x: x[0], reverse=True)
            return [item[1] for item in scored[:top_k]]
        except Exception as e:
            logger.error(f"Fallback search error: {e}")
            return []

    def delete_document(self, document_id: str) -> bool:
        """Delete a document and its chunks."""
        try:
            with self._connection() as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM documents WHERE document_id = ?", (document_id,))
                cursor.execute("DELETE FROM document_chunks WHERE document_id = ?", (document_id,))
                cursor.execute("DELETE FROM document_chunks_fts WHERE document_id = ?", (document_id,))
                conn.commit()
            return True
        except Exception as e:
            logger.error(f"Failed to delete document {document_id}: {e}")
            return False

    def detach_session_documents(self, session_id: str) -> bool:
        """Detach all documents from a given session without deleting records."""
        try:
            with self._connection() as conn:
                cursor = conn.cursor()
                cursor.execute("UPDATE documents SET session_id = NULL WHERE session_id = ?", (session_id,))
                cursor.execute("UPDATE document_chunks SET session_id = NULL WHERE session_id = ?", (session_id,))
                cursor.execute("UPDATE document_chunks_fts SET session_id = NULL WHERE session_id = ?", (session_id,))
                conn.commit()
            return True
        except Exception as e:
            logger.error(f"Failed to detach session {session_id}: {e}")
            return False


document_store = DocumentStore()
