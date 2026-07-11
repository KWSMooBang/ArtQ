"""Curation HTTP endpoints (F4) — mounted under /api/v1.

  GET /curations             list published curations (paginated)
  GET /curations/{id}        curation detail with its ordered events
"""

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.domain.curations.repository import CurationRepository
from app.domain.curations.schemas import CurationDetail, CurationListResponse
from app.domain.curations.service import CurationService

router = APIRouter(prefix="/curations", tags=["curations"])


def get_service(session: AsyncSession = Depends(get_session)) -> CurationService:
    return CurationService(CurationRepository(session))


@router.get("", response_model=CurationListResponse, summary="List published curations")
async def list_curations(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    service: CurationService = Depends(get_service),
) -> CurationListResponse:
    return await service.list_curations(page=page, page_size=page_size)


@router.get("/{curation_id}", response_model=CurationDetail, summary="Curation detail")
async def get_curation(
    curation_id: UUID,
    service: CurationService = Depends(get_service),
) -> CurationDetail:
    return await service.get_curation(curation_id)
