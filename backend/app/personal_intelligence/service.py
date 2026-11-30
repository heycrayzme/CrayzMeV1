"""Personal Experience Intelligence service: summary, user controls, and reset."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session, selectinload

from app.analytics.events import emit_analytics_event
from app.core.database import bind_rls_context
from app.models.catalogue import Category, Experience, ExperienceCategory
from app.models.discovery import UserExperienceSignal, UserInterestAffinity
from app.models.enums import DiscoveryEventType
from app.models.journeys import ExperienceVisit
from app.models.users import User, UserPreference
from app.onboarding.personality_rules import PERSONALITY_DEFINITIONS
from app.personal_intelligence.affinity import recalculate_user_affinities
from app.personal_intelligence.learning_rules import LEARNING_RULE_VERSION
from app.personal_intelligence.schemas import (
    LearnedInterestItem,
    PersonalIntelligencePreferencesPatch,
    PersonalIntelligenceResponse,
)
from app.personal_intelligence.signals import record_learning_signal


def get_personal_intelligence_summary(db: Session, *, user: User) -> PersonalIntelligenceResponse:
    """Return private 'Your CRAYZ is evolving' summary and controls."""
    bind_rls_context(db, user_id=user.id)
    pref = db.scalar(select(UserPreference).where(UserPreference.user_id == user.id))
    onboarding_cats = list(pref.preferred_categories) if pref else []

    affinities = db.scalars(
        select(UserInterestAffinity)
        .where(UserInterestAffinity.user_id == user.id)
        .order_by(UserInterestAffinity.affinity_score.desc())
    ).all()
    cat_names = {c.slug: c.name for c in db.scalars(select(Category)).all()}

    visits = db.scalars(select(ExperienceVisit).where(ExperienceVisit.user_id == user.id)).all()
    exp_ids = {v.experience_id for v in visits}
    explored_cats: list[str] = []
    if exp_ids:
        exps = db.scalars(
            select(Experience)
            .options(selectinload(Experience.category_links))
            .where(Experience.id.in_(exp_ids))
        ).all()
        seen_c: set[str] = set()
        for exp in exps:
            for lk in exp.category_links:
                if lk.is_primary and lk.category.slug not in seen_c:
                    seen_c.add(lk.category.slug)
                    explored_cats.append(lk.category.name)

    repeat_count = sum(1 for v in visits if v.visit_number > 1)
    p_title = None
    if user.crayz_personality_type:
        defn = next(
            (d for d in PERSONALITY_DEFINITIONS if d.id == user.crayz_personality_type), None
        )
        p_title = (
            getattr(defn, "name", getattr(defn, "title", user.crayz_personality_type))
            if defn
            else user.crayz_personality_type
        )

    learned_items = [
        LearnedInterestItem(
            category_slug=a.category_slug,
            category_name=cat_names.get(a.category_slug, a.category_slug),
            affinity_score=float(a.affinity_score),
            source=a.source,
            sample_count=a.sample_count,
            excluded_by_user=a.excluded_by_user,
            is_onboarding_interest=a.category_slug in onboarding_cats,
            last_signal_at=a.last_signal_at,
        )
        for a in affinities
    ]
    excluded_cats = [a.category_slug for a in affinities if a.excluded_by_user]
    behavior_enabled = pref.behavior_personalization_enabled if pref else True

    if not visits:
        explanation = (
            "Your personal profile is still developing from your onboarding preferences. "
            "Complete experiences to help CRAYZME learn what you enjoy."
        )
    elif not behavior_enabled:
        explanation = (
            "Behaviour-based personalization is currently paused. "
            "Recommendations use your explicit preferences and current requests."
        )
    else:
        explanation = (
            f"Learned from {len(visits)} completed experience(s) while preserving your "
            "onboarding interests and current requests."
        )

    return PersonalIntelligenceResponse(
        rule_version=LEARNING_RULE_VERSION,
        personality_type=user.crayz_personality_type,
        personality_title=p_title,
        experiences_completed=len(visits),
        repeat_visits_count=repeat_count,
        categories_explored=explored_cats,
        onboarding_interests=onboarding_cats,
        learned_interests=learned_items,
        excluded_categories=excluded_cats,
        excluded_activities=list(pref.excluded_activities) if pref else [],
        behavior_personalization_enabled=behavior_enabled,
        personalization_reset_at=pref.personalization_reset_at if pref else None,
        explanation=explanation,
    )


def update_personal_intelligence_preferences(
    db: Session, *, user: User, payload: PersonalIntelligencePreferencesPatch
) -> PersonalIntelligenceResponse:
    """Update behavior personalization toggle, interest corrections, or activity exclusions."""
    bind_rls_context(db, user_id=user.id)
    pref = db.scalar(select(UserPreference).where(UserPreference.user_id == user.id))
    if pref is None:
        pref = UserPreference(user_id=user.id)
        db.add(pref)
        db.flush()

    if payload.behavior_personalization_enabled is not None:
        pref.behavior_personalization_enabled = payload.behavior_personalization_enabled
        recalculate_user_affinities(db, user_id=user.id)
        if not payload.behavior_personalization_enabled:
            emit_analytics_event(
                db,
                event_type=DiscoveryEventType.PERSONALIZATION_DISABLED,
                user_id=user.id,
                metadata={"action": "disabled"},
            )

    if payload.excluded_activities is not None:
        pref.excluded_activities = list(dict.fromkeys(payload.excluded_activities))

    if payload.correct_category and payload.corrected_action:
        aff = db.scalar(
            select(UserInterestAffinity).where(
                UserInterestAffinity.user_id == user.id,
                UserInterestAffinity.category_slug == payload.correct_category,
            )
        )
        if payload.corrected_action == "EXCLUDE":
            if aff is None:
                aff = UserInterestAffinity(
                    user_id=user.id,
                    category_slug=payload.correct_category,
                    source="EXPLICIT",
                    excluded_by_user=True,
                )
                db.add(aff)
            else:
                aff.excluded_by_user = True
            emit_analytics_event(
                db,
                event_type=DiscoveryEventType.INTEREST_EXCLUDED,
                user_id=user.id,
                metadata={"category_slug": payload.correct_category},
            )
        elif payload.corrected_action == "INCLUDE":
            if aff is not None:
                aff.excluded_by_user = False
            emit_analytics_event(
                db,
                event_type=DiscoveryEventType.INTEREST_CONFIRMED,
                user_id=user.id,
                metadata={"category_slug": payload.correct_category},
            )
        elif payload.corrected_action in {"BOOST", "REDUCE"}:
            # Find any experience in this category or update affinity directly via explicit signal
            cat_exp = db.scalar(
                select(Experience)
                .join(ExperienceCategory, ExperienceCategory.experience_id == Experience.id)
                .join(Category, Category.id == ExperienceCategory.category_id)
                .where(Category.slug == payload.correct_category)
            )
            sig_type = (
                "EXPLICIT_INTEREST_CONFIRMED"
                if payload.corrected_action == "BOOST"
                else "EXPLICIT_INTEREST_REMOVED"
            )
            if cat_exp is not None:
                record_learning_signal(
                    db,
                    user_id=user.id,
                    experience_id=cat_exp.id,
                    signal_type=sig_type,
                    dedup_key=f"explicit:{payload.correct_category}:{sig_type}:{datetime.now(UTC).isoformat()}",
                    signal_source="USER_CORRECTION",
                    metadata={"category": payload.correct_category},
                )
            recalculate_user_affinities(db, user_id=user.id)

    db.commit()
    return get_personal_intelligence_summary(db, user=user)


def reset_personal_intelligence(db: Session, *, user: User) -> PersonalIntelligenceResponse:
    """Reset learned personalization without deleting journey or visit history."""
    bind_rls_context(db, user_id=user.id)
    now = datetime.now(UTC)
    pref = db.scalar(select(UserPreference).where(UserPreference.user_id == user.id))
    if pref is None:
        pref = UserPreference(user_id=user.id)
        db.add(pref)
    pref.personalization_reset_at = now
    pref.excluded_activities = []

    # Mark prior learning signals inactive so they are not replayed after reset
    db.execute(
        update(UserExperienceSignal)
        .where(UserExperienceSignal.user_id == user.id)
        .values(is_active_for_learning=False)
    )
    for aff in db.scalars(
        select(UserInterestAffinity).where(UserInterestAffinity.user_id == user.id)
    ).all():
        aff.excluded_by_user = False

    recalculate_user_affinities(db, user_id=user.id, now=now)
    emit_analytics_event(
        db,
        event_type=DiscoveryEventType.PERSONALIZATION_RESET,
        user_id=user.id,
        metadata={"action": "reset"},
    )
    db.commit()
    return get_personal_intelligence_summary(db, user=user)
