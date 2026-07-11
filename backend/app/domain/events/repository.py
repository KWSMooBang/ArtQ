"""Data-access layer for the sync pipeline.

Handles venue resolution (match-or-create), event upsert keyed on
`(source, source_id)`, and the bulk status refresh. All methods operate on
normalized schemas, never on source-specific shapes.
"""

from datetime import date, timedelta

from sqlalchemy import case, cast, func, literal_column, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.events.enums import EventStatus
from app.domain.events.models import Event, Venue
from app.domain.events.schemas import NormalizedEvent, NormalizedVenue
from app.domain.events.status import ENDING_SOON_DAYS, today_kst


def _match_key(value: str | None) -> str:
    return (value or "").strip().lower()


class EventRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def find_or_create_venue(self, nv: NormalizedVenue) -> Venue:
        """Match an existing venue by normalized (name, address); create one on miss.

        v1 uses exact normalized matching. Fuzzy name/address similarity and an
        operator review queue are noted as follow-ups in
        docs/EXTERNAL_INTEGRATIONS.md.
        """
        name_key = _match_key(nv.name)
        addr_key = _match_key(nv.address)
        stmt = select(Venue).where(
            func.lower(func.trim(Venue.name)) == name_key,
            func.coalesce(func.lower(func.trim(Venue.address)), "") == addr_key,
        )
        existing = (await self.session.execute(stmt)).scalars().first()
        if existing is not None:
            return existing

        venue = Venue(
            name=nv.name,
            address=nv.address,
            region=nv.region,
            lat=nv.lat,
            lng=nv.lng,
            category=nv.category,
        )
        if nv.lat is not None and nv.lng is not None:
            venue.geom = func.ST_SetSRID(func.ST_MakePoint(nv.lng, nv.lat), 4326)
        self.session.add(venue)
        # Flush so the new venue gets an id and is visible to subsequent lookups
        # within the same batch (avoids creating duplicates for repeated venues).
        await self.session.flush()
        return venue

    async def upsert_event(
        self,
        ne: NormalizedEvent,
        venue_id,
        status: EventStatus,
    ) -> bool:
        """Insert or update an event by `(source, source_id)`. Returns True if inserted.

        On conflict, mutable fields are refreshed from the source; `created_at` and the
        row id are preserved.
        """
        values = {
            "type": ne.type,
            "title": ne.title,
            "description": ne.description,
            "venue_id": venue_id,
            "start_date": ne.start_date,
            "end_date": ne.end_date,
            "status": status,
            "price_info": ne.price_info,
            "images": ne.images,
            "source": ne.source,
            "source_id": ne.source_id,
            "source_url": ne.source_url,
            "booking_links": [link.model_dump() for link in ne.booking_links],
        }
        stmt = pg_insert(Event).values(**values)
        update_cols = {
            c: stmt.excluded[c]
            for c in values
            if c not in ("source", "source_id")
        }
        update_cols["updated_at"] = func.now()
        stmt = stmt.on_conflict_do_update(
            constraint="uq_events_source_source_id",
            set_=update_cols,
        ).returning(literal_column("(xmax = 0)"))  # xmax==0 => row was freshly inserted
        result = await self.session.execute(stmt)
        return bool(result.scalar())

    async def refresh_statuses(self, today: date | None = None) -> int:
        """Recompute `status` for every event from its dates. Returns rows updated."""
        today = today or today_kst()
        soon = today + timedelta(days=ENDING_SOON_DAYS)
        # Cast the CASE result to the event_status enum so it compares against the
        # enum-typed column (Postgres has no event_status <> text operator).
        new_status = cast(
            case(
                (Event.end_date.is_not(None) & (Event.end_date < today), EventStatus.ended.value),
                (
                    Event.start_date.is_not(None) & (Event.start_date > today),
                    EventStatus.upcoming.value,
                ),
                (
                    Event.end_date.is_not(None) & (Event.end_date <= soon),
                    EventStatus.ending_soon.value,
                ),
                else_=EventStatus.ongoing.value,
            ),
            Event.__table__.c.status.type,
        )
        stmt = (
            update(Event)
            .where(Event.status != new_status)
            .values(status=new_status, updated_at=func.now())
        )
        result = await self.session.execute(stmt)
        return result.rowcount or 0
