"""CRAYZ Passport, completion verification, private evidence, and reviewer endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Header, Query, Request, Response, UploadFile, status

from app.api.deps import DbSessionDep, SettingsDep
from app.auth.dependencies import CurrentUserDep, get_auth_rate_limiter
from app.auth.rate_limit import AuthRateLimiter
from app.passport.schemas import (
    EvidenceItemRead,
    GrantReviewerRoleRequest,
    PassportDashboardResponse,
    PassportStampDetailResponse,
    PassportStampSummaryRead,
    ReviewerAssignRequest,
    ReviewerDecisionRequest,
    ReviewerVerificationDetail,
    ReviewerVerificationQueueItem,
    VerificationRequestRead,
    VerificationResubmitRequest,
    VerificationSubmissionRequest,
)
from app.passport.service import (
    assign_reviewer,
    decide_verification,
    get_authorized_evidence_bytes,
    get_passport_dashboard,
    get_reviewer_verification_detail,
    get_stamp_detail,
    get_user_verification_detail,
    grant_reviewer_role,
    list_reviewer_queue,
    list_user_stamps,
    list_user_verifications,
    resubmit_verification,
    submit_visit_verification,
    upload_verification_evidence,
    withdraw_verification,
)

passport_me_router = APIRouter(prefix="/me", tags=["passport"])
reviewer_router = APIRouter(prefix="/reviewer", tags=["reviewer"])
passport_admin_router = APIRouter(prefix="/admin", tags=["admin-passport"])


def enforce_reviewer_rate_limit(
    request: Request,
    limiter: Annotated[AuthRateLimiter, Depends(get_auth_rate_limiter)],
) -> None:
    client_host = request.client.host if request.client else "unknown"
    limiter.check_and_record(f"reviewer:{client_host}", limit=60)


@passport_me_router.get("/passport", response_model=PassportDashboardResponse)
def get_my_passport(
    db: DbSessionDep,
    user: CurrentUserDep,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> PassportDashboardResponse:
    return get_passport_dashboard(db, user=user, limit=limit, offset=offset)


@passport_me_router.get("/passport/stamps", response_model=list[PassportStampSummaryRead])
def get_my_passport_stamps(
    db: DbSessionDep,
    user: CurrentUserDep,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[PassportStampSummaryRead]:
    return list_user_stamps(db, user=user, limit=limit, offset=offset)


@passport_me_router.get("/passport/stamps/{stamp_id}", response_model=PassportStampDetailResponse)
def get_my_passport_stamp_detail(
    stamp_id: UUID, db: DbSessionDep, user: CurrentUserDep
) -> PassportStampDetailResponse:
    return get_stamp_detail(db, user=user, stamp_id=stamp_id)


@passport_me_router.get("/verifications", response_model=list[VerificationRequestRead])
def get_my_verifications(db: DbSessionDep, user: CurrentUserDep) -> list[VerificationRequestRead]:
    return list_user_verifications(db, user=user)


@passport_me_router.post(
    "/visits/{visit_id}/verification",
    response_model=VerificationRequestRead,
    status_code=status.HTTP_201_CREATED,
)
def post_submit_visit_verification(
    visit_id: UUID,
    payload: VerificationSubmissionRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
    settings: SettingsDep,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> VerificationRequestRead:
    return submit_visit_verification(
        db,
        user=user,
        visit_id=visit_id,
        payload=payload,
        settings=settings,
        header_idempotency_key=idempotency_key,
    )


@passport_me_router.get("/verifications/{verification_id}", response_model=VerificationRequestRead)
def get_my_verification_detail(
    verification_id: UUID, db: DbSessionDep, user: CurrentUserDep
) -> VerificationRequestRead:
    return get_user_verification_detail(db, user=user, verification_id=verification_id)


@passport_me_router.post(
    "/verifications/{verification_id}/evidence",
    response_model=EvidenceItemRead,
    status_code=status.HTTP_201_CREATED,
)
async def post_upload_verification_evidence(
    verification_id: UUID,
    db: DbSessionDep,
    user: CurrentUserDep,
    settings: SettingsDep,
    file: Annotated[UploadFile, File(...)],
) -> EvidenceItemRead:
    raw = await file.read(settings.evidence_max_bytes + 1)
    return upload_verification_evidence(
        db,
        user=user,
        verification_id=verification_id,
        raw_bytes=raw,
        settings=settings,
    )


@passport_me_router.get("/verifications/{verification_id}/evidence/{evidence_id}")
def get_my_verification_evidence_bytes(
    verification_id: UUID,
    evidence_id: UUID,
    db: DbSessionDep,
    user: CurrentUserDep,
    settings: SettingsDep,
) -> Response:
    data, mime = get_authorized_evidence_bytes(
        db,
        actor=user,
        verification_id=verification_id,
        evidence_id=evidence_id,
        settings=settings,
        reviewer_mode=False,
    )
    return Response(
        content=data,
        media_type=mime,
        headers={
            "Cache-Control": "private, no-store, max-age=0",
            "X-Content-Type-Options": "nosniff",
        },
    )


@passport_me_router.post(
    "/verifications/{verification_id}/withdraw",
    response_model=VerificationRequestRead,
)
def post_withdraw_verification(
    verification_id: UUID, db: DbSessionDep, user: CurrentUserDep
) -> VerificationRequestRead:
    return withdraw_verification(db, user=user, verification_id=verification_id)


@passport_me_router.post(
    "/verifications/{verification_id}/resubmit",
    response_model=VerificationRequestRead,
)
def post_resubmit_verification(
    verification_id: UUID,
    payload: VerificationResubmitRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
) -> VerificationRequestRead:
    return resubmit_verification(db, user=user, verification_id=verification_id, payload=payload)


@reviewer_router.get("/verifications", response_model=list[ReviewerVerificationQueueItem])
def get_reviewer_verifications(
    db: DbSessionDep,
    user: CurrentUserDep,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[ReviewerVerificationQueueItem]:
    return list_reviewer_queue(db, reviewer=user, limit=limit, offset=offset)


@reviewer_router.get("/verifications/{verification_id}", response_model=ReviewerVerificationDetail)
def get_reviewer_verification(
    verification_id: UUID, db: DbSessionDep, user: CurrentUserDep
) -> ReviewerVerificationDetail:
    return get_reviewer_verification_detail(db, reviewer=user, verification_id=verification_id)


@reviewer_router.get("/verifications/{verification_id}/evidence/{evidence_id}")
def get_reviewer_evidence_bytes(
    verification_id: UUID,
    evidence_id: UUID,
    db: DbSessionDep,
    user: CurrentUserDep,
    settings: SettingsDep,
) -> Response:
    data, mime = get_authorized_evidence_bytes(
        db,
        actor=user,
        verification_id=verification_id,
        evidence_id=evidence_id,
        settings=settings,
        reviewer_mode=True,
    )
    return Response(
        content=data,
        media_type=mime,
        headers={
            "Cache-Control": "private, no-store, max-age=0",
            "X-Content-Type-Options": "nosniff",
        },
    )


@reviewer_router.post(
    "/verifications/{verification_id}/decision",
    response_model=ReviewerVerificationDetail,
    dependencies=[Depends(enforce_reviewer_rate_limit)],
)
def post_reviewer_decision(
    verification_id: UUID,
    payload: ReviewerDecisionRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
    settings: SettingsDep,
) -> ReviewerVerificationDetail:
    return decide_verification(
        db,
        reviewer=user,
        verification_id=verification_id,
        payload=payload,
        settings=settings,
    )


@passport_admin_router.post(
    "/verifications/{verification_id}/assign",
    status_code=status.HTTP_204_NO_CONTENT,
)
def post_assign_reviewer(
    verification_id: UUID,
    payload: ReviewerAssignRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
) -> None:
    assign_reviewer(
        db,
        admin_user=user,
        verification_id=verification_id,
        reviewer_user_id=payload.reviewer_user_id,
    )


@passport_admin_router.post("/reviewers/{user_id}/role")
def post_grant_reviewer_role(
    user_id: UUID,
    payload: GrantReviewerRoleRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
) -> dict[str, str]:
    return grant_reviewer_role(db, admin_user=user, target_user_id=user_id, role=payload.role)
