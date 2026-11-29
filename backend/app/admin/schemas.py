"""Schemas for admin experience management, verification reviews, providers, and imports."""

from datetime import datetime
from decimal import Decimal
from typing import Literal
from urllib.parse import urlparse
from uuid import UUID

from pydantic import Field, field_validator, model_validator

from app.models.enums import (
    ConfidenceLevel,
    CostBasis,
    CostType,
    ExperienceDifficulty,
    ExperienceType,
    IndoorOutdoor,
    OfferingType,
    ProviderEligibilityStatus,
    RiskLevel,
    SourceType,
)
from app.schemas.common import PaginationMeta, StrictSchema


def _validate_http_url(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    parsed = urlparse(cleaned)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("URL must use http or https scheme with a valid host.")
    return cleaned


class AdminProviderCreateRequest(StrictSchema):
    name: str = Field(min_length=2, max_length=200)
    website: str | None = Field(default=None, max_length=500)
    public_contact: str | None = Field(default=None, max_length=255)
    external_reference: str | None = Field(default=None, max_length=160)
    eligibility_status: ProviderEligibilityStatus = ProviderEligibilityStatus.PENDING
    verification_notes: str | None = Field(default=None, max_length=2000)

    @field_validator("website")
    @classmethod
    def _check_website(cls, value: str | None) -> str | None:
        return _validate_http_url(value)


class AdminProviderResponse(StrictSchema):
    id: UUID
    name: str
    website: str | None
    public_contact: str | None
    external_reference: str | None
    eligibility_status: str
    verification_notes: str | None
    created_at: datetime


class AdminSourceCreateRequest(StrictSchema):
    source_type: SourceType
    source_title: str = Field(min_length=2, max_length=255)
    source_url: str | None = Field(default=None, max_length=500)
    notes: str | None = Field(default=None, max_length=2000)
    observed_at: datetime | None = None
    verified_at: datetime | None = None
    is_confidential: bool = False

    @field_validator("source_url")
    @classmethod
    def _check_url(cls, value: str | None) -> str | None:
        return _validate_http_url(value)


class AdminSourceResponse(StrictSchema):
    id: UUID
    source_type: str
    source_title: str
    source_url: str | None
    notes: str | None
    observed_at: datetime | None
    verified_at: datetime | None
    is_confidential: bool


class AdminReviewRecordResponse(StrictSchema):
    id: UUID
    reviewer_user_id: UUID | None
    decision: str
    reason: str
    evidence_references: list[str]
    previous_verification_status: str
    new_verification_status: str
    previous_publication_status: str
    new_publication_status: str
    created_at: datetime


class AdminExperienceWriteRequest(StrictSchema):
    title: str = Field(min_length=3, max_length=200)
    slug: str = Field(min_length=3, max_length=160, pattern=r"^[a-z0-9-]+$")
    short_description: str = Field(min_length=10, max_length=400)
    detailed_description: str = Field(min_length=20, max_length=10000)
    primary_category_slug: str = Field(min_length=1, max_length=80, pattern=r"^[a-z0-9-]+$")
    secondary_category_slugs: list[str] = Field(default_factory=list, max_length=10)
    interest_tags: list[str] = Field(default_factory=list, max_length=20)

    country: str = Field(default="India", min_length=2, max_length=120)
    state: str = Field(default="Karnataka", min_length=2, max_length=120)
    city: str = Field(default="Bengaluru", min_length=2, max_length=120)
    locality: str | None = Field(default=None, max_length=160)
    location_name: str = Field(min_length=2, max_length=200)
    address_or_meeting_point: str | None = Field(default=None, max_length=1000)
    geographic_coverage: str | None = Field(default=None, max_length=160)
    location_precision: str | None = Field(default=None, max_length=32)
    latitude: Decimal | None = Field(default=None, ge=-90, le=90)
    longitude: Decimal | None = Field(default=None, ge=-180, le=180)

    experience_type: ExperienceType = ExperienceType.DIY
    offering_type: OfferingType = OfferingType.PERMANENT
    schedule_summary: str | None = Field(default=None, max_length=1000)
    operating_days: list[str] = Field(default_factory=list, max_length=7)
    event_start_at: datetime | None = None
    event_end_at: datetime | None = None
    validity_start_at: datetime | None = None
    validity_end_at: datetime | None = None
    provider_id: UUID | None = None

    estimated_cost_min_minor: int | None = Field(default=None, ge=0)
    estimated_cost_max_minor: int | None = Field(default=None, ge=0)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    cost_basis: CostBasis = CostBasis.PER_PERSON
    cost_type: CostType = CostType.UNKNOWN
    entry_fee_minor: int | None = Field(default=None, ge=0)
    equipment_fee_minor: int | None = Field(default=None, ge=0)
    booking_fee_minor: int | None = Field(default=None, ge=0)
    estimated_transport_cost_minor: int | None = Field(default=None, ge=0)
    cost_inclusions: list[str] = Field(default_factory=list, max_length=15)
    cost_exclusions: list[str] = Field(default_factory=list, max_length=15)
    pricing_verified_at: datetime | None = None
    pricing_source: str | None = Field(default=None, max_length=255)
    pricing_confidence: ConfidenceLevel | None = None

    estimated_duration_minutes: int | None = Field(default=None, gt=0, le=2880)
    duration_max_minutes: int | None = Field(default=None, gt=0, le=2880)
    preparation_minutes: int | None = Field(default=None, ge=0, le=480)
    estimated_travel_duration_minutes: int | None = Field(default=None, ge=0, le=720)
    travel_duration_assumptions: str | None = Field(default=None, max_length=500)
    difficulty: ExperienceDifficulty | None = None

    suitable_companions: list[str] = Field(default_factory=list, max_length=10)
    age_min: int | None = Field(default=None, ge=0, le=120)
    age_max: int | None = Field(default=None, ge=0, le=120)
    age_suitability_confirmed: bool = False
    accessibility_confirmed: bool = False
    fitness_requirements: str | None = Field(default=None, max_length=500)
    indoor_outdoor: IndoorOutdoor | None = None
    weather_sensitive: bool = False
    transport_options: list[str] = Field(default_factory=list, max_length=10)
    best_time_to_visit: str | None = Field(default=None, max_length=255)
    seasonality: str | None = Field(default=None, max_length=255)
    opening_hours: dict[str, object] | None = None
    access_restrictions: str | None = Field(default=None, max_length=1000)
    safety_information: str | None = Field(default=None, max_length=2000)
    safety_precautions: str | None = Field(default=None, max_length=2000)
    accessibility_information: str | None = Field(default=None, max_length=2000)
    how_to_reach: str | None = Field(default=None, max_length=2000)
    public_transport_guidance: str | None = Field(default=None, max_length=1000)
    parking_info: str | None = Field(default=None, max_length=500)
    what_to_carry: list[str] = Field(default_factory=list, max_length=20)
    preparation_instructions: str | None = Field(default=None, max_length=2000)
    diy_instructions: str | None = Field(default=None, max_length=4000)
    booking_instructions: str | None = Field(default=None, max_length=2000)
    cancellation_policy: str | None = Field(default=None, max_length=1000)
    external_booking_links: list[dict[str, str]] = Field(default_factory=list, max_length=5)

    risk_level: RiskLevel | None = None
    verification_scope: str | None = Field(default=None, max_length=120)
    verification_notes: str | None = Field(default=None, max_length=2000)
    evidence_confidence: ConfidenceLevel | None = None

    @model_validator(mode="after")
    def _validate_pairs(self) -> "AdminExperienceWriteRequest":
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("latitude and longitude must both be provided or both omitted.")
        if (
            self.estimated_cost_min_minor is not None
            and self.estimated_cost_max_minor is not None
            and self.estimated_cost_max_minor < self.estimated_cost_min_minor
        ):
            raise ValueError("estimated_cost_max_minor must be >= estimated_cost_min_minor.")
        if (
            self.estimated_duration_minutes is not None
            and self.duration_max_minutes is not None
            and self.duration_max_minutes < self.estimated_duration_minutes
        ):
            raise ValueError("duration_max_minutes must be >= estimated_duration_minutes.")
        for link in self.external_booking_links:
            if "url" in link:
                _validate_http_url(link["url"])
        return self


class AdminExperiencePatchRequest(StrictSchema):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    short_description: str | None = Field(default=None, min_length=10, max_length=400)
    detailed_description: str | None = Field(default=None, min_length=20, max_length=10000)
    locality: str | None = Field(default=None, max_length=160)
    location_name: str | None = Field(default=None, min_length=2, max_length=200)
    address_or_meeting_point: str | None = Field(default=None, max_length=1000)
    latitude: Decimal | None = Field(default=None, ge=-90, le=90)
    longitude: Decimal | None = Field(default=None, ge=-180, le=180)
    experience_type: ExperienceType | None = None
    offering_type: OfferingType | None = None
    schedule_summary: str | None = Field(default=None, max_length=1000)
    validity_start_at: datetime | None = None
    validity_end_at: datetime | None = None
    provider_id: UUID | None = None
    estimated_cost_min_minor: int | None = Field(default=None, ge=0)
    estimated_cost_max_minor: int | None = Field(default=None, ge=0)
    cost_basis: CostBasis | None = None
    cost_type: CostType | None = None
    estimated_duration_minutes: int | None = Field(default=None, gt=0, le=2880)
    duration_max_minutes: int | None = Field(default=None, gt=0, le=2880)
    difficulty: ExperienceDifficulty | None = None
    suitable_companions: list[str] | None = Field(default=None, max_length=10)
    age_min: int | None = Field(default=None, ge=0, le=120)
    age_max: int | None = Field(default=None, ge=0, le=120)
    age_suitability_confirmed: bool | None = None
    accessibility_confirmed: bool | None = None
    indoor_outdoor: IndoorOutdoor | None = None
    transport_options: list[str] | None = Field(default=None, max_length=10)
    safety_information: str | None = Field(default=None, max_length=2000)
    safety_precautions: str | None = Field(default=None, max_length=2000)
    accessibility_information: str | None = Field(default=None, max_length=2000)
    access_restrictions: str | None = Field(default=None, max_length=1000)
    how_to_reach: str | None = Field(default=None, max_length=2000)
    public_transport_guidance: str | None = Field(default=None, max_length=1000)
    diy_instructions: str | None = Field(default=None, max_length=4000)
    booking_instructions: str | None = Field(default=None, max_length=2000)
    what_to_carry: list[str] | None = Field(default=None, max_length=20)
    risk_level: RiskLevel | None = None
    verification_notes: str | None = Field(default=None, max_length=2000)


class AdminReviewDecisionRequest(StrictSchema):
    decision: Literal["APPROVE_VERIFY", "REQUEST_CHANGES", "REJECT"]
    reason: str = Field(min_length=5, max_length=2000)
    evidence_references: list[str] = Field(default_factory=list, max_length=20)
    verification_scope: str | None = Field(default=None, max_length=120)
    evidence_confidence: ConfidenceLevel = ConfidenceLevel.MEDIUM


class AdminActionReasonRequest(StrictSchema):
    reason: str = Field(min_length=5, max_length=2000)


class AdminExperienceSummary(StrictSchema):
    id: UUID
    slug: str
    title: str
    city: str
    locality: str | None
    experience_type: str
    offering_type: str
    risk_level: str
    verification_status: str
    publication_status: str
    is_suspended: bool
    last_verified_at: datetime | None
    validity_end_at: datetime | None
    publication_blockers: list[str]
    source_count: int
    updated_at: datetime


class AdminMediaItemResponse(StrictSchema):
    id: UUID
    media_type: str
    url: str
    alt_text: str
    caption: str | None = None
    creator_name: str | None = None
    source_url: str | None = None
    attribution_text: str | None = None
    license_name: str | None = None
    width: int | None = None
    height: int | None = None
    publication_status: str
    verification_status: str
    storage_backend: str
    display_order: int
    is_primary: bool


class AdminMediaPatchRequest(StrictSchema):
    alt_text: str | None = Field(default=None, min_length=3, max_length=300)
    caption: str | None = Field(default=None, max_length=300)
    creator_name: str | None = Field(default=None, max_length=200)
    source_url: str | None = Field(default=None, max_length=500)
    attribution_text: str | None = Field(default=None, max_length=300)
    license_name: str | None = Field(default=None, max_length=120)
    publication_status: Literal["PUBLISHED", "DRAFT", "ARCHIVED"] | None = None
    is_primary: bool | None = None

    @field_validator("source_url")
    @classmethod
    def _check_source_url(cls, value: str | None) -> str | None:
        return _validate_http_url(value)


class AdminExperienceDetail(AdminExperienceSummary):
    short_description: str
    detailed_description: str
    location_name: str
    address_or_meeting_point: str | None
    estimated_cost_min_minor: int | None
    estimated_cost_max_minor: int | None
    cost_basis: str
    cost_type: str
    estimated_duration_minutes: int | None
    difficulty: str | None
    suitable_companions: list[str]
    transport_options: list[str]
    safety_information: str | None
    safety_precautions: str | None
    accessibility_information: str | None
    diy_instructions: str | None
    booking_instructions: str | None
    verification_scope: str | None
    verification_notes: str | None
    evidence_confidence: str | None
    publication_decision_reason: str | None
    provider: AdminProviderResponse | None
    sources: list[AdminSourceResponse]
    reviews: list[AdminReviewRecordResponse]
    media_items: list[AdminMediaItemResponse] = Field(default_factory=list)


class AdminExperienceListResponse(StrictSchema):
    items: list[AdminExperienceSummary]
    pagination: PaginationMeta


class AdminImportRowError(StrictSchema):
    row_index: int
    slug: str | None
    error: str


class AdminImportRequest(StrictSchema):
    format: Literal["json", "csv"] = "json"
    dry_run: bool = True
    records: list[dict[str, object]] | None = None
    csv_text: str | None = Field(default=None, max_length=500_000)


class AdminImportResponse(StrictSchema):
    dry_run: bool
    total_rows: int
    created_count: int
    skipped_duplicates: int
    error_count: int
    errors: list[AdminImportRowError]
    created_slugs: list[str]
