"""Public experience catalogue endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Path

from app.api.deps import DbSessionDep
from app.auth.dependencies import OptionalUserDep
from app.core.exceptions import AppError
from app.journeys.schemas import ExperienceReviewsResponse
from app.journeys.service import list_public_experience_reviews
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
    from datetime import datetime

    from sqlalchemy import select

    from app.discovery.live_validator import evaluate_candidate_live_context
    from app.discovery.temporal import IST, evaluate_temporal_eligibility
    from app.models.catalogue import Experience

    detail = get_published_experience_by_slug(db, slug)
    exp = db.scalar(select(Experience).where(Experience.id == detail.id))
    if exp is not None:
        today_ist = datetime.now(IST).date()
        t_res = evaluate_temporal_eligibility(db, exp, target_date=today_ist)
        lv_res = evaluate_candidate_live_context(db, exp, target_date=today_ist)
        detail.is_expired = t_res.is_expired or t_res.status_label in {
            "EXPIRED",
            "CANCELLED",
            "POSTPONED",
        }
        detail.temporal_status = t_res.status_label
        detail.applicable_dates = t_res.applicable_dates_label
        detail.live_advisories = list(lv_res.advisories)
        detail.verification_sources = list(
            {
                s["url"]: s
                for s in [*(t_res.source_urls or ()), *(lv_res.source_links or ())]
                if s.get("url")
            }.values()
        )
        from app.discovery.commerce import match_materials_and_products
        from app.discovery.enablement import (
            build_cost_and_readiness,
            build_enablement_summary,
            rank_mobility_options,
        )
        from app.discovery.pulse import get_pulse_summary

        mats, prods = match_materials_and_products(db, exp, target_date=today_ist)
        mob_opts = rank_mobility_options(
            db,
            exp,
            target_date=today_ist,
            live_advisories=detail.live_advisories,
        )
        cost_bd, readiness_chk = build_cost_and_readiness(
            exp, materials=mats, products=prods, mobility_options=mob_opts
        )
        detail.execution_mode = getattr(exp, "execution_mode", "IN_PERSON") or "IN_PERSON"
        detail.grade_min = getattr(exp, "grade_min", None)
        detail.grade_max = getattr(exp, "grade_max", None)
        detail.supervision_required = bool(getattr(exp, "supervision_required", False))
        detail.learning_outcomes = list(getattr(exp, "learning_outcomes", None) or [])
        detail.completion_criteria = list(getattr(exp, "completion_criteria", None) or [])
        detail.materials = mats
        detail.recommended_products = prods
        detail.mobility_options = mob_opts
        detail.cost_breakdown = cost_bd
        detail.readiness_checklist = readiness_chk
        detail.enablement_summary = build_enablement_summary(
            exp, materials=mats, products=prods, mobility_options=mob_opts
        )
        detail.pulse_summary = get_pulse_summary(
            db, experience_id=exp.id, target_date_ist=today_ist
        )
    return detail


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


@router.get("/{experience_id}/reviews", response_model=ExperienceReviewsResponse)
def get_experience_reviews(
    experience_id: UUID,
    db: DbSessionDep,
) -> dict[str, object]:
    return list_public_experience_reviews(db, experience_id=experience_id)
