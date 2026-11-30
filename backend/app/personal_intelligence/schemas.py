"""Pydantic schemas for Personal Experience Intelligence summary and user controls."""

from datetime import datetime
from typing import Literal

from pydantic import Field

from app.schemas.common import StrictSchema


class LearnedInterestItem(StrictSchema):
    """Single category affinity item with clear origin (onboarding vs learned)."""

    category_slug: str
    category_name: str
    affinity_score: float
    source: str
    sample_count: int
    excluded_by_user: bool
    is_onboarding_interest: bool
    last_signal_at: datetime | None = None


class PersonalIntelligenceResponse(StrictSchema):
    """Private 'Your CRAYZ is evolving' summary and personalization controls."""

    rule_version: str
    personality_type: str | None
    personality_title: str | None
    experiences_completed: int
    repeat_visits_count: int
    categories_explored: list[str]
    onboarding_interests: list[str]
    learned_interests: list[LearnedInterestItem]
    excluded_categories: list[str]
    excluded_activities: list[str]
    behavior_personalization_enabled: bool
    personalization_reset_at: datetime | None = None
    explanation: str


class PersonalIntelligencePreferencesPatch(StrictSchema):
    """User controls for behavior personalization, interest correction, and exclusions."""

    behavior_personalization_enabled: bool | None = None
    correct_category: str | None = Field(default=None, max_length=80)
    corrected_action: Literal["BOOST", "REDUCE", "EXCLUDE", "INCLUDE"] | None = None
    excluded_activities: list[str] | None = Field(default=None, max_length=30)
