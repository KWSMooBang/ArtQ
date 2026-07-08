"""Redis client used for list caching, today's-pick cache, batch locks, and rate limiting.

A single module-level async client is shared across the app (redis-py manages its own
connection pool). It is closed on application shutdown (see app.main lifespan).
"""

from redis.asyncio import Redis, from_url

from app.core.config import settings

redis_client: Redis = from_url(
    settings.redis_url,
    encoding="utf-8",
    decode_responses=True,
)


def get_redis() -> Redis:
    """FastAPI dependency returning the shared Redis client."""
    return redis_client
