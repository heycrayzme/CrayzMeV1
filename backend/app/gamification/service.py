"""Transactional gamification service backed by PostgreSQL XP ledger & achievements."""

from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import bind_rls_context
from app.gamification.achievement_rules import (
    ACHIEVEMENT_SPEC_BY_CODE,
    ACHIEVEMENT_SPECS,
    AchievementDefinitionSpec,
)
from app.gamification.level_rules import (
    LEVEL_CODE_MAP,
    LEVEL_DEFINITIONS,
    LEVEL_POLICY_VERSION,
    compute_level_progress,
)
from app.gamification.reward_engine import (
    award_entitlement,
    ensure_achievement_catalog,
    evaluate_user_achievements,
    get_effective_xp_balance,
)
from app.gamification.reward_rules import (
    MAX_EXPLORATION_REWARDS_PER_DAY,
    XP_POLICY_VERSION,
    XP_REWARD_AMOUNTS,
    explore_entitlement_key,
    local_calendar_date,
)
from app.gamification.schemas import (
    AchievementCatalogItem,
    EarnedAchievementPublic,
    ExplorationEventResponse,
    GamificationLevelsResponse,
    GamificationPreferencesPatch,
    GamificationPreferencesRead,
    GamificationSummaryResponse,
    LevelTierRead,
    XPHistoryResponse,
    XPLedgerEntryRead,
)
from app.gamification.xp_rules import ONBOARDING_IDEMPOTENCY_KEY, ONBOARDING_XP_AMOUNT
from app.models.catalogue import Experience
from app.models.discovery import DiscoveryAnalyticsEvent
from app.models.enums import (
    DiscoveryEventType,
    OnboardingStatus,
    PassportStampStatus,
    PublicationStatus,
    VerificationStatus,
    XPSourceType,
)
from app.models.gamification import (
    Achievement,
    PassportStamp,
    RewardEntitlement,
    UserAchievement,
    XPLedger,
)
from app.models.users import User, UserPreference


def get_user_xp_balance(db: Session, user_id: UUID) -> int:
    """Derive authoritative XP balance directly from the immutable XP ledger."""
    return get_effective_xp_balance(db, user_id)


def _compute_highest_level(db: Session, user_id: UUID, current_balance: int) -> str:
    pos_total = int(
        db.scalar(
            select(func.coalesce(func.sum(XPLedger.xp_delta), 0)).where(
                XPLedger.user_id == user_id,
                XPLedger.xp_delta > 0,
            )
        )
        or 0
    )
    return compute_level_progress(max(current_balance, pos_total)).current_level


def _get_preferences_read(db: Session, user_id: UUID) -> GamificationPreferencesRead:
    pref = db.scalar(select(UserPreference).where(UserPreference.user_id == user_id))
    if pref is None:
        return GamificationPreferencesRead()
    return GamificationPreferencesRead(
        hide_xp_display=pref.hide_xp_display,
        hide_achievement_progress=pref.hide_achievement_progress,
        disable_celebratory_animations=pref.disable_celebratory_animations,
        disable_achievement_notifications=pref.disable_achievement_notifications,
    )


def get_gamification_summary(db: Session, user_id: UUID) -> GamificationSummaryResponse:
    """Return authoritative XP balance, level progress, and earned active achievements."""
    bind_rls_context(db, user_id=user_id)
    xp_balance = get_effective_xp_balance(db, user_id)
    progress = compute_level_progress(xp_balance)
    highest_level = _compute_highest_level(db, user_id, xp_balance)

    rows = db.execute(
        select(Achievement, UserAchievement)
        .join(UserAchievement, UserAchievement.achievement_id == Achievement.id)
        .where(
            UserAchievement.user_id == user_id,
            UserAchievement.status == "ACTIVE",
        )
        .order_by(UserAchievement.earned_at.desc())
    ).all()

    achievements = [
        EarnedAchievementPublic(
            code=ach.code,
            title=ach.title,
            description=ach.description,
            earned_at=ua.earned_at,
            icon_key=ach.icon_key,
            achievement_category=ach.achievement_category,
            status=ua.status,
        )
        for ach, ua in rows
    ]

    stamps = db.scalars(
        select(PassportStamp).where(
            PassportStamp.user_id == user_id,
            PassportStamp.status == PassportStampStatus.ACTIVE.value,
        )
    ).all()
    verified_cats = {s.category_snapshot for s in stamps if s.category_snapshot}

    db.add(
        DiscoveryAnalyticsEvent(
            user_id=user_id,
            event_type=DiscoveryEventType.PROGRESSION_VIEWED.value,
            metadata_json={},
        )
    )
    db.commit()

    return GamificationSummaryResponse(
        xp_balance=xp_balance,
        current_level=progress.current_level,
        next_level=progress.next_level,
        next_level_threshold=progress.next_level_threshold,
        xp_to_next_level=progress.xp_to_next_level,
        progress_percent=progress.progress_percent,
        achievements=achievements,
        reward_policy_version=XP_POLICY_VERSION,
        level_policy_version=LEVEL_POLICY_VERSION,
        current_level_min_xp=progress.current_level_min_xp,
        highest_level=highest_level,
        active_stamps_count=len(stamps),
        verified_categories_count=len(verified_cats),
        preferences=_get_preferences_read(db, user_id),
    )


