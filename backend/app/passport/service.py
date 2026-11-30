"""CRAYZ Passport, completion verification, stamp issuance, revocation, and reviewer service."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import Settings
from app.core.database import bind_rls_context
from app.models.catalogue import Category, Experience, ExperienceCategory
from app.models.discovery import DiscoveryAnalyticsEvent
from app.models.enums import (
    AuditActorType,
    CompletionVerificationStatus,
    DiscoveryEventType,
    PassportStampStatus,
    UserRole,
)
from app.models.gamification import (
    CompletionVerificationRequest,
    PassportStamp,
    ReviewerAssignment,
    VerificationDecisionLog,
    VerificationEvidence,
)
from app.models.governance import AuditEvent
from app.models.journeys import ExperienceVisit, Journey
from app.models.users import User
from app.passport.evidence_storage import (
    read_private_evidence_bytes,
    validate_and_store_private_evidence,
)
from app.passport.schemas import (
    EvidenceItemRead,
    PassportDashboardResponse,
    PassportStampDetailResponse,
    PassportStampSummaryRead,
    ReviewerDecisionRequest,
    ReviewerVerificationDetail,
    ReviewerVerificationQueueItem,
    VerificationRequestRead,
    VerificationResubmitRequest,
    VerificationSubmissionRequest,
    VerifiedVisitHistoryItem,
)
from app.personal_intelligence.affinity import recalculate_user_affinities
from app.personal_intelligence.signals import record_learning_signal

ACTIVE_VERIFICATION_STATUSES = {
    CompletionVerificationStatus.PENDING.value,
    CompletionVerificationStatus.NEEDS_INFORMATION.value,
}

ALLOWED_VERIFICATION_TRANSITIONS: dict[str, set[str]] = {
    CompletionVerificationStatus.PENDING.value: {
        CompletionVerificationStatus.VERIFIED.value,
        CompletionVerificationStatus.REJECTED.value,
        CompletionVerificationStatus.NEEDS_INFORMATION.value,
        CompletionVerificationStatus.WITHDRAWN.value,
    },
    CompletionVerificationStatus.NEEDS_INFORMATION.value: {
        CompletionVerificationStatus.PENDING.value,
        CompletionVerificationStatus.VERIFIED.value,
        CompletionVerificationStatus.REJECTED.value,
        CompletionVerificationStatus.WITHDRAWN.value,
    },
    CompletionVerificationStatus.REJECTED.value: {
        CompletionVerificationStatus.PENDING.value,
    },
    CompletionVerificationStatus.WITHDRAWN.value: {
        CompletionVerificationStatus.PENDING.value,
    },
    CompletionVerificationStatus.VERIFIED.value: {
        CompletionVerificationStatus.REVOKED.value,
    },
    CompletionVerificationStatus.REVOKED.value: set(),
}


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _pseudonymous_ref(user_id: UUID) -> str:
    return f"EXP-{str(user_id).split('-')[0].upper()}"


def _log_analytics(
    db: Session,
    *,
    user_id: UUID,
    event_type: str,
    experience_id: UUID | None = None,
    metadata: dict[str, object] | None = None,
) -> None:
    db.add(
        DiscoveryAnalyticsEvent(
            user_id=user_id,
            experience_id=experience_id,
            event_type=event_type,
            metadata_json=metadata or {},
        )
    )


def _log_audit(
    db: Session,
    *,
    actor_user_id: UUID | None,
    actor_type: str,
    event_type: str,
    target_entity: str,
    target_id: str | None,
    metadata: dict[str, object] | None = None,
) -> None:
    db.add(
        AuditEvent(
            actor_user_id=actor_user_id,
            actor_type=actor_type,
            event_type=event_type,
            target_entity=target_entity,
            target_id=target_id,
            metadata_json=metadata or {},
        )
    )


def _load_experience_meta(
    db: Session, exp_ids: set[UUID]
) -> tuple[dict[UUID, Experience], dict[str, str]]:
    cat_names = {c.slug: c.name for c in db.scalars(select(Category)).all()}
    if not exp_ids:
        return {}, cat_names
    exps = db.scalars(
        select(Experience)
        .options(selectinload(Experience.category_links).selectinload(ExperienceCategory.category))
        .where(Experience.id.in_(exp_ids))
    ).all()
    return {e.id: e for e in exps}, cat_names


def _primary_category_slug(exp: Experience | None) -> str:
    if exp is None or not exp.category_links:
        return "local-exploration"
    primary = next((lk for lk in exp.category_links if lk.is_primary), exp.category_links[0])
    return primary.category.slug if primary.category else "local-exploration"


def _to_evidence_read(ev: VerificationEvidence) -> EvidenceItemRead:
    return EvidenceItemRead(
        id=ev.id,
        mime_type=ev.mime_type,
        file_size_bytes=ev.file_size_bytes,
        width=ev.width,
        height=ev.height,
        is_deleted=ev.is_deleted,
        retained_until=ev.retained_until,
        created_at=ev.created_at,
    )


def _to_verification_read(
    req: CompletionVerificationRequest,
    exp: Experience | None,
    ev_items: list[VerificationEvidence],
) -> VerificationRequestRead:
    return VerificationRequestRead(
        id=req.id,
        visit_id=req.visit_id,
        experience_id=req.experience_id,
        experience_title=exp.title if exp else None,
        experience_slug=exp.slug if exp else None,
        category_slug=_primary_category_slug(exp) if exp else None,
        verification_method=req.verification_method,
        status=req.status,
        claimed_visit_date=req.claimed_visit_date,
        user_notes=req.user_notes,
        submitted_at=req.submitted_at,
        reviewed_at=req.reviewed_at,
        decision_reason_code=req.decision_reason_code,
        evidence_policy_version=req.evidence_policy_version,
        verification_rule_version=req.verification_rule_version,
        assurance_level=req.assurance_level,
        evidence_items=[_to_evidence_read(e) for e in ev_items],
        can_resubmit=req.status
        in {
            CompletionVerificationStatus.NEEDS_INFORMATION.value,
            CompletionVerificationStatus.REJECTED.value,
            CompletionVerificationStatus.WITHDRAWN.value,
        },
    )


def _to_stamp_summary(
    stamp: PassportStamp,
    exp: Experience | None,
    cat_names: dict[str, str],
) -> PassportStampSummaryRead:
    cat_slug = stamp.category_snapshot or _primary_category_slug(exp)
    return PassportStampSummaryRead(
        id=stamp.id,
        canonical_experience_id=stamp.canonical_experience_id,
        experience_id=stamp.experience_id,
        experience_slug=exp.slug if exp else None,
        experience_title=stamp.experience_title_snapshot
        or (exp.title if exp else "CRAYZ Experience"),
        category_slug=cat_slug,
        category_name=cat_names.get(cat_slug, cat_slug.replace("-", " ").title()),
        stamp_code=stamp.stamp_code,
        stamp_design_version=stamp.stamp_design_version,
        verification_method=stamp.verification_method,
        status=stamp.status,
        verified_visit_count=stamp.verified_visit_count,
        first_verified_at=stamp.first_verified_at,
        issued_at=stamp.issued_at,
        revoked_at=stamp.revoked_at,
        reinstated_at=stamp.reinstated_at,
    )


def get_passport_dashboard(
    db: Session,
    *,
    user: User,
    limit: int = 50,
    offset: int = 0,
) -> PassportDashboardResponse:
    """Return authenticated user's private CRAYZ Passport summary and stamps."""
    bind_rls_context(db, user_id=user.id)
    stamps = db.scalars(
        select(PassportStamp)
        .where(PassportStamp.user_id == user.id)
        .order_by(PassportStamp.issued_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()

    pending_reqs = db.scalars(
        select(CompletionVerificationRequest)
        .where(
            CompletionVerificationRequest.user_id == user.id,
            CompletionVerificationRequest.status.in_(
                {
                    CompletionVerificationStatus.PENDING.value,
                    CompletionVerificationStatus.NEEDS_INFORMATION.value,
                }
            ),
        )
        .order_by(CompletionVerificationRequest.submitted_at.desc())
    ).all()

    total_completed = int(
        db.scalar(
            select(func.count(ExperienceVisit.id)).where(
                ExperienceVisit.user_id == user.id,
                ExperienceVisit.is_corrected.is_(False),
            )
        )
        or 0
    )
    total_verified = int(
        db.scalar(
            select(func.count(ExperienceVisit.id)).where(
                ExperienceVisit.user_id == user.id,
                ExperienceVisit.is_corrected.is_(False),
                ExperienceVisit.completion_verification_status
                == CompletionVerificationStatus.VERIFIED.value,
            )
        )
        or 0
    )

    exp_ids = {s.experience_id for s in stamps} | {r.experience_id for r in pending_reqs}
    exp_map, cat_names = _load_experience_meta(db, exp_ids)

    ev_by_req: dict[UUID, list[VerificationEvidence]] = {}
    if pending_reqs:
        req_ids = [r.id for r in pending_reqs]
        evs = db.scalars(
            select(VerificationEvidence).where(VerificationEvidence.verification_id.in_(req_ids))
        ).all()
        for ev in evs:
            ev_by_req.setdefault(ev.verification_id, []).append(ev)

    active_stamps = [s for s in stamps if s.status == PassportStampStatus.ACTIVE.value]
    categories_explored = list(
        dict.fromkeys(
            cat_names.get(
                s.category_snapshot or _primary_category_slug(exp_map.get(s.experience_id)),
                s.category_snapshot or "Nature",
            )
            for s in active_stamps
        )
    )

    _log_analytics(db, user_id=user.id, event_type=DiscoveryEventType.PASSPORT_VIEWED.value)
    db.commit()

    return PassportDashboardResponse(
        explorer_since=user.created_at,
        active_stamps_count=len(active_stamps),
        total_verified_visits=total_verified,
        total_completed_visits=total_completed,
        categories_explored=categories_explored,
        stamps=[_to_stamp_summary(s, exp_map.get(s.experience_id), cat_names) for s in stamps],
        pending_verifications=[
            _to_verification_read(r, exp_map.get(r.experience_id), ev_by_req.get(r.id, []))
            for r in pending_reqs
        ],
    )


def list_user_stamps(
    db: Session, *, user: User, limit: int = 50, offset: int = 0
) -> list[PassportStampSummaryRead]:
    bind_rls_context(db, user_id=user.id)
    stamps = db.scalars(
        select(PassportStamp)
        .where(PassportStamp.user_id == user.id)
        .order_by(PassportStamp.issued_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    exp_map, cat_names = _load_experience_meta(db, {s.experience_id for s in stamps})
    return [_to_stamp_summary(s, exp_map.get(s.experience_id), cat_names) for s in stamps]


def get_stamp_detail(db: Session, *, user: User, stamp_id: UUID) -> PassportStampDetailResponse:
    bind_rls_context(db, user_id=user.id)
    stamp = db.scalar(
        select(PassportStamp).where(PassportStamp.id == stamp_id, PassportStamp.user_id == user.id)
    )
    if stamp is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Passport stamp not found."
        )
    exp_map, cat_names = _load_experience_meta(db, {stamp.experience_id})
    exp = exp_map.get(stamp.experience_id)

    visits = db.scalars(
        select(ExperienceVisit)
        .where(
            ExperienceVisit.user_id == user.id,
            ExperienceVisit.experience_id == stamp.canonical_experience_id,
            ExperienceVisit.is_corrected.is_(False),
        )
        .order_by(ExperienceVisit.visited_at.desc())
    ).all()
    verified_visits = [
        VerifiedVisitHistoryItem(
            visit_id=v.id,
            visit_number=v.visit_number,
            visited_at=v.visited_at,
            companion_mode=v.companion_mode,
            completion_verification_status=v.completion_verification_status,
        )
        for v in visits
        if v.completion_verification_status == CompletionVerificationStatus.VERIFIED.value
    ]

    can_revisit = bool(
        exp is not None
        and exp.publication_status == "PUBLISHED"
        and exp.verification_status == "VERIFIED"
        and not exp.is_suspended
    )
    return PassportStampDetailResponse(
        stamp=_to_stamp_summary(stamp, exp, cat_names),
        total_completed_visits=len(visits),
        verified_visits=verified_visits,
        experience_city=exp.city if exp else None,
        experience_locality=exp.locality if exp else None,
        experience_short_description=exp.short_description if exp else None,
        can_revisit=can_revisit,
    )


def submit_visit_verification(
    db: Session,
    *,
    user: User,
    visit_id: UUID,
    payload: VerificationSubmissionRequest,
    settings: Settings,
    header_idempotency_key: str | None = None,
) -> VerificationRequestRead:
    """Submit a completed visit for independent completion verification."""
    bind_rls_context(db, user_id=user.id)
    if not payload.consent_granted:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Explicit reviewer access consent is required to submit verification.",
        )

    idem_key = payload.idempotency_key or header_idempotency_key
    if idem_key:
        existing_idem = db.scalar(
            select(CompletionVerificationRequest).where(
                CompletionVerificationRequest.user_id == user.id,
                CompletionVerificationRequest.idempotency_key == idem_key,
            )
        )
        if existing_idem is not None:
            exp_map, _ = _load_experience_meta(db, {existing_idem.experience_id})
            evs = db.scalars(
                select(VerificationEvidence).where(
                    VerificationEvidence.verification_id == existing_idem.id
                )
            ).all()
            return _to_verification_read(
                existing_idem, exp_map.get(existing_idem.experience_id), evs
            )

    visit = db.scalar(
        select(ExperienceVisit).where(
            ExperienceVisit.id == visit_id,
            ExperienceVisit.user_id == user.id,
        )
    )
    if visit is None or visit.is_corrected:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Eligible completed visit not found.",
        )
    if visit.completion_verification_status == CompletionVerificationStatus.VERIFIED.value:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This visit is already verified.",
        )

    active_req = db.scalar(
        select(CompletionVerificationRequest).where(
            CompletionVerificationRequest.visit_id == visit.id,
            CompletionVerificationRequest.status.in_(ACTIVE_VERIFICATION_STATUSES),
        )
    )
    if active_req is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An active verification request already exists for this visit.",
        )

    claimed_date = payload.claimed_visit_date or visit.visited_at
    if claimed_date.tzinfo is None:
        claimed_date = claimed_date.replace(tzinfo=UTC)
    if claimed_date > _utcnow() + timedelta(minutes=5):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Claimed visit date cannot be in the future.",
        )

    now = _utcnow()
    req = CompletionVerificationRequest(
        user_id=user.id,
        visit_id=visit.id,
        experience_id=visit.experience_id,
        verification_method=payload.verification_method,
        status=CompletionVerificationStatus.PENDING.value,
        claimed_visit_date=claimed_date,
        user_notes=payload.user_notes,
        submitted_at=now,
        evidence_consent_at=now,
        evidence_policy_version=settings.evidence_policy_version,
        verification_rule_version=settings.verification_rule_version,
        assurance_level="HIGH"
        if payload.verification_method in {"PROVIDER_ATTESTATION", "PARTICIPATION_RECEIPT"}
        else "STANDARD",
        idempotency_key=idem_key,
    )
    db.add(req)
    db.flush()

    visit.completion_verification_status = CompletionVerificationStatus.PENDING.value
    db.add(
        VerificationDecisionLog(
            verification_id=req.id,
            actor_user_id=user.id,
            actor_role=AuditActorType.USER.value,
            from_status=CompletionVerificationStatus.NOT_SUBMITTED.value,
            to_status=CompletionVerificationStatus.PENDING.value,
            decision_reason_code="USER_SUBMITTED",
        )
    )
    _log_analytics(
        db,
        user_id=user.id,
        event_type=DiscoveryEventType.VERIFICATION_SUBMITTED.value,
        experience_id=visit.experience_id,
        metadata={"method": payload.verification_method},
    )
    db.commit()
    db.refresh(req)

    exp_map, _ = _load_experience_meta(db, {req.experience_id})
    return _to_verification_read(req, exp_map.get(req.experience_id), [])


