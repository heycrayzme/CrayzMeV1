"""Onboarding service: config, guest preview, progress persistence, completion & analytics."""

from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.service import get_or_create_preferences
from app.core.database import bind_rls_context
from app.core.exceptions import AppError
from app.core.logging import correlation_id_ctx
from app.gamification.service import (
    award_onboarding_completion_rewards,
    get_gamification_summary,
)
from app.gamification.xp_rules import ONBOARDING_XP_AMOUNT
from app.models.catalogue import Category
from app.models.discovery import UserInterestAffinity
from app.models.enums import AuditActorType, OnboardingStatus
from app.models.governance import AuditEvent
from app.models.users import User, UserPreference
from app.onboarding.completeness import CompletenessResult, calculate_profile_completeness
from app.onboarding.personality import (
    PersonalityClassification,
    PersonalityInput,
    classify_crayz_personality,
)
from app.onboarding.personality_rules import PERSONALITY_BY_ID, PERSONALITY_DEFINITIONS
from app.onboarding.schemas import (
    CompletenessPublic,
    DisplayPersonalityUpdate,
    OnboardingCompleteRequest,
    OnboardingCompleteResponse,
    OnboardingConfigResponse,
    OnboardingPreferencePayload,
    OnboardingProgressRequest,
    OnboardingStateResponse,
    OptionItem,
    PersonalityDefinitionPublic,
    PersonalityPreviewResponse,
    PersonalityResultPublic,
)

ONBOARDING_VERSION = "v1"


def _record_analytics_audit(
    db: Session,
    *,
    event_type: str,
    user_id=None,
    step: int | None = None,
    metadata: dict[str, object] | None = None,
) -> None:
    payload: dict[str, object] = {
        "onboarding_version": ONBOARDING_VERSION,
        **(metadata or {}),
    }
    if step is not None:
        payload["step"] = step
    db.add(
        AuditEvent(
            actor_user_id=user_id,
            actor_type=AuditActorType.USER.value if user_id else AuditActorType.SYSTEM.value,
            event_type=event_type,
            target_entity="onboarding",
            target_id=str(user_id) if user_id else None,
            correlation_id=correlation_id_ctx.get(),
            metadata_json=payload,
        )
    )


