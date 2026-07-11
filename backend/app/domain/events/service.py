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
