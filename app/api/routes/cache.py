"""
Cache management API router for stats, clearing, and invalidation.
"""

from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
from app.services.cache import cache_service

router = APIRouter()


class InvalidateRequest(BaseModel):
    namespace: Optional[str] = None
    query: Optional[str] = None
    key: Optional[str] = None


@router.get("/api/cache/stats")
async def get_cache_stats():
    """Retrieve exact-cache and semantic-cache operational statistics."""
    stats = await cache_service.get_stats()
    from app.services.semantic_cache import semantic_cache_service
    stats["semantic_cache"] = await semantic_cache_service.get_stats()
    return stats


@router.post("/api/cache/clear")
async def clear_cache(pattern: Optional[str] = "irium:*"):
    """Clear all or pattern-matching cached entries."""
    effective_pattern = pattern or "irium:*"
    semantic_deleted = 0
    if effective_pattern in {"*", "irium:*", "irium:semantic:*"}:
        from app.services.semantic_cache import semantic_cache_service
        semantic_deleted = await semantic_cache_service.clear()
    deleted = await cache_service.clear(pattern=effective_pattern)
    return {
        "status": "cleared",
        "keys_deleted": deleted + semantic_deleted,
        "exact_keys_deleted": deleted,
        "semantic_keys_deleted": semantic_deleted,
        "pattern": pattern
    }


@router.post("/api/cache/invalidate")
async def invalidate_entry(request: InvalidateRequest):
    """Invalidate a specific cache key or query."""
    if request.key:
        success = await cache_service.delete(request.key)
        return {"status": "deleted" if success else "not_found", "key": request.key}
    
    if request.namespace and request.query:
        key = cache_service.build_key(request.namespace, request.query)
        success = await cache_service.delete(key)
        return {"status": "deleted" if success else "not_found", "key": key}

    return {"status": "error", "message": "Specify either 'key' or both 'namespace' and 'query'"}