def get_onboarding_config(db: Session) -> OnboardingConfigResponse:
    """Return public onboarding configuration, taxonomy, and personality definitions."""
    categories = db.scalars(
        select(Category)
        .where(Category.is_active.is_(True))
        .order_by(Category.display_order.asc(), Category.name.asc())
    ).all()

    interest_options = [
        OptionItem(id=cat.slug, label=cat.name, description=cat.description) for cat in categories
    ]

    return OnboardingConfigResponse(
        onboarding_version=ONBOARDING_VERSION,
        total_steps=5,
        supported_steps=[
            OptionItem(id="1", label="What makes you feel alive?"),
            OptionItem(id="2", label="Who do you explore with?"),
            OptionItem(id="3", label="What's your ideal escape?"),
            OptionItem(id="4", label="How do you get around?"),
            OptionItem(id="5", label="How CRAYZ are you?"),
        ],
        interest_options=interest_options,
        companion_options=[
            OptionItem(id="SOLO", label="Just me"),
            OptionItem(id="PARTNER", label="My partner"),
            OptionItem(id="FAMILY", label="Family"),
            OptionItem(id="FRIENDS", label="Friends"),
            OptionItem(id="NEW_PEOPLE", label="New people"),
            OptionItem(id="FLEXIBLE", label="Anyone — I am flexible"),
        ],
        social_preference_options=[
            OptionItem(id="PEACEFUL_PLACES", label="Prefer peaceful places"),
            OptionItem(id="SMALL_GROUPS", label="Prefer small groups"),
            OptionItem(id="MEET_NEW_PEOPLE", label="Enjoy meeting new people"),
            OptionItem(id="COMFORTABLE_WITH_CROWDS", label="Comfortable with crowds"),
        ],
        time_options=[
            OptionItem(id="45", label="Under 1 hour"),
            OptionItem(id="90", label="1–2 hours"),
            OptionItem(id="180", label="2–4 hours"),
            OptionItem(id="300", label="Half day"),
            OptionItem(id="480", label="Full day"),
            OptionItem(id="1440", label="Weekend"),
            OptionItem(id="FLEXIBLE", label="Flexible"),
        ],
        budget_options=[
            OptionItem(id="0:0", label="Free experiences"),
            OptionItem(id="0:25000", label="Under ₹250"),
            OptionItem(id="25000:50000", label="₹250–₹500"),
            OptionItem(id="50000:100000", label="₹500–₹1,000"),
            OptionItem(id="100000:250000", label="₹1,000–₹2,500"),
            OptionItem(id="250000:500000", label="₹2,500–₹5,000"),
            OptionItem(id="500000:1000000", label="Above ₹5,000"),
            OptionItem(id="FLEXIBLE", label="Flexible"),
        ],
        locality_suggestions=[
            "Whitefield",
            "Indiranagar",
            "Koramangala",
            "Electronic City",
            "Jayanagar",
            "HSR Layout",
            "Yelahanka",
            "Hebbal",
        ],
        transport_options=[
            OptionItem(id="CAR", label="Car"),
            OptionItem(id="MOTORCYCLE", label="Motorcycle"),
            OptionItem(id="PUBLIC_TRANSPORT", label="Public transport"),
            OptionItem(id="WALKING", label="Walking"),
            OptionItem(id="CYCLING", label="Cycling"),
            OptionItem(id="TAXI_CAB", label="Taxi or cab"),
            OptionItem(id="FLEXIBLE", label="Flexible"),
        ],
        travel_radius_options=[
            OptionItem(id="10", label="Nearby experiences"),
            OptionItem(id="25", label="Up to 25 km"),
            OptionItem(id="50", label="Up to 50 km"),
            OptionItem(id="100", label="Up to 100 km"),
            OptionItem(id="150", label="Up to 150 km"),
            OptionItem(id="FLEXIBLE", label="Flexible"),
        ],
        novelty_options=[
            OptionItem(
                id="FAMILIAR",
                label="My Comfort Zone",
                description="I enjoy familiar experiences and things I already love.",
            ),
            OptionItem(
                id="BALANCED",
                label="A Little Adventurous",
                description="I like discovering new things related to my interests.",
            ),
            OptionItem(
                id="ADVENTUROUS",
                label="Surprise Me",
                description="I am open to unexpected experiences within my practical limits.",
            ),
        ],
        difficulty_options=[
            OptionItem(id="EASY", label="Relaxed / Easy"),
            OptionItem(id="MODERATE", label="Moderate"),
            OptionItem(id="CHALLENGING", label="Challenging"),
        ],
        experience_format_options=[
            OptionItem(id="DIY", label="Explore independently — DIY"),
            OptionItem(id="HOSTED", label="Guided or hosted experiences"),
            OptionItem(id="BOTH", label="Both"),
        ],
        accessibility_options=[
            OptionItem(id="STEP_FREE", label="Step-free access"),
            OptionItem(id="LIMITED_WALKING", label="Limited walking"),
            OptionItem(id="PREFER_NOT_TO_SPECIFY", label="Prefer not to specify"),
        ],
        personalities=[
            PersonalityDefinitionPublic(
                id=p.id,
                display_name=p.display_name,
                short_description=p.short_description,
                template_description=p.template_description,
                icon_name=p.icon_name,
                visual_theme=p.visual_theme,
                suggested_categories=list(p.suggested_categories),
            )
            for p in PERSONALITY_DEFINITIONS
        ],
    )


