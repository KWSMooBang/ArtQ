"""FastAPI application entrypoint.

Wires the app-wide concerns (CORS, error envelope, lifespan) and mounts routers.
Application endpoints live under `settings.api_prefix` (/api/v1); `/health` is mounted
unprefixed for load-balancer/orchestrator health checks (docs/API_SPEC.md).
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.cache import redis_client
from app.core.config import settings
from app.core.database import engine
from app.core.errors import register_exception_handlers
from app.domain.curations.router import router as curations_router
from app.domain.events.router import router as events_router
from app.health import router as health_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: resources (DB engine, Redis client) are created lazily at import time.
    yield
    # Shutdown: release pooled connections cleanly.
    await redis_client.aclose()
    await engine.dispose()


app = FastAPI(
    title="ArtQ Backend",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS: allow the Flutter app (mobile + web builds). Tightened per-env later.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)

# Unprefixed health check.
app.include_router(health_router)

# Application routers under /api/v1.
app.include_router(events_router, prefix=settings.api_prefix)
app.include_router(curations_router, prefix=settings.api_prefix)
