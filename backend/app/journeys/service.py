"""Personal journey lifecycle, visit history, feedback, and next-experience service."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.analytics.events import emit_analytics_event
from app.core.database import bind_rls_context
from app.core.logging import correlation_id_ctx
from app.journeys.schemas import (
    BookingLinkOpenedRequest,
    CancelJourneyRequest,
    CompleteJourneyRequest,
    CorrectVisitRequest,
    ExperienceLifecycleResponse,
    ExperienceVisitRead,
    FeedbackRead,
    FeedbackSubmissionRequest,
    JourneyDashboardResponse,
    JourneyExperienceSummary,
    JourneyItemRead,
    PlanExperienceRequest,
    PlanJourneyRequest,
    RecordBookingRequest,
    RetrospectiveVisitRequest,
    SaveJourneyRequest,
    StartExperienceRequest,
)
from app.models.catalogue import Experience, ExperienceCategory
from app.models.discovery import (
    DiscoveryRequest,
    Recommendation,
    UserExperienceSignal,
)
from app.models.enums import (
    AuditActorType,
    BookingStatus,
    CompletionVerificationStatus,
    DiscoveryEventType,
    JourneyStatus,
)
from app.models.gamification import CompletionVerificationRequest, PassportStamp
from app.models.governance import AuditEvent
from app.models.journeys import ExperienceVisit, Feedback, Journey, JourneyTransitionLog
from app.models.users import User
from app.personal_intelligence.affinity import recalculate_user_affinities
from app.personal_intelligence.signals import record_learning_signal
from app.services.catalogue_service import _eligible_experience_filters

ACTIVE_JOURNEY_STATUSES = {
    JourneyStatus.SAVED.value,
    JourneyStatus.SELECTED.value,
    JourneyStatus.PLANNED.value,
    JourneyStatus.GOING.value,
}

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    JourneyStatus.SAVED.value: {
        JourneyStatus.PLANNED.value,
        JourneyStatus.GOING.value,
        JourneyStatus.COMPLETED.value,
        JourneyStatus.CANCELLED.value,
    },
    JourneyStatus.SELECTED.value: {
        JourneyStatus.SAVED.value,
        JourneyStatus.PLANNED.value,
        JourneyStatus.GOING.value,
        JourneyStatus.COMPLETED.value,
        JourneyStatus.CANCELLED.value,
    },
    JourneyStatus.PLANNED.value: {
        JourneyStatus.PLANNED.value,
        JourneyStatus.GOING.value,
        JourneyStatus.COMPLETED.value,
        JourneyStatus.CANCELLED.value,
    },
    JourneyStatus.GOING.value: {
        JourneyStatus.PLANNED.value,
        JourneyStatus.COMPLETED.value,
        JourneyStatus.CANCELLED.value,
    },
    JourneyStatus.COMPLETED.value: set(),
    JourneyStatus.CANCELLED.value: set(),
}


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _validate_transition(current_status: str, target_status: str) -> None:
    if target_status not in ALLOWED_TRANSITIONS.get(current_status, set()):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot transition journey from {current_status} to {target_status}.",
        )


def _load_verified_experience(db: Session, experience_id: UUID) -> Experience:
    exp = db.scalar(
        select(Experience)
        .options(
            selectinload(Experience.category_links).selectinload(ExperienceCategory.category),
            selectinload(Experience.media_items),
            selectinload(Experience.provider),
        )
        .where(
            Experience.id == experience_id,
            *_eligible_experience_filters(),
        )
    )
    if exp is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Eligible experience not found.",
        )
    return exp


def _load_experiences_map(db: Session, experience_ids: set[UUID]) -> dict[UUID, Experience]:
    if not experience_ids:
        return {}
    exps = db.scalars(
        select(Experience)
        .options(
            selectinload(Experience.category_links).selectinload(ExperienceCategory.category),
            selectinload(Experience.media_items),
            selectinload(Experience.provider),
        )
        .where(Experience.id.in_(experience_ids))
    ).all()
    return {e.id: e for e in exps}


def _to_experience_summary(exp: Experience | None) -> JourneyExperienceSummary | None:
    if exp is None:
        return None
    primary_link = next(
        (lk for lk in exp.category_links if lk.is_primary),
        exp.category_links[0] if exp.category_links else None,
    )
    hero_media = next(
        (m for m in exp.media_items if m.is_primary),
        exp.media_items[0] if exp.media_items else None,
    )
    return JourneyExperienceSummary(
        id=exp.id,
        slug=exp.slug,
        title=exp.title,
        short_description=exp.short_description,
        primary_category=primary_link.category.slug if primary_link else None,
        primary_category_name=primary_link.category.name if primary_link else None,
        neighborhood=exp.locality,
        city=exp.city,
        duration_minutes=exp.estimated_duration_minutes,
        cost_tier=exp.cost_type,
        hero_image_url=hero_media.url if hero_media else None,
        experience_type=exp.experience_type,
        provider_name=exp.provider.name if exp.provider else None,
        provider_website=exp.provider.website if exp.provider else None,
        booking_instructions=exp.booking_instructions,
    )


def _to_feedback_read(fb: Feedback | None) -> FeedbackRead | None:
    if fb is None:
        return None
    return FeedbackRead(
        id=fb.id,
        visit_id=fb.visit_id,
        rating=None if fb.skipped else fb.rating,
        would_repeat_choice=fb.would_repeat_choice,
        would_repeat=fb.would_repeat,
        positive_characteristics=list(fb.positive_characteristics or []),
        negative_characteristics=list(fb.negative_characteristics or []),
        dissatisfaction_reason=fb.dissatisfaction_reason,
        comment=fb.comment,
        skipped=fb.skipped,
        created_at=fb.created_at,
        updated_at=fb.updated_at,
    )


def _to_journey_read(journey: Journey, exp: Experience | None) -> JourneyItemRead:
    return JourneyItemRead(
        id=journey.id,
        experience_id=journey.experience_id,
        experience=_to_experience_summary(exp),
        status=journey.status,
        source_context=journey.recommendation_bucket or "EXPLORE",
        recommendation_id=journey.recommendation_id,
        recommendation_bucket=journey.recommendation_bucket,
        planned_for=journey.planned_for,
        planned_time=journey.planned_time,
        companion_mode=journey.companion_mode,
        participant_count=journey.participant_count,
        reminder_preference=journey.reminder_preference,
        notes=journey.notes,
        started_at=journey.started_at,
        completed_at=journey.completed_at,
        cancelled_at=journey.cancelled_at,
        transport_preference=journey.transport_preference,
        booking_status=journey.booking_status,
        booking_link_opened_at=journey.booking_link_opened_at,
        booking_confirmed_at=journey.booking_confirmed_at,
        booking_provider_name=journey.booking_provider_name,
        booking_reference=journey.booking_reference,
        booking_amount_minor=journey.booking_amount_minor,
        booking_participant_count=journey.booking_participant_count,
        booking_notes=journey.booking_notes,
        booking_cancelled_at=journey.booking_cancelled_at,
        created_at=journey.created_at,
        updated_at=journey.updated_at,
    )


def _to_visit_read(
    visit: ExperienceVisit, exp: Experience | None, fb: Feedback | None
) -> ExperienceVisitRead:
    return ExperienceVisitRead(
        id=visit.id,
        journey_id=visit.journey_id,
        recommendation_id=visit.recommendation_id,
        experience_id=visit.experience_id,
        experience=_to_experience_summary(exp),
        visit_number=visit.visit_number,
        visited_at=visit.visited_at,
        completion_source=visit.completion_source,
        is_retrospective=visit.is_retrospective,
        completion_verification_status=visit.completion_verification_status,
        actual_duration_minutes=visit.actual_duration_minutes,
        actual_cost_minor=visit.actual_cost_minor,
        companion_mode=visit.companion_mode,
        notes=visit.notes,
        is_corrected=visit.is_corrected,
        correction_reason=visit.correction_reason,
        feedback=_to_feedback_read(fb),
        created_at=visit.created_at,
    )


def _get_owned_journey(db: Session, *, user: User, journey_id: UUID, lock: bool = False) -> Journey:
    stmt = select(Journey).where(Journey.id == journey_id, Journey.user_id == user.id)
    if lock:
        stmt = stmt.with_for_update()
    journey = db.scalar(stmt)
    if journey is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Journey item not found.",
        )
    return journey


def _get_owned_visit(db: Session, *, user: User, visit_id: UUID) -> ExperienceVisit:
    visit = db.scalar(
        select(ExperienceVisit).where(
            ExperienceVisit.id == visit_id, ExperienceVisit.user_id == user.id
        )
    )
    if visit is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Experience visit not found.",
        )
    return visit


def _log_analytics_event(
    db: Session,
    *,
    user: User,
    event_type: str,
    experience_id: UUID | None = None,
    recommendation_id: UUID | None = None,
    discovery_request_id: UUID | None = None,
    dedup_key: str | None = None,
    payload: dict[str, object] | None = None,
) -> None:
    emit_analytics_event(
        db,
        event_type=event_type,
        user_id=user.id,
        experience_id=experience_id,
        recommendation_id=recommendation_id,
        discovery_request_id=discovery_request_id,
        dedup_key=dedup_key,
        metadata=payload,
    )


def _validate_recommendation_provenance(
    db: Session,
    *,
    user: User,
    experience_id: UUID,
    recommendation_id: UUID,
) -> tuple[Recommendation, DiscoveryRequest]:
    """Verify server-side ownership, experience match, and classification of recommendation_id."""
    rec = db.scalar(select(Recommendation).where(Recommendation.id == recommendation_id))
    if rec is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid recommendation reference.",
        )
    disc_req = db.scalar(
        select(DiscoveryRequest).where(DiscoveryRequest.id == rec.discovery_request_id)
    )
    if disc_req is None or disc_req.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Recommendation does not belong to the authenticated user.",
        )
    if rec.experience_id != experience_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Recommendation does not match the selected experience.",
        )
    return rec, disc_req


def _record_journey_transition(
    db: Session,
    *,
    journey: Journey,
    from_status: str | None,
    to_status: str,
    reason: str | None = None,
) -> None:
    corr_id = correlation_id_ctx.get()
    db.add(
        JourneyTransitionLog(
            journey_id=journey.id,
            user_id=journey.user_id,
            from_status=from_status,
            to_status=to_status,
            planned_for_snapshot=journey.planned_for,
            planned_time_snapshot=journey.planned_time,
            reason=reason,
            correlation_id=corr_id if corr_id and corr_id != "-" else None,
        )
    )


def _next_visit_number(db: Session, *, user_id: UUID, experience_id: UUID) -> int:
    max_num = db.scalar(
        select(func.coalesce(func.max(ExperienceVisit.visit_number), 0)).where(
            ExperienceVisit.user_id == user_id,
            ExperienceVisit.experience_id == experience_id,
            ExperienceVisit.is_corrected.is_(False),
        )
    )
    return int(max_num or 0) + 1


def _validate_visited_at(visited_at: datetime) -> datetime:
    dt = visited_at if visited_at.tzinfo is not None else visited_at.replace(tzinfo=UTC)
    if dt > _utcnow() + timedelta(minutes=5):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Completion date cannot be in the future.",
        )
    return dt


def get_journey_dashboard(db: Session, *, user: User) -> JourneyDashboardResponse:
    """Return private journey lists (saved, planned, going, completed visits, cancelled)."""
    bind_rls_context(db, user_id=user.id)
    journeys = db.scalars(
        select(Journey)
        .where(Journey.user_id == user.id, Journey.is_archived.is_(False))
        .order_by(Journey.updated_at.desc())
    ).all()
    visits = db.scalars(
        select(ExperienceVisit)
        .where(ExperienceVisit.user_id == user.id)
        .order_by(ExperienceVisit.visited_at.desc())
    ).all()
    feedbacks = db.scalars(select(Feedback).where(Feedback.user_id == user.id)).all()
    fb_by_visit = {f.visit_id: f for f in feedbacks}

    exp_ids = {j.experience_id for j in journeys} | {v.experience_id for v in visits}
    exp_map = _load_experiences_map(db, exp_ids)

    saved: list[JourneyItemRead] = []
    planned: list[JourneyItemRead] = []
    going: list[JourneyItemRead] = []
    cancelled: list[JourneyItemRead] = []

    for j in journeys:
        item = _to_journey_read(j, exp_map.get(j.experience_id))
        if j.status in {JourneyStatus.SAVED.value, JourneyStatus.SELECTED.value}:
            saved.append(item)
        elif j.status == JourneyStatus.PLANNED.value:
            planned.append(item)
        elif j.status == JourneyStatus.GOING.value:
            going.append(item)
        elif j.status == JourneyStatus.CANCELLED.value:
            cancelled.append(item)

    completed_visits = [
        _to_visit_read(v, exp_map.get(v.experience_id), fb_by_visit.get(v.id))
        for v in visits
        if not v.is_corrected
    ]
    return JourneyDashboardResponse(
        saved=saved,
        planned=planned,
        going=going,
        completed_visits=completed_visits,
        cancelled=cancelled,
        stats={
            "saved_count": len(saved),
            "planned_count": len(planned),
            "going_count": len(going),
            "completed_count": len(completed_visits),
            "cancelled_count": len(cancelled),
        },
    )


def get_journey_item(db: Session, *, user: User, journey_id: UUID) -> JourneyItemRead:
    bind_rls_context(db, user_id=user.id)
    journey = _get_owned_journey(db, user=user, journey_id=journey_id)
    exp_map = _load_experiences_map(db, {journey.experience_id})
    return _to_journey_read(journey, exp_map.get(journey.experience_id))


def save_journey(db: Session, *, user: User, payload: SaveJourneyRequest) -> JourneyItemRead:
    """Save or select a verified experience into the user's private journey."""
    bind_rls_context(db, user_id=user.id)
    exp = _load_verified_experience(db, payload.experience_id)

    validated_rec: Recommendation | None = None
    validated_req: DiscoveryRequest | None = None
    if payload.recommendation_id is not None:
        validated_rec, validated_req = _validate_recommendation_provenance(
            db, user=user, experience_id=exp.id, recommendation_id=payload.recommendation_id
        )
    server_bucket = (
        validated_rec.bucket if validated_rec is not None else payload.recommendation_bucket
    )

    existing = db.scalar(
        select(Journey).where(
            Journey.user_id == user.id,
            Journey.experience_id == exp.id,
            Journey.status.in_(ACTIVE_JOURNEY_STATUSES),
            Journey.is_archived.is_(False),
        )
    )
    if existing is not None:
        if payload.notes is not None:
            existing.notes = payload.notes
        if existing.recommendation_id is None and validated_rec is not None:
            existing.recommendation_id = validated_rec.id
            existing.recommendation_bucket = validated_rec.bucket
        db.commit()
        db.refresh(existing)
        return _to_journey_read(existing, exp)

    corr_id = correlation_id_ctx.get()
    journey = Journey(
        user_id=user.id,
        experience_id=exp.id,
        status=payload.status,
        recommendation_id=validated_rec.id if validated_rec else None,
        recommendation_bucket=server_bucket,
        experience_title_snapshot=exp.title,
        source_context=payload.source_context or "EXPLORE",
        correlation_id=corr_id if corr_id and corr_id != "-" else None,
        notes=payload.notes,
    )
    db.add(journey)
    db.flush()
    _record_journey_transition(db, journey=journey, from_status=None, to_status=journey.status)

    record_learning_signal(
        db,
        user_id=user.id,
        experience_id=exp.id,
        signal_type="EXPERIENCE_SAVED",
        dedup_key=f"journey:{journey.id}:EXPERIENCE_SAVED",
        signal_source="JOURNEY_LIFECYCLE",
        recommendation_id=journey.recommendation_id,
    )
    _log_analytics_event(
        db,
        user=user,
        event_type=(
            DiscoveryEventType.RECOMMENDATION_SELECTED.value
            if payload.status == JourneyStatus.SELECTED.value
            else DiscoveryEventType.EXPERIENCE_SAVED.value
        ),
        experience_id=exp.id,
        recommendation_id=journey.recommendation_id,
        discovery_request_id=validated_req.id if validated_req else None,
        dedup_key=f"journey:{journey.id}:saved",
        payload={"journey_id": str(journey.id), "bucket": server_bucket},
    )
    if (
        validated_rec is not None
        and validated_req is not None
        and validated_req.unfulfilled_reason_codes
    ):
        _log_analytics_event(
            db,
            user=user,
            event_type=DiscoveryEventType.ALTERNATIVE_ACCEPTED.value,
            experience_id=exp.id,
            recommendation_id=validated_rec.id,
            discovery_request_id=validated_req.id,
            dedup_key=f"alt_acc:{validated_rec.id}:{journey.id}",
            payload={"journey_id": str(journey.id), "bucket": validated_rec.bucket},
        )
    recalculate_user_affinities(db, user_id=user.id)
    from app.gamification.reward_engine import award_entitlement
    from app.gamification.reward_rules import XP_REWARD_AMOUNTS, save_entitlement_key
    from app.models.enums import XPSourceType

    award_entitlement(
        db,
        user_id=user.id,
        entitlement_key=save_entitlement_key(exp.id),
        source_type=XPSourceType.EXPERIENCE_FIRST_SAVED.value,
        xp_amount=XP_REWARD_AMOUNTS["EXPERIENCE_FIRST_SAVED"],
        description=f"Saved experience: {exp.title}",
        reason_code="EXPERIENCE_FIRST_SAVED",
        canonical_experience_id=exp.id,
        source_id=journey.id,
    )
    db.commit()
    db.refresh(journey)
    return _to_journey_read(journey, exp)


