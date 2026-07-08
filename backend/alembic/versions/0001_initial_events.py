"""initial venues and events tables (feat-101)

Revision ID: 0001_initial_events
Revises:
Create Date: 2026-07-08
"""
from collections.abc import Sequence

import geoalchemy2
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0001_initial_events"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _timestamp_columns() -> list[sa.Column]:
    now = sa.func.now()
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=now, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=now, nullable=False),
    ]


def upgrade() -> None:
    # PostGIS is required by the geography column; ensure the extension exists.
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")

    # create_type=False: create the types explicitly below (once), and prevent
    # create_table from emitting a second CREATE TYPE for the same enum.
    event_type = postgresql.ENUM(
        "exhibition", "performance", name="event_type", create_type=False
    )
    event_status = postgresql.ENUM(
        "upcoming", "ongoing", "ending_soon", "ended", name="event_status", create_type=False
    )
    event_type.create(op.get_bind(), checkfirst=True)
    event_status.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "venues",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("region", sa.Text(), nullable=True),
        sa.Column("lat", sa.Double(), nullable=True),
        sa.Column("lng", sa.Double(), nullable=True),
        sa.Column(
            "geom",
            geoalchemy2.Geography(
                geometry_type="POINT", srid=4326, spatial_index=False
            ),
            nullable=True,
        ),
        sa.Column("category", sa.Text(), nullable=True),
        *_timestamp_columns(),
    )
    op.create_index("ix_venues_geom", "venues", ["geom"], postgresql_using="gist")

    op.create_table(
        "events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("type", event_type, nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "venue_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("venues.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("start_date", sa.Date(), nullable=True),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("status", event_status, nullable=False),
        sa.Column("price_info", sa.Text(), nullable=True),
        sa.Column("images", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("source", sa.String(length=64), nullable=False),
        sa.Column("source_id", sa.String(length=255), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("booking_links", postgresql.JSONB(), nullable=False, server_default="[]"),
        *_timestamp_columns(),
        sa.UniqueConstraint("source", "source_id", name="uq_events_source_source_id"),
    )
    op.create_index("ix_events_venue_id", "events", ["venue_id"])
    op.create_index("ix_events_status", "events", ["status"])
    op.create_index("ix_events_type", "events", ["type"])
    op.create_index("ix_events_dates", "events", ["start_date", "end_date"])


def downgrade() -> None:
    op.drop_index("ix_events_dates", table_name="events")
    op.drop_index("ix_events_type", table_name="events")
    op.drop_index("ix_events_status", table_name="events")
    op.drop_index("ix_events_venue_id", table_name="events")
    op.drop_table("events")
    op.drop_index("ix_venues_geom", table_name="venues")
    op.drop_table("venues")
    postgresql.ENUM(name="event_status").drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name="event_type").drop(op.get_bind(), checkfirst=True)
    # PostGIS extension is left in place (may be shared by other objects).
