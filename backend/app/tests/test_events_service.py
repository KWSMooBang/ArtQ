"""Tests for EventService (pagination math, ORM→schema mapping, 404s) with fakes."""

import uuid
from datetime import date, datetime
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.domain.events.enums import EventStatus, EventType
from app.domain.events.service import EventService, _to_list_item


def _venue(name="예술의전당", region="서울"):
    return SimpleNamespace(id=uuid.uuid4(), name=name, region=region)


def _event(**over):
    base = dict(
        id=uuid.uuid4(),
        type=EventType.performance,
        title="여름 콘서트",
        description="설명",
        status=EventStatus.ongoing,
        start_date=date(2026, 7, 1),
        end_date=date(2026, 7, 20),
        price_info="30,000원",
        images=["http://img/1.jpg", "http://img/2.jpg"],
        source="kopis",
        source_url="http://kopis/PF1",
        booking_links=[],
        venue=_venue(),
        created_at=datetime(2026, 7, 1, 0, 0),
        updated_at=datetime(2026, 7, 1, 0, 0),
    )
    base.update(over)
    return SimpleNamespace(**base)


class FakeRepo:
    def __init__(self, rows=None, total=0, event=None):
        self._rows = rows or []
        self._total = total
        self._event = event
        self.last_kwargs = None

    async def list_events(self, **kwargs):
        self.last_kwargs = kwargs
        return self._rows, self._total

    async def get_event(self, event_id):
        return self._event


def test_to_list_item_uses_first_image_as_thumbnail():
    item = _to_list_item(_event())
    assert item.thumbnail == "http://img/1.jpg"
    assert item.venue.name == "예술의전당"


def test_to_list_item_no_images():
    item = _to_list_item(_event(images=[]))
    assert item.thumbnail is None


def test_to_list_item_no_venue():
    item = _to_list_item(_event(venue=None))
    assert item.venue is None


async def test_list_has_next_true_when_more_pages():
    repo = FakeRepo(rows=[_event() for _ in range(20)], total=45)
    svc = EventService(repo)
    resp = await svc.list_events(
        type_=None, region=None, status=None, page=1, page_size=20
    )
    assert resp.total == 45
    assert resp.has_next is True
    assert len(resp.items) == 20


async def test_list_has_next_false_on_last_page():
    repo = FakeRepo(rows=[_event() for _ in range(5)], total=45)
    svc = EventService(repo)
    resp = await svc.list_events(
        type_=None, region=None, status=None, page=3, page_size=20
    )
    assert resp.has_next is False  # 3*20=60 >= 45


async def test_list_forwards_filters_to_repo():
    repo = FakeRepo(rows=[], total=0)
    svc = EventService(repo)
    await svc.list_events(
        type_=EventType.exhibition, region="서울", status=EventStatus.ongoing,
        page=2, page_size=10,
    )
    assert repo.last_kwargs == {
        "type_": EventType.exhibition, "region": "서울",
        "status": EventStatus.ongoing, "page": 2, "page_size": 10,
    }


async def test_get_event_maps_full_detail():
    ev = _event()
    svc = EventService(FakeRepo(event=ev))
    out = await svc.get_event(ev.id)
    assert out.id == ev.id
    assert out.title == "여름 콘서트"
    assert out.venue.name == "예술의전당"
    assert out.images == ["http://img/1.jpg", "http://img/2.jpg"]


async def test_get_event_missing_raises_404():
    svc = EventService(FakeRepo(event=None))
    with pytest.raises(HTTPException) as exc:
        await svc.get_event(uuid.uuid4())
    assert exc.value.status_code == 404


async def test_booking_click_missing_event_raises_404():
    svc = EventService(FakeRepo(event=None))
    with pytest.raises(HTTPException) as exc:
        await svc.log_booking_click(uuid.uuid4(), provider="interpark")
    assert exc.value.status_code == 404