def delete_saved_journey(db: Session, *, user: User, journey_id: UUID) -> None:
    """Remove/unsave an uncompleted saved/selected journey item and emit EXPERIENCE_UNSAVED."""
    bind_rls_context(db, user_id=user.id)
    journey = _get_owned_journey(db, user=user, journey_id=journey_id)
    if journey.status == JourneyStatus.COMPLETED.value:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Completed journeys cannot be deleted via remove-saved.",
        )

    record_learning_signal(
        db,
        user_id=user.id,
        experience_id=journey.experience_id,
        signal_type="EXPERIENCE_UNSAVED",
        dedup_key=f"journey:{journey.id}:EXPERIENCE_UNSAVED",
        signal_source="JOURNEY_LIFECYCLE",
        recommendation_id=journey.recommendation_id,
    )
    _log_analytics_event(
        db,
        user=user,
        event_type=DiscoveryEventType.EXPERIENCE_UNSAVED.value,
        experience_id=journey.experience_id,
        recommendation_id=journey.recommendation_id,
        dedup_key=f"journey:{journey.id}:unsaved",
        payload={"journey_id": str(journey.id)},
    )

    linked_visits = int(
        db.scalar(
            select(func.count(ExperienceVisit.id)).where(ExperienceVisit.journey_id == journey.id)
        )
        or 0
    )
    if linked_visits > 0:
        journey.is_archived = True
        journey.archived_at = _utcnow()
        _record_journey_transition(
            db, journey=journey, from_status=journey.status, to_status="ARCHIVED"
        )
    else:
        db.delete(journey)
    db.commit()


