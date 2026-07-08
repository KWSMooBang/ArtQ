"""Shared test fixtures.

The health test runs without real Postgres/Redis by overriding the DB session and
Redis dependencies with lightweight fakes, so `uv run pytest` is green in CI and on a
fresh checkout without docker-compose up. Integration tests that need real services
are added alongside the features that require them.
"""

from collections.abc import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.cache import get_redis
from app.core.database import get_session
from app.main import app


class _FakeResult:
    def scalar(self):
        return 1


class _FakeSession:
    async def execute(self, *args, **kwargs):
        return _FakeResult()


class _FakeRedis:
    async def ping(self) -> bool:
        return True


async def _override_get_session() -> AsyncGenerator[_FakeSession, None]:
    yield _FakeSession()


def _override_get_redis() -> _FakeRedis:
    return _FakeRedis()


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    app.dependency_overrides[get_session] = _override_get_session
    app.dependency_overrides[get_redis] = _override_get_redis
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()
