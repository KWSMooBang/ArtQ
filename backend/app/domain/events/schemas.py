"""Normalized (source-agnostic) schemas.

Each integration's mapper converts its raw records into these pydantic models
(docs/EXTERNAL_INTEGRATIONS.md — "Normalization Strategy"). Everything downstream of
the mappers — dedupe, venue matching, upsert — operates only on these, never on
source-specific shapes. These are ingestion DTOs; the API response schemas served to
clients (feat-102) are separate.
"""

from datetime import date

from pydantic import BaseModel, ConfigDict

from app.domain.events.enums import EventType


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
