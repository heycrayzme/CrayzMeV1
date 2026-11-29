"""Public experience catalogue schemas."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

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
    attribution_text: str | None
    license_name: str | None
    is_primary: bool


class ExperienceSummary(StrictSchema):
    """Public summary card representation of a verified, published experience."""

    id: UUID
    slug: str
    title: str
    short_description: str
    city: str
    state: str
    country: str
    location_name: str
    experience_type: str
    estimated_cost_min_minor: int | None
    estimated_cost_max_minor: int | None
    currency: str
    estimated_duration_minutes: int | None
    difficulty: str | None
    suitable_companions: list[str]
    categories: list[ExperienceCategoryRef]
    primary_media: ExperienceMediaPublic | None
    last_verified_at: datetime


class ExperienceDetail(ExperienceSummary):
    """Detailed public view of a verified, published experience."""

    detailed_description: str
    latitude: Decimal | None
    longitude: Decimal | None
    estimated_travel_duration_minutes: int | None
    travel_duration_assumptions: str | None
    transport_options: list[str]
    best_time_to_visit: str | None
    seasonality: str | None
    opening_hours: dict[str, object] | None
    access_restrictions: str | None
    safety_information: str | None
    accessibility_information: str | None
    diy_instructions: str | None
    external_booking_links: list[dict[str, str]]
    media_attribution: list[dict[str, str]]
    media_items: list[ExperienceMediaPublic]


class ExperienceListResponse(StrictSchema):
    """Paginated list of verified, published experiences."""

    items: list[ExperienceSummary]
    pagination: PaginationMeta
    applied_filters: dict[str, str | None]