def plan_journey(
    db: Session, *, user: User, journey_id: UUID, payload: PlanJourneyRequest
) -> JourneyItemRead:
    bind_rls_context(db, user_id=user.id)
    journey = _get_owned_journey(db, user=user, journey_id=journey_id, lock=True)
    _validate_transition(journey.status, JourneyStatus.PLANNED.value)

    prev_status = journey.status
    is_reschedule = prev_status == JourneyStatus.PLANNED.value
    journey.status = JourneyStatus.PLANNED.value
    if payload.planned_for is not None:
        journey.planned_for = payload.planned_for
    if payload.planned_time is not None:
        journey.planned_time = payload.planned_time
    if payload.companion_mode is not None:
        journey.companion_mode = payload.companion_mode
    if payload.participant_count is not None:
        journey.participant_count = payload.participant_count
    if payload.transport_preference is not None:
        journey.transport_preference = payload.transport_preference
    if payload.reminder_preference is not None:
        journey.reminder_preference = payload.reminder_preference
    if payload.notes is not None:
        journey.notes = payload.notes

    _record_journey_transition(
        db,
        journey=journey,
        from_status=prev_status,
        to_status=JourneyStatus.PLANNED.value,
        reason="rescheduled" if is_reschedule else None,
    )
    sig_type = "EXPERIENCE_RESCHEDULED" if is_reschedule else "EXPERIENCE_PLANNED"
    sig_dedup = (
        f"journey:{journey.id}:RESCHEDULED:{_utcnow().isoformat()}"
        if is_reschedule
        else f"journey:{journey.id}:PLANNED"
    )
    record_learning_signal(
        db,
        user_id=user.id,
        experience_id=journey.experience_id,
        signal_type=sig_type,
        dedup_key=sig_dedup,
        signal_source="JOURNEY_LIFECYCLE",
        recommendation_id=journey.recommendation_id,
    )
    _log_analytics_event(
        db,
        user=user,
        event_type=(
            DiscoveryEventType.EXPERIENCE_RESCHEDULED.value
            if is_reschedule
            else DiscoveryEventType.EXPERIENCE_PLANNED.value
        ),
        experience_id=journey.experience_id,
        recommendation_id=journey.recommendation_id,
        payload={"journey_id": str(journey.id), "rescheduled": is_reschedule},
    )
    recalculate_user_affinities(db, user_id=user.id)
    from app.gamification.reward_engine import award_entitlement
    from app.gamification.reward_rules import XP_REWARD_AMOUNTS, plan_entitlement_key
    from app.models.enums import XPSourceType

    award_entitlement(
        db,
        user_id=user.id,
        entitlement_key=plan_entitlement_key(journey.experience_id),
        source_type=XPSourceType.EXPERIENCE_FIRST_PLANNED.value,
        xp_amount=XP_REWARD_AMOUNTS["EXPERIENCE_FIRST_PLANNED"],
        description=f"Planned experience: {journey.experience_title_snapshot or 'CRAYZ outing'}",
        reason_code="EXPERIENCE_FIRST_PLANNED",
        canonical_experience_id=journey.experience_id,
        source_id=journey.id,
    )
    db.commit()
    db.refresh(journey)
    exp_map = _load_experiences_map(db, {journey.experience_id})
    return _to_journey_read(journey, exp_map.get(journey.experience_id))