def _validate_interest_slugs(db: Session, slugs: list[str]) -> None:
    if not slugs:
        return
    active = set(
        db.scalars(
            select(Category.slug).where(Category.slug.in_(slugs), Category.is_active.is_(True))
        ).all()
    )
    unknown = [slug for slug in slugs if slug not in active]
    if unknown:
        raise AppError(
            message=f"Unknown or inactive interest categories: {', '.join(unknown)}.",
            code="invalid_categories",
            status_code=422,
        )


def _to_personality_public(result: PersonalityClassification) -> PersonalityResultPublic:
    return PersonalityResultPublic(
        primary_id=result.primary_id,
        primary_name=result.primary_name,
        secondary_id=result.secondary_id,
        secondary_name=result.secondary_name,
        short_description=result.short_description,
        template_description=result.template_description,
        icon_name=result.icon_name,
        visual_theme=result.visual_theme,
        suggested_categories=list(result.suggested_categories),
        reason_codes=list(result.reason_codes),
        rule_version=result.rule_version,
    )


def _to_completeness_public(result: CompletenessResult) -> CompletenessPublic:
    return CompletenessPublic(
        percentage=result.percentage,
        completed_dimensions=list(result.completed_dimensions),
        missing_dimensions=list(result.missing_dimensions),
        suggested_next_action=result.suggested_next_action,
    )


def _classify_from_payload(payload: OnboardingPreferencePayload) -> PersonalityClassification:
    return classify_crayz_personality(
        PersonalityInput(
            interests=tuple(payload.preferred_categories),
            open_to_anything=payload.open_to_anything,
            difficulty=payload.preferred_difficulty,
            experience_format=payload.preferred_experience_format,
            exploration_preference=payload.exploration_preference,
            companions=tuple(payload.preferred_companion_modes),
            social_preferences=tuple(payload.social_preferences),
        )
    )


def _completeness_from_payload(payload: OnboardingPreferencePayload) -> CompletenessResult:
    skipped = list(payload.skipped_sections)
    if payload.time_flexible and "time_budget_flexible" not in skipped:
        skipped.append("time_budget_flexible")
    return calculate_profile_completeness(
        interests=payload.preferred_categories,
        open_to_anything=payload.open_to_anything,
        companions=payload.preferred_companion_modes,
        preferred_duration_minutes=payload.preferred_duration_minutes,
        budget_min_minor=payload.budget_min_minor,
        budget_max_minor=payload.budget_max_minor,
        budget_scope=payload.budget_scope,
        starting_city=payload.preferred_city,
        transport=payload.preferred_transport,
        exploration_preference=payload.exploration_preference,
        experience_format=payload.preferred_experience_format,
        skipped_sections=skipped,
    )


def preview_guest_personality(
    db: Session, payload: OnboardingPreferencePayload
) -> PersonalityPreviewResponse:
    """Stateless guest personality & completeness preview (creates zero accounts or XP)."""
    _validate_interest_slugs(db, payload.preferred_categories)
    personality = _classify_from_payload(payload)
    completeness = _completeness_from_payload(payload)
    return PersonalityPreviewResponse(
        personality=_to_personality_public(personality),
        completeness=_to_completeness_public(completeness),
    )