def list_user_verifications(db: Session, *, user: User) -> list[VerificationRequestRead]:
    bind_rls_context(db, user_id=user.id)
    reqs = db.scalars(
        select(CompletionVerificationRequest)
        .where(CompletionVerificationRequest.user_id == user.id)
        .order_by(CompletionVerificationRequest.submitted_at.desc())
    ).all()
    if not reqs:
        return []
    exp_map, _ = _load_experience_meta(db, {r.experience_id for r in reqs})
    evs = db.scalars(
        select(VerificationEvidence).where(
            VerificationEvidence.verification_id.in_([r.id for r in reqs])
        )
    ).all()
    ev_by_req: dict[UUID, list[VerificationEvidence]] = {}
    for ev in evs:
        ev_by_req.setdefault(ev.verification_id, []).append(ev)
    return [
        _to_verification_read(r, exp_map.get(r.experience_id), ev_by_req.get(r.id, []))
        for r in reqs
    ]


def get_user_verification_detail(
    db: Session, *, user: User, verification_id: UUID
) -> VerificationRequestRead:
    bind_rls_context(db, user_id=user.id)
    req = db.scalar(
        select(CompletionVerificationRequest).where(
            CompletionVerificationRequest.id == verification_id,
            CompletionVerificationRequest.user_id == user.id,
        )
    )
    if req is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Verification request not found."
        )
    exp_map, _ = _load_experience_meta(db, {req.experience_id})
    evs = list(
        db.scalars(
            select(VerificationEvidence).where(VerificationEvidence.verification_id == req.id)
        ).all()
    )
    return _to_verification_read(req, exp_map.get(req.experience_id), evs)