def start_journey(db: Session, *, user: User, journey_id: UUID) -> JourneyItemRead:
    bind_rls_context(db, user_id=user.id)
    journey = _get_owned_journey(db, user=user, journey_id=journey_id, lock=True)
    _validate_transition(journey.status, JourneyStatus.GOING.value)

    prev_status = journey.status
    journey.status = JourneyStatus.GOING.value
    journey.started_at = journey.started_at or _utcnow()
    _record_journey_transition(
        db, journey=journey, from_status=prev_status, to_status=JourneyStatus.GOING.value
    )
    record_learning_signal(
        db,
        user_id=user.id,
        experience_id=journey.experience_id,
        signal_type="EXPERIENCE_STARTED",
        dedup_key=f"journey:{journey.id}:GOING",
        signal_source="JOURNEY_LIFECYCLE",
        recommendation_id=journey.recommendation_id,
    )
    _log_analytics_event(
        db,
        user=user,
        event_type=DiscoveryEventType.EXPERIENCE_STARTED.value,
        experience_id=journey.experience_id,
        recommendation_id=journey.recommendation_id,
        dedup_key=f"journey:{journey.id}:started",
        payload={"journey_id": str(journey.id)},
    )
    recalculate_user_affinities(db, user_id=user.id)
    db.commit()
    db.refresh(journey)
    exp_map = _load_experiences_map(db, {journey.experience_id})
    return _to_journey_read(journey, exp_map.get(journey.experience_id))


def cancel_journey(
    db: Session, *, user: User, journey_id: UUID, payload: CancelJourneyRequest
) -> JourneyItemRead:
    bind_rls_context(db, user_id=user.id)
    journey = _get_owned_journey(db, user=user, journey_id=journey_id, lock=True)
    _validate_transition(journey.status, JourneyStatus.CANCELLED.value)

    prev_status = journey.status
    journey.status = JourneyStatus.CANCELLED.value
    journey.cancelled_at = _utcnow()
    _record_journey_transition(
        db,
        journey=journey,
        from_status=prev_status,
        to_status=JourneyStatus.CANCELLED.value,
        reason=payload.reason,
    )
    if payload.reason:
        journey.notes = (
            f"{journey.notes}\n[Cancelled: {payload.reason}]".strip()
            if journey.notes
            else f"[Cancelled: {payload.reason}]"
        )
    record_learning_signal(
        db,
        user_id=user.id,
        experience_id=journey.experience_id,
        signal_type="EXPERIENCE_CANCELLED",
        dedup_key=f"journey:{journey.id}:CANCELLED",
        signal_source="JOURNEY_LIFECYCLE",
        recommendation_id=journey.recommendation_id,
    )
    _log_analytics_event(
        db,
        user=user,
        event_type=DiscoveryEventType.EXPERIENCE_CANCELLED.value,
        experience_id=journey.experience_id,
        recommendation_id=journey.recommendation_id,
        dedup_key=f"journey:{journey.id}:cancelled",
        payload={"journey_id": str(journey.id)},
    )
    recalculate_user_affinities(db, user_id=user.id)
    db.commit()
    db.refresh(journey)
    exp_map = _load_experiences_map(db, {journey.experience_id})
    return _to_journey_read(journey, exp_map.get(journey.experience_id))


def complete_journey(
    db: Session,
    *,
    user: User,
    journey_id: UUID,
    payload: CompleteJourneyRequest,
    header_idempotency_key: str | None = None,
) -> ExperienceVisitRead:
    """Complete a journey item without awarding premature XP or stamps."""
    bind_rls_context(db, user_id=user.id)
    idem_key = payload.idempotency_key or header_idempotency_key

    if idem_key:
        existing_visit = db.scalar(
            select(ExperienceVisit).where(
                ExperienceVisit.user_id == user.id,
                ExperienceVisit.idempotency_key == idem_key,
            )
        )
        if existing_visit is not None:
            exp_map = _load_experiences_map(db, {existing_visit.experience_id})
            fb = db.scalar(
                select(Feedback).where(
                    Feedback.user_id == user.id, Feedback.visit_id == existing_visit.id
                )
            )
            return _to_visit_read(existing_visit, exp_map.get(existing_visit.experience_id), fb)

    journey = _get_owned_journey(db, user=user, journey_id=journey_id, lock=True)
    _validate_transition(journey.status, JourneyStatus.COMPLETED.value)

    visited_at = _validate_visited_at(payload.visited_at or _utcnow())
    journey.status = JourneyStatus.COMPLETED.value
    journey.completed_at = visited_at

    visit_num = _next_visit_number(db, user_id=user.id, experience_id=journey.experience_id)
    visit = ExperienceVisit(
        user_id=user.id,
        journey_id=journey.id,
        experience_id=journey.experience_id,
        recommendation_id=journey.recommendation_id,
        visit_number=visit_num,
        visited_at=visited_at,
        completion_source="USER_CONFIRMED",
        is_retrospective=False,
        completion_verification_status=CompletionVerificationStatus.NOT_SUBMITTED.value,
        actual_duration_minutes=payload.actual_duration_minutes,
        actual_cost_minor=payload.actual_cost_minor,
        companion_mode=payload.companion_mode or journey.companion_mode,
        notes=payload.notes,
        idempotency_key=idem_key,
    )
    db.add(visit)
    db.flush()

    sig_type = "EXPERIENCE_REPEATED" if visit_num > 1 else "EXPERIENCE_COMPLETED"
    record_learning_signal(
        db,
        user_id=user.id,
        experience_id=journey.experience_id,
        visit_id=visit.id,
        signal_type=sig_type,
        dedup_key=f"visit:{visit.id}:{sig_type}",
        signal_source="VISIT_COMPLETION",
        metadata={"visit_number": visit_num},
    )
    _log_analytics_event(
        db,
        user=user,
        event_type=DiscoveryEventType.EXPERIENCE_COMPLETED.value,
        experience_id=journey.experience_id,
        recommendation_id=visit.recommendation_id,
        payload={"visit_id": str(visit.id), "visit_number": visit_num},
    )
    recalculate_user_affinities(db, user_id=user.id)
    from app.growth.attribution import mark_attribution_stage

    mark_attribution_stage(db, user_id=user.id, stage="FIRST_EXPERIENCE_COMPLETED")
    db.commit()
    db.refresh(visit)

    exp_map = _load_experiences_map(db, {visit.experience_id})
    return _to_visit_read(visit, exp_map.get(visit.experience_id), None)


