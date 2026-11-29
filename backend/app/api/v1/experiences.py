"""Public experience catalogue endpoints."""

from typing import Annotated

from fastapi import APIRouter, Path, Query

from app.api.deps import DbSessionDep
from app.auth.dependencies import OptionalUserDep
from app.models.enums import ExperienceDifficulty, ExperienceType
from app.schemas.experiences import (
    ExperienceDetail,
    ExperienceListResponse,
    ExperienceReportRequest,
    ExperienceReportResponse,
)
from app.services.catalogue_service import (
    get_published_experience_by_slug,
    list_published_experiences,
    submit_experience_information_report,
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
    q: Annotated[str | None, Query(min_length=1, max_length=120)] = None,
    locality: Annotated[str | None, Query(min_length=1, max_length=160)] = None,
    cost_max_minor: Annotated[int | None, Query(ge=0, le=100_000_000)] = None,
    duration_max_minutes: Annotated[int | None, Query(gt=0, le=2880)] = None,
    difficulty: Annotated[ExperienceDifficulty | None, Query()] = None,
) -> ExperienceListResponse:
    """Return paginated published and verified experiences."""
    return list_published_experiences(
        db,
        page=page,
        page_size=page_size,
        category_slug=category,
        city=city,
        experience_type=experience_type.value if experience_type else None,
        q=q,
        locality=locality,
        cost_max_minor=cost_max_minor,
        duration_max_minutes=duration_max_minutes,
        difficulty=difficulty.value if difficulty else None,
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


@router.post(
    "/{slug}/reports",
    response_model=ExperienceReportResponse,
    status_code=201,
    summary="Report inaccurate or outdated experience details",
)
def report_experience_issue(
    db: DbSessionDep,
    slug: Annotated[str, Path(min_length=1, max_length=160, pattern=r"^[a-z0-9-]+$")],
    payload: ExperienceReportRequest,
    user: OptionalUserDep,
) -> ExperienceReportResponse:
    return submit_experience_information_report(db, slug=slug, payload=payload, user=user)
