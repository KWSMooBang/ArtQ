"""Tests for the sync orchestrator (dedupe, upsert, per-source failure isolation)."""

import uuid
from datetime import date

from app.domain.events.enums import EventType
from app.domain.events.schemas import NormalizedEvent, NormalizedVenue
from app.jobs.sync_events import SourceSpec, run_sync

TODAY = date(2026, 7, 8)


class FakeClient:
    def __init__(self, source_name, records=None, error=None):
        self.source_name = source_name
        self._records = records or []
        self._error = error

    async def fetch(self):
        if self._error:
            raise self._error
        return self._records


class FakeSession:
    def __init__(self):
        self.commits = 0
        self.rollbacks = 0

    async def commit(self):
        self.commits += 1

    async def rollback(self):
        self.rollbacks += 1


class FakeRedis:
    def __init__(self):
        self.store = {}

    async def set(self, key, value):
        self.store[key] = value


class FakeRepo:
    def __init__(self):
        self.upserts = []
        self.venues = {}
        self.refresh_calls = 0

    async def find_or_create_venue(self, nv):
        key = nv.name
        if key not in self.venues:
            self.venues[key] = uuid.uuid4()

        class _V:
            id = self.venues[key]

        return _V()

    async def upsert_event(self, ne, venue_id, status):
        self.upserts.append((ne.source, ne.source_id, venue_id, status))
        return True  # treat all as created

    async def refresh_statuses(self, today):
        self.refresh_calls += 1
        return 3


def _mapper(record):
    return NormalizedEvent(
        source=record["source"],
        source_id=record["source_id"],
        type=EventType.performance,
        title=record["title"],
        start_date=record.get("start"),
        end_date=record.get("end"),
        venue=NormalizedVenue(name=record["venue"]) if record.get("venue") else None,
    )


async def test_dedupe_within_batch():
    records = [
        {"source": "kopis", "source_id": "A", "title": "first", "venue": "V1"},
        {"source": "kopis", "source_id": "A", "title": "dup", "venue": "V1"},
        {"source": "kopis", "source_id": "B", "title": "second", "venue": "V1"},
    ]
    repo = FakeRepo()
    session = FakeSession()
    redis = FakeRedis()
    specs = [SourceSpec(FakeClient("kopis", records), _mapper)]

    report = await run_sync(session, redis, specs, today=TODAY, repo=repo)

    # A is deduped → 2 upserts (A, B), and the same venue is reused.
    assert len(repo.upserts) == 2
    assert {u[1] for u in repo.upserts} == {"A", "B"}
    assert len(repo.venues) == 1
    result = report.results[0]
    assert result.normalized == 2
    assert result.created == 2
    assert result.ok


async def test_source_failure_is_isolated():
    good = [{"source": "culture_portal", "source_id": "X", "title": "ok", "venue": "V"}]
    repo = FakeRepo()
    session = FakeSession()
    redis = FakeRedis()
    specs = [
        SourceSpec(FakeClient("kopis", error=RuntimeError("boom")), _mapper),
        SourceSpec(FakeClient("culture_portal", good), _mapper),
    ]

    report = await run_sync(session, redis, specs, today=TODAY, repo=repo)

    by_source = {r.source: r for r in report.results}
    assert by_source["kopis"].ok is False
    assert "boom" in by_source["kopis"].error
    assert by_source["culture_portal"].ok is True
    # The healthy source still upserted despite the other's failure.
    assert len(repo.upserts) == 1
    assert session.rollbacks == 1  # failed source rolled back
    assert repo.refresh_calls == 1  # status refresh runs regardless
    assert report.ok is False


async def test_metrics_recorded_for_successful_source():
    records = [{"source": "kopis", "source_id": "A", "title": "t", "venue": "V"}]
    repo = FakeRepo()
    redis = FakeRedis()
    specs = [SourceSpec(FakeClient("kopis", records), _mapper)]

    await run_sync(FakeSession(), redis, specs, today=TODAY, repo=repo)

    assert redis.store["sync:last_count:kopis"] == 1
    assert "sync:last_success:kopis" in redis.store
