"""Tests for GET /health."""


async def test_health_ok(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["checks"] == {"database": True, "redis": True}


async def test_health_is_unprefixed(client):
    # /health must not live under /api/v1 (used as the raw ALB health check path).
    resp = await client.get("/api/v1/health")
    assert resp.status_code == 404
