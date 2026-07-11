"""Data-access for curations (F4).

Only *published* curations (`published_at IS NOT NULL`) are exposed by the public API;
drafts are invisible.
"""

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.domain.curations.models import Curation, CurationItem
from app.domain.events.models import Event


class CurationRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_published(
        self, *, page: int = 1, page_size: int = 20
    ) -> tuple[list[Curation], int]:
        base = select(Curation).where(Curation.published_at.is_not(None))
        total = await self.session.scalar(
            select(func.count()).select_from(base.subquery())
        )
        rows = (
            await self.session.execute(
                base.order_by(Curation.published_at.desc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
        ).scalars().all()
        return list(rows), int(total or 0)

    async def get_published(self, curation_id: UUID) -> Curation | None:
        """A published curation with its ordered items and each item's event+venue."""
        return (
            await self.session.execute(
                select(Curation)
                .where(
                    Curation.id == curation_id,
                    Curation.published_at.is_not(None),
                )
                .options(
                    selectinload(Curation.items)
                    .selectinload(CurationItem.event)
                    .selectinload(Event.venue)
                )
            )
        ).scalars().first()
