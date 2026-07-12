"""Curation and CurationItem ORM models (docs/DATA_MODEL.md, F4).

A Curation is an editorially-grouped collection of events; CurationItem is the ordered
mapping from a curation to the events it contains. `published_at IS NULL` marks a draft
(not shown by the public API).
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.domain.events.models import Event


class Curation(Base):
    __tablename__ = "curations"

    id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    title: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    cover_image: Mapped[str | None] = mapped_column(Text, nullable=True)
    # NULL = draft; set to a timestamp to publish.
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    items: Mapped[list["CurationItem"]] = relationship(
        back_populates="curation",
        cascade="all, delete-orphan",
        order_by="CurationItem.order",
    )


class CurationItem(Base):
    __tablename__ = "curation_items"

    id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    curation_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("curations.id", ondelete="CASCADE"), nullable=False
    )
    event_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    # Display order within the curation ("order" is quoted — it's a SQL keyword).
    order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)

    curation: Mapped["Curation"] = relationship(back_populates="items")
    event: Mapped["Event"] = relationship()

    __table_args__ = (
        # An event appears at most once per curation.
        UniqueConstraint("curation_id", "event_id", name="uq_curation_items_curation_event"),
    )
