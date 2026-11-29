"""Structured discovery request contract for Day 3 Ask CRAYZ (zero LLM dependency)."""

from datetime import date
from typing import Literal

from pydantic import Field

from app.schemas.common import StrictSchema


class StructuredDiscoveryIntent(StrictSchema):
    """Validated structured intent consumed by the Day 3 deterministic recommendation engine."""

    raw_query: str | None = Field(default=None, max_length=300)
    interests: list[str] = Field(default_factory=list, max_length=15)
    starting_city: str = Field(default="Bengaluru", min_length=1, max_length=120)
    starting_locality: str | None = Field(default=None, max_length=160)
    available_minutes: int | None = Field(default=None, gt=0, le=2880)
    budget_max_minor: int | None = Field(default=None, ge=0, le=100_000_000)
    budget_scope: Literal["TOTAL_WITH_TRAVEL", "ACTIVITY_ONLY", "FLEXIBLE"] | None = None
    companion_mode: str | None = Field(default=None, max_length=32)
    group_size: int | None = Field(default=None, ge=1, le=50)
    transport_modes: list[str] = Field(default_factory=list, max_length=6)
    novelty_preference: Literal["FAMILIAR", "BALANCED", "ADVENTUROUS"] | None = None
    difficulty_preference: Literal["EASY", "MODERATE", "CHALLENGING", "EXPERT"] | None = None
    experience_format: Literal["DIY", "HOSTED", "BOTH"] | None = None
    preferred_date: date | None = None
    quick_replies: list[str] = Field(default_factory=list, max_length=8)
    uses_saved_profile_defaults: bool = False
