"""Liveness/readiness endpoint.

`GET /health` returns 200 only when the app can reach both PostgreSQL and Redis.
Kept unprefixed (no /api/v1) so it can be used directly as the ALB target group
health check path (see docs/DEPLOYMENT.md).
"""

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from redis.asyncio import Redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import get_redis
from app.core.database import get_session

router = APIRouter(tags=["system"])


async def _check_db(session: AsyncSession) -> bool:
    try:
        await session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


async def _check_redis(redis: Redis) -> bool:
    try:
        return bool(await redis.ping())
    except Exception:
        return False


@router.get("/health", summary="Liveness/readiness check")
async def health(
    session: AsyncSession = Depends(get_session),
    redis: Redis = Depends(get_redis),
) -> JSONResponse:
    checks = {
        "database": await _check_db(session),
        "redis": await _check_redis(redis),
    }
    healthy = all(checks.values())
    return JSONResponse(
        status_code=200 if healthy else 503,
        content={
            "status": "ok" if healthy else "unhealthy",
            "checks": checks,
        },
    )
