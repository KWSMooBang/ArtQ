"""Events HTTP endpoints (F1, F2, F3) — mounted under the /api/v1 prefix.

  GET  /events                      list with type/region/status filters + pagination
  GET  /events/nearby               map search (radius or bounds) — F3
  GET  /events/{event_id}           detail
  POST /events/{event_id}/booking-click  log a booking-link click (analytics)
"""

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import get_redis
from app.core.database import get_session
from app.domain.events.enums import EventStatus, EventType
from app.domain.events.repository import EventRepository
from app.domain.events.schemas import EventListResponse, EventOut, NearbyEventsResponse
from app.domain.events.service import EventService

router = APIRouter(prefix="/events", tags=["events"])


def get_service(
    session: AsyncSession = Depends(get_session),
    redis: Redis = Depends(get_redis),
) -> EventService:
    return EventService(EventRepository(session), redis)


class BookingClickIn(BaseModel):
    provider: str | None = None
    url: str | None = None


@router.get("", response_model=EventListResponse, summary="List events")
async def list_events(
    type: EventType | None = Query(None, description="exhibition | performance"),
    region: str | None = Query(None, description="Partial venue region match"),
    status: EventStatus | None = Query(
        None, description="upcoming | ongoing | ending_soon | ended"
    ),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    service: EventService = Depends(get_service),
) -> EventListResponse:
    return await service.list_events(
        type_=type, region=region, status=status, page=page, page_size=page_size
    )


# NOTE: declared before /{event_id} so "nearby" isn't parsed as a UUID path param.
@router.get("/nearby", response_model=NearbyEventsResponse, summary="Map search (radius or bounds)")
async def nearby_events(
    lat: float | None = Query(None, description="Radius mode: center latitude"),
    lng: float | None = Query(None, description="Radius mode: center longitude"),
    radius_km: float | None = Query(None, gt=0, description="Radius mode: radius in km"),
    sw_lat: float | None = Query(None, description="Bounds mode: south-west latitude"),
    sw_lng: float | None = Query(None, description="Bounds mode: south-west longitude"),
    ne_lat: float | None = Query(None, description="Bounds mode: north-east latitude"),
    ne_lng: float | None = Query(None, description="Bounds mode: north-east longitude"),
    type: EventType | None = Query(None, description="exhibition | performance"),
    status: EventStatus | None = Query(None),
    limit: int = Query(200, ge=1, le=500, description="Max results per viewport"),
    service: EventService = Depends(get_service),
) -> NearbyEventsResponse:
    return await service.find_nearby(
        lat=lat, lng=lng, radius_km=radius_km,
        sw_lat=sw_lat, sw_lng=sw_lng, ne_lat=ne_lat, ne_lng=ne_lng,
        type_=type, status=status, limit=limit,
    )


@router.get("/{event_id}", response_model=EventOut, summary="Event detail")
async def get_event(
    event_id: UUID,
    service: EventService = Depends(get_service),
) -> EventOut:
    return await service.get_event(event_id)


@router.post("/{event_id}/booking-click", status_code=202, summary="Log a booking-link click")
async def booking_click(
    event_id: UUID,
    body: BookingClickIn | None = None,
    service: EventService = Depends(get_service),
) -> dict:
    await service.log_booking_click(event_id, body.provider if body else None)
    return {"status": "ok"}
