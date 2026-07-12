"""Tests for GET /events/nearby (F3): mode validation, capped detection, routing.

The PostGIS query itself is exercised in the live verification; here the repo is faked
so we test the service's mode selection and the router wiring (incl. that "nearby" is
not swallowed by the /{event_id} UUID route).
"""

import uuid
from datetime import date
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.domain.events.router import get_service
from app.domain.events.service import EventService
from app.main import app


def _event():
    return SimpleNamespace(
        id=uuid.uuid4(),
        type="performance",
        title="콘서트",
        status="ongoing",
        start_date=date(2026, 7, 1),
        end_date=date(2026, 7, 20),
        images=["http://img/1.jpg"],
        venue=SimpleNamespace(id=uuid.uuid4(), name="홀", region="서울", lat=37.5, lng=127.0),
    )


class FakeRepo:
    def __init__(self, rows=None):
        self._rows = rows or []
        self.last_kwargs = None

    async def find_nearby(self, **kwargs):
        self.last_kwargs = kwargs
        return self._rows


async def test_radius_mode_forwards_center():
    repo = FakeRepo(rows=[_event()])
    svc = EventService(repo)
    resp = await svc.find_nearby(
        lat=37.5, lng=127.0, radius_km=2.0,
        sw_lat=None, sw_lng=None, ne_lat=None, ne_lng=None,
        type_=None, status=None, limit=200,
    )
    assert resp.count == 1 and resp.capped is False
    assert repo.last_kwargs["center"] == (37.5, 127.0)
    assert repo.last_kwargs["bounds"] is None
    assert repo.last_kwargs["limit"] == 201  # +1 to detect cap


async def test_bounds_mode_forwards_bounds():
    repo = FakeRepo(rows=[])
    svc = EventService(repo)
    await svc.find_nearby(
        lat=None, lng=None, radius_km=None,
        sw_lat=37.4, sw_lng=126.9, ne_lat=37.6, ne_lng=127.1,
        type_=None, status=None, limit=200,
    )
    assert repo.last_kwargs["center"] is None
    assert repo.last_kwargs["bounds"] == (37.4, 126.9, 37.6, 127.1)


async def test_capped_when_over_limit():
    repo = FakeRepo(rows=[_event() for _ in range(6)])  # limit+1 rows
    svc = EventService(repo)
    resp = await svc.find_nearby(
        lat=37.5, lng=127.0, radius_km=2.0,
        sw_lat=None, sw_lng=None, ne_lat=None, ne_lng=None,
        type_=None, status=None, limit=5,
    )
    assert resp.capped is True
    assert resp.count == 5  # trimmed to limit


async def test_no_mode_raises_400():
    svc = EventService(FakeRepo())
    with pytest.raises(HTTPException) as exc:
        await svc.find_nearby(
            lat=None, lng=None, radius_km=None,
            sw_lat=None, sw_lng=None, ne_lat=None, ne_lng=None,
            type_=None, status=None, limit=200,
        )
    assert exc.value.status_code == 400


async def test_both_modes_raises_400():
    svc = EventService(FakeRepo())
    with pytest.raises(HTTPException) as exc:
        await svc.find_nearby(
            lat=37.5, lng=127.0, radius_km=2.0,
            sw_lat=37.4, sw_lng=126.9, ne_lat=37.6, ne_lng=127.1,
            type_=None, status=None, limit=200,
        )
    assert exc.value.status_code == 400


async def test_partial_radius_raises_400():
    svc = EventService(FakeRepo())
    with pytest.raises(HTTPException) as exc:
        await svc.find_nearby(
            lat=37.5, lng=None, radius_km=2.0,  # missing lng
            sw_lat=None, sw_lng=None, ne_lat=None, ne_lng=None,
            type_=None, status=None, limit=200,
        )
    assert exc.value.status_code == 400


# --- routing: "nearby" must reach the geo route, not the /{event_id} UUID route ---


class _CapturingService:
    def __init__(self):
        self.called = False

    async def find_nearby(self, **kwargs):
        self.called = True
        from app.domain.events.schemas import NearbyEventsResponse
        return NearbyEventsResponse(items=[], count=0, capped=False)


@pytest.fixture
def nearby_client(client):
    fake = _CapturingService()
    app.dependency_overrides[get_service] = lambda: fake
    yield client, fake
    app.dependency_overrides.pop(get_service, None)


async def test_nearby_route_not_shadowed_by_detail(nearby_client):
    client, fake = nearby_client
    params = {"lat": 37.5, "lng": 127.0, "radius_km": 2}
    resp = await client.get("/api/v1/events/nearby", params=params)
    assert resp.status_code == 200
    assert fake.called is True


async def test_nearby_bad_radius_rejected_by_query_validation(nearby_client):
    client, _ = nearby_client
    params = {"lat": 37.5, "lng": 127.0, "radius_km": -1}
    resp = await client.get("/api/v1/events/nearby", params=params)
    assert resp.status_code == 422  # gt=0 on the Query