def create_retrospective_visit(
    db: Session,
    *,
    user: User,
    payload: RetrospectiveVisitRequest,
    header_idempotency_key: str | None = None,
) -> ExperienceVisitRead:
    """Log an already-completed experience directly into ExperienceVisit + Journey."""
    bind_rls_context(db, user_id=user.id)
    idem_key = payload.idempotency_key or header_idempotency_key
    if idem_key:
        existing_visit = db.scalar(
            select(ExperienceVisit).where(
                ExperienceVisit.user_id == user.id,
                ExperienceVisit.idempotency_key == idem_key,
            )
        )
        if existing_visit is not None:
            exp_map = _load_experiences_map(db, {existing_visit.experience_id})
            fb = db.scalar(
                select(Feedback).where(
                    Feedback.user_id == user.id, Feedback.visit_id == existing_visit.id
                )
            )
            return _to_visit_read(existing_visit, exp_map.get(existing_visit.experience_id), fb)

    exp = _load_verified_experience(db, payload.experience_id)
    visited_at = _validate_visited_at(payload.visited_at)

    journey = Journey(
        user_id=user.id,
        experience_id=exp.id,
        status=JourneyStatus.COMPLETED.value,
        experience_title_snapshot=exp.title,
        companion_mode=payload.companion_mode,
        completed_at=visited_at,
        notes=payload.notes,
    )
    db.add(journey)
    db.flush()

    visit_num = _next_visit_number(db, user_id=user.id, experience_id=exp.id)
    visit = ExperienceVisit(
        user_id=user.id,
        journey_id=journey.id,
        experience_id=exp.id,
        visit_number=visit_num,
        visited_at=visited_at,
        completion_source="RETROSPECTIVE_ENTRY",
        is_retrospective=True,
        completion_verification_status=CompletionVerificationStatus.NOT_SUBMITTED.value,
        actual_duration_minutes=payload.actual_duration_minutes,
        actual_cost_minor=payload.actual_cost_minor,
        companion_mode=payload.companion_mode,
        notes=payload.notes,
        idempotency_key=idem_key,
    )
    db.add(visit)
    db.flush()

    sig_type = "EXPERIENCE_REPEATED" if visit_num > 1 else "EXPERIENCE_COMPLETED"
    record_learning_signal(
        db,
        user_id=user.id,
        experience_id=exp.id,
        visit_id=visit.id,
        signal_type=sig_type,
        dedup_key=f"visit:{visit.id}:{sig_type}",
        signal_source="RETROSPECTIVE_COMPLETION",
        metadata={"visit_number": visit_num, "is_retrospective": True},
    )
    _log_analytics_event(
        db,
        user=user,
        event_type=DiscoveryEventType.RETROSPECTIVE_VISIT_RECORDED.value,
        experience_id=exp.id,
        dedup_key=f"visit:{visit.id}:retrospective",
        payload={"visit_id": str(visit.id), "is_retrospective": True},
    )
    recalculate_user_affinities(db, user_id=user.id)
    from app.growth.attribution import mark_attribution_stage

    mark_attribution_stage(db, user_id=user.id, stage="FIRST_EXPERIENCE_COMPLETED")
    db.commit()
    db.refresh(visit)
    return _to_visit_read(visit, exp, None)


def list_visits(db: Session, *, user: User) -> list[ExperienceVisitRead]:
    bind_rls_context(db, user_id=user.id)
    visits = db.scalars(
        select(ExperienceVisit)
        .where(ExperienceVisit.user_id == user.id)
        .order_by(ExperienceVisit.visited_at.desc())
    ).all()
    feedbacks = db.scalars(select(Feedback).where(Feedback.user_id == user.id)).all()
    fb_by_visit = {f.visit_id: f for f in feedbacks}
    exp_map = _load_experiences_map(db, {v.experience_id for v in visits})
    return [_to_visit_read(v, exp_map.get(v.experience_id), fb_by_visit.get(v.id)) for v in visits]


def get_visit_detail(db: Session, *, user: User, visit_id: UUID) -> ExperienceVisitRead:
    bind_rls_context(db, user_id=user.id)
    visit = _get_owned_visit(db, user=user, visit_id=visit_id)
    fb = db.scalar(
        select(Feedback).where(Feedback.user_id == user.id, Feedback.visit_id == visit.id)
    )
    exp_map = _load_experiences_map(db, {visit.experience_id})
    return _to_visit_read(visit, exp_map.get(visit.experience_id), fb)


def correct_visit(
    db: Session, *, user: User, visit_id: UUID, payload: CorrectVisitRequest
) -> ExperienceVisitRead:
    """Controlled visit correction with audit logging and affinity recalculation."""
    bind_rls_context(db, user_id=user.id)
    visit = _get_owned_visit(db, user=user, visit_id=visit_id)

    if payload.visited_at is not None:
        visit.visited_at = _validate_visited_at(payload.visited_at)
    if payload.actual_duration_minutes is not None:
        visit.actual_duration_minutes = payload.actual_duration_minutes
    if payload.actual_cost_minor is not None:
        visit.actual_cost_minor = payload.actual_cost_minor
    if payload.companion_mode is not None:
        visit.companion_mode = payload.companion_mode
    if payload.notes is not None:
        visit.notes = payload.notes

    visit.correction_reason = payload.correction_reason
    if payload.mark_cancelled:
        visit.is_corrected = True
        if visit.journey_id is not None:
            journey = db.scalar(
                select(Journey).where(Journey.id == visit.journey_id, Journey.user_id == user.id)
            )
            if journey is not None:
                journey.status = JourneyStatus.CANCELLED.value
                journey.cancelled_at = _utcnow()
        signals = db.scalars(
            select(UserExperienceSignal).where(
                UserExperienceSignal.user_id == user.id,
                UserExperienceSignal.visit_id == visit.id,
            )
        ).all()
        for sig in signals:
            sig.is_active_for_learning = False
        from app.passport.service import reassess_passport_after_visit_correction

        reassess_passport_after_visit_correction(
            db,
            user_id=user.id,
            visit_id=visit.id,
            reason=payload.correction_reason,
        )
        recalculate_user_affinities(db, user_id=user.id)
        from app.gamification.reward_engine import reverse_entitlement
        from app.gamification.reward_rules import feedback_entitlement_key

        reverse_entitlement(
            db,
            user_id=user.id,
            entitlement_key=feedback_entitlement_key(visit.id),
            reason_code="VISIT_CORRECTED",
            description="Reversed feedback XP after visit correction",
        )

    db.add(
        AuditEvent(
            actor_user_id=user.id,
            actor_type=AuditActorType.USER.value,
            event_type="VISIT_CORRECTED",
            target_entity="experience_visit",
            target_id=str(visit.id),
            metadata_json={
                "mark_cancelled": payload.mark_cancelled,
                "reason": payload.correction_reason,
            },
        )
    )
    _log_analytics_event(
        db,
        user=user,
        event_type=DiscoveryEventType.VISIT_CORRECTED.value,
        experience_id=visit.experience_id,
        recommendation_id=visit.recommendation_id,
        payload={"visit_id": str(visit.id)},
    )
    db.commit()
    db.refresh(visit)
    fb = db.scalar(
        select(Feedback).where(Feedback.user_id == user.id, Feedback.visit_id == visit.id)
    )
    exp_map = _load_experiences_map(db, {visit.experience_id})
    return _to_visit_read(visit, exp_map.get(visit.experience_id), fb)


