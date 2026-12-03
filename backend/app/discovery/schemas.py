"""Structured discovery request and 3-choice recommendation response contracts."""

from datetime import date, datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import Field

from app.models.enums import (
    DiscoveryEventType,
    IndoorOutdoor,
    RecommendationBucket,
    RecommendationDismissalReason,
)
from app.schemas.common import StrictSchema
from app.schemas.experiences import ExperienceCategoryRef, ExperienceMediaPublic

IntentStrength = Literal["EXPLORATORY", "PREFERENCE", "HARD_REQUIREMENT"]
MatchType = Literal["EXACT", "CLOSEST", "ALTERNATIVE"]


class StructuredDiscoveryIntent(StrictSchema):
    """Validated structured intent consumed by the Day 3 deterministic recommendation engine."""

    raw_query: str | None = Field(default=None, max_length=300)
    interests: list[str] = Field(default_factory=list, max_length=15)
    requested_categories: list[str] = Field(default_factory=list, max_length=15)
    requested_activities: list[str] = Field(default_factory=list, max_length=15)
    understood_activity_label: str | None = Field(default=None, max_length=120)
    category_intent_strength: IntentStrength = "EXPLORATORY"
    excluded_categories: list[str] = Field(default_factory=list, max_length=15)
    motivations: list[str] = Field(default_factory=list, max_length=10)
    starting_city: str = Field(default="Bengaluru", min_length=1, max_length=120)
    starting_locality: str | None = Field(default=None, max_length=160)
    available_minutes: int | None = Field(default=None, gt=0, le=2880)
    budget_max_minor: int | None = Field(default=None, ge=0, le=100_000_000)
    budget_is_hard: bool = True
    budget_scope: Literal["TOTAL_WITH_TRAVEL", "ACTIVITY_ONLY", "FLEXIBLE"] | None = None
    companion_mode: str | None = Field(default=None, max_length=32)
    group_size: int | None = Field(default=None, ge=1, le=50)
    transport_modes: list[str] = Field(default_factory=list, max_length=6)
    max_distance_km: float | None = Field(default=None, gt=0, le=500)
    novelty_preference: Literal["FAMILIAR", "BALANCED", "ADVENTUROUS"] | None = None
    difficulty_preference: Literal["EASY", "MODERATE", "CHALLENGING", "EXPERT"] | None = None
    experience_format: Literal["DIY", "HOSTED", "BOTH"] | None = None
    indoor_outdoor_preference: IndoorOutdoor | None = None
    preferred_date: date | None = None
    accessibility_required: bool = False
    age_of_youngest: int | None = Field(default=None, ge=0, le=120)
    excluded_experience_ids: list[UUID] = Field(default_factory=list, max_length=50)
    exclude_completed: bool = True
    quick_replies: list[str] = Field(default_factory=list, max_length=8)
    uses_saved_profile_defaults: bool = False


class GuestSessionPreferences(StrictSchema):
    """Optional confirmed session preferences for guest users."""

    preferred_categories: list[str] = Field(default_factory=list, max_length=15)
    preferred_companion_modes: list[str] = Field(default_factory=list, max_length=6)
    preferred_transport_modes: list[str] = Field(default_factory=list, max_length=6)
    preferred_duration_minutes: int | None = Field(default=None, gt=0, le=2880)
    budget_max_minor: int | None = Field(default=None, ge=0, le=100_000_000)
    starting_city: str | None = Field(default=None, max_length=120)
    exploration_preference: Literal["FAMILIAR", "BALANCED", "ADVENTUROUS"] | None = None
    experience_format: Literal["DIY", "HOSTED", "BOTH"] | None = None


class DiscoveryRecommendationRequest(StrictSchema):
    """Public or authenticated discovery request."""

    intent: StructuredDiscoveryIntent
    session_preferences: GuestSessionPreferences | None = None
    session_key: str | None = Field(default=None, max_length=128)


class NormalizedIntentSummary(StrictSchema):
    """Normalized effective constraints distinguishing hard requirements from soft preferences."""

    starting_city: str
    starting_locality: str | None
    requested_categories: list[str]
    requested_activities: list[str] = Field(default_factory=list)
    understood_activity_label: str | None = None
    category_intent_strength: IntentStrength = "EXPLORATORY"
    excluded_categories: list[str] = Field(default_factory=list)
    motivations: list[str] = Field(default_factory=list)
    interests: list[str]
    available_minutes: int | None
    budget_max_minor: int | None
    budget_is_hard: bool = True
    budget_scope: str | None
    companion_mode: str | None
    transport_modes: list[str]
    max_distance_km: float | None
    experience_format: str | None
    difficulty_preference: str | None
    indoor_outdoor_preference: IndoorOutdoor | None = None
    novelty_preference: str
    preferred_date: date | None
    accessibility_required: bool
    age_of_youngest: int | None = None
    uses_saved_profile_defaults: bool
    # Soft preference signals (used for ranking, never hard rejection)
    soft_budget_max_minor: int | None = None
    soft_available_minutes: int | None = None
    soft_companion_modes: list[str] = Field(default_factory=list)
    soft_transport_modes: list[str] = Field(default_factory=list)
    soft_experience_format: str | None = None
    soft_interests: list[str] = Field(default_factory=list)


