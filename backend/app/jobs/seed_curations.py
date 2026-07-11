"""Dev/demo seed for curations (feat-104).

Builds a few rule-based curations from events already in the DB so the read endpoints
have content locally. This is NOT the production authoring path (curations are
operator-created; automated AI curation is a future extension per docs/ARCHITECTURE.md)
— it's a convenience seed, idempotent by title.

    uv run python -m app.jobs.seed_curations
"""

import asyncio
import logging
from datetime import UTC, datetime

from sqlalchemy import delete, select

from app.domain.curations.models import Curation, CurationItem
from app.domain.events.enums import EventStatus, EventType
from app.domain.events.repository import EventRepository

logger = logging.getLogger(__name__)

# (title, description, filter kwargs for EventRepository.list_events)
SEED_SPECS = [
    (
        "지금 볼 수 있는 전시",
        "현재 진행 중인 전시 모음",
        {"type_": EventType.exhibition, "status": EventStatus.ongoing},
    ),
    (
        "곧 끝나는 공연",
        "막을 내리기 전에 놓치지 마세요",
        {"type_": EventType.performance, "status": EventStatus.ending_soon},
    ),
    (
        "새로 시작하는 공연",
        "곧 개막하는 공연들",
        {"type_": EventType.performance, "status": EventStatus.upcoming},
    ),
]

ITEMS_PER_CURATION = 10


async def seed(session) -> list[tuple[str, int]]:
    event_repo = EventRepository(session)
    results: list[tuple[str, int]] = []

    for title, description, filters in SEED_SPECS:
        # Idempotent by title: remove any existing curation with this title first.
        existing = (
            await session.execute(select(Curation).where(Curation.title == title))
        ).scalars().all()
        for c in existing:
            await session.execute(delete(Curation).where(Curation.id == c.id))

        events, _ = await event_repo.list_events(page=1, page_size=ITEMS_PER_CURATION, **filters)
        if not events:
            logger.info("skip '%s' — no matching events", title)
            continue

        curation = Curation(
            title=title,
            description=description,
            published_at=datetime.now(UTC),
        )
        curation.items = [
            CurationItem(event_id=ev.id, order=i) for i, ev in enumerate(events)
        ]
        session.add(curation)
        results.append((title, len(events)))

    await session.commit()
    return results


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    from app.core.database import SessionLocal, engine

    async with SessionLocal() as session:
        results = await seed(session)

    for title, n in results:
        logger.info("seeded curation '%s' with %d items", title, n)
    logger.info("done: %d curations", len(results))
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
