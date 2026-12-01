#!/usr/bin/env python3
"""Backfill dense embeddings for chunks indexed before hybrid RAG was enabled."""
import asyncio

from app.services.document_store import document_store
from app.services.document_embeddings import document_embedding_service


async def main() -> None:
    import sqlite3
    from app.services.document_store import DB_PATH

    with sqlite3.connect(DB_PATH) as connection:
        document_ids = [
            row[0] for row in connection.execute(
                "SELECT DISTINCT document_id FROM document_chunks WHERE embedding IS NULL"
            )
        ]

    total = 0
    for document_id in document_ids:
        document = document_store.get_document(document_id)
        if not document:
            continue
        chunks = document_store.get_all_chunks_for_document(document_id)
        for offset in range(0, len(chunks), 32):
            batch = chunks[offset:offset + 32]
            vectors = await asyncio.to_thread(
                document_embedding_service.embed_documents,
                [chunk["content"] for chunk in batch],
            )
            if any(vector is None for vector in vectors):
                raise RuntimeError("Embedding generation failed; existing BM25 indexes were left unchanged.")
            for chunk, vector in zip(batch, vectors):
                chunk["embedding"] = vector
            if not document_store.save_chunks(
                document_id=document_id,
                chunks=batch,
                session_id=document.get("session_id"),
                filename=document.get("filename"),
            ):
                raise RuntimeError(f"Failed to save embeddings for {document_id}")
            total += len(batch)
        print(f"Embedded {len(chunks)} chunks for {document.get('filename')} ({document_id})")

    print(f"Backfill complete: {total} chunks embedded across {len(document_ids)} documents.")


if __name__ == "__main__":
    asyncio.run(main())
