"""
Local document embedding service for hybrid document retrieval.
Uses FastEmbed's ONNX BGE-small model; no external embedding API is called.
"""
import threading
from typing import Iterable, List, Optional

from app.core import logger, settings


class DocumentEmbeddingService:
    def __init__(self) -> None:
        self._model = None
        self._lock = threading.Lock()
        self._inference_lock = threading.Lock()
        self._failed = False

    def _get_model(self):
        if self._model is not None or self._failed:
            return self._model
        with self._lock:
            if self._model is not None or self._failed:
                return self._model
            try:
                from fastembed import TextEmbedding
                self._model = TextEmbedding(
                    model_name=settings.DOCUMENT_EMBEDDING_MODEL,
                    cache_dir=settings.DOCUMENT_EMBEDDING_CACHE_DIR,
                    threads=settings.DOCUMENT_EMBEDDING_THREADS,
                )
                logger.info("Document embedding model loaded: %s", settings.DOCUMENT_EMBEDDING_MODEL)
            except Exception as exc:
                self._failed = True
                logger.exception("Document embeddings unavailable; keyword retrieval remains active: %s", exc)
        return self._model

    def embed_documents(self, texts: Iterable[str]) -> List[Optional[bytes]]:
        values = [str(text or "").strip() for text in texts]
        if not values:
            return []
        model = self._get_model()
        if model is None:
            return [None] * len(values)
        try:
            with self._inference_lock:
                vectors = list(model.embed([f"passage: {value}" for value in values]))
            return [vector.astype("float32").tobytes() for vector in vectors]
        except Exception as exc:
            logger.exception("Document embedding failed; falling back to BM25: %s", exc)
            return [None] * len(values)

    def embed_query(self, query: str) -> Optional[bytes]:
        model = self._get_model()
        if model is None:
            return None
        try:
            with self._inference_lock:
                vector = next(model.query_embed(f"query: {query.strip()}"))
            return vector.astype("float32").tobytes()
        except Exception as exc:
            logger.warning("Query embedding failed; using BM25 only: %s", exc)
            return None


document_embedding_service = DocumentEmbeddingService()
