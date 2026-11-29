"""Public experience catalogue endpoints."""

from typing import Annotated

from fastapi import APIRouter, Path

from app.api.deps import DbSessionDep
from app.auth.dependencies import OptionalUserDep
from app.core.exceptions import AppError
from app.schemas.experiences import (
    ExperienceDetail,
    ExperienceReportRequest,
    ExperienceReportResponse,
)
from app.services.catalogue_service import (
    get_published_experience_by_slug,
    submit_experience_information_report,
)

router = APIRouter(prefix="/experiences", tags=["experiences"])


@router.get("", summary="Unrestricted catalogue browsing removed")
def list_experiences_disabled() -> None:
    """Unrestricted consumer catalogue browsing is disabled; use 3-choice discovery."""
    raise AppError(
        message=(
            "Unrestricted catalogue browsing has been removed. "
            "Use POST /api/v1/discovery/recommendations for up to 3 personalized recommendations."
        ),
        code="unrestricted_catalogue_disabled",
        status_code=410,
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
