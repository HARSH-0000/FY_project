# IRIUM document RAG

## Retrieval architecture

- **Parsing:** Docling is the required primary parser for PDF/DOCX (headings, reading order, tables and page provenance). It does not silently fall back when parsing fails.
- **Chunking:** page-aware paragraph chunks retain heading context and keep Markdown tables together.
- **Embeddings:** local FastEmbed ONNX model `BAAI/bge-small-en-v1.5` (384 dimensions).
- **Sparse retrieval:** SQLite FTS5 BM25.
- **Dense retrieval:** exact cosine similarity over document-scoped float32 vectors stored in SQLite.
- **Fusion:** Reciprocal Rank Fusion (RRF), avoiding direct comparison of BM25 and cosine score scales.
- **Grounding:** low-relevance evidence is withheld from the document agent so unrelated questions can fall back to general research.

## Primary parser configuration

Docling is installed as a core application dependency and is the default for PDF/DOCX. The standard Docker build installs it; no optional build argument is required.

```env
DOCUMENT_PARSER_BACKEND=docling
```

Rebuild the image:

```bash
docker compose up -d --build app
```

There is no automatic fallback to PyMuPDF/python-docx if Docling fails. This is intentional: parsing errors must be visible rather than silently returning lower-quality or incomplete extraction. An explicit temporary legacy override is available with `DOCUMENT_PARSER_BACKEND=legacy`, but it is not the default.

**EC2 capacity warning:** Docling loads layout and OCR models and can consume substantial RAM and CPU, especially on first use. Monitor `docker stats` and host memory during the first PDF/DOCX ingestion. If the current EC2 instance runs out of memory or is OOM-killed, resize it before processing large or scanned files.

## Persistence

The document index is stored in `/app/data/documents.db`; embedding model files are stored under `/app/data/fastembed`. Compose now mounts the host `./data` directory at `/app/data`.

**Before the first deployment of this volume change**, preserve any existing in-container document database:

```bash
cd ~/apps/irium
mkdir -p data
docker cp irium_app:/app/data/. ./data/
```

Do this while the old app container still exists and before recreating it. Do not run `docker compose down -v`.

## Existing documents

Existing rows receive a nullable `embedding` column through a backward-compatible SQLite migration. Existing chunks continue to use BM25. New uploads receive dense vectors automatically. Existing documents can be re-uploaded to build dense vectors; a bulk re-embedding command is not included yet.

## Retrieval settings

- `DOCUMENT_EMBEDDING_MODEL`: FastEmbed model name.
- `DOCUMENT_EMBEDDING_CACHE_DIR`: local model cache.
- `DOCUMENT_EMBEDDING_THREADS`: ONNX CPU threads.
- `DOCUMENT_HYBRID_CANDIDATES`: candidate pool per retriever.
- `DOCUMENT_RRF_K`: RRF smoothing constant.
- `DOCUMENT_MIN_VECTOR_SIMILARITY`: minimum semantic score before document evidence is trusted (lexical coverage can also qualify evidence).

## Operational notes

The dense search is an exact cosine scan over chunks scoped to a document or chat session. This avoids adding a Qdrant service to the current small EC2 instance. If the index grows into many thousands of chunks per session, move vectors to Qdrant or PostgreSQL pgvector and retain the same hybrid/RRF interface.