def upload_verification_evidence(
    db: Session,
    *,
    user: User,
    verification_id: UUID,
    raw_bytes: bytes,
    settings: Settings,
) -> EvidenceItemRead:
    """Validate, sanitize, and attach private evidence image to user's verification request."""
    bind_rls_context(db, user_id=user.id)
    req = db.scalar(
        select(CompletionVerificationRequest).where(
            CompletionVerificationRequest.id == verification_id,
            CompletionVerificationRequest.user_id == user.id,
        )
    )
    if req is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Verification request not found."
        )
    if req.status not in ACTIVE_VERIFICATION_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Evidence can only be added to active verification requests.",
        )

    existing_count = int(
        db.scalar(
            select(func.count(VerificationEvidence.id)).where(
                VerificationEvidence.verification_id == req.id,
                VerificationEvidence.is_deleted.is_(False),
            )
        )
        or 0
    )
    if existing_count >= settings.evidence_max_images:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Maximum {settings.evidence_max_images} evidence images permitted.",
        )

    storage_key, mime_type, size_bytes, width, height, checksum = (
        validate_and_store_private_evidence(raw_bytes=raw_bytes, settings=settings)
    )

    # Privacy-preserving checksum reuse detection (never exposes other users)
    dup_checksum = db.scalar(
        select(VerificationEvidence.id).where(
            VerificationEvidence.sha256_checksum == checksum,
            VerificationEvidence.verification_id != req.id,
        )
    )
    if dup_checksum is not None and not req.suspicious_reason_code:
        req.suspicious_reason_code = "DUPLICATE_EVIDENCE_CHECKSUM"

    ev = VerificationEvidence(
        verification_id=req.id,
        user_id=user.id,
        storage_key=storage_key,
        mime_type=mime_type,
        file_size_bytes=size_bytes,
        width=width,
        height=height,
        sha256_checksum=checksum,
        retained_until=_utcnow() + timedelta(days=settings.evidence_retention_days),
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return _to_evidence_read(ev)


def withdraw_verification(
    db: Session, *, user: User, verification_id: UUID
) -> VerificationRequestRead:
    bind_rls_context(db, user_id=user.id)
    req = db.scalar(
        select(CompletionVerificationRequest)
        .where(
            CompletionVerificationRequest.id == verification_id,
            CompletionVerificationRequest.user_id == user.id,
        )
        .with_for_update()
    )
    if req is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Verification request not found."
        )
    if CompletionVerificationStatus.WITHDRAWN.value not in ALLOWED_VERIFICATION_TRANSITIONS.get(
        req.status, set()
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot withdraw verification in status {req.status}.",
        )

    prev = req.status
    req.status = CompletionVerificationStatus.WITHDRAWN.value
    visit = db.scalar(select(ExperienceVisit).where(ExperienceVisit.id == req.visit_id))
    if visit is not None:
        visit.completion_verification_status = CompletionVerificationStatus.WITHDRAWN.value

    db.add(
        VerificationDecisionLog(
            verification_id=req.id,
            actor_user_id=user.id,
            actor_role=AuditActorType.USER.value,
            from_status=prev,
            to_status=req.status,
            decision_reason_code="USER_WITHDREW",
        )
    )
    _log_analytics(
        db,
        user_id=user.id,
        event_type=DiscoveryEventType.VERIFICATION_WITHDRAWN.value,
        experience_id=req.experience_id,
    )
    db.commit()
    db.refresh(req)
    exp_map, _ = _load_experience_meta(db, {req.experience_id})
    return _to_verification_read(req, exp_map.get(req.experience_id), [])


