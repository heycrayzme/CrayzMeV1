"""Pydantic schemas for gamification summary and achievements."""

from datetime import datetime

from app.schemas.common import StrictSchema


class EarnedAchievementPublic(StrictSchema):
    """Public representation of an achievement unlocked by the authenticated user."""

    code: str
    title: str
    description: str
    earned_at: datetime


class GamificationSummaryResponse(StrictSchema):
    """Authoritative server-derived XP, level, and achievement summary."""

    xp_balance: int
    current_level: str
    next_level: str | None
    next_level_threshold: int | None
    xp_to_next_level: int
    progress_percent: int
    achievements: list[EarnedAchievementPublic]
