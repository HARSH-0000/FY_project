"""
Semantic response cache for IRIUM.

Stores embeddings and response payloads in Redis Search vector indexes.
The cache is deliberately conservative: only stable SIMPLE-route responses
are eligible, and lookups are scoped by user and prior conversation context.
"""

import asyncio
import hashlib
import json
import re
import threading
import time
from typing import Any, Dict, List, Optional

import numpy as np

from app.core import logger, settings
from app.services.cache import cache_service


INDEX_NAME = "irium_semantic_idx"
KEY_PREFIX = "irium:semantic:"
EMBEDDING_DIMENSION = 384


class SemanticCacheService:
    """Redis-backed semantic cache using cosine similarity."""

    VOLATILE_QUERY_PATTERN = re.compile(
        r"\b("
        r"today|tonight|right now|currently|current|latest|recent|live|"
        r"real[\s-]?time|as of|this week|this month|this quarter|"
        r"share price|stock price|market price|trading at|intraday|"
        r"exchange rate|forex rate|usd\s*/\s*inr|price target"
        r")\b",
        flags=re.IGNORECASE,
    )

    def __init__(self) -> None:
        self._model = None
        self._model_lock = threading.Lock()
        self._index_lock = asyncio.Lock()
        self._index_ready = False
        self._model_load_failed = False
        self._last_index_attempt = 0.0
        self._semantic_hits = 0
        self._semantic_misses = 0
        self._semantic_writes = 0
        self._semantic_errors = 0

    @staticmethod
    def is_cacheable_query(query: str) -> bool:
        """Only short, stable informational questions are eligible."""
        text = (query or "").strip()
        if len(text) < 8 or len(text) > 1000:
            return False
        return not SemanticCacheService.VOLATILE_QUERY_PATTERN.search(text)

    @staticmethod
    def build_context_fingerprint(
        conversation_history: Optional[List[Dict[str, Any]]],
        current_query: str,
        original_query: Optional[str] = None,
        memory_context: str = "",
        conversation_intent: str = "FOLLOW_UP",
    ) -> str:
        """
        Fingerprint prior turns only. The current user message is removed so
        paraphrases in the same context can find one another semantically.
        """
        current_values = {
            value.strip().casefold()
            for value in (current_query, original_query or "")
            if value and value.strip()
        }

        turns = []
        for turn in conversation_history or []:
            if not isinstance(turn, dict):
                continue
            role = str(turn.get("role", "user")).strip().lower()
            content = str(turn.get("content", "")).strip()
            if content:
                turns.append({"role": role, "content": content})

        # The frontend may include the current user message in the supplied
        # history. Remove only that trailing turn, preserving older repetitions.
        if (
            turns
            and turns[-1]["role"] == "user"
            and turns[-1]["content"].casefold() in current_values
        ):
            turns.pop()

        # Standalone NEW_QUERY requests should share the global (or user-scoped)
        # semantic cache even when the conversation contains unrelated prior turns.
        # Only referential FOLLOW_UP requests need a history-specific cache scope.
        intent = str(conversation_intent or "NEW_QUERY").upper()
        prior_turns = turns[-6:] if intent == "FOLLOW_UP" else []
        context_payload = {
            "intent": intent,
            "turns": prior_turns,
            "memory": (memory_context or "").strip(),
        }
        if not context_payload["turns"] and not context_payload["memory"]:
            return "no-history"

        serialized = json.dumps(
            context_payload,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        )
        return hashlib.sha256(serialized.encode("utf-8")).hexdigest()[:24]

    @staticmethod
    def build_scope(user_id: Optional[int]) -> str:
        """Isolate authenticated users while allowing safe public-cache reuse."""
        identity = f"user:{user_id}" if user_id is not None else "anonymous"
        return hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]

    @staticmethod
    def build_entity_signature(query: str) -> str:
        """Prevent similar questions about different known tickers sharing answers."""
        try:
            from app.services.memory import memory_service

            entities = set(memory_service.extract_companies_from_query(query))
        except Exception:
            entities = set()

        # Normalize common company-name aliases to the same canonical symbol.
        # This prevents "Axis Bank" and "AXISBANK" from entering different cache scopes.
        aliases = {
            "HDFC BANK": ("HDFCBANK", "HDFC"),
            "ICICI BANK": ("ICICIBANK", "ICICI"),
            "AXIS BANK": ("AXISBANK", "AXIS"),
            "KOTAK MAHINDRA BANK": ("KOTAKBANK", "KOTAK"),
            "STATE BANK OF INDIA": ("SBIN", "SBI"),
            "PUNJAB NATIONAL BANK": ("PNB",),
            "BANK OF BARODA": ("BANKBARODA",),
            "CANARA BANK": ("CANBK",),
            "IDFC FIRST BANK": ("IDFCFIRSTB",),
            "BAJAJ FINANCE": ("BAJFINANCE",),
            "LARSEN AND TOUBRO": ("LT",),
            "RELIANCE INDUSTRIES": ("RELIANCE",),
            "TATA CONSULTANCY SERVICES": ("TCS",),
            "TATA MOTORS": ("TATAMOTORS",),
            "TATA STEEL": ("TATASTEEL",),
            "BHARTI AIRTEL": ("BHARTIARTL",),
            "SUN PHARMA": ("SUNPHARMA",),
            "HINDUSTAN UNILEVER": ("HINDUNILVR",),
            "ASIAN PAINTS": ("ASIANPAINT",),
            "ULTRATECH CEMENT": ("ULTRACEMCO",),
            "HCL TECHNOLOGIES": ("HCLTECH",),
            "TECH MAHINDRA": ("TECHM",),
            "JSW STEEL": ("JSWSTEEL",),
            "ADANI ENTERPRISES": ("ADANIENT",),
            "ADANI PORTS": ("ADANIPORTS",),
        }
        normalized_query = re.sub(r"[^a-z0-9]+", " ", query.casefold()).strip()
        for company_name, (canonical_symbol, *aliases_to_remove) in aliases.items():
            if re.search(
                rf"\\b{re.escape(company_name.casefold())}\\b",
                normalized_query,
            ):
                entities.difference_update(aliases_to_remove)
                entities.add(canonical_symbol)

        raw_entities = ",".join(sorted(entities)) if entities else "no-known-entity"
        return hashlib.sha256(raw_entities.encode("utf-8")).hexdigest()[:24]

    @staticmethod
    def _model_signature() -> str:
        return hashlib.sha256(
            settings.SEMANTIC_CACHE_MODEL.encode("utf-8")
        ).hexdigest()[:16]

    def _get_redis_client(self):
        if not settings.REDIS_ENABLED or cache_service._using_fallback:
            return None
        return cache_service._redis_client

    def _get_model_sync(self):
        if self._model is not None:
            return self._model
        if self._model_load_failed:
            return None

        with self._model_lock:
            if self._model is not None:
                return self._model
            if self._model_load_failed:
                return None
            try:
                from fastembed import TextEmbedding

                self._model = TextEmbedding(
                    model_name=settings.SEMANTIC_CACHE_MODEL,
                    cache_dir=settings.SEMANTIC_CACHE_MODEL_CACHE_DIR,
                    threads=settings.SEMANTIC_CACHE_EMBEDDING_THREADS,
                )
                logger.info(
                    "Semantic cache embedding model loaded: "
                    f"{settings.SEMANTIC_CACHE_MODEL}"
                )
                return self._model
            except Exception as exc:
                self._model_load_failed = True
                self._semantic_errors += 1
                logger.warning(
                    "Semantic cache embedding model could not be loaded; "
                    f"semantic caching is skipped: {exc}"
                )
                return None

    async def _embed(self, text: str) -> Optional[np.ndarray]:
        model = await asyncio.to_thread(self._get_model_sync)
        if model is None:
            return None

        try:
            # FastEmbed returns a generator of NumPy vectors and uses ONNX Runtime,
            # avoiding the large PyTorch runtime for this CPU-only cache workload.
            vector = await asyncio.to_thread(
                lambda: next(iter(model.embed([text])))
            )
            vector = np.asarray(vector, dtype=np.float32).reshape(-1)
            if vector.size != EMBEDDING_DIMENSION:
                raise ValueError(
                    f"Expected {EMBEDDING_DIMENSION} dimensions, got {vector.size}"
                )
            return vector
        except Exception as exc:
            self._semantic_errors += 1
            logger.warning(f"Semantic cache embedding failed: {exc}")
            return None

    async def _ensure_index(self, client) -> bool:
        if self._index_ready:
            return True

        # Avoid repeatedly retrying an unavailable Redis Search module.
        if time.monotonic() - self._last_index_attempt < 30:
            return False

        async with self._index_lock:
            if self._index_ready:
                return True
            self._last_index_attempt = time.monotonic()

            try:
                await client.ft(INDEX_NAME).info()
                self._index_ready = True
                return True
            except Exception:
                pass

            try:
                from redis.commands.search.field import TagField, VectorField
                try:
                    from redis.commands.search.index_definition import (
                        IndexDefinition,
                        IndexType,
                    )
                except ImportError:
                    # Compatibility with older redis-py releases.
                    from redis.commands.search.indexDefinition import (
                        IndexDefinition,
                        IndexType,
                    )

                schema = (
                    TagField("namespace"),
                    TagField("scope"),
                    TagField("context"),
                    TagField("entities"),
                    TagField("route"),
                    TagField("model"),
                    VectorField(
                        "embedding",
                        "HNSW",
                        {
                            "TYPE": "FLOAT32",
                            "DIM": EMBEDDING_DIMENSION,
                            "DISTANCE_METRIC": "COSINE",
                            "M": 16,
                            "EF_CONSTRUCTION": 200,
                        },
                    ),
                )
                await client.ft(INDEX_NAME).create_index(
                    schema,
                    definition=IndexDefinition(
                        prefix=[KEY_PREFIX],
                        index_type=IndexType.HASH,
                    ),
                )
                self._index_ready = True
                logger.info(
                    f"Semantic cache Redis vector index ready: {INDEX_NAME}"
                )
                return True
            except Exception as exc:
                # Another worker may have created the index between info/create.
                try:
                    await client.ft(INDEX_NAME).info()
                    self._index_ready = True
                    return True
                except Exception:
                    self._semantic_errors += 1
                    logger.warning(
                        "Semantic cache Redis vector index unavailable. "
                        "Ensure Redis 8+ with vector search is running: "
                        f"{exc}"
                    )
                    return False

    async def search(
        self,
        query: str,
        scope: str,
        context: str,
        entities: str,
    ) -> Optional[Dict[str, Any]]:
        """Return a safely scoped cached result above the similarity threshold."""
        if not settings.SEMANTIC_CACHE_ENABLED or not self.is_cacheable_query(query):
            return None

        client = self._get_redis_client()
        if client is None or not await self._ensure_index(client):
            return None

        vector = await self._embed(query)
        if vector is None:
            return None

        try:
            from redis.commands.search.query import Query

            top_k = max(1, min(int(settings.SEMANTIC_CACHE_TOP_K), 20))
            filter_query = (
                f"(@namespace:{{research}} "
                f"@scope:{{{scope}}} "
                f"@context:{{{context}}} "
                f"@entities:{{{entities}}} "
                f"@route:{{SIMPLE}} "
                f"@model:{{{self._model_signature()}}})"
                f"=>[KNN {top_k} @embedding $vec AS distance]"
            )
            redis_query = (
                Query(filter_query)
                .return_field("distance")
                .paging(0, top_k)
                .dialect(2)
            )
            response = await client.ft(INDEX_NAME).search(
                redis_query,
                query_params={"vec": vector.tobytes()},
            )

            threshold = float(settings.SEMANTIC_CACHE_THRESHOLD)
            for document in response.docs:
                distance = float(getattr(document, "distance", 2.0))
                similarity = 1.0 - distance
                if similarity < threshold:
                    continue

                document_id = getattr(document, "id", None)
                payload_text = (
                    await client.hget(document_id, "payload")
                    if document_id
                    else getattr(document, "payload", None)
                )
                if not payload_text:
                    continue

                try:
                    cached_result = json.loads(payload_text)
                except (TypeError, ValueError):
                    continue

                if (
                    not isinstance(cached_result, dict)
                    or cached_result.get("error")
                    or cached_result.get("type") == "report"
                    or cached_result.get("requires_clarification")
                    or str(cached_result.get("route", "")).upper() != "SIMPLE"
                ):
                    continue

                self._semantic_hits += 1
                logger.info(
                    "Semantic cache HIT "
                    f"(similarity={similarity:.4f}, threshold={threshold:.4f})"
                )
                return {
                    "result": cached_result,
                    "similarity": round(similarity, 4),
                }

            self._semantic_misses += 1
            return None
        except Exception as exc:
            self._semantic_errors += 1
            logger.warning(f"Semantic cache lookup failed; continuing to research: {exc}")
            return None

    async def store(
        self,
        query: str,
        result: Dict[str, Any],
        scope: str,
        context: str,
        entities: str,
        ttl_seconds: int,
    ) -> bool:
        """Store eligible SIMPLE-route responses with an expiring vector record."""
        if not settings.SEMANTIC_CACHE_ENABLED or not self.is_cacheable_query(query):
            return False
        if (
            not isinstance(result, dict)
            or result.get("error")
            or result.get("type") == "report"
            or result.get("requires_clarification")
            or str(result.get("route", "")).upper() != "SIMPLE"
        ):
            return False

        client = self._get_redis_client()
        if client is None or not await self._ensure_index(client):
            return False

        vector = await self._embed(query)
        if vector is None:
            return False

        normalized_query = " ".join(query.casefold().split())
        key_material = f"{scope}:{context}:{entities}:{normalized_query}"
        key_hash = hashlib.sha256(key_material.encode("utf-8")).hexdigest()
        redis_key = f"{KEY_PREFIX}{key_hash}"

        try:
            mapping = {
                "namespace": "research",
                "scope": scope,
                "context": context,
                "entities": entities,
                "route": "SIMPLE",
                "model": self._model_signature(),
                "query": query[:1000],
                "payload": json.dumps(result, ensure_ascii=False, default=str),
                "embedding": vector.tobytes(),
            }
            pipeline = client.pipeline(transaction=True)
            pipeline.hset(redis_key, mapping=mapping)
            pipeline.expire(redis_key, max(1, int(ttl_seconds)))
            await pipeline.execute()
            self._semantic_writes += 1
            return True
        except Exception as exc:
            self._semantic_errors += 1
            logger.warning(f"Semantic cache write failed; research response is unaffected: {exc}")
            return False

    async def clear(self) -> int:
        """Delete semantic cache records without dropping the shared Redis index."""
        client = self._get_redis_client()
        if client is None:
            return 0

        try:
            keys = [
                key
                async for key in client.scan_iter(match=f"{KEY_PREFIX}*", count=500)
            ]
            if not keys:
                return 0
            return int(await client.delete(*keys))
        except Exception as exc:
            self._semantic_errors += 1
            logger.warning(f"Semantic cache clear failed: {exc}")
            return 0

    async def get_stats(self) -> Dict[str, Any]:
        client = self._get_redis_client()
        redis_vector_ready = False
        if settings.SEMANTIC_CACHE_ENABLED and client is not None:
            redis_vector_ready = await self._ensure_index(client)

        return {
            "enabled": bool(settings.SEMANTIC_CACHE_ENABLED),
            "backend": "redis_vector" if redis_vector_ready else "unavailable",
            "index": INDEX_NAME,
            "index_ready": redis_vector_ready,
            "model": settings.SEMANTIC_CACHE_MODEL,
            "model_loaded": self._model is not None,
            "similarity_threshold": settings.SEMANTIC_CACHE_THRESHOLD,
            "top_k": settings.SEMANTIC_CACHE_TOP_K,
            "hits": self._semantic_hits,
            "misses": self._semantic_misses,
            "writes": self._semantic_writes,
            "errors": self._semantic_errors,
        }


semantic_cache_service = SemanticCacheService()