def resubmit_verification(
    db: Session,
    *,
    user: User,
    verification_id: UUID,
    payload: VerificationResubmitRequest,
) -> VerificationRequestRead:
    bind_rls_context(db, user_id=user.id)
    if not payload.consent_granted:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Explicit reviewer access consent is required.",
        )
    req = db.scalar(
        select(CompletionVerificationRequest)
        .where(
            CompletionVerificationRequest.id == verification_id,
            CompletionVerificationRequest.user_id == user.id,
        )
        .with_for_update()
    )
    if req is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Verification request not found."
        )
    if CompletionVerificationStatus.PENDING.value not in ALLOWED_VERIFICATION_TRANSITIONS.get(
        req.status, set()
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot resubmit verification in status {req.status}.",
        )

    prev = req.status
    req.status = CompletionVerificationStatus.PENDING.value
    if payload.claimed_visit_date is not None:
        req.claimed_visit_date = payload.claimed_visit_date
    if payload.user_notes is not None:
        req.user_notes = payload.user_notes
    req.submitted_at = _utcnow()
    req.evidence_consent_at = _utcnow()

    visit = db.scalar(select(ExperienceVisit).where(ExperienceVisit.id == req.visit_id))
    if visit is not None:
        visit.completion_verification_status = CompletionVerificationStatus.PENDING.value

    db.add(
        VerificationDecisionLog(
            verification_id=req.id,
            actor_user_id=user.id,
            actor_role=AuditActorType.USER.value,
            from_status=prev,
            to_status=req.status,
            decision_reason_code="USER_RESUBMITTED",
        )
    )
    db.commit()
    db.refresh(req)
    exp_map, _ = _load_experience_meta(db, {req.experience_id})
    evs = list(
        db.scalars(
            select(VerificationEvidence).where(VerificationEvidence.verification_id == req.id)
        ).all()
    )
    return _to_verification_read(req, exp_map.get(req.experience_id), evs)


def _assert_completion_reviewer(user: User) -> None:
    if user.role != UserRole.COMPLETION_REVIEWER.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Completion reviewer role required.",
        )


def assign_reviewer(
    db: Session,
    *,
    admin_user: User,
    verification_id: UUID,
    reviewer_user_id: UUID,
) -> None:
    """Assign an authorized COMPLETION_REVIEWER to a pending verification request."""
    if admin_user.role != UserRole.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Administrator role required."
        )
    bind_rls_context(db, auth_bootstrap=True)
    req = db.scalar(
        select(CompletionVerificationRequest).where(
            CompletionVerificationRequest.id == verification_id
        )
    )
    if req is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Verification request not found."
        )
    reviewer = db.scalar(select(User).where(User.id == reviewer_user_id))
    if reviewer is None or reviewer.role != UserRole.COMPLETION_REVIEWER.value:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Target user does not hold COMPLETION_REVIEWER role.",
        )
    if req.user_id == reviewer.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="A user cannot be assigned to review their own submission.",
        )

    prior_active = db.scalars(
        select(ReviewerAssignment).where(
            ReviewerAssignment.verification_id == req.id,
            ReviewerAssignment.is_active.is_(True),
        )
    ).all()
    for pa in prior_active:
        pa.is_active = False
        pa.revoked_at = _utcnow()

    req.assigned_reviewer_id = reviewer.id
    db.add(
        ReviewerAssignment(
            verification_id=req.id,
            reviewer_user_id=reviewer.id,
            assigned_by_user_id=admin_user.id,
            is_active=True,
        )
    )
    _log_audit(
        db,
        actor_user_id=admin_user.id,
        actor_type=AuditActorType.ADMIN.value,
        event_type="REVIEWER_ASSIGNED",
        target_entity="completion_verification_request",
        target_id=str(req.id),
        metadata={"reviewer_user_id": str(reviewer.id)},
    )
    db.commit()


