"""API response schemas for curations (F4).

Curation detail embeds its events using the same `EventListItem` shape as the events
list (docs/API_SPEC.md), so clients reuse one event renderer everywhere.
"""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.domain.events.schemas import EventListItem


class CurationSummary(BaseModel):
    """A row in GET /curations."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    description: str | None = None
    cover_image: str | None = None
    published_at: datetime | None = None


class CurationItemOut(BaseModel):
    order: int
    note: str | None = None
    event: EventListItem


class CurationDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    description: str | None = None
    cover_image: str | None = None
    published_at: datetime | None = None
    items: list[CurationItemOut]


class CurationListResponse(BaseModel):
    items: list[CurationSummary]
    total: int
    page: int
    page_size: int
    has_next: bool
