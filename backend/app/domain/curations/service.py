"""Curation business logic (F4)."""

from uuid import UUID

from fastapi import HTTPException

from app.domain.curations.models import Curation
from app.domain.curations.repository import CurationRepository
from app.domain.curations.schemas import (
    CurationDetail,
    CurationItemOut,
    CurationListResponse,
    CurationSummary,
)
from app.domain.events.service import _to_list_item


def _to_detail(curation: Curation) -> CurationDetail:
    return CurationDetail(
        id=curation.id,
        title=curation.title,
        description=curation.description,
        cover_image=curation.cover_image,
        published_at=curation.published_at,
        items=[
            CurationItemOut(order=i.order, note=i.note, event=_to_list_item(i.event))
            for i in curation.items
        ],
    )


class CurationService:
    def __init__(self, repo: CurationRepository):
        self.repo = repo

    async def list_curations(self, *, page: int, page_size: int) -> CurationListResponse:
        rows, total = await self.repo.list_published(page=page, page_size=page_size)
        return CurationListResponse(
            items=[CurationSummary.model_validate(c) for c in rows],
            total=total,
            page=page,
            page_size=page_size,
            has_next=page * page_size < total,
        )

    async def get_curation(self, curation_id: UUID) -> CurationDetail:
        curation = await self.repo.get_published(curation_id)
        if curation is None:
            raise HTTPException(status_code=404, detail="Curation not found")
        return _to_detail(curation)