def grant_reviewer_role(
    db: Session, *, admin_user: User, target_user_id: UUID, role: str
) -> dict[str, str]:
    if admin_user.role != UserRole.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Administrator role required."
        )
    bind_rls_context(db, auth_bootstrap=True)
    target = db.scalar(select(User).where(User.id == target_user_id))
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    target.role = role
    if role != UserRole.COMPLETION_REVIEWER.value:
        active_assigns = db.scalars(
            select(ReviewerAssignment).where(
                ReviewerAssignment.reviewer_user_id == target.id,
                ReviewerAssignment.is_active.is_(True),
            )
        ).all()
        for a in active_assigns:
            a.is_active = False
            a.revoked_at = _utcnow()
        assigned_reqs = db.scalars(
            select(CompletionVerificationRequest).where(
                CompletionVerificationRequest.assigned_reviewer_id == target.id,
                CompletionVerificationRequest.status.in_(ACTIVE_VERIFICATION_STATUSES),
            )
        ).all()
        for r in assigned_reqs:
            r.assigned_reviewer_id = None
    _log_audit(
        db,
        actor_user_id=admin_user.id,
        actor_type=AuditActorType.ADMIN.value,
        event_type="REVIEWER_ROLE_UPDATED",
        target_entity="user",
        target_id=str(target.id),
        metadata={"role": role},
    )
    db.commit()
    return {"user_id": str(target.id), "role": target.role}


def list_reviewer_queue(
    db: Session, *, reviewer: User, limit: int = 50, offset: int = 0
) -> list[ReviewerVerificationQueueItem]:
    _assert_completion_reviewer(reviewer)
    bind_rls_context(db, user_id=reviewer.id)
    reqs = db.scalars(
        select(CompletionVerificationRequest)
        .where(
            CompletionVerificationRequest.assigned_reviewer_id == reviewer.id,
            CompletionVerificationRequest.user_id != reviewer.id,
            CompletionVerificationRequest.status.in_(ACTIVE_VERIFICATION_STATUSES),
        )
        .order_by(CompletionVerificationRequest.submitted_at.asc())
        .limit(limit)
        .offset(offset)
    ).all()
    if not reqs:
        return []
    exp_map, _ = _load_experience_meta(db, {r.experience_id for r in reqs})
    counts = dict(
        db.execute(
            select(VerificationEvidence.verification_id, func.count(VerificationEvidence.id))
            .where(
                VerificationEvidence.verification_id.in_([r.id for r in reqs]),
                VerificationEvidence.is_deleted.is_(False),
            )
            .group_by(VerificationEvidence.verification_id)
        ).all()
    )
    return [
        ReviewerVerificationQueueItem(
            id=r.id,
            pseudonymous_submitter_ref=_pseudonymous_ref(r.user_id),
            experience_id=r.experience_id,
            experience_title=exp_map[r.experience_id].title
            if r.experience_id in exp_map
            else "Experience",
            verification_method=r.verification_method,
            status=r.status,
            claimed_visit_date=r.claimed_visit_date,
            submitted_at=r.submitted_at,
            evidence_count=int(counts.get(r.id, 0)),
            suspicious_reason_code=r.suspicious_reason_code,
        )
        for r in reqs
    ]


def get_reviewer_verification_detail(
    db: Session, *, reviewer: User, verification_id: UUID
) -> ReviewerVerificationDetail:
    _assert_completion_reviewer(reviewer)
    bind_rls_context(db, user_id=reviewer.id)
    req = db.scalar(
        select(CompletionVerificationRequest).where(
            CompletionVerificationRequest.id == verification_id,
            CompletionVerificationRequest.assigned_reviewer_id == reviewer.id,
        )
    )
    if req is None or req.user_id == reviewer.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this verification request.",
        )
    exp_map, _ = _load_experience_meta(db, {req.experience_id})
    exp = exp_map.get(req.experience_id)
    evs = list(
        db.scalars(
            select(VerificationEvidence).where(
                VerificationEvidence.verification_id == req.id,
                VerificationEvidence.is_deleted.is_(False),
            )
        ).all()
    )
    return ReviewerVerificationDetail(
        id=req.id,
        pseudonymous_submitter_ref=_pseudonymous_ref(req.user_id),
        experience_id=req.experience_id,
        experience_title=exp.title if exp else "Experience",
        experience_city=exp.city if exp else None,
        experience_locality=exp.locality if exp else None,
        verification_method=req.verification_method,
        status=req.status,
        claimed_visit_date=req.claimed_visit_date,
        user_notes=req.user_notes,
        submitted_at=req.submitted_at,
        reviewed_at=req.reviewed_at,
        decision_reason_code=req.decision_reason_code,
        reviewer_notes=req.reviewer_notes,
        suspicious_reason_code=req.suspicious_reason_code,
        evidence_items=[_to_evidence_read(e) for e in evs],
    )


def get_authorized_evidence_bytes(
    db: Session,
    *,
    actor: User,
    verification_id: UUID,
    evidence_id: UUID,
    settings: Settings,
    reviewer_mode: bool = False,
) -> tuple[bytes, str]:
    """Stream private evidence bytes only to owner or assigned non-self reviewer."""
    if reviewer_mode:
        _assert_completion_reviewer(actor)
    bind_rls_context(db, user_id=actor.id)

    req = db.scalar(
        select(CompletionVerificationRequest).where(
            CompletionVerificationRequest.id == verification_id
        )
    )
    if req is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Verification request not found."
        )
    if reviewer_mode:
        if req.assigned_reviewer_id != actor.id or req.user_id == actor.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to access this private evidence.",
            )
    elif req.user_id != actor.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this private evidence.",
        )

    ev = db.scalar(
        select(VerificationEvidence).where(
            VerificationEvidence.id == evidence_id,
            VerificationEvidence.verification_id == req.id,
            VerificationEvidence.is_deleted.is_(False),
        )
    )
    if ev is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Evidence item not found."
        )
    return read_private_evidence_bytes(storage_key=ev.storage_key, settings=settings), ev.mime_type


