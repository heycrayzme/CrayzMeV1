"""Deterministic risk classification, material-change detection, and publication gating."""

from datetime import UTC, datetime

from app.models.catalogue import Experience
from app.models.enums import (
    ExperienceDifficulty,
    ExperienceType,
    ProviderEligibilityStatus,
    RiskLevel,
    VerificationStatus,
)

HIGH_RISK_CATEGORIES = {"adventure", "wildlife"}
MODERATE_RISK_CATEGORIES = {"nature", "heritage", "local-exploration", "photography"}
MATERIAL_FIELDS = {
    "city",
    "state",
    "locality",
    "location_name",
    "address_or_meeting_point",
    "latitude",
    "longitude",
    "experience_type",
    "provider_id",
    "estimated_cost_min_minor",
    "estimated_cost_max_minor",
    "cost_type",
    "entry_fee_minor",
    "equipment_fee_minor",
    "booking_fee_minor",
    "age_min",
    "age_max",
    "safety_information",
    "safety_precautions",
    "access_restrictions",
    "opening_hours",
    "validity_start_at",
    "validity_end_at",
    "risk_level",
}


def classify_risk_level(
    *,
    primary_category_slug: str | None,
    difficulty: str | None,
    indoor_outdoor: str | None,
    experience_type: str,
) -> str:
    """Deterministically classify baseline activity risk without hardcoded venue shortcuts."""
    if primary_category_slug in HIGH_RISK_CATEGORIES or difficulty in {
        ExperienceDifficulty.CHALLENGING.value,
        ExperienceDifficulty.EXPERT.value,
    }:
        return RiskLevel.HIGH.value

    if (
        primary_category_slug in MODERATE_RISK_CATEGORIES
        or indoor_outdoor == "OUTDOOR"
        or difficulty == ExperienceDifficulty.MODERATE.value
    ):
        return RiskLevel.MODERATE.value

    if indoor_outdoor == "INDOOR" and experience_type in {
        ExperienceType.HOSTED.value,
        ExperienceType.BOTH.value,
        ExperienceType.DIY.value,
    }:
        return RiskLevel.LOW.value

    return RiskLevel.LOW.value


def detect_material_changes(experience: Experience, updates: dict[str, object]) -> list[str]:
    """Return names of material fields whose values actually changed."""
    changed: list[str] = []
    for field_name, new_value in updates.items():
        if field_name not in MATERIAL_FIELDS:
            continue
        current_value = getattr(experience, field_name)
        if current_value != new_value:
            changed.append(field_name)
    return changed


def get_publication_blockers(experience: Experience, *, now: datetime | None = None) -> list[str]:
    """Return human-readable reasons preventing publication or public discovery."""
    ref_now = now or datetime.now(UTC)
    blockers: list[str] = []

    if experience.is_suspended:
        blockers.append("Experience is currently suspended.")
    if experience.verification_status != VerificationStatus.VERIFIED.value:
        blockers.append("Experience verification_status must be VERIFIED.")
    if experience.last_verified_at is None:
        blockers.append("last_verified_at timestamp is required.")
    if experience.risk_level == RiskLevel.RESTRICTED.value:
        blockers.append("RESTRICTED experiences cannot be published.")
    if not experience.estimated_duration_minutes or experience.estimated_duration_minutes <= 0:
        blockers.append("estimated_duration_minutes must be greater than 0.")
    if not (experience.safety_information or experience.safety_precautions):
        blockers.append("Safety information or safety precautions are required.")
    if not experience.suitable_companions:
        blockers.append("At least one suitable companion mode is required.")
    if experience.validity_end_at is not None and experience.validity_end_at < ref_now:
        blockers.append("Experience validity window has expired.")
    if experience.event_end_at is not None and experience.event_end_at < ref_now:
        blockers.append("Event end time has passed.")

    if experience.experience_type in {ExperienceType.HOSTED.value, ExperienceType.BOTH.value}:
        if experience.provider is None:
            blockers.append("Hosted experiences require an associated provider record.")
        elif experience.provider.eligibility_status != ProviderEligibilityStatus.ELIGIBLE.value:
            blockers.append("Associated provider is not ELIGIBLE.")

    if experience.risk_level == RiskLevel.HIGH.value:
        verified_sources = [s for s in experience.sources if s.verified_at is not None]
        if not verified_sources:
            blockers.append("HIGH risk experiences require at least one verified source record.")

    return blockers