def submit_or_update_feedback(
    db: Session,
    *,
    user: User,
    visit_id: UUID,
    payload: FeedbackSubmissionRequest,
) -> FeedbackRead:
    """Create or update lightweight feedback for a completed visit."""
    bind_rls_context(db, user_id=user.id)
    visit = _get_owned_visit(db, user=user, visit_id=visit_id)

    if not payload.skipped and payload.rating is None and payload.would_repeat_choice is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Provide a rating, repeat choice, or mark feedback as skipped.",
        )

    fb = db.scalar(
        select(Feedback).where(Feedback.user_id == user.id, Feedback.visit_id == visit.id)
    )
    would_repeat_bool = (
        True
        if payload.would_repeat_choice == "YES"
        else False
        if payload.would_repeat_choice == "NO"
        else None
    )
    if fb is None:
        fb = Feedback(
            user_id=user.id,
            visit_id=visit.id,
            experience_id=visit.experience_id,
        )
        db.add(fb)

    fb.rating = payload.rating if payload.rating is not None else 3
    fb.would_repeat_choice = payload.would_repeat_choice
    fb.would_repeat = would_repeat_bool
    fb.positive_characteristics = list(payload.positive_characteristics)
    fb.negative_characteristics = list(payload.negative_characteristics)
    fb.dissatisfaction_reason = payload.dissatisfaction_reason
    fb.comment = payload.comment
    fb.skipped = payload.skipped
    db.flush()

    # Deactivate prior feedback signals for this visit before recording latest feedback signal
    prior_fb_sigs = db.scalars(
        select(UserExperienceSignal).where(
            UserExperienceSignal.user_id == user.id,
            UserExperienceSignal.visit_id == visit.id,
            UserExperienceSignal.signal_type.in_({"FEEDBACK_SUBMITTED", "FEEDBACK_UPDATED"}),
        )
    ).all()
    for sig in prior_fb_sigs:
        sig.is_active_for_learning = False

    if not payload.skipped:
        sig_type = "FEEDBACK_UPDATED" if prior_fb_sigs else "FEEDBACK_SUBMITTED"

        record_learning_signal(
            db,
            user_id=user.id,
            experience_id=visit.experience_id,
            visit_id=visit.id,
            signal_type=sig_type,
            dedup_key=f"feedback:{visit.id}:{sig_type}:{datetime.now(UTC).timestamp():.6f}",
            signal_source="USER_FEEDBACK",
            metadata={
                "rating": payload.rating,
                "would_repeat_choice": payload.would_repeat_choice,
                "dissatisfaction_reason": payload.dissatisfaction_reason,
                "positive_characteristics": payload.positive_characteristics,
                "negative_characteristics": payload.negative_characteristics,
            },
        )
        _log_analytics_event(
            db,
            user=user,
            event_type=(
                DiscoveryEventType.FEEDBACK_UPDATED.value
                if prior_fb_sigs
                else DiscoveryEventType.FEEDBACK_SUBMITTED.value
            ),
            experience_id=visit.experience_id,
            recommendation_id=visit.recommendation_id,
            payload={"visit_id": str(visit.id), "feedback_id": str(fb.id)},
        )

    recalculate_user_affinities(db, user_id=user.id)
    if not payload.skipped:
        from app.gamification.reward_engine import award_entitlement
        from app.gamification.reward_rules import (
            MAX_FEEDBACK_REWARDS_PER_DAY,
            XP_REWARD_AMOUNTS,
            feedback_entitlement_key,
            local_calendar_date,
        )
        from app.models.enums import XPSourceType

        award_entitlement(
            db,
            user_id=user.id,
            entitlement_key=feedback_entitlement_key(visit.id),
            source_type=XPSourceType.ELIGIBLE_FEEDBACK_SUBMITTED.value,
            xp_amount=XP_REWARD_AMOUNTS["ELIGIBLE_FEEDBACK_SUBMITTED"],
            description="Submitted experience feedback",
            reason_code="ELIGIBLE_FEEDBACK_SUBMITTED",
            canonical_experience_id=visit.experience_id,
            source_id=fb.id,
            local_date=local_calendar_date(visit.visited_at),
            daily_cap=MAX_FEEDBACK_REWARDS_PER_DAY,
        )
    db.commit()
    db.refresh(fb)
    return _to_feedback_read(fb)  # type: ignore[return-value]


def submit_experience_review(
    db: Session,
    *,
    user: User,
    experience_id: UUID,
    payload: FeedbackSubmissionRequest,
) -> FeedbackRead:
    """Create or update a star rating & review after visiting or booking an experience."""
    bind_rls_context(db, user_id=user.id)
    latest_visit = db.scalar(
        select(ExperienceVisit)
        .where(
            ExperienceVisit.user_id == user.id,
            ExperienceVisit.experience_id == experience_id,
        )
        .order_by(ExperienceVisit.visited_at.desc())
    )
    if latest_visit is not None:
        return submit_or_update_feedback(
            db, user=user, visit_id=latest_visit.id, payload=payload
        )

    eligible_journey = db.scalar(
        select(Journey)
        .where(
            Journey.user_id == user.id,
            Journey.experience_id == experience_id,
            Journey.is_archived.is_(False),
        )
        .order_by(Journey.updated_at.desc())
    )
    has_booked_or_gone = eligible_journey is not None and (
        eligible_journey.status in {"GOING", "COMPLETED"}
        or eligible_journey.booking_status
        in {"BOOKING_LINK_OPENED", "USER_CONFIRMED", "PROVIDER_CONFIRMED"}
    )
    if not has_booked_or_gone:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Book or visit this experience first before leaving a star rating and review.",
        )
    if payload.rating is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Please select a star rating between 1 and 5.",
        )

    fb = db.scalar(
        select(Feedback)
        .where(
            Feedback.user_id == user.id,
            Feedback.experience_id == experience_id,
            Feedback.visit_id.is_(None),
        )
        .order_by(Feedback.created_at.desc())
    )
    would_repeat_bool = (
        True
        if payload.would_repeat_choice == "YES"
        else False
        if payload.would_repeat_choice == "NO"
        else None
    )
    if fb is None:
        fb = Feedback(
            user_id=user.id,
            experience_id=experience_id,
            visit_id=None,
        )
        db.add(fb)

    fb.rating = payload.rating
    fb.would_repeat_choice = payload.would_repeat_choice
    fb.would_repeat = would_repeat_bool
    fb.positive_characteristics = list(payload.positive_characteristics)
    fb.negative_characteristics = list(payload.negative_characteristics)
    fb.dissatisfaction_reason = payload.dissatisfaction_reason
    fb.comment = payload.comment
    fb.skipped = False
    db.flush()
    recalculate_user_affinities(db, user_id=user.id)
    db.commit()
    db.refresh(fb)
    return _to_feedback_read(fb)  # type: ignore[return-value]


def list_public_experience_reviews(
    db: Session,
    *,
    experience_id: UUID,
) -> dict[str, object]:
    """Return average star rating and saved user reviews for an experience."""
    bind_rls_context(db, auth_bootstrap=True)
    rows = db.execute(
        select(Feedback, User.display_name)
        .join(User, User.id == Feedback.user_id)
        .where(
            Feedback.experience_id == experience_id,
            Feedback.skipped.is_(False),
        )
        .order_by(Feedback.created_at.desc())
        .limit(20)
    ).all()
    items: list[dict[str, object]] = []
    ratings: list[int] = []
    for fb, display_name in rows:
        if fb.rating is not None:
            ratings.append(int(fb.rating))
        first_name = (display_name or "").strip().split()[0] if display_name else ""
        items.append(
            {
                "id": fb.id,
                "author_name": first_name or "CRAYZ Explorer",
                "rating": int(fb.rating or 5),
                "comment": fb.comment,
                "would_repeat_choice": fb.would_repeat_choice,
                "created_at": fb.created_at,
            }
        )
    avg = round(sum(ratings) / len(ratings), 1) if ratings else None
    return {
        "average_rating": avg,
        "review_count": len(items),
        "reviews": items,
    }


