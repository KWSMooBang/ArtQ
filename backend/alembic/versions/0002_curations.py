"""curations and curation_items tables (feat-104)

Revision ID: 0002_curations
Revises: 0001_initial_events
Create Date: 2026-07-10
"""
from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0002_curations"
down_revision: str | None = "0001_initial_events"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _timestamp_columns() -> list[sa.Column]:
    now = sa.func.now()
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=now, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=now, nullable=False),
    ]


def upgrade() -> None:
    op.create_table(
        "curations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("cover_image", sa.Text(), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        *_timestamp_columns(),
    )
    # Filtered index: the list query only ever reads published curations.
    op.create_index(
        "ix_curations_published_at",
        "curations",
        ["published_at"],
        postgresql_where=sa.text("published_at IS NOT NULL"),
    )

    op.create_table(
        "curation_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "curation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("curations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "event_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("events.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("note", sa.Text(), nullable=True),
        sa.UniqueConstraint("curation_id", "event_id", name="uq_curation_items_curation_event"),
    )
    op.create_index("ix_curation_items_curation_id", "curation_items", ["curation_id"])


def downgrade() -> None:
    op.drop_index("ix_curation_items_curation_id", table_name="curation_items")
    op.drop_table("curation_items")
    op.drop_index("ix_curations_published_at", table_name="curations")
    op.drop_table("curations")
