"""Public category endpoints."""

from fastapi import APIRouter

from app.api.deps import DbSessionDep
from app.schemas.categories import CategoryListResponse
from app.services.catalogue_service import list_active_categories

router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("", response_model=CategoryListResponse, summary="List active categories")
def list_categories(db: DbSessionDep) -> CategoryListResponse:
    """Return active experience categories ordered for consumer display."""
    return list_active_categories(db)