def decide_verification(
    db: Session,
    *,
    reviewer: User,
    verification_id: UUID,
    payload: ReviewerDecisionRequest,
    settings: Settings,
) -> ReviewerVerificationDetail:
    """Atomically review verification request and issue/retain/reinstate Passport stamp."""
    _assert_completion_reviewer(reviewer)
    bind_rls_context(db, auth_bootstrap=True)

    req = db.scalar(
        select(CompletionVerificationRequest)
        .where(CompletionVerificationRequest.id == verification_id)
        .with_for_update()
    )
    if req is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Verification request not found."
        )
    if req.user_id == reviewer.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Reviewers cannot approve or decide their own submissions.",
        )
    if req.assigned_reviewer_id != reviewer.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not assigned to review this verification request.",
        )

    # Idempotent approval retry protection
    if payload.decision == "APPROVE" and req.status == CompletionVerificationStatus.VERIFIED.value:
        return get_reviewer_verification_detail(
            db, reviewer=reviewer, verification_id=verification_id
        )

    if req.status not in ACTIVE_VERIFICATION_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Verification request is already finalized ({req.status}).",
        )

    visit = db.scalar(
        select(ExperienceVisit).where(ExperienceVisit.id == req.visit_id).with_for_update()
    )
    if visit is None or visit.is_corrected:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Underlying visit was corrected or invalidated.",
        )

    now = _utcnow()
    prev_status = req.status
    retention_until = now + timedelta(days=settings.evidence_retention_days)

    if payload.decision == "RETURN_FOR_REASSIGNMENT":
        req.assigned_reviewer_id = None
        req.reviewer_notes = payload.reviewer_notes
        req.decision_reason_code = payload.decision_reason_code
        active_assign = db.scalars(
            select(ReviewerAssignment).where(
                ReviewerAssignment.verification_id == req.id,
                ReviewerAssignment.is_active.is_(True),
            )
        ).all()
        for a in active_assign:
            a.is_active = False
            a.revoked_at = now
        db.add(
            VerificationDecisionLog(
                verification_id=req.id,
                actor_user_id=reviewer.id,
                actor_role=AuditActorType.COMPLETION_REVIEWER.value,
                from_status=prev_status,
                to_status=req.status,
                decision_reason_code=payload.decision_reason_code,
                notes=payload.reviewer_notes,
            )
        )
        db.commit()
        exp_map, _ = _load_experience_meta(db, {req.experience_id})
        exp = exp_map.get(req.experience_id)
        return ReviewerVerificationDetail(
            id=req.id,
            pseudonymous_submitter_ref=_pseudonymous_ref(req.user_id),
            experience_id=req.experience_id,
            experience_title=exp.title if exp else "Experience",
            verification_method=req.verification_method,
            status=req.status,
            claimed_visit_date=req.claimed_visit_date,
            submitted_at=req.submitted_at,
            decision_reason_code=req.decision_reason_code,
            evidence_items=[],
        )

    if payload.decision == "APPROVE":
        req.status = CompletionVerificationStatus.VERIFIED.value
        req.reviewed_at = now
        req.decision_reason_code = payload.decision_reason_code
        req.reviewer_notes = payload.reviewer_notes
        visit.completion_verification_status = CompletionVerificationStatus.VERIFIED.value
        db.flush()

        # Update evidence retention post-decision
        evs = db.scalars(
            select(VerificationEvidence).where(VerificationEvidence.verification_id == req.id)
        ).all()
        for ev in evs:
            ev.retained_until = retention_until

        exp_map, _ = _load_experience_meta(db, {req.experience_id})
        exp = exp_map.get(req.experience_id)
        cat_slug = _primary_category_slug(exp)

        # Lock existing stamp for (user_id, canonical_experience_id)
        stamp = db.scalar(
            select(PassportStamp)
            .where(
                PassportStamp.user_id == req.user_id,
                PassportStamp.canonical_experience_id == req.experience_id,
            )
            .with_for_update()
        )
        verified_count = int(
            db.scalar(
                select(func.count(ExperienceVisit.id)).where(
                    ExperienceVisit.user_id == req.user_id,
                    ExperienceVisit.experience_id == req.experience_id,
                    ExperienceVisit.is_corrected.is_(False),
                    ExperienceVisit.completion_verification_status
                    == CompletionVerificationStatus.VERIFIED.value,
                )
            )
            or 1
        )
        prior_active_stamps = int(
            db.scalar(
                select(func.count(PassportStamp.id)).where(
                    PassportStamp.user_id == req.user_id,
                    PassportStamp.status == PassportStampStatus.ACTIVE.value,
                )
            )
            or 0
        )
        prior_category_stamps = int(
            db.scalar(
                select(func.count(PassportStamp.id)).where(
                    PassportStamp.user_id == req.user_id,
                    PassportStamp.category_snapshot == cat_slug,
                    PassportStamp.status == PassportStampStatus.ACTIVE.value,
                )
            )
            or 0
        )

        from app.gamification.reward_engine import (
            award_entitlement,
            evaluate_user_achievements,
            reinstate_entitlement,
        )
        from app.gamification.reward_rules import (
            XP_REWARD_AMOUNTS,
            category_entitlement_key,
            passport_entitlement_key,
            wildcard_entitlement_key,
        )
        from app.models.discovery import DiscoveryRequest, Recommendation
        from app.models.enums import XPSourceType

        if stamp is None:
            stamp = PassportStamp(
                user_id=req.user_id,
                experience_id=req.experience_id,
                canonical_experience_id=req.experience_id,
                first_verified_visit_id=visit.id,
                stamp_code=f"CRAYZ-{str(req.experience_id)[:6].upper()}-{uuid4().hex[:8].upper()}",
                category_snapshot=cat_slug,
                experience_title_snapshot=exp.title if exp else "CRAYZ Experience",
                stamp_design_version="stamp-v1",
                verification_method=req.verification_method,
                status=PassportStampStatus.ACTIVE.value,
                verified_visit_count=verified_count,
                first_verified_at=visit.visited_at,
                issued_at=now,
            )
            db.add(stamp)
            db.flush()
            _log_analytics(
                db,
                user_id=req.user_id,
                event_type=DiscoveryEventType.PASSPORT_STAMP_EARNED.value,
                experience_id=req.experience_id,
                metadata={"stamp_id": str(stamp.id)},
            )
            award_entitlement(
                db,
                user_id=req.user_id,
                entitlement_key=passport_entitlement_key(req.experience_id),
                source_type=XPSourceType.UNIQUE_PASSPORT_STAMP_EARNED.value,
                xp_amount=XP_REWARD_AMOUNTS["UNIQUE_PASSPORT_STAMP_EARNED"],
                description=f"Earned Passport stamp: {stamp.experience_title_snapshot}",
                reason_code="UNIQUE_PASSPORT_STAMP_EARNED",
                canonical_experience_id=req.experience_id,
                source_id=stamp.id,
            )
            award_entitlement(
                db,
                user_id=req.user_id,
                entitlement_key=category_entitlement_key(cat_slug),
                source_type=XPSourceType.FIRST_VERIFIED_CATEGORY.value,
                xp_amount=XP_REWARD_AMOUNTS["FIRST_VERIFIED_CATEGORY"],
                description=f"First verified experience in {cat_slug}",
                reason_code="FIRST_VERIFIED_CATEGORY",
                canonical_experience_id=req.experience_id,
                source_id=stamp.id,
            )
            if prior_active_stamps == 0:
                _log_audit(
                    db,
                    actor_user_id=reviewer.id,
                    actor_type=AuditActorType.COMPLETION_REVIEWER.value,
                    event_type="FIRST_VERIFIED_EXPERIENCE",
                    target_entity="passport_stamp",
                    target_id=str(stamp.id),
                )
            _log_audit(
                db,
                actor_user_id=reviewer.id,
                actor_type=AuditActorType.COMPLETION_REVIEWER.value,
                event_type="UNIQUE_PASSPORT_STAMP_ISSUED",
                target_entity="passport_stamp",
                target_id=str(stamp.id),
            )
            if prior_category_stamps == 0:
                _log_audit(
                    db,
                    actor_user_id=reviewer.id,
                    actor_type=AuditActorType.COMPLETION_REVIEWER.value,
                    event_type="FIRST_VERIFIED_CATEGORY",
                    target_entity="passport_stamp",
                    target_id=str(stamp.id),
                    metadata={"category_slug": cat_slug},
                )
        elif stamp.status == PassportStampStatus.REVOKED.value:
            stamp.status = PassportStampStatus.ACTIVE.value
            stamp.reinstated_at = now
            stamp.revocation_reason = None
            stamp.verified_visit_count = verified_count
            reinstate_entitlement(
                db,
                user_id=req.user_id,
                entitlement_key=passport_entitlement_key(req.experience_id),
                xp_amount=XP_REWARD_AMOUNTS["UNIQUE_PASSPORT_STAMP_EARNED"],
                reason_code="STAMP_REINSTATED",
                description=f"Reinstated Passport stamp: {stamp.experience_title_snapshot}",
            )
            reinstate_entitlement(
                db,
                user_id=req.user_id,
                entitlement_key=category_entitlement_key(cat_slug),
                xp_amount=XP_REWARD_AMOUNTS["FIRST_VERIFIED_CATEGORY"],
                reason_code="CATEGORY_REINSTATED",
                description=f"Reinstated first verified category: {cat_slug}",
            )
            _log_audit(
                db,
                actor_user_id=reviewer.id,
                actor_type=AuditActorType.COMPLETION_REVIEWER.value,
                event_type="PASSPORT_STAMP_REINSTATED",
                target_entity="passport_stamp",
                target_id=str(stamp.id),
            )
        else:
            stamp.verified_visit_count = verified_count
            _log_analytics(
                db,
                user_id=req.user_id,
                event_type=DiscoveryEventType.REPEAT_VISIT_VERIFIED.value,
                experience_id=req.experience_id,
                metadata={"stamp_id": str(stamp.id), "verified_visit_count": verified_count},
            )
            _log_audit(
                db,
                actor_user_id=reviewer.id,
                actor_type=AuditActorType.COMPLETION_REVIEWER.value,
                event_type="VERIFIED_REPEAT_VISIT",
                target_entity="passport_stamp",
                target_id=str(stamp.id),
                metadata={"verified_visit_count": verified_count},
            )

        # Trusted Wildcard provenance check (server Recommendation + DiscoveryRequest ownership)
        if visit.journey_id is not None and not visit.is_retrospective:
            j = db.scalar(select(Journey).where(Journey.id == visit.journey_id))
            if j is not None and j.recommendation_id is not None:
                trusted_rec = db.scalar(
                    select(Recommendation)
                    .join(
                        DiscoveryRequest, DiscoveryRequest.id == Recommendation.discovery_request_id
                    )
                    .where(
                        Recommendation.id == j.recommendation_id,
                        Recommendation.experience_id == req.experience_id,
                        Recommendation.bucket == "WILDCARD",
                        DiscoveryRequest.user_id == req.user_id,
                    )
                )
                if trusted_rec is not None:
                    award_entitlement(
                        db,
                        user_id=req.user_id,
                        entitlement_key=wildcard_entitlement_key(req.experience_id),
                        source_type=XPSourceType.VERIFIED_WILDCARD_COMPLETION.value,
                        xp_amount=XP_REWARD_AMOUNTS["VERIFIED_WILDCARD_COMPLETION"],
                        description="Completed verified Wildcard experience",
                        reason_code="VERIFIED_WILDCARD_COMPLETION",
                        canonical_experience_id=req.experience_id,
                        source_id=visit.id,
                    )
                    reinstate_entitlement(
                        db,
                        user_id=req.user_id,
                        entitlement_key=wildcard_entitlement_key(req.experience_id),
                        xp_amount=XP_REWARD_AMOUNTS["VERIFIED_WILDCARD_COMPLETION"],
                        reason_code="WILDCARD_REINSTATED",
                        description="Reinstated verified Wildcard XP",
                    )
                    _log_audit(
                        db,
                        actor_user_id=reviewer.id,
                        actor_type=AuditActorType.COMPLETION_REVIEWER.value,
                        event_type="VERIFIED_WILDCARD_COMPLETION",
                        target_entity="experience_visit",
                        target_id=str(visit.id),
                    )

        evaluate_user_achievements(db, user_id=req.user_id, trigger_source="VERIFICATION_APPROVED")

        # Personal intelligence confidence boost without double-counting completion
        record_learning_signal(
            db,
            user_id=req.user_id,
            experience_id=req.experience_id,
            visit_id=visit.id,
            signal_type="EXPERIENCE_COMPLETION_VERIFIED",
            dedup_key=f"verified-visit:{visit.id}",
            signal_source="VERIFICATION_APPROVAL",
        )
        recalculate_user_affinities(db, user_id=req.user_id)
        _log_analytics(
            db,
            user_id=req.user_id,
            event_type=DiscoveryEventType.VERIFICATION_APPROVED.value,
            experience_id=req.experience_id,
        )
    elif payload.decision == "REJECT":
        req.status = CompletionVerificationStatus.REJECTED.value
        req.reviewed_at = now
        req.decision_reason_code = payload.decision_reason_code
        req.reviewer_notes = payload.reviewer_notes
        visit.completion_verification_status = CompletionVerificationStatus.REJECTED.value
        for ev in db.scalars(
            select(VerificationEvidence).where(VerificationEvidence.verification_id == req.id)
        ).all():
            ev.retained_until = retention_until
        _log_analytics(
            db,
            user_id=req.user_id,
            event_type=DiscoveryEventType.VERIFICATION_REJECTED.value,
            experience_id=req.experience_id,
        )
    elif payload.decision == "NEEDS_INFORMATION":
        req.status = CompletionVerificationStatus.NEEDS_INFORMATION.value
        req.reviewed_at = now
        req.decision_reason_code = payload.decision_reason_code
        req.reviewer_notes = payload.reviewer_notes
        visit.completion_verification_status = CompletionVerificationStatus.NEEDS_INFORMATION.value

    db.add(
        VerificationDecisionLog(
            verification_id=req.id,
            actor_user_id=reviewer.id,
            actor_role=AuditActorType.COMPLETION_REVIEWER.value,
            from_status=prev_status,
            to_status=req.status,
            decision_reason_code=payload.decision_reason_code,
            notes=payload.reviewer_notes,
        )
    )
    db.commit()
    return get_reviewer_verification_detail(db, reviewer=reviewer, verification_id=verification_id)


