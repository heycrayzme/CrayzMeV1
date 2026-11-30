"""Pydantic schemas for gamification summary, XP ledger, levels, achievements, and preferences."""

from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.schemas.common import StrictSchema


class EarnedAchievementPublic(StrictSchema):
    """Public representation of an achievement unlocked by the authenticated user."""

    code: str
    title: str
    description: str
    earned_at: datetime
    icon_key: str | None = None
    achievement_category: str = "MILESTONE"
    status: str = "ACTIVE"


class AchievementCatalogItem(StrictSchema):
    code: str
    title: str
    description: str
    criteria_summary: str
    icon_key: str
    achievement_category: str
    earned: bool
    status: str | None = None
    earned_at: datetime | None = None
    revoked_at: datetime | None = None
    current_progress: int = 0
    target_progress: int = 1


class XPLedgerEntryRead(StrictSchema):
    id: UUID
    source_type: str
    xp_delta: int
    description: str
    reason_code: str | None = None
    reward_policy_version: str
    canonical_experience_id: UUID | None = None
    effective_at: datetime
    created_at: datetime


class XPHistoryResponse(StrictSchema):
    xp_balance: int
    total_count: int
    items: list[XPLedgerEntryRead] = Field(default_factory=list)


class LevelTierRead(StrictSchema):
    code: str
    name: str
    required_xp: int
    reached: bool


class GamificationLevelsResponse(StrictSchema):
    level_policy_version: str
    xp_balance: int
    current_level: str
    current_level_min_xp: int
    next_level: str | None
    next_level_threshold: int | None
    xp_to_next_level: int
    progress_percent: int
    highest_level: str
    levels: list[LevelTierRead] = Field(default_factory=list)


class GamificationPreferencesRead(StrictSchema):
    hide_xp_display: bool = False
    hide_achievement_progress: bool = False
    disable_celebratory_animations: bool = False
    disable_achievement_notifications: bool = False


class GamificationPreferencesPatch(StrictSchema):
    hide_xp_display: bool | None = None
    hide_achievement_progress: bool | None = None
    disable_celebratory_animations: bool | None = None
    disable_achievement_notifications: bool | None = None


class ExplorationEventRequest(StrictSchema):
    experience_id: UUID


class ExplorationEventResponse(StrictSchema):
    awarded: bool
    xp_delta: int
    xp_balance: int
    message: str


class GamificationSummaryResponse(StrictSchema):
    """Authoritative server-derived XP, level, and achievement summary."""

    xp_balance: int
    current_level: str
    next_level: str | None
    next_level_threshold: int | None
    xp_to_next_level: int
    progress_percent: int
    achievements: list[EarnedAchievementPublic]
    reward_policy_version: str = "xp-v1.0.0"
    level_policy_version: str = "levels-v1.0.0"
    current_level_min_xp: int = 0
    highest_level: str = "Curious Soul"
    active_stamps_count: int = 0
    verified_categories_count: int = 0
    preferences: GamificationPreferencesRead = Field(default_factory=GamificationPreferencesRead)