def _apply_preferences(
    pref: UserPreference,
    user: User,
    payload: OnboardingPreferencePayload,
    *,
    replace: bool,
) -> None:
    if replace or payload.preferred_categories:
        pref.preferred_categories = payload.preferred_categories
    pref.open_to_anything = (
        payload.open_to_anything or pref.open_to_anything
        if not replace
        else payload.open_to_anything
    )
    if replace or payload.preferred_companion_modes:
        pref.preferred_companion_modes = payload.preferred_companion_modes
    if replace or payload.social_preferences:
        pref.social_preferences = payload.social_preferences
    if replace or payload.preferred_duration_minutes is not None:
        pref.preferred_duration_minutes = payload.preferred_duration_minutes
    if replace or payload.budget_min_minor is not None or payload.budget_max_minor is not None:
        pref.budget_min_minor = payload.budget_min_minor
        pref.budget_max_minor = payload.budget_max_minor
    if replace or payload.budget_scope is not None:
        pref.budget_scope = payload.budget_scope
    if payload.preferred_city:
        pref.preferred_city = payload.preferred_city
        user.home_city = payload.preferred_city
    if replace or payload.preferred_locality is not None:
        pref.preferred_locality = payload.preferred_locality
        user.locality = payload.preferred_locality
    if replace or payload.preferred_transport:
        pref.preferred_transport = payload.preferred_transport
    if replace or payload.travel_radius_km is not None:
        pref.travel_radius_km = payload.travel_radius_km
    if replace or payload.exploration_preference is not None:
        pref.exploration_preference = payload.exploration_preference
    if replace or payload.preferred_difficulty is not None:
        pref.preferred_difficulty = payload.preferred_difficulty
    if replace or payload.preferred_experience_format is not None:
        pref.preferred_experience_format = payload.preferred_experience_format
    if replace or payload.accessibility_needs:
        pref.accessibility_needs = dict(payload.accessibility_needs)
    if replace or payload.adaptive_answers:
        pref.adaptive_answers = dict(payload.adaptive_answers)
    pref.preference_source = "EXPLICIT"


def _build_state_response(db: Session, user: User) -> OnboardingStateResponse:
    pref = get_or_create_preferences(db, user)
    completeness = calculate_profile_completeness(
        interests=pref.preferred_categories,
        open_to_anything=pref.open_to_anything,
        companions=pref.preferred_companion_modes,
        preferred_duration_minutes=pref.preferred_duration_minutes,
        budget_min_minor=pref.budget_min_minor,
        budget_max_minor=pref.budget_max_minor,
        budget_scope=pref.budget_scope,
        starting_city=pref.preferred_city,
        transport=pref.preferred_transport,
        exploration_preference=pref.exploration_preference,
        experience_format=pref.preferred_experience_format,
        skipped_sections=user.onboarding_skipped_sections,
    )

    personality: PersonalityResultPublic | None = None
    if user.crayz_personality_type and user.crayz_personality_type in PERSONALITY_BY_ID:
        stored = user.personality_result_json or {}
        defn = PERSONALITY_BY_ID[user.crayz_personality_type]
        sec_id = user.secondary_personality_type
        sec_defn = PERSONALITY_BY_ID.get(sec_id) if sec_id else None
        personality = PersonalityResultPublic(
            primary_id=defn.id,
            primary_name=defn.display_name,
            secondary_id=sec_defn.id if sec_defn else None,
            secondary_name=sec_defn.display_name if sec_defn else None,
            short_description=defn.short_description,
            template_description=defn.template_description,
            icon_name=defn.icon_name,
            visual_theme=defn.visual_theme,
            suggested_categories=list(defn.suggested_categories),
            reason_codes=list(stored.get("reason_codes", []))
            if isinstance(stored.get("reason_codes"), list)
            else [],
            rule_version=user.personality_rule_version or "v1",
        )

    ready = (
        (len(pref.preferred_categories) > 0 or pref.open_to_anything)
        and len(pref.preferred_companion_modes) > 0
        and (
            pref.preferred_duration_minutes is not None
            or "time_budget_flexible" in (user.onboarding_skipped_sections or [])
        )
    ) or user.onboarding_status == OnboardingStatus.COMPLETED.value

    return OnboardingStateResponse(
        onboarding_status=user.onboarding_status,
        onboarding_version=user.onboarding_version,
        current_step=user.onboarding_last_step,
        state_version=user.onboarding_state_version,
        completed_sections=list(completeness.completed_dimensions),
        missing_core_fields=list(completeness.missing_dimensions),
        skipped_sections=list(user.onboarding_skipped_sections or []),
        completeness=_to_completeness_public(completeness),
        personality=personality,
        preferred_display_personality=user.preferred_display_personality,
        ready_for_recommendations=ready,
        started_at=user.onboarding_started_at,
        completed_at=user.onboarding_completed_at,
    )


