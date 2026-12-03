"""Pydantic schemas for personal journeys, experience lifecycle, visits, and feedback."""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

JourneyStatusType = Literal["SAVED", "SELECTED", "PLANNED", "GOING", "COMPLETED", "CANCELLED"]
BookingStatusType = Literal[
    "NOT_APPLICABLE",
    "NOT_BOOKED",
    "BOOKING_LINK_OPENED",
    "USER_CONFIRMED",
    "PROVIDER_CONFIRMED",
    "CANCELLED",
]
CompanionModeType = Literal["solo", "partner", "friends", "family", "group"]
TransportPreferenceType = Literal[
    "car",
    "motorcycle",
    "public_transport",
    "walking",
    "cycling",
    "undecided",
]
WouldRepeatType = Literal["YES", "MAYBE", "NO"]
DissatisfactionReasonType = Literal[
    "PROVIDER_QUALITY",
    "COST_DISSATISFACTION",
    "ACCESSIBILITY_ISSUE",
    "LOGISTICS_ISSUE",
    "WEATHER_OR_CROWD",
    "ACTIVITY_NOT_ENJOYED",
]


class JourneyExperienceSummary(BaseModel):
    id: UUID
    slug: str
    title: str
    short_description: str | None = None
    primary_category: str | None = None
    primary_category_name: str | None = None
    neighborhood: str | None = None
    city: str | None = None
    duration_minutes: int | None = None
    cost_tier: str | None = None
    hero_image_url: str | None = None
    experience_type: str | None = None
    provider_name: str | None = None
    provider_website: str | None = None
    booking_instructions: str | None = None


class FeedbackRead(BaseModel):
    id: UUID
    visit_id: UUID | None = None
    rating: int | None = None
    would_repeat_choice: str | None = None
    would_repeat: bool | None = None
    positive_characteristics: list[str] = Field(default_factory=list)
    negative_characteristics: list[str] = Field(default_factory=list)
    dissatisfaction_reason: str | None = None
    comment: str | None = None
    skipped: bool = False
    created_at: datetime
    updated_at: datetime


class ExperienceVisitRead(BaseModel):
    id: UUID
    journey_id: UUID | None = None
    recommendation_id: UUID | None = None
    experience_id: UUID
    experience: JourneyExperienceSummary | None = None
    visit_number: int
    visited_at: datetime
    completion_source: str
    is_retrospective: bool
    completion_verification_status: str
    actual_duration_minutes: int | None = None
    actual_cost_minor: int | None = None
    companion_mode: str | None = None
    notes: str | None = None
    is_corrected: bool = False
    correction_reason: str | None = None
    feedback: FeedbackRead | None = None
    created_at: datetime


class JourneyItemRead(BaseModel):
    id: UUID
    experience_id: UUID
    experience: JourneyExperienceSummary | None = None
    status: str
    source_context: str
    recommendation_id: UUID | None = None
    recommendation_bucket: str | None = None
    planned_for: datetime | None = None
    planned_time: str | None = None
    companion_mode: str | None = None
    participant_count: int | None = None
    reminder_preference: str | None = None
    notes: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    cancelled_at: datetime | None = None
    transport_preference: str | None = None
    booking_status: str = "NOT_BOOKED"
    booking_link_opened_at: datetime | None = None
    booking_confirmed_at: datetime | None = None
    booking_provider_name: str | None = None
    booking_reference: str | None = None
    booking_amount_minor: int | None = None
    booking_participant_count: int | None = None
    booking_notes: str | None = None
    booking_cancelled_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class JourneyDashboardResponse(BaseModel):
    saved: list[JourneyItemRead] = Field(default_factory=list)
    planned: list[JourneyItemRead] = Field(default_factory=list)
    going: list[JourneyItemRead] = Field(default_factory=list)
    completed_visits: list[ExperienceVisitRead] = Field(default_factory=list)
    cancelled: list[JourneyItemRead] = Field(default_factory=list)
    stats: dict[str, int] = Field(default_factory=dict)


class SaveJourneyRequest(BaseModel):
    experience_id: UUID
    source_context: str = Field(default="EXPLORE", max_length=64)
    recommendation_id: UUID | None = None
    recommendation_bucket: str | None = Field(default=None, max_length=24)
    status: Literal["SAVED", "SELECTED"] = "SAVED"
    notes: str | None = Field(default=None, max_length=1000)


class PlanJourneyRequest(BaseModel):
    planned_for: datetime | None = None
    planned_time: str | None = Field(default=None, max_length=32)
    companion_mode: CompanionModeType | None = None
    participant_count: int | None = Field(default=None, ge=1, le=50)
    transport_preference: TransportPreferenceType | None = None
    reminder_preference: str | None = Field(default=None, max_length=32)
    notes: str | None = Field(default=None, max_length=1000)


