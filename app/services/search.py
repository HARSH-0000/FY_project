from app.providers.tavily import tavily_provider
from app.core import logger
from typing import List, Dict
from app.services.source_policy import official_domains_for_query, rank_source, source_is_official


class SearchService:
    """Search service that retrieves primary sources before secondary coverage."""

    def __init__(self):
        self.tavily = tavily_provider

    def _rank(self, results: List[Dict], preferred: List[str]) -> List[Dict]:
        seen = set()
        unique = []
        for result in results:
            url = (result.get("url") or "").strip()
            if not url or url in seen:
                continue
            seen.add(url)
            result["is_official_source"] = source_is_official(url, preferred)
            result["priority_score"] = rank_source(result, preferred)
            unique.append(result)
        return sorted(
            unique,
            key=lambda item: (item["priority_score"], item.get("score", 0)),
            reverse=True,
        )

    async def _retrieve(self, query: str, max_results: int, depth: str = "basic") -> List[Dict]:
        preferred = official_domains_for_query(query)
        results: List[Dict] = []

        # First pass: search primary sources directly. If none are mapped, skip this pass.
        if preferred:
            try:
                official_results = await self.tavily.search(
                    query=query,
                    max_results=max(5, min(max_results, 8)),
                    search_depth=depth,
                    include_domains=preferred,
                )
                results.extend(official_results)
                logger.info(
                    "Official-source pass returned %s results for domains=%s",
                    len(official_results), preferred,
                )
            except Exception as exc:
                # An official-domain search failure must not prevent a normal search.
                logger.warning("Official-source search failed; continuing with broad search: %s", exc)

        # Second pass: broad search supplies independent secondary evidence and fills gaps.
        try:
            broad_results = await self.tavily.search(
                query=query,
                max_results=max_results,
                search_depth=depth,
            )
            results.extend(broad_results)
        except Exception:
            if not results:
                raise
            logger.warning("Broad search failed; returning official-source results only")

        return self._rank(results, preferred)

    async def search(self, query: str, max_results: int = 10) -> List[Dict]:
        try:
            import time
            from app.core.observability import trace_span, metrics
            from app.services.cache import cache_service

            preferred = official_domains_for_query(query)
            cache_key = cache_service.build_key(
                "search_v2_official_first", query,
                max_results=max_results, preferred_domains=preferred,
            )
            cached = await cache_service.get(cache_key)
            if cached is not None:
                return cached

            start = time.time()
            with trace_span("retrieval:search", results_requested=max_results):
                results = await self._retrieve(query, max_results)
            metrics.record_retrieval((time.time() - start) * 1000)
            await cache_service.set(cache_key, results, ttl_seconds=1800)
            logger.info("Search completed: %s results; official domains=%s", len(results), preferred)
            return results
        except Exception as exc:
            logger.error("Search failed: %s", exc)
            raise

    async def search_with_context(self, query: str, search_depth: str = "basic") -> Dict:
        try:
            import time
            from app.core.observability import trace_span, metrics
            from app.services.cache import cache_service

            preferred = official_domains_for_query(query)
            cache_key = cache_service.build_key(
                "search_context_v2_official_first", query,
                depth=search_depth, preferred_domains=preferred,
            )
            cached = await cache_service.get(cache_key)
            if cached is not None:
                return cached

            start = time.time()
            with trace_span("retrieval:search_with_context", query=query[:50]):
                results = await self._retrieve(
                    query, max_results=10, depth=search_depth
                )
                # The direct answer is obtained from the broad search, not from a
                # restricted official-only result set.
                broad = await self.tavily.search_with_answer(
                    query, search_depth=search_depth
                )
            metrics.record_retrieval((time.time() - start) * 1000)

            # Merge any broad results not already returned by the two-pass search.
            merged = self._rank(
                results + broad.get("results", []), preferred
            )
            payload = {"answer": broad.get("answer", ""), "results": merged}
            await cache_service.set(cache_key, payload, ttl_seconds=1800)
            return payload
        except Exception as exc:
            logger.error("Search with context failed: %s", exc)
            raise


search_service = SearchService()
