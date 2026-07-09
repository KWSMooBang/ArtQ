"""Endpoint tests for the events router (routing, validation, error envelope).

Uses the ASGI client with `get_service` overridden by a fake, so no DB is needed.
"""

import uuid

import pytest
from fastapi import HTTPException

from app.domain.events.enums import EventStatus, EventType
from app.domain.events.router import get_service
from app.domain.events.schemas import EventListItem, EventListResponse, VenueSummary
from app.main import app


class FakeService:
    def __init__(self):
        self.booking_calls = []

    async def list_events(self, *, type_, region, status, page, page_size):
        item = EventListItem(
            id=uuid.uuid4(),
            type=EventType.performance,
            title="여름 콘서트",
            status=EventStatus.ongoing,
            thumbnail="http://img/1.jpg",
            venue=VenueSummary(id=uuid.uuid4(), name="예술의전당", region="서울"),
        )
        return EventListResponse(
            items=[item], total=1, page=page, page_size=page_size, has_next=False
        )

    async def get_event(self, event_id):
        raise HTTPException(status_code=404, detail="Event not found")

    async def log_booking_click(self, event_id, provider):
        self.booking_calls.append((event_id, provider))


@pytest.fixture
def api_client(client):
    fake = FakeService()
    app.dependency_overrides[get_service] = lambda: fake
    yield client, fake
    app.dependency_overrides.pop(get_service, None)


async def test_list_events_ok(api_client):
    client, _ = api_client
    resp = await client.get("/api/v1/events")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 1
    assert body["has_next"] is False
    assert body["items"][0]["thumbnail"] == "http://img/1.jpg"


async def test_list_events_rejects_bad_page_size(api_client):
    client, _ = api_client
    resp = await client.get("/api/v1/events", params={"page_size": 500})
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"


async def test_list_events_rejects_bad_type(api_client):
    client, _ = api_client
    resp = await client.get("/api/v1/events", params={"type": "movie"})
    assert resp.status_code == 422


async def test_get_event_not_found_uses_semantic_code(api_client):
    client, _ = api_client
    resp = await client.get(f"/api/v1/events/{uuid.uuid4()}")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "NOT_FOUND"


async def test_get_event_rejects_bad_uuid(api_client):
    client, _ = api_client
    resp = await client.get("/api/v1/events/not-a-uuid")
    assert resp.status_code == 422


async def test_booking_click_accepted(api_client):
    client, fake = api_client
    eid = uuid.uuid4()
    resp = await client.post(
        f"/api/v1/events/{eid}/booking-click", json={"provider": "interpark"}
    )
    assert resp.status_code == 202
    assert resp.json() == {"status": "ok"}
    assert fake.booking_calls == [(eid, "interpark")]
