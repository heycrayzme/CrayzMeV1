"""Deterministic configuration-driven adaptive follow-up question rules (max 2)."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AdaptiveQuestionOption:
    id: str
    label: str


@dataclass(frozen=True, slots=True)
class AdaptiveQuestionRule:
    id: str
    trigger_dimension: str
    trigger_values: tuple[str, ...]
    prompt: str
    options: tuple[AdaptiveQuestionOption, ...]


ADAPTIVE_RULES: tuple[AdaptiveQuestionRule, ...] = (
    AdaptiveQuestionRule(
        id="photography_style",
        trigger_dimension="interests",
        trigger_values=("photography",),
        prompt="Which photography subjects excite you most?",
        options=(
            AdaptiveQuestionOption("LANDSCAPES", "Landscapes & Sunrise"),
            AdaptiveQuestionOption("WILDLIFE", "Wildlife & Birds"),
            AdaptiveQuestionOption("ARCHITECTURE", "Architecture & Heritage"),
            AdaptiveQuestionOption("STREET", "Street & Everyday Life"),
        ),
    ),
    AdaptiveQuestionRule(
        id="food_style",
        trigger_dimension="interests",
        trigger_values=("food",),
        prompt="What kind of food exploration sounds best?",
        options=(
            AdaptiveQuestionOption("LOCAL_BREAKFAST", "Classic Local Breakfasts"),
            AdaptiveQuestionOption("FILTER_COFFEE", "Filter Coffee & Cafes"),
            AdaptiveQuestionOption("STREET_FOOD", "Evening Street Food"),
            AdaptiveQuestionOption("ARTISAN_BAKERIES", "Artisan Bakeries & Markets"),
        ),
    ),
    AdaptiveQuestionRule(
        id="family_friendly",
        trigger_dimension="companions",
        trigger_values=("FAMILY",),
        prompt="Should we prioritize family-friendly experiences?",
        options=(
            AdaptiveQuestionOption("FAMILY_FRIENDLY_YES", "Yes, family-friendly"),
            AdaptiveQuestionOption("FAMILY_FRIENDLY_FLEXIBLE", "Either is fine"),
        ),
    ),
    AdaptiveQuestionRule(
        id="public_transport_walk",
        trigger_dimension="transport",
        trigger_values=("PUBLIC_TRANSPORT",),
        prompt="How much walking from a metro or bus stop works for you?",
        options=(
            AdaptiveQuestionOption("WALK_SHORT", "Up to 10 min walk"),
            AdaptiveQuestionOption("WALK_MEDIUM", "10–25 min walk is fine"),
        ),
    ),
)


def select_adaptive_questions(
    *,
    interests: list[str],
    companions: list[str],
    transport: list[str],
    max_questions: int = 2,
) -> list[AdaptiveQuestionRule]:
    """Deterministically select at most 2 optional contextual follow-up questions."""
    selected: list[AdaptiveQuestionRule] = []
    values_by_dim = {
        "interests": set(interests),
        "companions": set(companions),
        "transport": set(transport),
    }

    for rule in ADAPTIVE_RULES:
        if len(selected) >= max_questions:
            break
        dim_values = values_by_dim.get(rule.trigger_dimension, set())
        if any(trigger in dim_values for trigger in rule.trigger_values):
            selected.append(rule)

    return selected
