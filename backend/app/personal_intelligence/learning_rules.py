"""Versioned deterministic learning weights, recency decay, and dissatisfaction rules."""

from __future__ import annotations

from datetime import UTC, datetime

LEARNING_RULE_VERSION = "pi-v1.0.0"

# Relative signal weights (Section 15)
SIGNAL_WEIGHTS: dict[str, float] = {
    "VIEWED": 0.5,
    "EXPERIENCE_VIEWED": 0.5,
    "SAVED_FOR_LATER": 2.0,
    "EXPERIENCE_SAVED": 2.0,
    "EXPERIENCE_UNSAVED": -2.0,
    "EXPERIENCE_PLANNED": 3.0,
    "EXPERIENCE_STARTED": 3.0,
    "EXPERIENCE_CANCELLED": -2.0,
    "COMPLETED": 5.0,
    "EXPERIENCE_COMPLETED": 5.0,
    "EXPERIENCE_COMPLETION_VERIFIED": 1.5,
    "EXPERIENCE_REPEATED": 3.0,
    "EXPLICIT_INTEREST_CONFIRMED": 15.0,
    "EXPLICIT_INTEREST_REMOVED": -10.0,
}

MAX_VIEWS_PER_CATEGORY = 3
MAX_REPEATS_PER_EXPERIENCE = 3

NON_ACTIVITY_DISSATISFACTION_REASONS = frozenset(
    {
        "PROVIDER_QUALITY",
        "COST_DISSATISFACTION",
        "ACCESSIBILITY_ISSUE",
        "LOGISTICS_ISSUE",
        "WEATHER_OR_CROWD",
    }
)


def compute_feedback_weight(
    *,
    rating: int,
    would_repeat_choice: str | None,
    dissatisfaction_reason: str | None,
    skipped: bool,
) -> float:
    """Compute bounded category affinity delta from visit feedback.

    Provider/cost/logistics/accessibility dissatisfaction does not suppress category affinity.
    """
    if skipped:
        return 0.0
    if rating >= 5:
        return 10.0 if would_repeat_choice != "NO" else 5.0
    if rating == 4:
        return 6.0 if would_repeat_choice == "YES" else 5.0
    if rating == 3:
        return 1.0
    # Negative rating (1 or 2)
    if dissatisfaction_reason in NON_ACTIVITY_DISSATISFACTION_REASONS:
        return 0.0
    return -8.0 if rating == 1 else -4.0


def recency_multiplier(event_at: datetime | None, *, now: datetime | None = None) -> float:
    """Apply stepped recency weighting without erasing older interests."""
    if event_at is None:
        return 1.0
    ref = now or datetime.now(UTC)
    ev = event_at if event_at.tzinfo is not None else event_at.replace(tzinfo=UTC)
    age_days = max(0.0, (ref - ev).total_seconds() / 86400.0)
    if age_days <= 30.0:
        return 1.0
    if age_days <= 90.0:
        return 0.75
    return 0.50


def normalize_affinity_score(base_score: float, weighted_delta: float) -> float:
    """Normalize onboarding base + weighted learning delta into [0.05, 0.99]."""
    raw = base_score + (weighted_delta / 40.0)
    return round(max(0.05, min(0.99, raw)), 4)
