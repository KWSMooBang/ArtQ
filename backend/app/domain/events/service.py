"""Events business logic (feat-102).

Sits between the router and the repository: applies pagination rules, maps ORM models
to API response schemas, and handles the booking-click log. Raises HTTPException with
semantic detail so the shared error envelope (core/errors.py) turns it into
`{error:{code,message}}` (e.g. 404 → NOT_FOUND).
"""

import logging
from uuid import UUID

from fastapi import HTTPException
from redis.asyncio import Redis

from app.domain.events.enums import EventStatus, EventType
from app.domain.events.models import Event
from app.domain.events.repository import EventRepository
from app.domain.events.schemas import (
    EventListItem,
    EventListResponse,
    EventOut,
    NearbyEventsResponse,
    VenueSummary,
)

logger = logging.getLogger(__name__)


def _to_list_item(event: Event) -> EventListItem:
    return EventListItem(
        id=event.id,
        type=event.type,
        title=event.title,
        status=event.status,
        start_date=event.start_date,
        end_date=event.end_date,
        thumbnail=event.images[0] if event.images else None,
        venue=VenueSummary.model_validate(event.venue) if event.venue else None,
    )


class EventService:
    def __init__(self, repo: EventRepository, redis: Redis | None = None):
        self.repo = repo
        self.redis = redis

    async def list_events(
        self,
        *,
        type_: EventType | None,
        region: str | None,
        status: EventStatus | None,
        page: int,
        page_size: int,
    ) -> EventListResponse:
        rows, total = await self.repo.list_events(
            type_=type_, region=region, status=status, page=page, page_size=page_size
        )
        return EventListResponse(
            items=[_to_list_item(e) for e in rows],
            total=total,
            page=page,
            page_size=page_size,
            has_next=page * page_size < total,
        )

    async def find_nearby(
        self,
        *,
        lat: float | None,
        lng: float | None,
        radius_km: float | None,
        sw_lat: float | None,
        sw_lng: float | None,
        ne_lat: float | None,
        ne_lng: float | None,
        type_: EventType | None,
        status: EventStatus | None,
        limit: int,
    ) -> NearbyEventsResponse:
        radius_mode = None not in (lat, lng, radius_km)
        bounds_mode = None not in (sw_lat, sw_lng, ne_lat, ne_lng)
        radius_partial = any(v is not None for v in (lat, lng, radius_km))
        bounds_partial = any(v is not None for v in (sw_lat, sw_lng, ne_lat, ne_lng))

        if radius_mode and bounds_mode:
            raise HTTPException(
                status_code=400,
                detail="Provide either radius (lat,lng,radius_km) or bounds, not both",
            )
        if radius_mode:
            if bounds_partial:
                raise HTTPException(status_code=400, detail="Do not mix radius and bounds params")
            if radius_km <= 0:
                raise HTTPException(status_code=400, detail="radius_km must be positive")
            center, bounds = (lat, lng), None
        elif bounds_mode:
            if radius_partial:
                raise HTTPException(status_code=400, detail="Do not mix radius and bounds params")
            center, bounds = None, (sw_lat, sw_lng, ne_lat, ne_lng)
        else:
            raise HTTPException(
                status_code=400,
                detail="Provide radius (lat,lng,radius_km) or bounds (sw_lat,sw_lng,ne_lat,ne_lng)",
            )

        # Fetch one extra to detect whether the cap was hit.
        rows = await self.repo.find_nearby(
            center=center, radius_km=radius_km, bounds=bounds,
            type_=type_, status=status, limit=limit + 1,
        )
        capped = len(rows) > limit
        rows = rows[:limit]
        return NearbyEventsResponse(
            items=[_to_list_item(e) for e in rows], count=len(rows), capped=capped
        )

    async def get_event(self, event_id: UUID) -> EventOut:
        event = await self.repo.get_event(event_id)
        if event is None:
            raise HTTPException(status_code=404, detail="Event not found")
        return EventOut.model_validate(event)

    async def log_booking_click(self, event_id: UUID, provider: str | None) -> None:
        """Record a booking-link click. The backend only logs it; the client handles
        the actual deep-link navigation (docs/ARCHITECTURE.md — Booking Link)."""
        event = await self.repo.get_event(event_id)
        if event is None:
            raise HTTPException(status_code=404, detail="Event not found")
        logger.info("booking click: event=%s provider=%s", event_id, provider)
        if self.redis is not None:
            try:
                await self.redis.incr(f"booking_click:{event_id}")
            except Exception:  # analytics counter is best-effort
                logger.warning("failed to record booking click counter", exc_info=True)
