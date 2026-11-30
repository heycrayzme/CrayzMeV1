"""Versioned XP reward policy (xp-v1.0.0), daily caps, and entitlement key builders."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID
from zoneinfo import ZoneInfo

XP_POLICY_VERSION = "xp-v1.0.0"
PILOT_TIMEZONE = ZoneInfo("Asia/Kolkata")

MAX_EXPLORATION_REWARDS_PER_DAY = 5
MAX_EXPLORATION_XP_PER_DAY = 25
MAX_FEEDBACK_REWARDS_PER_DAY = 2

XP_REWARD_AMOUNTS: dict[str, int] = {
    "ONBOARDING_COMPLETED": 50,
    "PROFILE_COMPLETED": 25,
    "UNIQUE_EXPERIENCE_EXPLORED": 5,
    "EXPERIENCE_FIRST_SAVED": 10,
    "EXPERIENCE_FIRST_PLANNED": 20,
    "ELIGIBLE_FEEDBACK_SUBMITTED": 30,
    "UNIQUE_PASSPORT_STAMP_EARNED": 100,
    "FIRST_VERIFIED_CATEGORY": 50,
    "VERIFIED_WILDCARD_COMPLETION": 50,
}


def local_calendar_date(now: datetime | None = None) -> str:
    """Return YYYY-MM-DD in Asia/Kolkata for daily cap enforcement."""
    ref = now or datetime.now(UTC)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=UTC)
    return ref.astimezone(PILOT_TIMEZONE).date().isoformat()


def explore_entitlement_key(canonical_experience_id: UUID, local_date: str) -> str:
    return f"explore:{canonical_experience_id}:{local_date}"


def save_entitlement_key(canonical_experience_id: UUID) -> str:
    return f"save:{canonical_experience_id}:first"


def plan_entitlement_key(canonical_experience_id: UUID) -> str:
    return f"plan:{canonical_experience_id}:first"


def feedback_entitlement_key(visit_id: UUID) -> str:
    return f"feedback:{visit_id}:first"


def passport_entitlement_key(canonical_experience_id: UUID) -> str:
    return f"passport:{canonical_experience_id}:first"


def category_entitlement_key(category_slug: str) -> str:
    return f"category:{category_slug}:first_verified"


def wildcard_entitlement_key(canonical_experience_id: UUID) -> str:
    return f"wildcard:{canonical_experience_id}:first_verified"