class PlanExperienceRequest(PlanJourneyRequest):
    experience_id: UUID
    source_context: str = Field(default="EXPERIENCE_DETAIL", max_length=64)
    recommendation_id: UUID | None = None
    recommendation_bucket: str | None = Field(default=None, max_length=24)
    idempotency_key: str | None = Field(default=None, max_length=128)


class StartExperienceRequest(BaseModel):
    experience_id: UUID
    source_context: str = Field(default="EXPERIENCE_DETAIL", max_length=64)
    recommendation_id: UUID | None = None
    recommendation_bucket: str | None = Field(default=None, max_length=24)


class BookingLinkOpenedRequest(BaseModel):
    recommendation_id: UUID | None = None
    source_context: str = Field(default="EXPERIENCE_DETAIL", max_length=64)


class RecordBookingRequest(BaseModel):
    experience_id: UUID
    journey_id: UUID | None = None
    planned_for: datetime | None = None
    planned_time: str | None = Field(default=None, max_length=32)
    provider_name: str | None = Field(default=None, max_length=200)
    participant_count: int | None = Field(default=None, ge=1, le=50)
    amount_minor: int | None = Field(default=None, ge=0, le=10_000_000)
    booking_reference: str | None = Field(default=None, max_length=120)
    notes: str | None = Field(default=None, max_length=1000)
    source_context: str = Field(default="EXPERIENCE_DETAIL", max_length=64)
    recommendation_id: UUID | None = None
    recommendation_bucket: str | None = Field(default=None, max_length=24)
    idempotency_key: str | None = Field(default=None, max_length=128)


class ExperienceLifecycleResponse(BaseModel):
    experience_id: UUID
    active_journey: JourneyItemRead | None = None
    latest_cancelled_journey: JourneyItemRead | None = None
    latest_visit: ExperienceVisitRead | None = None
    latest_verification_id: UUID | None = None
    latest_verification_status: str | None = None
    passport_stamp_id: UUID | None = None
    passport_stamp_status: str | None = None
    repeat_visit_count: int = 0
    recommended_primary_action: str = "IM_GOING"


class CancelJourneyRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=300)


class CompleteJourneyRequest(BaseModel):
    visited_at: datetime | None = None
    actual_duration_minutes: int | None = Field(default=None, ge=1, le=1440)
    actual_cost_minor: int | None = Field(default=None, ge=0, le=10_000_000)
    companion_mode: CompanionModeType | None = None
    notes: str | None = Field(default=None, max_length=1000)
    idempotency_key: str | None = Field(default=None, max_length=128)


class RetrospectiveVisitRequest(BaseModel):
    experience_id: UUID
    visited_at: datetime
    actual_duration_minutes: int | None = Field(default=None, ge=1, le=1440)
    actual_cost_minor: int | None = Field(default=None, ge=0, le=10_000_000)
    companion_mode: CompanionModeType | None = None
    notes: str | None = Field(default=None, max_length=1000)
    idempotency_key: str | None = Field(default=None, max_length=128)


class CorrectVisitRequest(BaseModel):
    visited_at: datetime | None = None
    actual_duration_minutes: int | None = Field(default=None, ge=1, le=1440)
    actual_cost_minor: int | None = Field(default=None, ge=0, le=10_000_000)
    companion_mode: CompanionModeType | None = None
    notes: str | None = Field(default=None, max_length=1000)
    mark_cancelled: bool = False
    correction_reason: str = Field(min_length=3, max_length=300)


class PublicExperienceReviewItem(BaseModel):
    id: UUID
    author_name: str
    rating: int
    comment: str | None = None
    would_repeat_choice: str | None = None
    created_at: datetime


class ExperienceReviewsResponse(BaseModel):
    average_rating: float | None = None
    review_count: int = 0
    reviews: list[PublicExperienceReviewItem] = Field(default_factory=list)


class FeedbackSubmissionRequest(BaseModel):
    rating: int | None = Field(default=None, ge=1, le=5)
    would_repeat_choice: WouldRepeatType | None = None
    positive_characteristics: list[str] = Field(default_factory=list, max_length=10)
    negative_characteristics: list[str] = Field(default_factory=list, max_length=10)
    dissatisfaction_reason: DissatisfactionReasonType | None = None
    comment: str | None = Field(default=None, max_length=1500)
    skipped: bool = False


class NextExperienceRequest(BaseModel):
    mood: str | None = Field(default=None, max_length=64)
    budget: str | None = Field(default=None, max_length=32)
    companion_mode: CompanionModeType | None = None
    time_available_minutes: int | None = Field(default=None, ge=15, le=720)
    preferred_category: str | None = Field(default=None, max_length=64)
    novelty_mode: Literal["balanced", "fresh", "similar"] = "balanced"
