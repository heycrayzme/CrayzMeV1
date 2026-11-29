"""Pydantic schemas for authentication, user profiles, preferences, and onboarding readiness."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import Field, field_validator, model_validator

from app.schemas.common import StrictSchema

CompanionMode = Literal["SOLO", "PARTNER", "FAMILY", "FRIENDS", "NEW_PEOPLE"]
TransportMode = Literal[
    "CAR",
    "MOTORCYCLE",
    "PUBLIC_TRANSPORT",
    "WALKING",
    "CYCLING",
    "FLEXIBLE",
]
ExplorationMode = Literal["FAMILIAR", "BALANCED", "ADVENTUROUS"]
DifficultyMode = Literal["EASY", "MODERATE", "CHALLENGING", "EXPERT"]
ExperienceFormat = Literal["DIY", "HOSTED", "BOTH"]


class VerifiedExternalIdentity(StrictSchema):
    """Verified identity extracted from the authentication provider SDK."""

    provider: str
    provider_project_id: str
    external_subject: str
    email: str | None = None
    email_verified: bool
    display_name: str | None = None
    picture_url: str | None = None
    auth_time: datetime | None = None
    sign_in_provider: str | None = None


class BootstrapRequest(StrictSchema):
    """Account bootstrap / registration payload for authenticated Google identities."""

    terms_accepted: bool = False
    terms_version: str = Field(default="v1-draft", min_length=1, max_length=32)
    privacy_acknowledged: bool = False
    privacy_version: str = Field(default="v1-draft", min_length=1, max_length=32)
    adult_eligibility_confirmed: bool = False
    marketing_consent: bool = False
    home_city: str | None = Field(default=None, min_length=1, max_length=120)


class UserProfilePublic(StrictSchema):
    """Authenticated user's safe profile representation."""

    id: UUID
    display_name: str | None
    email: str | None
    avatar_url: str | None
    home_city: str
    locality: str | None
    status: str
    role: str
    crayz_personality_type: str | None
    onboarding_status: str
    onboarding_version: str
    onboarding_completed_at: datetime | None
    adult_eligibility_confirmed: bool
    terms_accepted_version: str | None
    terms_accepted_at: datetime | None
    privacy_acknowledged_version: str | None
    privacy_acknowledged_at: datetime | None
    marketing_consent: bool
    last_login_at: datetime | None
    created_at: datetime
    updated_at: datetime


class UserProfileUpdate(StrictSchema):
    """Permitted profile fields editable by the authenticated user."""

    display_name: str | None = Field(default=None, min_length=1, max_length=120)
    home_city: str | None = Field(default=None, min_length=1, max_length=120)
    locality: str | None = Field(default=None, max_length=160)
    marketing_consent: bool | None = None

    @field_validator("display_name", "home_city", "locality", mode="before")
    @classmethod
    def _strip_optional_text(cls, value: object) -> object:
        if isinstance(value, str):
            trimmed = value.strip()
            return trimmed if trimmed else None
        return value


class UserPreferencesPublic(StrictSchema):
    """Authenticated user's persistent preference profile."""

    user_id: UUID
    preferred_city: str
    preferred_locality: str | None
    preferred_categories: list[str]
    preferred_companion_modes: list[str]
    preferred_transport: list[str]
    budget_min_minor: int | None
    budget_max_minor: int | None
    budget_currency: str
    preferred_duration_minutes: int | None
    max_travel_minutes: int | None
    exploration_preference: str | None
    preferred_difficulty: str | None
    preferred_experience_format: str | None
    accessibility_needs: dict[str, object]
    preference_source: str
    updated_at: datetime


class UserPreferencesUpdate(StrictSchema):
    """Validated preference update payload (PUT or PATCH)."""

    preferred_city: str | None = Field(default=None, min_length=1, max_length=120)
    preferred_locality: str | None = Field(default=None, max_length=160)
    preferred_categories: list[str] | None = Field(default=None, max_length=20)
    preferred_companion_modes: list[CompanionMode] | None = Field(default=None, max_length=5)
    preferred_transport: list[TransportMode] | None = Field(default=None, max_length=6)
    budget_min_minor: int | None = Field(default=None, ge=0, le=100_000_000)
    budget_max_minor: int | None = Field(default=None, ge=0, le=100_000_000)
    preferred_duration_minutes: int | None = Field(default=None, gt=0, le=1440)
    max_travel_minutes: int | None = Field(default=None, gt=0, le=720)
    exploration_preference: ExplorationMode | None = None
    preferred_difficulty: DifficultyMode | None = None
    preferred_experience_format: ExperienceFormat | None = None
    accessibility_needs: dict[str, object] | None = None
    crayz_personality_type: str | None = Field(default=None, max_length=64)

    @field_validator(
        "preferred_city", "preferred_locality", "crayz_personality_type", mode="before"
    )
    @classmethod
    def _strip_strings(cls, value: object) -> object:
        if isinstance(value, str):
            trimmed = value.strip()
            return trimmed if trimmed else None
        return value

    @field_validator("preferred_categories")
    @classmethod
    def _dedupe_categories(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        return list(dict.fromkeys(item.strip().lower() for item in value if item.strip()))

    @model_validator(mode="after")
    def _validate_budget_bounds(self) -> "UserPreferencesUpdate":
        if (
            self.budget_min_minor is not None
            and self.budget_max_minor is not None
            and self.budget_max_minor < self.budget_min_minor
        ):
            raise ValueError("budget_max_minor must be greater than or equal to budget_min_minor.")
        return self


class OnboardingReadinessResponse(StrictSchema):
    """Readiness summary for Batch B gamified onboarding and Day 3 Ask CRAYZ."""

    onboarding_status: str
    onboarding_version: str
    completed_sections: list[str]
    missing_core_fields: list[str]
    ready_for_recommendations: bool


class AuthSessionResponse(StrictSchema):
    """Authenticated session status response."""

    authenticated: bool
    provisioned: bool
    provider: str
    user: UserProfilePublic | None = None


class BootstrapResponse(StrictSchema):
    """Account bootstrap response indicating new vs returning user."""

    is_new_user: bool
    user: UserProfilePublic


class LogoutResponse(StrictSchema):
    """Documented local sign-out response for bearer-token auth."""

    status: Literal["signed_out_locally"]
    note: str


class AccountDeleteRequest(StrictSchema):
    """Explicit confirmation required before durable account deletion."""

    confirmation_text: Literal["DELETE MY ACCOUNT"]
    reason: str | None = Field(default=None, max_length=120)


class AccountDeleteResponse(StrictSchema):
    """Account deletion confirmation response."""

    status: Literal["deleted"]
    deleted_at: datetime
    external_identity_deleted: bool
