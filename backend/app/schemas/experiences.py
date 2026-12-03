"""Public experience catalogue schemas."""

from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import Field

from app.models.enums import InformationReportType
from app.schemas.common import PaginationMeta, StrictSchema


class ExperienceCategoryRef(StrictSchema):
    """Lightweight category reference attached to an experience."""

    slug: str
    name: str
    is_primary: bool


class ExperienceMediaPublic(StrictSchema):
    """Attribution-safe public media reference."""

    media_type: str
    url: str
    alt_text: str
    caption: str | None = None
    creator_name: str | None = None
    source_url: str | None = None
    attribution_text: str | None
    license_name: str | None
    width: int | None = None
    height: int | None = None
    is_primary: bool


class ExperienceProviderPublic(StrictSchema):
    """Public-only provider reference for hosted experiences (never confidential docs)."""

    name: str
    website: str | None
    public_contact: str | None
    eligibility_status: str


class ExperienceSourcePublic(StrictSchema):
    """Non-confidential verification source reference."""

    source_type: str
    source_title: str
    source_url: str | None
    observed_at: datetime | None
    verified_at: datetime | None


class ExperienceSummary(StrictSchema):
    """Public summary card representation of a verified, published experience."""

    id: UUID
    slug: str
    title: str
    short_description: str
    city: str
    state: str
    country: str
    locality: str | None = None
    location_name: str
    experience_type: str
    offering_type: str = "PERMANENT"
    estimated_cost_min_minor: int | None
    estimated_cost_max_minor: int | None
    currency: str
    cost_basis: str = "PER_PERSON"
    cost_type: str = "UNKNOWN"
    estimated_duration_minutes: int | None
    duration_max_minutes: int | None = None
    difficulty: str | None
    suitable_companions: list[str]
    categories: list[ExperienceCategoryRef]
    primary_media: ExperienceMediaPublic | None
    last_verified_at: datetime


class ExperienceDetail(ExperienceSummary):
    """Detailed public view of a verified, published experience."""

    detailed_description: str
    address_or_meeting_point: str | None = None
    latitude: Decimal | None
    longitude: Decimal | None
    schedule_summary: str | None = None
    operating_days: list[str] = Field(default_factory=list)
    event_start_at: datetime | None = None
    event_end_at: datetime | None = None
    entry_fee_minor: int | None = None
    equipment_fee_minor: int | None = None
    booking_fee_minor: int | None = None
    estimated_transport_cost_minor: int | None = None
    cost_inclusions: list[str] = Field(default_factory=list)
    cost_exclusions: list[str] = Field(default_factory=list)
    pricing_verified_at: datetime | None = None
    pricing_source: str | None = None
    pricing_confidence: str | None = None
    estimated_travel_duration_minutes: int | None
    travel_duration_assumptions: str | None
    transport_options: list[str]
    best_time_to_visit: str | None
    seasonality: str | None
    opening_hours: dict[str, object] | None
    access_restrictions: str | None
    safety_information: str | None
    safety_precautions: str | None = None
    accessibility_information: str | None
    accessibility_confirmed: bool = False
    age_min: int | None = None
    age_max: int | None = None
    age_suitability_confirmed: bool = False
    fitness_requirements: str | None = None
    indoor_outdoor: str | None = None
    weather_sensitive: bool = False
    how_to_reach: str | None = None
    public_transport_guidance: str | None = None
    parking_info: str | None = None
    what_to_carry: list[str] = Field(default_factory=list)
    preparation_instructions: str | None = None
    diy_instructions: str | None
    booking_instructions: str | None = None
    cancellation_policy: str | None = None
    external_booking_links: list[dict[str, str]]
    risk_level: str = "LOW"
    verification_scope: str | None = None
    evidence_confidence: str | None = None
    provider: ExperienceProviderPublic | None = None
    sources: list[ExperienceSourcePublic] = Field(default_factory=list)
    media_attribution: list[dict[str, str]]
    media_items: list[ExperienceMediaPublic]
    is_expired: bool = False
    temporal_status: str = "ACTIVE"
    applicable_dates: str | None = None
    live_advisories: list[dict[str, Any]] = Field(default_factory=list)
    verification_sources: list[dict[str, str]] = Field(default_factory=list)
    execution_mode: str = "IN_PERSON"
    grade_min: int | None = None
    grade_max: int | None = None
    supervision_required: bool = False
    learning_outcomes: list[str] = Field(default_factory=list)
    completion_criteria: list[str] = Field(default_factory=list)
    materials: list[dict[str, Any]] = Field(default_factory=list)
    recommended_products: list[dict[str, Any]] = Field(default_factory=list)
    mobility_options: list[dict[str, Any]] = Field(default_factory=list)
    cost_breakdown: dict[str, Any] | None = None
    readiness_checklist: dict[str, Any] | None = None
    enablement_summary: dict[str, Any] | None = None
    pulse_summary: dict[str, Any] | None = None


class ExperienceReportRequest(StrictSchema):
    report_type: InformationReportType
    description: str = Field(min_length=10, max_length=2000)


class ExperienceReportResponse(StrictSchema):
    id: UUID
    report_type: str
    status: str
    message: str


class ExperienceListResponse(StrictSchema):
    """Paginated list of verified, published experiences."""

    items: list[ExperienceSummary]
    pagination: PaginationMeta
    applied_filters: dict[str, str | None]
