"""Pydantic schemas for onboarding config, progress, completion, and personality preview."""

from datetime import datetime
from typing import Literal

from pydantic import Field, field_validator, model_validator

from app.gamification.schemas import GamificationSummaryResponse
from app.schemas.common import StrictSchema

BudgetScope = Literal["TOTAL_WITH_TRAVEL", "ACTIVITY_ONLY", "FLEXIBLE"]
OnboardingStep = int


class OptionItem(StrictSchema):
    id: str
    label: str
    description: str | None = None


class PersonalityDefinitionPublic(StrictSchema):
    id: str
    display_name: str
    short_description: str
    template_description: str
    icon_name: str
    visual_theme: str
    suggested_categories: list[str]


class OnboardingConfigResponse(StrictSchema):
    onboarding_version: str
    total_steps: int
    supported_steps: list[OptionItem]
    interest_options: list[OptionItem]
    companion_options: list[OptionItem]
    social_preference_options: list[OptionItem]
    time_options: list[OptionItem]
    budget_options: list[OptionItem]
    locality_suggestions: list[str]
    transport_options: list[OptionItem]
    travel_radius_options: list[OptionItem]
    novelty_options: list[OptionItem]
    difficulty_options: list[OptionItem]
    experience_format_options: list[OptionItem]
    accessibility_options: list[OptionItem]
    personalities: list[PersonalityDefinitionPublic]


class OnboardingPreferencePayload(StrictSchema):
    """Structured preferences submitted during guest preview, progress, or completion."""

    preferred_categories: list[str] = Field(default_factory=list, max_length=20)
    open_to_anything: bool = False
    preferred_companion_modes: list[str] = Field(default_factory=list, max_length=6)
    social_preferences: list[str] = Field(default_factory=list, max_length=6)
    preferred_duration_minutes: int | None = Field(default=None, gt=0, le=2880)
    time_flexible: bool = False
    budget_min_minor: int | None = Field(default=None, ge=0, le=100_000_000)
    budget_max_minor: int | None = Field(default=None, ge=0, le=100_000_000)
    budget_scope: BudgetScope | None = None
    preferred_city: str | None = Field(default=None, min_length=1, max_length=120)
    preferred_locality: str | None = Field(default=None, max_length=160)
    preferred_transport: list[str] = Field(default_factory=list, max_length=7)
    travel_radius_km: int | None = Field(default=None, gt=0, le=500)
    exploration_preference: Literal["FAMILIAR", "BALANCED", "ADVENTUROUS"] | None = None
    preferred_difficulty: Literal["EASY", "MODERATE", "CHALLENGING", "EXPERT"] | None = None
    preferred_experience_format: Literal["DIY", "HOSTED", "BOTH"] | None = None
    accessibility_needs: dict[str, object] = Field(default_factory=dict)
    adaptive_answers: dict[str, str] = Field(default_factory=dict)
    skipped_sections: list[str] = Field(default_factory=list, max_length=10)

    @field_validator("preferred_categories")
    @classmethod
    def _clean_categories(cls, value: list[str]) -> list[str]:
        return list(dict.fromkeys(v.strip().lower() for v in value if v.strip()))

    @model_validator(mode="after")
    def _validate_budget(self) -> "OnboardingPreferencePayload":
        if (
            self.budget_min_minor is not None
            and self.budget_max_minor is not None
            and self.budget_max_minor < self.budget_min_minor
        ):
            raise ValueError("budget_max_minor must be >= budget_min_minor.")
        return self


class PersonalityResultPublic(StrictSchema):
    primary_id: str
    primary_name: str
    secondary_id: str | None
    secondary_name: str | None
    short_description: str
    template_description: str
    icon_name: str
    visual_theme: str
    suggested_categories: list[str]
    reason_codes: list[str]
    rule_version: str
    is_fun_exploration_profile: bool = True


class CompletenessPublic(StrictSchema):
    percentage: int
    completed_dimensions: list[str]
    missing_dimensions: list[str]
    suggested_next_action: str | None


class PersonalityPreviewResponse(StrictSchema):
    personality: PersonalityResultPublic
    completeness: CompletenessPublic


class OnboardingProgressRequest(StrictSchema):
    current_step: int = Field(ge=1, le=5)
    expected_state_version: int | None = Field(default=None, ge=1)
    preferences: OnboardingPreferencePayload


class OnboardingCompleteRequest(StrictSchema):
    preferences: OnboardingPreferencePayload
    expected_state_version: int | None = Field(default=None, ge=1)
    replace_existing: bool = True


class OnboardingStateResponse(StrictSchema):
    onboarding_status: str
    onboarding_version: str
    current_step: int
    state_version: int
    completed_sections: list[str]
    missing_core_fields: list[str]
    skipped_sections: list[str]
    completeness: CompletenessPublic
    personality: PersonalityResultPublic | None
    preferred_display_personality: str | None
    ready_for_recommendations: bool
    started_at: datetime | None
    completed_at: datetime | None


class OnboardingCompleteResponse(StrictSchema):
    state: OnboardingStateResponse
    personality: PersonalityResultPublic
    completeness: CompletenessPublic
    gamification: GamificationSummaryResponse
    xp_awarded_now: int
    achievement_unlocked_now: bool


class DisplayPersonalityUpdate(StrictSchema):
    preferred_display_personality: str | None = Field(default=None, max_length=64)