def get_user_onboarding_state(db: Session, user: User) -> OnboardingStateResponse:
    return _build_state_response(db, user)


def save_onboarding_progress(
    db: Session, *, user: User, request: OnboardingProgressRequest
) -> OnboardingStateResponse:
    """Persist confirmed step progress with optimistic concurrency check."""
    _validate_interest_slugs(db, request.preferences.preferred_categories)
    if (
        request.expected_state_version is not None
        and request.expected_state_version != user.onboarding_state_version
    ):
        raise AppError(
            message="Onboarding state has changed in another session. Please refresh.",
            code="stale_onboarding_state",
            status_code=409,
        )

    pref = get_or_create_preferences(db, user)
    now = datetime.now(UTC)
    if user.onboarding_started_at is None:
        user.onboarding_started_at = now
        _record_analytics_audit(db, event_type="onboarding_started", user_id=user.id, step=1)

    _apply_preferences(pref, user, request.preferences, replace=False)

    if user.onboarding_status == OnboardingStatus.NOT_STARTED.value:
        user.onboarding_status = OnboardingStatus.IN_PROGRESS.value
    user.onboarding_last_step = max(user.onboarding_last_step, request.current_step)
    skipped = list(request.preferences.skipped_sections)
    if request.preferences.time_flexible and "time_budget_flexible" not in skipped:
        skipped.append("time_budget_flexible")
    user.onboarding_skipped_sections = skipped
    user.onboarding_state_version += 1

    _record_analytics_audit(
        db,
        event_type="onboarding_step_completed",
        user_id=user.id,
        step=request.current_step,
    )
    db.commit()
    bind_rls_context(db, user_id=user.id)
    db.refresh(user)
    return _build_state_response(db, user)


def complete_user_onboarding(
    db: Session, *, user: User, request: OnboardingCompleteRequest
) -> OnboardingCompleteResponse:
    """Transactionally complete onboarding, classify personality, and award initial rewards."""
    bind_rls_context(db, user_id=user.id)
    _validate_interest_slugs(db, request.preferences.preferred_categories)
    if (
        request.expected_state_version is not None
        and request.expected_state_version != user.onboarding_state_version
    ):
        raise AppError(
            message="Onboarding state has changed in another session. Please refresh.",
            code="stale_onboarding_state",
            status_code=409,
        )

    payload = request.preferences
    if not payload.preferred_categories and not payload.open_to_anything:
        raise AppError(
            message=(
                "Select at least one interest or choose 'Open to anything' to complete onboarding."
            ),
            code="onboarding_minimum_requirements_missing",
            status_code=422,
        )

    pref = get_or_create_preferences(db, user)
    now = datetime.now(UTC)
    if user.onboarding_started_at is None:
        user.onboarding_started_at = now

    _apply_preferences(pref, user, payload, replace=request.replace_existing)
    skipped = list(payload.skipped_sections)
    if payload.time_flexible and "time_budget_flexible" not in skipped:
        skipped.append("time_budget_flexible")
    user.onboarding_skipped_sections = skipped

    classification = classify_crayz_personality(
        PersonalityInput(
            interests=tuple(pref.preferred_categories),
            open_to_anything=pref.open_to_anything,
            difficulty=pref.preferred_difficulty,
            experience_format=pref.preferred_experience_format,
            exploration_preference=pref.exploration_preference,
            companions=tuple(pref.preferred_companion_modes),
            social_preferences=tuple(pref.social_preferences),
        )
    )

    user.crayz_personality_type = classification.primary_id
    user.secondary_personality_type = classification.secondary_id
    user.personality_rule_version = classification.rule_version
    user.personality_result_json = {
        "reason_codes": list(classification.reason_codes),
        "affinity_scores": classification.affinity_scores,
    }
    user.onboarding_status = OnboardingStatus.COMPLETED.value
    user.onboarding_last_step = 5
    if user.onboarding_completed_at is None:
        user.onboarding_completed_at = now
    user.onboarding_state_version += 1

    xp_awarded_now, achievement_unlocked_now = award_onboarding_completion_rewards(db, user.id)

    top_interest = (payload.adaptive_answers or {}).get("top_interest")
    for cat_slug in dict.fromkeys(payload.preferred_categories):
        score = Decimal("0.8500") if cat_slug == top_interest else Decimal("0.7000")
        aff = db.scalar(
            select(UserInterestAffinity).where(
                UserInterestAffinity.user_id == user.id,
                UserInterestAffinity.category_slug == cat_slug,
            )
        )
        if aff is None:
            db.add(
                UserInterestAffinity(
                    user_id=user.id,
                    category_slug=cat_slug,
                    affinity_score=score,
                    source="ONBOARDING",
                    sample_count=1,
                )
            )
        else:
            aff.affinity_score = score
            aff.source = "ONBOARDING"

    _record_analytics_audit(
        db,
        event_type="onboarding_completed",
        user_id=user.id,
        step=5,
        metadata={
            "primary_personality": classification.primary_id,
            "xp_awarded": ONBOARDING_XP_AMOUNT if xp_awarded_now else 0,
            "achievement_unlocked": achievement_unlocked_now,
        },
    )
    from app.growth.attribution import mark_attribution_stage
    from app.growth.campaign_service import try_award_founding_explorer

    mark_attribution_stage(db, user_id=user.id, stage="ONBOARDING_COMPLETED")
    try_award_founding_explorer(db, user=user)
    db.commit()
    bind_rls_context(db, user_id=user.id)
    db.refresh(user)

    state = _build_state_response(db, user)
    gamification = get_gamification_summary(db, user.id)
    assert state.personality is not None
    return OnboardingCompleteResponse(
        state=state,
        personality=state.personality,
        completeness=state.completeness,
        gamification=gamification,
        xp_awarded_now=ONBOARDING_XP_AMOUNT if xp_awarded_now else 0,
        achievement_unlocked_now=achievement_unlocked_now,
    )