def reassess_passport_after_visit_correction(
    db: Session,
    *,
    user_id: UUID,
    visit_id: UUID,
    reason: str,
) -> None:
    """Revoke or adjust Passport stamp when a verified visit is invalidated."""
    visit = db.scalar(
        select(ExperienceVisit).where(
            ExperienceVisit.id == visit_id, ExperienceVisit.user_id == user_id
        )
    )
    if visit is None:
        return

    now = _utcnow()
    verif_reqs = db.scalars(
        select(CompletionVerificationRequest).where(
            CompletionVerificationRequest.visit_id == visit.id,
            CompletionVerificationRequest.user_id == user_id,
        )
    ).all()
    for vr in verif_reqs:
        if vr.status in {
            CompletionVerificationStatus.VERIFIED.value,
            CompletionVerificationStatus.PENDING.value,
            CompletionVerificationStatus.NEEDS_INFORMATION.value,
        }:
            prev = vr.status
            vr.status = CompletionVerificationStatus.REVOKED.value
            db.add(
                VerificationDecisionLog(
                    verification_id=vr.id,
                    actor_user_id=user_id,
                    actor_role=AuditActorType.USER.value,
                    from_status=prev,
                    to_status=vr.status,
                    decision_reason_code="VISIT_CORRECTED",
                    notes=reason,
                )
            )
    if visit.completion_verification_status == CompletionVerificationStatus.VERIFIED.value:
        visit.completion_verification_status = CompletionVerificationStatus.REVOKED.value
    db.flush()

    stamp = db.scalar(
        select(PassportStamp)
        .where(
            PassportStamp.user_id == user_id,
            PassportStamp.canonical_experience_id == visit.experience_id,
        )
        .with_for_update()
    )
    if stamp is None:
        return

    remaining_verified = db.scalars(
        select(ExperienceVisit)
        .where(
            ExperienceVisit.user_id == user_id,
            ExperienceVisit.experience_id == visit.experience_id,
            ExperienceVisit.is_corrected.is_(False),
            ExperienceVisit.completion_verification_status
            == CompletionVerificationStatus.VERIFIED.value,
        )
        .order_by(ExperienceVisit.visited_at.asc())
    ).all()

    if remaining_verified:
        stamp.verified_visit_count = len(remaining_verified)
        if stamp.first_verified_visit_id == visit.id:
            stamp.first_verified_visit_id = remaining_verified[0].id
            stamp.first_verified_at = remaining_verified[0].visited_at
    else:
        stamp.verified_visit_count = 0
        if stamp.status == PassportStampStatus.ACTIVE.value:
            stamp.status = PassportStampStatus.REVOKED.value
            stamp.revoked_at = now
            stamp.revocation_reason = reason
            _log_audit(
                db,
                actor_user_id=user_id,
                actor_type=AuditActorType.SYSTEM.value,
                event_type="PASSPORT_STAMP_REVOKED",
                target_entity="passport_stamp",
                target_id=str(stamp.id),
                metadata={"reason": reason},
            )
            _log_analytics(
                db,
                user_id=user_id,
                event_type=DiscoveryEventType.PASSPORT_STAMP_REVOKED.value,
                experience_id=visit.experience_id,
                metadata={"stamp_id": str(stamp.id)},
            )
            _log_analytics(
                db,
                user_id=user_id,
                event_type=DiscoveryEventType.VERIFICATION_REVOKED.value,
                experience_id=visit.experience_id,
                metadata={"visit_id": str(visit.id)},
            )
            from app.sharing.retention import revoke_shares_for_source

            revoke_shares_for_source(
                db,
                owner_user_id=user_id,
                source_entity_type="passport_stamp",
                source_entity_id=str(stamp.id),
                reason_code="STAMP_REVOKED",
            )
            from app.gamification.reward_engine import (
                evaluate_user_achievements,
                reverse_entitlement,
            )
            from app.gamification.reward_rules import (
                category_entitlement_key,
                passport_entitlement_key,
                wildcard_entitlement_key,
            )

            reverse_entitlement(
                db,
                user_id=user_id,
                entitlement_key=passport_entitlement_key(visit.experience_id),
                reason_code="STAMP_REVOKED",
                description="Reversed Passport stamp XP after visit invalidation",
            )
            reverse_entitlement(
                db,
                user_id=user_id,
                entitlement_key=wildcard_entitlement_key(visit.experience_id),
                reason_code="STAMP_REVOKED",
                description="Reversed Wildcard XP after visit invalidation",
            )
            if stamp.category_snapshot:
                other_cat = db.scalar(
                    select(func.count(PassportStamp.id)).where(
                        PassportStamp.user_id == user_id,
                        PassportStamp.category_snapshot == stamp.category_snapshot,
                        PassportStamp.status == PassportStampStatus.ACTIVE.value,
                    )
                )
                if int(other_cat or 0) == 0:
                    reverse_entitlement(
                        db,
                        user_id=user_id,
                        entitlement_key=category_entitlement_key(stamp.category_snapshot),
                        reason_code="CATEGORY_REVOKED",
                        description=f"Reversed first category XP for {stamp.category_snapshot}",
                    )
            evaluate_user_achievements(db, user_id=user_id, trigger_source="VISIT_CORRECTED")
        else:
            from app.gamification.reward_engine import evaluate_user_achievements

            evaluate_user_achievements(db, user_id=user_id, trigger_source="VISIT_CORRECTED")
