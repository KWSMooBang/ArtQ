"""External data sync batch job (feat-101).

Pipeline per docs/EXTERNAL_INTEGRATIONS.md: fetch → map/normalize → dedupe → upsert →
status refresh. Each source is isolated: one source failing (network, parse, DB) is
logged and does not block the others, and its partial work is rolled back. Minimal
operational metrics (last success time, per-source processed counts) are written to
Redis.

Run as a standalone one-off task (the production-safe way to schedule it — see
docs/DEPLOYMENT.md "Batch Jobs in Production"):

    uv run python -m app.jobs.sync_events
"""

import asyncio
import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.events.repository import EventRepository
from app.domain.events.schemas import NormalizedEvent
from app.domain.events.status import derive_status, today_kst
from app.integrations.base import RawRecord, SourceClient

logger = logging.getLogger(__name__)


@dataclass
class SourceSpec:
    """A source client paired with the mapper that normalizes its records."""

    client: SourceClient
    mapper: Callable[[RawRecord], NormalizedEvent | None]


@dataclass
class SyncResult:
    source: str
    fetched: int = 0
    normalized: int = 0
    created: int = 0
    updated: int = 0
    ok: bool = True
    error: str | None = None


@dataclass
class SyncReport:
    results: list[SyncResult] = field(default_factory=list)
    status_refreshed: int = 0

    @property
    def ok(self) -> bool:
        return all(r.ok for r in self.results)


def _dedupe(events: list[NormalizedEvent]) -> list[NormalizedEvent]:
    """Collapse duplicate (source, source_id) records within a batch, keeping the last."""
    by_key: dict[tuple[str, str], NormalizedEvent] = {}
    for ev in events:
        by_key[(ev.source, ev.source_id)] = ev
    return list(by_key.values())


async def _record_metrics(redis: Redis, result: SyncResult) -> None:
    try:
        if result.ok:
            now = datetime.now(UTC).isoformat()
            await redis.set(f"sync:last_success:{result.source}", now)
            await redis.set(f"sync:last_count:{result.source}", result.normalized)
    except Exception:  # metrics are best-effort; never fail the sync over them
        logger.warning("failed to record sync metrics for %s", result.source, exc_info=True)


async def _sync_one(
    spec: SourceSpec,
    repo: EventRepository,
    session: AsyncSession,
    today: date,
) -> SyncResult:
    source = spec.client.source_name
    result = SyncResult(source=source)
    try:
        raw = await spec.client.fetch()
        result.fetched = len(raw)

        normalized = _dedupe([e for r in raw if (e := spec.mapper(r)) is not None])
        result.normalized = len(normalized)

        for ne in normalized:
            venue = await repo.find_or_create_venue(ne.venue) if ne.venue else None
            status = derive_status(ne.start_date, ne.end_date, today)
            created = await repo.upsert_event(ne, venue.id if venue else None, status)
            if created:
                result.created += 1
            else:
                result.updated += 1

        await session.commit()
        logger.info(
            "%s: fetched=%d normalized=%d created=%d updated=%d",
            source, result.fetched, result.normalized, result.created, result.updated,
        )
    except Exception as exc:
        await session.rollback()
        result.ok = False
        result.error = repr(exc)
        logger.exception("sync failed for source %s", source)
    return result


async def run_sync(
    session: AsyncSession,
    redis: Redis,
    specs: Sequence[SourceSpec],
    *,
    today: date | None = None,
    repo: EventRepository | None = None,
) -> SyncReport:
    """Run the sync for the given sources. Failures are isolated per source."""
    today = today or today_kst()
    repo = repo or EventRepository(session)
    report = SyncReport()

    for spec in specs:
        result = await _sync_one(spec, repo, session, today)
        report.results.append(result)
        await _record_metrics(redis, result)

    # Status refresh runs regardless of individual source outcomes so existing rows
    # transition (e.g. ongoing → ended) even when a source is temporarily down.
    try:
        report.status_refreshed = await repo.refresh_statuses(today)
        await session.commit()
    except Exception:
        await session.rollback()
        logger.exception("status refresh failed")

    return report


def build_specs_from_settings() -> list[SourceSpec]:
    """Construct source specs for every source that has an API key configured.

    A source with no key is skipped with a warning rather than failing the run — keys
    are issued on the provider's timeline (docs/EXTERNAL_INTEGRATIONS.md schedule risk).
    """
    from app.core.config import settings
    from app.integrations.culture_portal.client import CulturePortalClient
    from app.integrations.culture_portal.mapper import map_culture_portal_record
    from app.integrations.kopis.client import KopisClient
    from app.integrations.kopis.mapper import map_kopis_record

    specs: list[SourceSpec] = []
    if settings.kopis_api_key:
        specs.append(SourceSpec(KopisClient(settings.kopis_api_key), map_kopis_record))
    else:
        logger.warning("KOPIS_API_KEY not set — skipping kopis source")
    if settings.culture_portal_api_key:
        specs.append(
            SourceSpec(
                CulturePortalClient(settings.culture_portal_api_key),
                map_culture_portal_record,
            )
        )
    else:
        logger.warning("CULTURE_PORTAL_API_KEY not set — skipping culture_portal source")
    return specs


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    from app.core.cache import redis_client
    from app.core.database import SessionLocal, engine

    specs = build_specs_from_settings()
    if not specs:
        logger.warning("no sources configured (no API keys) — nothing to sync")

    async with SessionLocal() as session:
        report = await run_sync(session, redis_client, specs)

    for r in report.results:
        status = "ok" if r.ok else f"FAILED ({r.error})"
        logger.info(
            "[%s] %s fetched=%d normalized=%d created=%d updated=%d",
            r.source, status, r.fetched, r.normalized, r.created, r.updated,
        )
    logger.info("status refreshed rows: %d", report.status_refreshed)

    await redis_client.aclose()
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
