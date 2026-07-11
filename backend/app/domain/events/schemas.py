"""Events domain schemas.

Two groups live here:
  - **Ingestion DTOs** (`Normalized*`): the mappers convert each source's raw records
    into these; dedupe/venue-matching/upsert operate only on them
    (docs/EXTERNAL_INTEGRATIONS.md — "Normalization Strategy").
  - **API response schemas** (`*Out`, `EventListResponse`): what the read endpoints
    (feat-102) serialize back to clients, built from ORM models via `from_attributes`.
"""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.domain.events.enums import EventStatus, EventType

# --- Ingestion DTOs ---


class BookingLink(BaseModel):
    provider: str
    url: str


class NormalizedVenue(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str
    address: str | None = None
    region: str | None = None
    lat: float | None = None
    lng: float | None = None
    category: str | None = None


class NormalizedEvent(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    # Identity: the source's own id is preserved and used as the upsert key.
    source: str
    source_id: str

    type: EventType
    title: str
    description: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    price_info: str | None = None
    images: list[str] = []
    source_url: str | None = None
    booking_links: list[BookingLink] = []

    venue: NormalizedVenue | None = None


# --- API response schemas ---


class VenueOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    address: str | None = None
    region: str | None = None
    lat: float | None = None
    lng: float | None = None
    category: str | None = None


class VenueSummary(BaseModel):
    """Lightweight venue info embedded in list items. Includes coordinates so the same
    item shape works for map markers (GET /events/nearby, F3)."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    region: str | None = None
    lat: float | None = None
    lng: float | None = None


class EventListItem(BaseModel):
    """A single row in the GET /events list (lighter than the detail payload)."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    type: EventType
    title: str
    status: EventStatus
    start_date: date | None = None
    end_date: date | None = None
    thumbnail: str | None = None
    venue: VenueSummary | None = None


class EventOut(BaseModel):
    """Full event detail (GET /events/{id})."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    type: EventType
    title: str
    description: str | None = None
    status: EventStatus
    start_date: date | None = None
    end_date: date | None = None
    price_info: str | None = None
    images: list[str] = []
    source: str
    source_url: str | None = None
    booking_links: list[BookingLink] = []
    venue: VenueOut | None = None
    created_at: datetime
    updated_at: datetime


class EventListResponse(BaseModel):
    items: list[EventListItem]
    total: int
    page: int
    page_size: int
    has_next: bool


class NearbyEventsResponse(BaseModel):
    """GET /events/nearby (F3). The map re-queries per viewport instead of paginating,
    so results are capped rather than paged; `capped` signals the client to cluster."""

    items: list[EventListItem]
    count: int
    capped: bool
