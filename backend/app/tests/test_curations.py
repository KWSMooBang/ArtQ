"""Tests for curations: service mapping/pagination/404 (fakes) + endpoint routing."""

import uuid
from datetime import UTC, date, datetime
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.domain.curations.router import get_service as curations_get_service
from app.domain.curations.schemas import CurationListResponse
from app.domain.curations.service import CurationService
from app.main import app


def _event():
    return SimpleNamespace(
        id=uuid.uuid4(),
        type="exhibition",
        title="현대미술전",
        status="ongoing",
        start_date=date(2026, 7, 1),
        end_date=date(2026, 9, 1),
        images=["http://img/a.jpg"],
        venue=SimpleNamespace(id=uuid.uuid4(), name="미술관", region="서울", lat=37.5, lng=127.0),
    )


def _curation(published=True, items=1):
    return SimpleNamespace(
        id=uuid.uuid4(),
        title="이번 주 추천",
        description="설명",
        cover_image="http://img/cover.jpg",
        published_at=datetime.now(UTC) if published else None,
        items=[SimpleNamespace(order=i, note=f"n{i}", event=_event()) for i in range(items)],
    )


class FakeRepo:
    def __init__(self, rows=None, total=0, detail=None):
        self._rows = rows or []
        self._total = total
        self._detail = detail
        self.last = None

    async def list_published(self, *, page, page_size):
        self.last = (page, page_size)
        return self._rows, self._total

    async def get_published(self, curation_id):
        return self._detail


async def test_list_maps_summaries_and_has_next():
    repo = FakeRepo(rows=[_curation(), _curation()], total=25)
    svc = CurationService(repo)
    resp = await svc.list_curations(page=1, page_size=20)
    assert resp.total == 25 and resp.has_next is True
    assert len(resp.items) == 2
    assert resp.items[0].title == "이번 주 추천"


async def test_list_last_page_has_next_false():
    repo = FakeRepo(rows=[_curation()], total=5)
    svc = CurationService(repo)
    resp = await svc.list_curations(page=1, page_size=20)
    assert resp.has_next is False


async def test_detail_maps_items_in_order():
    cur = _curation(items=3)
    svc = CurationService(FakeRepo(detail=cur))
    detail = await svc.get_curation(cur.id)
    assert detail.title == "이번 주 추천"
    assert [it.order for it in detail.items] == [0, 1, 2]
    # embedded event uses the shared EventListItem shape (thumbnail from images[0])
    assert detail.items[0].event.thumbnail == "http://img/a.jpg"
    assert detail.items[0].event.venue.name == "미술관"


async def test_detail_missing_or_draft_raises_404():
    svc = CurationService(FakeRepo(detail=None))
    with pytest.raises(HTTPException) as exc:
        await svc.get_curation(uuid.uuid4())
    assert exc.value.status_code == 404


# --- endpoint wiring ---


class FakeService:
    async def list_curations(self, *, page, page_size):
        return CurationListResponse(
            items=[], total=0, page=page, page_size=page_size, has_next=False
        )

    async def get_curation(self, curation_id):
        raise HTTPException(status_code=404, detail="Curation not found")


@pytest.fixture
def cur_client(client):
    app.dependency_overrides[curations_get_service] = lambda: FakeService()
    yield client
    app.dependency_overrides.pop(curations_get_service, None)


async def test_list_endpoint_ok(cur_client):
    resp = await cur_client.get("/api/v1/curations")
    assert resp.status_code == 200
    assert resp.json()["total"] == 0


async def test_detail_endpoint_404_semantic_code(cur_client):
    resp = await cur_client.get(f"/api/v1/curations/{uuid.uuid4()}")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "NOT_FOUND"


async def test_detail_endpoint_rejects_bad_uuid(cur_client):
    resp = await cur_client.get("/api/v1/curations/not-a-uuid")
    assert resp.status_code == 422