def get_experience_lifecycle(
    db: Session, *, user: User, experience_id: UUID
) -> ExperienceLifecycleResponse:
    """Return authoritative journey, booking, visit, verification, and stamp state."""
    bind_rls_context(db, user_id=user.id)
    exp = _load_verified_experience(db, experience_id)
    journeys = db.scalars(
        select(Journey)
        .where(
            Journey.user_id == user.id,
            Journey.experience_id == exp.id,
            Journey.is_archived.is_(False),
        )
        .order_by(Journey.updated_at.desc())
    ).all()
    active_j = next((j for j in journeys if j.status in ACTIVE_JOURNEY_STATUSES), None)
    cancelled_j = next((j for j in journeys if j.status == JourneyStatus.CANCELLED.value), None)

    visits = db.scalars(
        select(ExperienceVisit)
        .where(
            ExperienceVisit.user_id == user.id,
            ExperienceVisit.experience_id == exp.id,
            ExperienceVisit.is_corrected.is_(False),
        )
        .order_by(ExperienceVisit.visited_at.desc())
    ).all()
    latest_v = visits[0] if visits else None
    latest_fb = (
        db.scalar(select(Feedback).where(Feedback.visit_id == latest_v.id))
        if latest_v is not None
        else None
    )
    latest_verif = (
        db.scalar(
            select(CompletionVerificationRequest)
            .where(
                CompletionVerificationRequest.user_id == user.id,
                CompletionVerificationRequest.visit_id == latest_v.id,
            )
            .order_by(CompletionVerificationRequest.created_at.desc())
        )
        if latest_v is not None
        else None
    )
    stamp = db.scalar(
        select(PassportStamp).where(
            PassportStamp.user_id == user.id,
            PassportStamp.canonical_experience_id == exp.id,
        )
    )

    primary_action = "IM_GOING"
    if active_j is not None:
        if active_j.status in {JourneyStatus.SAVED.value, JourneyStatus.SELECTED.value}:
            primary_action = "PLAN_SAVED"
        elif active_j.status == JourneyStatus.PLANNED.value:
            primary_action = "START_EXPERIENCE"
        elif active_j.status == JourneyStatus.GOING.value:
            primary_action = "COMPLETE_EXPERIENCE"
    elif stamp is not None and stamp.status == "ACTIVE":
        primary_action = "VIEW_PASSPORT_STAMP"
    elif latest_v is not None:
        vs = latest_v.completion_verification_status
        if vs in {
            CompletionVerificationStatus.PENDING.value,
            CompletionVerificationStatus.NEEDS_INFORMATION.value,
        }:
            primary_action = "VIEW_VERIFICATION"
        elif vs == CompletionVerificationStatus.VERIFIED.value:
            primary_action = "VIEW_PASSPORT_STAMP"
        else:
            primary_action = "EARN_PASSPORT_STAMP"
    elif cancelled_j is not None:
        primary_action = "PLAN_AGAIN"

    return ExperienceLifecycleResponse(
        experience_id=exp.id,
        active_journey=_to_journey_read(active_j, exp) if active_j else None,
        latest_cancelled_journey=_to_journey_read(cancelled_j, exp) if cancelled_j else None,
        latest_visit=_to_visit_read(latest_v, exp, latest_fb) if latest_v else None,
        latest_verification_id=latest_verif.id if latest_verif else None,
        latest_verification_status=(
            latest_verif.status
            if latest_verif
            else (latest_v.completion_verification_status if latest_v else None)
        ),
        passport_stamp_id=stamp.id if stamp else None,
        passport_stamp_status=stamp.status if stamp else None,
        repeat_visit_count=len(visits),
        recommended_primary_action=primary_action,
    )


def plan_experience(db: Session, *, user: User, payload: PlanExperienceRequest) -> JourneyItemRead:
    """Create or update a PLANNED journey directly from an experience with idempotency."""
    bind_rls_context(db, user_id=user.id)
    exp = _load_verified_experience(db, payload.experience_id)

    if payload.idempotency_key:
        existing_idem = db.scalar(
            select(Journey).where(
                Journey.user_id == user.id,
                Journey.idempotency_key == payload.idempotency_key,
            )
        )
        if existing_idem is not None:
            return _to_journey_read(existing_idem, exp)

    existing_active = db.scalar(
        select(Journey)
        .where(
            Journey.user_id == user.id,
            Journey.experience_id == exp.id,
            Journey.is_archived.is_(False),
            Journey.status.in_(
                {
                    JourneyStatus.SAVED.value,
                    JourneyStatus.SELECTED.value,
                    JourneyStatus.PLANNED.value,
                }
            ),
        )
        .order_by(Journey.updated_at.desc())
        .with_for_update()
    )
    if existing_active is not None:
        if payload.idempotency_key and not existing_active.idempotency_key:
            existing_active.idempotency_key = payload.idempotency_key
        return plan_journey(db, user=user, journey_id=existing_active.id, payload=payload)

    validated_rec, validated_req = (
        _validate_recommendation_provenance(
            db,
            user=user,
            experience_id=exp.id,
            recommendation_id=payload.recommendation_id,
        )
        if payload.recommendation_id is not None
        else (None, None)
    )
    default_booking = (
        BookingStatus.NOT_APPLICABLE.value
        if exp.experience_type == "DIY"
        else BookingStatus.NOT_BOOKED.value
    )
    journey = Journey(
        user_id=user.id,
        experience_id=exp.id,
        status=JourneyStatus.SAVED.value,
        recommendation_id=validated_rec.id if validated_rec else None,
        recommendation_bucket=(
            validated_rec.bucket if validated_rec else payload.recommendation_bucket
        ),
        source_context=payload.source_context[:32],
        experience_title_snapshot=exp.title,
        idempotency_key=payload.idempotency_key,
        booking_status=default_booking,
        correlation_id=correlation_id_ctx.get(),
    )
    db.add(journey)
    db.flush()
    if validated_req is not None and validated_rec is not None:
        _log_analytics_event(
            db,
            user=user,
            event_type=DiscoveryEventType.RECOMMENDATION_SELECTED.value,
            experience_id=exp.id,
            recommendation_id=validated_rec.id,
            discovery_request_id=validated_req.id,
            dedup_key=f"rec_sel:{validated_rec.id}:{journey.id}",
            payload={"journey_id": str(journey.id)},
        )
    return plan_journey(db, user=user, journey_id=journey.id, payload=payload)


def start_experience(
    db: Session, *, user: User, payload: StartExperienceRequest
) -> JourneyItemRead:
    """Start an experience immediately ('I'm here now') without duplicate GOING rows."""
    bind_rls_context(db, user_id=user.id)
    exp = _load_verified_experience(db, payload.experience_id)

    active_going = db.scalar(
        select(Journey)
        .where(
            Journey.user_id == user.id,
            Journey.experience_id == exp.id,
            Journey.is_archived.is_(False),
            Journey.status == JourneyStatus.GOING.value,
        )
        .order_by(Journey.updated_at.desc())
    )
    if active_going is not None:
        return _to_journey_read(active_going, exp)

    existing = db.scalar(
        select(Journey)
        .where(
            Journey.user_id == user.id,
            Journey.experience_id == exp.id,
            Journey.is_archived.is_(False),
            Journey.status.in_(
                {
                    JourneyStatus.SAVED.value,
                    JourneyStatus.SELECTED.value,
                    JourneyStatus.PLANNED.value,
                }
            ),
        )
        .order_by(Journey.updated_at.desc())
        .with_for_update()
    )
    if existing is not None:
        return start_journey(db, user=user, journey_id=existing.id)

    validated_rec, _ = (
        _validate_recommendation_provenance(
            db,
            user=user,
            experience_id=exp.id,
            recommendation_id=payload.recommendation_id,
        )
        if payload.recommendation_id is not None
        else (None, None)
    )
    journey = Journey(
        user_id=user.id,
        experience_id=exp.id,
        status=JourneyStatus.PLANNED.value,
        recommendation_id=validated_rec.id if validated_rec else None,
        recommendation_bucket=(
            validated_rec.bucket if validated_rec else payload.recommendation_bucket
        ),
        source_context=payload.source_context[:32],
        experience_title_snapshot=exp.title,
        booking_status=(
            BookingStatus.NOT_APPLICABLE.value
            if exp.experience_type == "DIY"
            else BookingStatus.NOT_BOOKED.value
        ),
        correlation_id=correlation_id_ctx.get(),
    )
    db.add(journey)
    db.flush()
    return start_journey(db, user=user, journey_id=journey.id)


