"""Public experience catalogue endpoints."""

from typing import Annotated

from fastapi import APIRouter, Path, Query

from app.api.deps import DbSessionDep
from app.models.enums import ExperienceType
from app.schemas.experiences import ExperienceDetail, ExperienceListResponse
from app.services.catalogue_service import (
    get_published_experience_by_slug,
    list_published_experiences,
)

router = APIRouter(prefix="/experiences", tags=["experiences"])


@router.get("", response_model=ExperienceListResponse, summary="List eligible experiences")
def list_experiences(
    db: DbSessionDep,
    page: Annotated[int, Query(ge=1, le=1000)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 12,
    category: Annotated[
        str | None,
        Query(min_length=1, max_length=80, pattern=r"^[a-z0-9-]+$"),
    ] = None,
    city: Annotated[str | None, Query(min_length=1, max_length=120)] = None,
    experience_type: Annotated[ExperienceType | None, Query()] = None,
) -> ExperienceListResponse:
    """Return paginated published and verified experiences."""
    return list_published_experiences(
        db,
        page=page,
        page_size=page_size,
        category_slug=category,
        city=city,
        experience_type=experience_type.value if experience_type else None,
    )


@router.get(
    "/{slug}",
    response_model=ExperienceDetail,
    summary="Get eligible experience details by slug",
)
def get_experience(
    db: DbSessionDep,
    slug: Annotated[str, Path(min_length=1, max_length=160, pattern=r"^[a-z0-9-]+$")],
) -> ExperienceDetail:
    """Return detailed public information for a single verified, published experience."""
    return get_published_experience_by_slug(db, slug)