def recalculate_user_personality(db: Session, *, user: User) -> OnboardingStateResponse:
    """Recalculate personality from saved preferences without awarding duplicate XP."""
    pref = get_or_create_preferences(db, user)
    classification = classify_crayz_personality(
        PersonalityInput(
            interests=tuple(pref.preferred_categories),
            open_to_anything=pref.open_to_anything,
            difficulty=pref.preferred_difficulty,
            experience_format=pref.preferred_experience_format,
            exploration_preference=pref.exploration_preference,
            companions=tuple(pref.preferred_companion_modes),
            social_preferences=tuple(pref.social_preferences),
        )
    )
    user.crayz_personality_type = classification.primary_id
    user.secondary_personality_type = classification.secondary_id
    user.personality_rule_version = classification.rule_version
    user.personality_result_json = {
        "reason_codes": list(classification.reason_codes),
        "affinity_scores": classification.affinity_scores,
    }
    _record_analytics_audit(
        db,
        event_type="personality_recalculated",
        user_id=user.id,
        metadata={"primary_personality": classification.primary_id},
    )
    db.commit()
    bind_rls_context(db, user_id=user.id)
    db.refresh(user)
    return _build_state_response(db, user)


def update_display_personality(
    db: Session, *, user: User, payload: DisplayPersonalityUpdate
) -> OnboardingStateResponse:
    """Allow the user to choose a preferred display personality without altering calculated one."""
    if (
        payload.preferred_display_personality is not None
        and payload.preferred_display_personality not in PERSONALITY_BY_ID
    ):
        raise AppError(
            message="Unknown personality identifier.",
            code="invalid_personality",
            status_code=422,
        )
    user.preferred_display_personality = payload.preferred_display_personality
    db.commit()
    bind_rls_context(db, user_id=user.id)
    db.refresh(user)
    return _build_state_response(db, user)
