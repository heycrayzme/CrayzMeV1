"""Validated structured schemas for optional LLM intent and privacy-filtered context."""

from datetime import date
from enum import StrEnum
from typing import Literal

from pydantic import Field

from app.models.enums import IndoorOutdoor
from app.schemas.common import StrictSchema


class ConversationalAction(StrEnum):
    NEW_DISCOVERY = "NEW_DISCOVERY"
    REFINE_DISCOVERY = "REFINE_DISCOVERY"
    REQUEST_DIFFERENT_RECOMMENDATIONS = "REQUEST_DIFFERENT_RECOMMENDATIONS"
    VIEW_CURRENT_PREFERENCES = "VIEW_CURRENT_PREFERENCES"
    PROPOSE_PERMANENT_PREFERENCE_CHANGE = "PROPOSE_PERMANENT_PREFERENCE_CHANGE"
    ASK_EXPERIENCE_QUESTION = "ASK_EXPERIENCE_QUESTION"
    EXPLAIN_RECOMMENDATION = "EXPLAIN_RECOMMENDATION"
    ASK_CLARIFICATION = "ASK_CLARIFICATION"
    RESET_CONVERSATION = "RESET_CONVERSATION"
    UNSUPPORTED_REQUEST = "UNSUPPORTED_REQUEST"


class ExtractedConstraintDelta(StrictSchema):
    """Structured constraints proposed by NLU/LLM and independently validated by backend."""

    requested_categories: list[str] = Field(default_factory=list, max_length=10)
    requested_activities: list[str] = Field(default_factory=list, max_length=10)
    understood_activity_label: str | None = Field(default=None, max_length=120)
    category_intent_strength: Literal["EXPLORATORY", "PREFERENCE", "HARD_REQUIREMENT"] = (
        "EXPLORATORY"
    )
    excluded_categories: list[str] = Field(default_factory=list, max_length=10)
    motivations: list[str] = Field(default_factory=list, max_length=10)
    clear_categories: bool = False
    available_minutes: int | None = Field(default=None, gt=0, le=2880)
    budget_max_minor: int | None = Field(default=None, ge=0, le=100_000_000)
    budget_is_hard: bool = True
    clear_budget: bool = False
    starting_locality: str | None = Field(default=None, max_length=160)
    max_distance_km: float | None = Field(default=None, gt=0, le=500)
    transport_modes: list[str] = Field(default_factory=list, max_length=6)
    companion_mode: Literal["SOLO", "PARTNER", "FAMILY", "FRIENDS", "SMALL_GROUPS"] | None = None
    group_size: int | None = Field(default=None, ge=1, le=50)
    age_of_youngest: int | None = Field(default=None, ge=0, le=120)
    accessibility_required: bool | None = None
    preferred_date: date | None = None
    indoor_outdoor_preference: IndoorOutdoor | None = None
    experience_format: Literal["DIY", "HOSTED", "BOTH"] | None = None
    difficulty_preference: Literal["EASY", "MODERATE", "CHALLENGING", "EXPERT"] | None = None
    novelty_preference: Literal["FAMILIAR", "BALANCED", "ADVENTUROUS"] | None = None


class LLMIntentProposal(StrictSchema):
    """Strict output contract for optional LLM intent extraction."""

    action: ConversationalAction
    constraints: ExtractedConstraintDelta = Field(default_factory=ExtractedConstraintDelta)
    proposed_permanent_changes: dict[str, object] = Field(default_factory=dict)
    clarification_question: str | None = Field(default=None, max_length=300)
    grounded_answer: str | None = Field(default=None, max_length=600)


class MinimizedAIContext(StrictSchema):
    """Privacy-minimized context sent to an external LLM (no PII, tokens, or full history)."""

    city: str
    active_overrides: dict[str, object] = Field(default_factory=dict)
    recent_turns: list[dict[str, str]] = Field(default_factory=list, max_length=4)
    current_page: str | None = Field(default=None, max_length=80)
    viewing_experience_slug: str | None = Field(default=None, max_length=160)
    viewing_experience_facts: dict[str, object] | None = None