def get_xp_history(
    db: Session, *, user_id: UUID, limit: int = 30, offset: int = 0
) -> XPHistoryResponse:
    bind_rls_context(db, user_id=user_id)
    xp_balance = get_effective_xp_balance(db, user_id)
    total = int(db.scalar(select(func.count(XPLedger.id)).where(XPLedger.user_id == user_id)) or 0)
    rows = db.scalars(
        select(XPLedger)
        .where(XPLedger.user_id == user_id)
        .order_by(XPLedger.created_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return XPHistoryResponse(
        xp_balance=xp_balance,
        total_count=total,
        items=[
            XPLedgerEntryRead(
                id=r.id,
                source_type=r.source_type,
                xp_delta=r.xp_delta,
                description=r.description,
                reason_code=r.reason_code,
                reward_policy_version=r.reward_policy_version,
                canonical_experience_id=r.canonical_experience_id,
                effective_at=r.effective_at,
                created_at=r.created_at,
            )
            for r in rows
        ],
    )


def get_gamification_levels(db: Session, *, user_id: UUID) -> GamificationLevelsResponse:
    bind_rls_context(db, user_id=user_id)
    xp_balance = get_effective_xp_balance(db, user_id)
    progress = compute_level_progress(xp_balance)
    highest_level = _compute_highest_level(db, user_id, xp_balance)
    return GamificationLevelsResponse(
        level_policy_version=LEVEL_POLICY_VERSION,
        xp_balance=xp_balance,
        current_level=progress.current_level,
        current_level_min_xp=progress.current_level_min_xp,
        next_level=progress.next_level,
        next_level_threshold=progress.next_level_threshold,
        xp_to_next_level=progress.xp_to_next_level,
        progress_percent=progress.progress_percent,
        highest_level=highest_level,
        levels=[
            LevelTierRead(
                code=LEVEL_CODE_MAP.get(lv.name, lv.name.upper()),
                name=lv.name,
                required_xp=lv.required_xp,
                reached=xp_balance >= lv.required_xp,
            )
            for lv in LEVEL_DEFINITIONS
        ],
    )


def _spec_progress(
    spec: AchievementDefinitionSpec,
    *,
    onboarding_done: bool,
    active_stamp_count: int,
    cat_counts: Counter[str],
    distinct_cats: int,
    wildcard_count: int,
    max_repeat_visits: int,
) -> int:
    if spec.rule_type == "ONBOARDING":
        return 1 if onboarding_done else 0
    if spec.rule_type == "STAMP_COUNT":
        return min(spec.threshold, active_stamp_count)
    if spec.rule_type == "CATEGORY_STAMPS" and spec.category_slug:
        return min(spec.threshold, cat_counts.get(spec.category_slug, 0))
    if spec.rule_type == "CATEGORY_DIVERSITY":
        return min(spec.threshold, distinct_cats)
    if spec.rule_type == "WILDCARD_COUNT":
        return min(spec.threshold, wildcard_count)
    if spec.rule_type == "REPEAT_VISITS":
        return min(spec.threshold, max_repeat_visits)
    return 0


def list_achievements_catalog(db: Session, *, user_id: UUID) -> list[AchievementCatalogItem]:
    bind_rls_context(db, user_id=user_id)
    catalog = ensure_achievement_catalog(db)
    user = db.scalar(select(User).where(User.id == user_id))
    onboarding_done = bool(user and user.onboarding_status == OnboardingStatus.COMPLETED.value)

    stamps = db.scalars(
        select(PassportStamp).where(
            PassportStamp.user_id == user_id,
            PassportStamp.status == PassportStampStatus.ACTIVE.value,
        )
    ).all()
    cat_counts = Counter(s.category_snapshot for s in stamps if s.category_snapshot)
    distinct_cats = len(cat_counts)
    max_repeat = max((s.verified_visit_count for s in stamps), default=0)
    wildcard_count = int(
        db.scalar(
            select(func.count(RewardEntitlement.id)).where(
                RewardEntitlement.user_id == user_id,
                RewardEntitlement.source_type == XPSourceType.VERIFIED_WILDCARD_COMPLETION.value,
                RewardEntitlement.status == "ACTIVE",
            )
        )
        or 0
    )

    ua_by_ach = {
        ua.achievement_id: ua
        for ua in db.scalars(
            select(UserAchievement).where(UserAchievement.user_id == user_id)
        ).all()
    }

    items: list[AchievementCatalogItem] = []
    for spec in ACHIEVEMENT_SPECS:
        ach = catalog.get(spec.code)
        ua = ua_by_ach.get(ach.id) if ach else None
        is_earned = ua is not None and ua.status == "ACTIVE"
        prog = _spec_progress(
            spec,
            onboarding_done=onboarding_done,
            active_stamp_count=len(stamps),
            cat_counts=cat_counts,
            distinct_cats=distinct_cats,
            wildcard_count=wildcard_count,
            max_repeat_visits=max_repeat,
        )
        items.append(
            AchievementCatalogItem(
                code=spec.code,
                title=spec.title,
                description=spec.description,
                criteria_summary=spec.criteria_summary,
                icon_key=spec.icon_key,
                achievement_category=spec.achievement_category,
                earned=is_earned,
                status=ua.status if ua else None,
                earned_at=ua.earned_at if is_earned and ua else None,
                revoked_at=ua.revoked_at if ua and ua.status == "REVOKED" else None,
                current_progress=prog,
                target_progress=spec.threshold,
            )
        )
    db.commit()
    return items


def get_achievement_detail(
    db: Session, *, user_id: UUID, achievement_code: str
) -> AchievementCatalogItem:
    if achievement_code not in ACHIEVEMENT_SPEC_BY_CODE:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Achievement not found.")
    items = list_achievements_catalog(db, user_id=user_id)
    for item in items:
        if item.code == achievement_code:
            return item
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Achievement not found.")


def get_gamification_preferences(db: Session, *, user_id: UUID) -> GamificationPreferencesRead:
    bind_rls_context(db, user_id=user_id)
    return _get_preferences_read(db, user_id)


def update_gamification_preferences(
    db: Session, *, user_id: UUID, payload: GamificationPreferencesPatch
) -> GamificationPreferencesRead:
    bind_rls_context(db, user_id=user_id)
    pref = db.scalar(select(UserPreference).where(UserPreference.user_id == user_id))
    if pref is None:
        pref = UserPreference(user_id=user_id)
        db.add(pref)
        db.flush()

    if payload.hide_xp_display is not None:
        pref.hide_xp_display = payload.hide_xp_display
    if payload.hide_achievement_progress is not None:
        pref.hide_achievement_progress = payload.hide_achievement_progress
    if payload.disable_celebratory_animations is not None:
        pref.disable_celebratory_animations = payload.disable_celebratory_animations
    if payload.disable_achievement_notifications is not None:
        pref.disable_achievement_notifications = payload.disable_achievement_notifications

    if pref.hide_xp_display or pref.hide_achievement_progress:
        db.add(
            DiscoveryAnalyticsEvent(
                user_id=user_id,
                event_type=DiscoveryEventType.GAMIFICATION_DISPLAY_DISABLED.value,
                metadata_json={"hide_xp": pref.hide_xp_display},
            )
        )
    db.commit()
    return _get_preferences_read(db, user_id)


def record_exploration_interaction(
    db: Session, *, user_id: UUID, experience_id: UUID
) -> ExplorationEventResponse:
    """Award 5 XP once per published experience per Asia/Kolkata day (max 5/day)."""
    bind_rls_context(db, user_id=user_id)
    exp = db.scalar(
        select(Experience).where(
            Experience.id == experience_id,
            Experience.publication_status == PublicationStatus.PUBLISHED.value,
            Experience.verification_status == VerificationStatus.VERIFIED.value,
            Experience.is_suspended.is_(False),
        )
    )
    if exp is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Eligible published experience not found.",
        )

    day_str = local_calendar_date(datetime.now(UTC))
    ent_key = explore_entitlement_key(exp.id, day_str)
    awarded, delta = award_entitlement(
        db,
        user_id=user_id,
        entitlement_key=ent_key,
        source_type=XPSourceType.UNIQUE_EXPERIENCE_EXPLORED.value,
        xp_amount=XP_REWARD_AMOUNTS["UNIQUE_EXPERIENCE_EXPLORED"],
        description=f"Explored experience: {exp.title}",
        reason_code="EXPERIENCE_EXPLORED",
        canonical_experience_id=exp.id,
        source_id=exp.id,
        local_date=day_str,
        daily_cap=MAX_EXPLORATION_REWARDS_PER_DAY,
    )
    db.commit()
    balance = get_effective_xp_balance(db, user_id)
    msg = (
        f"+{delta} XP for exploring {exp.title}." if awarded else "Experience exploration recorded."
    )
    return ExplorationEventResponse(
        awarded=awarded,
        xp_delta=delta,
        xp_balance=balance,
        message=msg,
    )


def award_onboarding_completion_rewards(db: Session, user_id: UUID) -> tuple[bool, bool]:
    """Idempotently award 50 onboarding XP and CRAYZ_JOURNEY_BEGINS achievement."""
    xp_awarded, _ = award_entitlement(
        db,
        user_id=user_id,
        entitlement_key=ONBOARDING_IDEMPOTENCY_KEY,
        source_type=XPSourceType.ONBOARDING_COMPLETED.value,
        xp_amount=ONBOARDING_XP_AMOUNT,
        description="Completed CRAYZME onboarding",
        reason_code="ONBOARDING_COMPLETED",
    )
    unlocked = evaluate_user_achievements(
        db, user_id=user_id, trigger_source="ONBOARDING_COMPLETED"
    )
    return xp_awarded, ("CRAYZ_JOURNEY_BEGINS" in unlocked)
