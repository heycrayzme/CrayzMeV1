"""Transactional gamification service backed by PostgreSQL XP ledger & achievements."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.gamification.achievement_rules import (
    FIRST_ACHIEVEMENT_CODE,
    FIRST_ACHIEVEMENT_DESCRIPTION,
    FIRST_ACHIEVEMENT_TITLE,
)
from app.gamification.schemas import EarnedAchievementPublic, GamificationSummaryResponse
from app.gamification.xp_rules import (
    ONBOARDING_IDEMPOTENCY_KEY,
    ONBOARDING_XP_AMOUNT,
    compute_level_progress,
)
from app.models.enums import XPSourceType
from app.models.gamification import Achievement, UserAchievement, XPLedger


def get_user_xp_balance(db: Session, user_id: UUID) -> int:
    """Derive authoritative XP balance directly from the immutable XP ledger."""
    total = db.scalar(
        select(func.coalesce(func.sum(XPLedger.xp_delta), 0)).where(XPLedger.user_id == user_id)
    )
    return int(total or 0)


def get_gamification_summary(db: Session, user_id: UUID) -> GamificationSummaryResponse:
    """Return authoritative XP balance, level progress, and earned achievements."""
    xp_balance = get_user_xp_balance(db, user_id)
    progress = compute_level_progress(xp_balance)

    rows = db.execute(
        select(Achievement, UserAchievement.earned_at)
        .join(UserAchievement, UserAchievement.achievement_id == Achievement.id)
        .where(UserAchievement.user_id == user_id)
        .order_by(UserAchievement.earned_at.desc())
    ).all()

    achievements = [
        EarnedAchievementPublic(
            code=ach.code,
            title=ach.title,
            description=ach.description,
            earned_at=earned_at,
        )
        for ach, earned_at in rows
    ]

    return GamificationSummaryResponse(
        xp_balance=xp_balance,
        current_level=progress.current_level,
        next_level=progress.next_level,
        next_level_threshold=progress.next_level_threshold,
        xp_to_next_level=progress.xp_to_next_level,
        progress_percent=progress.progress_percent,
        achievements=achievements,
    )


def _get_or_create_first_achievement(db: Session) -> Achievement:
    ach = db.scalar(select(Achievement).where(Achievement.code == FIRST_ACHIEVEMENT_CODE))
    if ach is not None:
        return ach

    try:
        with db.begin_nested():
            ach = Achievement(
                code=FIRST_ACHIEVEMENT_CODE,
                title=FIRST_ACHIEVEMENT_TITLE,
                description=FIRST_ACHIEVEMENT_DESCRIPTION,
                xp_reward=0,
                criteria_summary="Complete CRAYZME onboarding for the first time.",
                is_active=True,
            )
            db.add(ach)
            db.flush()
        return ach
    except IntegrityError:
        existing = db.scalar(select(Achievement).where(Achievement.code == FIRST_ACHIEVEMENT_CODE))
        assert existing is not None
        return existing


def award_onboarding_completion_rewards(db: Session, user_id: UUID) -> tuple[bool, bool]:
    """
    Idempotently award 50 onboarding XP and CRAYZ_JOURNEY_BEGINS achievement.
    Returns (xp_awarded_now, achievement_unlocked_now).
    """
    xp_awarded = False
    achievement_unlocked = False

    existing_xp = db.scalar(
        select(XPLedger.id).where(
            XPLedger.user_id == user_id,
            XPLedger.idempotency_key == ONBOARDING_IDEMPOTENCY_KEY,
        )
    )
    if existing_xp is None:
        try:
            with db.begin_nested():
                db.add(
                    XPLedger(
                        user_id=user_id,
                        source_type=XPSourceType.ONBOARDING_COMPLETED.value,
                        idempotency_key=ONBOARDING_IDEMPOTENCY_KEY,
                        xp_delta=ONBOARDING_XP_AMOUNT,
                        description="Completed CRAYZME onboarding",
                    )
                )
                db.flush()
            xp_awarded = True
        except IntegrityError:
            xp_awarded = False

    achievement = _get_or_create_first_achievement(db)
    existing_unlock = db.scalar(
        select(UserAchievement.id).where(
            UserAchievement.user_id == user_id,
            UserAchievement.achievement_id == achievement.id,
        )
    )
    if existing_unlock is None:
        try:
            with db.begin_nested():
                db.add(
                    UserAchievement(
                        user_id=user_id,
                        achievement_id=achievement.id,
                        earned_at=datetime.now(UTC),
                    )
                )
                db.flush()
            achievement_unlocked = True
        except IntegrityError:
            achievement_unlocked = False

    return xp_awarded, achievement_unlocked
