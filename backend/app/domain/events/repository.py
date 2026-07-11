"""Data-access layer for the events domain.

Covers the sync pipeline (venue match-or-create, upsert keyed on
`(source, source_id)`, bulk status refresh) and the read queries backing the
list/detail API (feat-102).
"""

from datetime import date, timedelta
from uuid import UUID

from geoalchemy2 import Geography
from sqlalchemy import case, cast, func, literal_column, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.domain.events.enums import EventStatus, EventType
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

    # --- Read queries (feat-102) ---

    def _apply_filters(self, stmt, *, type_, region, status):
        if type_ is not None:
            stmt = stmt.where(Event.type == type_)
        if status is not None:
            stmt = stmt.where(Event.status == status)
        if region:
            # region values differ across sources (e.g. "서울" vs "서울특별시"), so match
            # loosely on the joined venue's region.
            stmt = stmt.join(Venue, Event.venue_id == Venue.id).where(
                Venue.region.ilike(f"%{region}%")
            )
        return stmt

    async def list_events(
        self,
        *,
        type_: EventType | None = None,
        region: str | None = None,
        status: EventStatus | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Event], int]:
        """Return one page of events (venue eager-loaded) plus the total match count."""
        base = self._apply_filters(
            select(Event), type_=type_, region=region, status=status
        )
        total = await self.session.scalar(
            select(func.count()).select_from(base.order_by(None).subquery())
        )

        rows = (
            await self.session.execute(
                base.options(selectinload(Event.venue))
                .order_by(Event.start_date.asc().nulls_last(), Event.id)
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
        ).scalars().all()
        return list(rows), int(total or 0)

    async def get_event(self, event_id: UUID) -> Event | None:
        return (
            await self.session.execute(
                select(Event)
                .options(selectinload(Event.venue))
                .where(Event.id == event_id)
            )
        ).scalars().first()

    # --- Geo search (feat-103) ---

    async def find_nearby(
        self,
        *,
        center: tuple[float, float] | None = None,  # (lat, lng)
        radius_km: float | None = None,
        bounds: tuple[float, float, float, float] | None = None,  # (sw_lat,sw_lng,ne_lat,ne_lng)
        type_: EventType | None = None,
        status: EventStatus | None = None,
        limit: int = 200,
    ) -> list[Event]:
        """PostGIS geo query joining through Venue.geom. Exactly one of `center+radius_km`
        or `bounds` must be given (validated by the caller). Events whose venue has no
        coordinates are excluded. Radius results are nearest-first."""
        stmt = (
            select(Event)
            .join(Venue, Event.venue_id == Venue.id)
            .where(Venue.geom.is_not(None))
            .options(selectinload(Event.venue))
        )

        if center is not None and radius_km is not None:
            lat, lng = center
            point = cast(func.ST_SetSRID(func.ST_MakePoint(lng, lat), 4326), Geography)
            stmt = stmt.where(func.ST_DWithin(Venue.geom, point, radius_km * 1000)).order_by(
                func.ST_Distance(Venue.geom, point).asc()
            )
        else:
            sw_lat, sw_lng, ne_lat, ne_lng = bounds
            envelope = cast(
                func.ST_MakeEnvelope(sw_lng, sw_lat, ne_lng, ne_lat, 4326), Geography
            )
            stmt = stmt.where(func.ST_Intersects(Venue.geom, envelope)).order_by(
                Event.start_date.asc().nulls_last(), Event.id
            )

        if type_ is not None:
            stmt = stmt.where(Event.type == type_)
        if status is not None:
            stmt = stmt.where(Event.status == status)

        rows = (await self.session.execute(stmt.limit(limit))).scalars().all()
        return list(rows)