class RecommendationCardPayload(StrictSchema):
    """Single Safe Bet, Adjacent, or Wildcard recommendation."""

    recommendation_id: UUID | None = None
    recommendation_type: RecommendationBucket
    rank_order: int
    experience_id: UUID
    slug: str
    title: str
    short_description: str
    primary_category: ExperienceCategoryRef | None
    categories: list[ExperienceCategoryRef]
    city: str
    locality: str | None
    location_name: str
    estimated_cost_min_minor: int | None
    estimated_cost_max_minor: int | None
    currency: str
    cost_basis: str
    cost_type: str
    estimated_duration_minutes: int | None
    duration_max_minutes: int | None
    estimated_travel_duration_minutes: int | None
    straight_line_distance_km: float | None
    experience_type: str
    offering_type: str
    difficulty: str | None
    suitable_companions: list[str]
    risk_level: str
    last_verified_at: datetime
    primary_media: ExperienceMediaPublic | None
    explanation: str
    match_type: MatchType = "EXACT"
    matched_attributes: list[str] = Field(default_factory=list)
    unmatched_preferences: list[str] = Field(default_factory=list)
    match_explanation: str | None = None
    reason_codes: list[str]
    limitations: list[str]
    relevance_score: float
    ticketing_url: str | None = None
    ticketing_label: str | None = None
    external_booking_links: list[dict[str, str]] = Field(default_factory=list)
    applicable_dates: str | None = None
    live_validation_status: str = "UNVERIFIED"
    live_advisories: list[dict[str, Any]] = Field(default_factory=list)
    verification_sources: list[dict[str, str]] = Field(default_factory=list)
    recommended_transport: str | None = None
    execution_mode: str = "IN_PERSON"
    supervision_required: bool = False
    materials: list[dict[str, Any]] = Field(default_factory=list)
    recommended_products: list[dict[str, Any]] = Field(default_factory=list)
    mobility_options: list[dict[str, Any]] = Field(default_factory=list)
    cost_breakdown: dict[str, Any] | None = None
    readiness_checklist: dict[str, Any] | None = None
    enablement_summary: dict[str, Any] | None = None
    pulse_summary: dict[str, Any] | None = None


class DiscoveryRecommendationResponse(StrictSchema):
    """Maximum 3-choice personalized discovery response."""

    discovery_request_id: UUID
    strategy_version: str
    recommendation_strategy_version: str = "v1.2.0"
    match_summary_type: Literal["EXACT", "MIXED", "CLOSEST", "ALTERNATIVE", "NONE"] = "EXACT"
    recommendation_count: int = Field(ge=0, le=3)
    normalized_intent: NormalizedIntentSummary
    recommendations: list[RecommendationCardPayload] = Field(max_length=3)
    unfulfilled_reason_codes: list[str]
    status_message: str
    suggested_clarifications: list[str]
    requires_user_confirmation: bool = False
    conflict_detected: str | None = None
    suggested_constraint_changes: list[str] = Field(default_factory=list)
    weather_context: dict[str, Any] | None = None
    batch_urgency_note: str | None = None
    combo_bundle: dict[str, Any] | None = None
    resolved_visit_date: date | None = None
    replacement_notices: list[str] = Field(default_factory=list)


class DiscoveryAnalyticsEventRequest(StrictSchema):
    """Client-side discovery interaction event (e.g., card viewed, provider link opened)."""

    event_type: DiscoveryEventType
    discovery_request_id: UUID | None = None
    recommendation_id: UUID | None = None
    experience_id: UUID | None = None
    session_key: str | None = Field(default=None, max_length=128)
    dedup_key: str | None = Field(default=None, max_length=180)
    metadata: dict[str, str] = Field(default_factory=dict)


class RecommendationDisplayedRequest(StrictSchema):
    """Record actual browser display/exposure of generated recommendation cards."""

    discovery_request_id: UUID
    recommendation_ids: list[UUID] = Field(min_length=1, max_length=3)
    session_key: str | None = Field(default=None, max_length=128)


class RecommendationDismissRequest(StrictSchema):
    """Optional 'Not for me' dismissal with structured non-punitive reason."""

    reason: RecommendationDismissalReason
    session_key: str | None = Field(default=None, max_length=128)


class GuestSessionClaimRequest(StrictSchema):
    """Authorize transfer of a guest discovery session to the newly authenticated user."""

    session_key: str = Field(min_length=4, max_length=128)