def record_booking_link_opened(
    db: Session, *, user: User, experience_id: UUID, payload: BookingLinkOpenedRequest
) -> JourneyItemRead:
    """Record external provider booking link handoff without marking booking confirmed."""
    bind_rls_context(db, user_id=user.id)
    exp = _load_verified_experience(db, experience_id)
    now = _utcnow()

    journey = db.scalar(
        select(Journey)
        .where(
            Journey.user_id == user.id,
            Journey.experience_id == exp.id,
            Journey.is_archived.is_(False),
            Journey.status.in_(ACTIVE_JOURNEY_STATUSES),
        )
        .order_by(Journey.updated_at.desc())
        .with_for_update()
    )
    if journey is None:
        validated_rec, _ = (
            _validate_recommendation_provenance(
                db, user=user, experience_id=exp.id, recommendation_id=payload.recommendation_id
            )
            if payload.recommendation_id is not None
            else (None, None)
        )
        journey = Journey(
            user_id=user.id,
            experience_id=exp.id,
            status=JourneyStatus.SAVED.value,
            recommendation_id=validated_rec.id if validated_rec else None,
            recommendation_bucket=validated_rec.bucket if validated_rec else None,
            source_context=payload.source_context[:32],
            experience_title_snapshot=exp.title,
            booking_status=BookingStatus.BOOKING_LINK_OPENED.value,
            booking_link_opened_at=now,
            booking_provider_name=exp.provider.name if exp.provider else None,
            correlation_id=correlation_id_ctx.get(),
        )
        db.add(journey)
        db.flush()
    else:
        journey.booking_link_opened_at = now
        if journey.booking_status in {
            BookingStatus.NOT_BOOKED.value,
            BookingStatus.NOT_APPLICABLE.value,
            BookingStatus.CANCELLED.value,
        }:
            journey.booking_status = BookingStatus.BOOKING_LINK_OPENED.value
        if not journey.booking_provider_name and exp.provider:
            journey.booking_provider_name = exp.provider.name

    _log_analytics_event(
        db,
        user=user,
        event_type=DiscoveryEventType.EXTERNAL_PROVIDER_LINK_OPENED.value,
        experience_id=exp.id,
        recommendation_id=journey.recommendation_id,
        payload={"journey_id": str(journey.id)},
    )
    db.commit()
    db.refresh(journey)
    return _to_journey_read(journey, exp)


def record_user_booking(
    db: Session, *, user: User, payload: RecordBookingRequest
) -> JourneyItemRead:
    """Record a user-confirmed external booking (never marks PROVIDER_CONFIRMED)."""
    bind_rls_context(db, user_id=user.id)
    exp = _load_verified_experience(db, payload.experience_id)
    now = _utcnow()

    if payload.idempotency_key:
        existing_idem = db.scalar(
            select(Journey).where(
                Journey.user_id == user.id,
                Journey.idempotency_key == payload.idempotency_key,
            )
        )
        if existing_idem is not None:
            return _to_journey_read(existing_idem, exp)

    journey: Journey | None = None
    if payload.journey_id is not None:
        journey = _get_owned_journey(db, user=user, journey_id=payload.journey_id, lock=True)
    else:
        journey = db.scalar(
            select(Journey)
            .where(
                Journey.user_id == user.id,
                Journey.experience_id == exp.id,
                Journey.is_archived.is_(False),
                Journey.status.in_(
                    {
                        JourneyStatus.SAVED.value,
                        JourneyStatus.SELECTED.value,
                        JourneyStatus.PLANNED.value,
                    }
                ),
            )
            .order_by(Journey.updated_at.desc())
            .with_for_update()
        )

    if journey is None:
        validated_rec, _ = (
            _validate_recommendation_provenance(
                db, user=user, experience_id=exp.id, recommendation_id=payload.recommendation_id
            )
            if payload.recommendation_id is not None
            else (None, None)
        )
        journey = Journey(
            user_id=user.id,
            experience_id=exp.id,
            status=JourneyStatus.PLANNED.value,
            recommendation_id=validated_rec.id if validated_rec else None,
            recommendation_bucket=(
                validated_rec.bucket if validated_rec else payload.recommendation_bucket
            ),
            source_context=payload.source_context[:32],
            experience_title_snapshot=exp.title,
            idempotency_key=payload.idempotency_key,
            correlation_id=correlation_id_ctx.get(),
        )
        db.add(journey)
        db.flush()
        prev_status = None
    else:
        prev_status = journey.status
        if journey.status in {JourneyStatus.SAVED.value, JourneyStatus.SELECTED.value}:
            journey.status = JourneyStatus.PLANNED.value
        if payload.idempotency_key and not journey.idempotency_key:
            journey.idempotency_key = payload.idempotency_key

    if payload.planned_for is not None:
        journey.planned_for = payload.planned_for
    if payload.planned_time is not None:
        journey.planned_time = payload.planned_time
    if payload.participant_count is not None:
        journey.participant_count = payload.participant_count
        journey.booking_participant_count = payload.participant_count
    journey.booking_status = BookingStatus.USER_CONFIRMED.value
    journey.booking_confirmed_at = now
    journey.booking_provider_name = payload.provider_name or (
        exp.provider.name if exp.provider else None
    )
    journey.booking_reference = payload.booking_reference
    journey.booking_amount_minor = payload.amount_minor
    journey.booking_notes = payload.notes
    journey.booking_cancelled_at = None

    _record_journey_transition(
        db,
        journey=journey,
        from_status=prev_status,
        to_status=journey.status,
        reason="booking_user_confirmed",
    )
    _log_analytics_event(
        db,
        user=user,
        event_type=DiscoveryEventType.EXPERIENCE_PLANNED.value,
        experience_id=exp.id,
        recommendation_id=journey.recommendation_id,
        payload={"journey_id": str(journey.id), "booking_action": "USER_CONFIRMED"},
    )
    db.commit()
    db.refresh(journey)
    return _to_journey_read(journey, exp)


def cancel_booking(db: Session, *, user: User, journey_id: UUID) -> JourneyItemRead:
    """Mark a user-recorded booking as cancelled without deleting the journey history."""
    bind_rls_context(db, user_id=user.id)
    journey = _get_owned_journey(db, user=user, journey_id=journey_id, lock=True)
    journey.booking_status = BookingStatus.CANCELLED.value
    journey.booking_cancelled_at = _utcnow()
    _log_analytics_event(
        db,
        user=user,
        event_type=DiscoveryEventType.EXPERIENCE_CANCELLED.value,
        experience_id=journey.experience_id,
        recommendation_id=journey.recommendation_id,
        payload={"journey_id": str(journey.id), "booking_action": "CANCELLED"},
    )
    db.commit()
    db.refresh(journey)
    exp_map = _load_experiences_map(db, {journey.experience_id})
    return _to_journey_read(journey, exp_map.get(journey.experience_id))


def repeat_experience(
    db: Session, *, user: User, payload: PlanExperienceRequest
) -> JourneyItemRead:
    """Create a fresh PLANNED journey for a repeat visit while keeping existing stamps."""
    bind_rls_context(db, user_id=user.id)
    return plan_experience(db, user=user, payload=payload)
