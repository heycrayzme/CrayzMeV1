"""Authenticated administrative routes for experience catalogue, verification, and import."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.admin.schemas import (
    AdminActionReasonRequest,
    AdminExperienceDetail,
    AdminExperienceListResponse,
    AdminExperiencePatchRequest,
    AdminExperienceWriteRequest,
    AdminImportRequest,
    AdminImportResponse,
    AdminProviderCreateRequest,
    AdminProviderResponse,
    AdminReviewDecisionRequest,
    AdminSourceCreateRequest,
)
from app.admin.service import (
    add_experience_source,
    create_admin_experience,
    create_provider,
    get_admin_experience,
    import_experiences,
    list_admin_experiences,
    list_providers,
    patch_admin_experience,
    publish_experience,
    review_experience,
    submit_experience_for_review,
    suspend_experience,
)
from app.api.deps import DbSessionDep
from app.auth.dependencies import require_role
from app.models.enums import UserRole
from app.models.users import User

router = APIRouter(prefix="/admin", tags=["admin"])

ReviewerUserDep = Annotated[
    User, Depends(require_role(UserRole.ADMIN.value, UserRole.REVIEWER.value))
]
AdminUserDep = Annotated[User, Depends(require_role(UserRole.ADMIN.value))]


@router.get(
    "/experiences",
    response_model=AdminExperienceListResponse,
    summary="List all experiences for editorial/admin management",
)
def admin_list_experiences(
    db: DbSessionDep,
    _actor: ReviewerUserDep,
    page: Annotated[int, Query(ge=1, le=1000)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 20,
    q: Annotated[str | None, Query(max_length=120)] = None,
    publication_status: Annotated[str | None, Query(max_length=32)] = None,
    verification_status: Annotated[str | None, Query(max_length=32)] = None,
    risk_level: Annotated[str | None, Query(max_length=16)] = None,
    incomplete_only: bool = False,
    stale_only: bool = False,
    expired_only: bool = False,
) -> AdminExperienceListResponse:
    return list_admin_experiences(
        db,
        page=page,
        page_size=page_size,
        q=q,
        publication_status=publication_status,
        verification_status=verification_status,
        risk_level=risk_level,
        incomplete_only=incomplete_only,
        stale_only=stale_only,
        expired_only=expired_only,
    )


@router.post(
    "/experiences",
    response_model=AdminExperienceDetail,
    status_code=201,
    summary="Create a draft experience",
)
def admin_create_experience(
    db: DbSessionDep, payload: AdminExperienceWriteRequest, actor: AdminUserDep
) -> AdminExperienceDetail:
    return create_admin_experience(db, payload=payload, actor=actor)


@router.get(
    "/experiences/{experience_id}",
    response_model=AdminExperienceDetail,
    summary="Get full admin detail for an experience",
)
def admin_get_experience(
    db: DbSessionDep, experience_id: UUID, _actor: ReviewerUserDep
) -> AdminExperienceDetail:
    return get_admin_experience(db, experience_id=experience_id)


@router.patch(
    "/experiences/{experience_id}",
    response_model=AdminExperienceDetail,
    summary="Update experience details (triggers reverification on material changes)",
)
def admin_patch_experience(
    db: DbSessionDep,
    experience_id: UUID,
    payload: AdminExperiencePatchRequest,
    actor: AdminUserDep,
) -> AdminExperienceDetail:
    return patch_admin_experience(db, experience_id=experience_id, payload=payload, actor=actor)


@router.post(
    "/experiences/{experience_id}/sources",
    response_model=AdminExperienceDetail,
    summary="Attach a verification source record",
)
def admin_add_source(
    db: DbSessionDep,
    experience_id: UUID,
    payload: AdminSourceCreateRequest,
    actor: ReviewerUserDep,
) -> AdminExperienceDetail:
    return add_experience_source(db, experience_id=experience_id, payload=payload, actor=actor)


@router.post(
    "/experiences/{experience_id}/submit-review",
    response_model=AdminExperienceDetail,
    summary="Submit draft experience for verification review",
)
def admin_submit_review(
    db: DbSessionDep,
    experience_id: UUID,
    payload: AdminActionReasonRequest,
    actor: AdminUserDep,
) -> AdminExperienceDetail:
    return submit_experience_for_review(
        db, experience_id=experience_id, payload=payload, actor=actor
    )


@router.post(
    "/experiences/{experience_id}/review",
    response_model=AdminExperienceDetail,
    summary="Record verification review decision",
)
def admin_review_experience(
    db: DbSessionDep,
    experience_id: UUID,
    payload: AdminReviewDecisionRequest,
    actor: ReviewerUserDep,
) -> AdminExperienceDetail:
    return review_experience(db, experience_id=experience_id, payload=payload, actor=actor)


@router.post(
    "/experiences/{experience_id}/publish",
    response_model=AdminExperienceDetail,
    summary="Publish an eligible verified experience",
)
def admin_publish_experience(
    db: DbSessionDep,
    experience_id: UUID,
    payload: AdminActionReasonRequest,
    actor: AdminUserDep,
) -> AdminExperienceDetail:
    return publish_experience(db, experience_id=experience_id, payload=payload, actor=actor)


@router.post(
    "/experiences/{experience_id}/suspend",
    response_model=AdminExperienceDetail,
    summary="Suspend an experience from public discovery",
)
def admin_suspend_experience(
    db: DbSessionDep,
    experience_id: UUID,
    payload: AdminActionReasonRequest,
    actor: AdminUserDep,
) -> AdminExperienceDetail:
    return suspend_experience(db, experience_id=experience_id, payload=payload, actor=actor)


@router.post(
    "/experiences/import",
    response_model=AdminImportResponse,
    summary="Idempotently import draft experiences from JSON or CSV",
)
def admin_import_experiences(
    db: DbSessionDep, payload: AdminImportRequest, actor: AdminUserDep
) -> AdminImportResponse:
    return import_experiences(db, payload=payload, actor=actor)


@router.get(
    "/providers",
    response_model=list[AdminProviderResponse],
    summary="List provider records",
)
def admin_list_providers(db: DbSessionDep, _actor: ReviewerUserDep) -> list[AdminProviderResponse]:
    return list_providers(db)


@router.post(
    "/providers",
    response_model=AdminProviderResponse,
    status_code=201,
    summary="Onboard a provider record manually",
)
def admin_create_provider(
    db: DbSessionDep, payload: AdminProviderCreateRequest, actor: AdminUserDep
) -> AdminProviderResponse:
    return create_provider(db, payload=payload, actor=actor)
