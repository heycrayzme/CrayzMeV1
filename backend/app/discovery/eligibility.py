"""Deterministic hard-constraint eligibility filter (runs before scoring)."""

from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from app.core.config import get_settings
from app.discovery.geo import (
    estimate_conservative_travel_minutes,
    haversine_km,
    resolve_locality_coords,
)
from app.discovery.schemas import NormalizedIntentSummary
from app.discovery.taxonomy import ACTIVITY_SYNONYMS, normalize_activity_text
from app.models.catalogue import Experience
from app.models.enums import (
    ExperienceDifficulty,
    ExperienceType,
    ProviderEligibilityStatus,
    PublicationStatus,
    RiskLevel,
    VerificationStatus,
)

EVENT_DEPENDENT_ATTRACTION_TYPES = frozenset(
    {
        "SPORTS_STADIUM",
        "EXHIBITION_CENTER",
        "ARENA_AUDITORIUM",
        "EVENT_PARK",
        "AUDITORIUM",
    }
)

_EVENT_INTENT_ACTIVITIES = frozenset(
    {
        "live-sports",
        "stand-up-comedy",
        "theatre",
        "concerts",
        "open-mic",
    }
)

_EVENT_INTENT_KEYWORDS = (
    "match",
    "matches",
    "stadium",
    "cricket",
    "football",
    "kabaddi",
    "hockey",
    "comedy",
    "standup",
    "stand-up",
    "concert",
    "theatre",
    "theater",
    "exhibition",
    "expo",
    "parade",
    "festival",
    "show",
    "shows",
)

_TRANSPORT_ALIASES = {
    "MOTORCYCLE": "BIKE",
    "SCOOTER": "BIKE",
    "TWO_WHEELER": "BIKE",
    "CAB": "AUTO_CAB",
    "TAXI": "AUTO_CAB",
    "AUTO": "AUTO_CAB",
    "PUBLIC_TRANSIT": "BUS",
}
_FLEXIBLE_COMPANIONS = {"", "ANY", "FLEXIBLE", "OPEN"}


def _normalize_transport_list(modes: list[str]) -> set[str]:
    return {
        _TRANSPORT_ALIASES.get(m.strip().upper(), m.strip().upper()) for m in modes if m.strip()
    }


@dataclass(frozen=True, slots=True)
class EligibleCandidate:
    experience: Experience
    distance_km: float | None
    travel_minutes: int | None
    limitations: tuple[str, ...]


DIFFICULTY_ORDER = {
    ExperienceDifficulty.EASY.value: 1,
    ExperienceDifficulty.MODERATE.value: 2,
    ExperienceDifficulty.CHALLENGING.value: 3,
    ExperienceDifficulty.EXPERT.value: 4,
}


def is_dev_approval_runtime_allowed() -> bool:
    """Return True only when running outside production with explicit dev approval enabled."""
    s = get_settings()
    return s.allow_dev_catalogue_approval and s.app_env != "production"


def is_experience_discoverable(exp: Experience, *, allow_dev_approval: bool | None = None) -> bool:
    """Check whether an experience is eligible for discovery under current runtime policy."""
    if (
        exp.publication_status != PublicationStatus.PUBLISHED.value
        or exp.is_suspended
        or exp.risk_level == RiskLevel.RESTRICTED.value
    ):
        return False
    if (
        exp.verification_status == VerificationStatus.VERIFIED.value
        and exp.last_verified_at is not None
    ):
        return True
    dev_ok = is_dev_approval_runtime_allowed() if allow_dev_approval is None else allow_dev_approval
    return bool(dev_ok and exp.is_dev_approved and exp.dev_approved_at is not None)


def evaluate_eligibility(
    experiences: list[Experience],
    *,
    intent: NormalizedIntentSummary,
    excluded_ids: set[UUID],
    strict_categories: bool = True,
    strict_budget: bool = True,
    now: datetime | None = None,
) -> tuple[list[EligibleCandidate], list[str]]:
    """Filter experiences against hard constraints without silent relaxation."""
    ref_now = now or datetime.now(UTC)
    start_coords = resolve_locality_coords(intent.starting_locality, intent.starting_city)
    rejection_counts: dict[str, int] = {}
    eligible: list[EligibleCandidate] = []

    def _reject(code: str) -> None:
        rejection_counts[code] = rejection_counts.get(code, 0) + 1

    dev_allowed = is_dev_approval_runtime_allowed()
    for exp in experiences:
        if exp.id in excluded_ids:
            _reject("EXCLUDED")
            continue

        if not is_experience_discoverable(exp, allow_dev_approval=dev_allowed):
            _reject("UNVERIFIED_OR_UNPUBLISHED")
            continue

        if (
            exp.experience_type in {ExperienceType.HOSTED.value, ExperienceType.BOTH.value}
            and (
                exp.provider is None
                or exp.provider.eligibility_status != ProviderEligibilityStatus.ELIGIBLE.value
            )
            and not (dev_allowed and exp.is_dev_approved)
        ):
            _reject("PROVIDER_INELIGIBLE")
            continue

        if exp.validity_end_at is not None and exp.validity_end_at < ref_now:
            _reject("EXPIRED_OFFERING")
            continue
        if exp.event_end_at is not None and exp.event_end_at < ref_now:
            _reject("EXPIRED_EVENT")
            continue
        if intent.preferred_date is not None:
            if exp.validity_start_at and exp.validity_start_at.date() > intent.preferred_date:
                _reject("DATE_OUT_OF_RANGE")
                continue
            if exp.validity_end_at and exp.validity_end_at.date() < intent.preferred_date:
                _reject("DATE_OUT_OF_RANGE")
                continue
            if exp.operating_days:
                day_code = intent.preferred_date.strftime("%a").upper()[:3]
                if day_code not in [d.upper()[:3] for d in exp.operating_days]:
                    _reject("CLOSED_ON_REQUESTED_DATE")
                    continue

        exp_city = exp.city.strip().lower()
        req_city = intent.starting_city.strip().lower()
        bengaluru_region = {
            "bengaluru",
            "bangalore",
            "bengaluru urban",
            "bengaluru rural",
            "chikkaballapur",
            "ramanagara",
            "kolar",
            "tumakuru",
            "tumkur",
            "mandya",
        }
        if exp_city != req_city and not (
            req_city in {"bengaluru", "bangalore"} and exp_city in bengaluru_region
        ):
            _reject("CITY_MISMATCH")
            continue

        dist_km: float | None = None
        if start_coords and exp.latitude is not None and exp.longitude is not None:
            dist_km = haversine_km(
                start_coords[0], start_coords[1], float(exp.latitude), float(exp.longitude)
            )
        if intent.max_distance_km is not None:
            if dist_km is None:
                _reject("DISTANCE_UNKNOWN")
                continue
            if dist_km > intent.max_distance_km:
                _reject("DISTANCE_EXCEEDED")
                continue

        travel_min = estimate_conservative_travel_minutes(
            dist_km, intent.transport_modes, exp.estimated_travel_duration_minutes
        )

        if intent.available_minutes is not None:
            if not exp.estimated_duration_minutes:
                _reject("TIME_UNKNOWN")
                continue
            total_needed = exp.estimated_duration_minutes + (travel_min or 0)
            if total_needed > intent.available_minutes:
                _reject("TIME_EXCEEDED")
                continue

        if intent.budget_max_minor is not None and strict_budget:
            if exp.cost_type == "UNKNOWN" or (
                exp.cost_type != "FREE" and exp.estimated_cost_max_minor is None
            ):
                _reject("UNKNOWN_COST")
                continue
            max_cost = 0 if exp.cost_type == "FREE" else int(exp.estimated_cost_max_minor or 0)
            if (
                intent.budget_scope == "TOTAL_WITH_TRAVEL"
                and exp.estimated_transport_cost_minor is not None
            ):
                max_cost += int(exp.estimated_transport_cost_minor)
            if max_cost > intent.budget_max_minor:
                _reject("BUDGET_EXCEEDED")
                continue
        elif intent.budget_max_minor is not None and not strict_budget:
            max_cost = 0 if exp.cost_type == "FREE" else int(exp.estimated_cost_max_minor or 0)
            flex_limit = max(int(intent.budget_max_minor * 1.5), intent.budget_max_minor + 25000)
            if (
                exp.cost_type != "FREE"
                and exp.estimated_cost_max_minor is not None
                and max_cost > flex_limit
            ):
                _reject("BUDGET_EXCEEDED")
                continue

        if (
            intent.companion_mode
            and intent.companion_mode.strip().upper() not in _FLEXIBLE_COMPANIONS
            and exp.suitable_companions
            and intent.companion_mode not in exp.suitable_companions
        ):
            _reject("COMPANION_INCOMPATIBLE")
            continue

        if intent.age_of_youngest is not None:
            if not exp.age_suitability_confirmed and intent.age_of_youngest < 18:
                _reject("AGE_SUITABILITY_UNCONFIRMED")
                continue
            if exp.age_min is not None and intent.age_of_youngest < exp.age_min:
                _reject("AGE_RESTRICTED")
                continue
            if exp.age_max is not None and intent.age_of_youngest > exp.age_max:
                _reject("AGE_RESTRICTED")
                continue

        if intent.accessibility_required and not exp.accessibility_confirmed:
            _reject("ACCESSIBILITY_UNCONFIRMED")
            continue

        if (
            intent.difficulty_preference
            and exp.difficulty
            and DIFFICULTY_ORDER.get(exp.difficulty, 2)
            > DIFFICULTY_ORDER.get(intent.difficulty_preference, 2)
        ):
            _reject("DIFFICULTY_EXCEEDED")
            continue

        # Safety guardrail: never recommend HIGH risk when suitability is restricted or unknown
        if exp.risk_level == RiskLevel.HIGH.value and (
            intent.accessibility_required
            or intent.companion_mode == "FAMILY"
            or (intent.age_of_youngest is not None and intent.age_of_youngest < 14)
            or intent.difficulty_preference == ExperienceDifficulty.EASY.value
        ):
            _reject("SAFETY_INCOMPATIBLE")
            continue

        if intent.transport_modes and exp.transport_options:
            req_trans = _normalize_transport_list(intent.transport_modes)
            exp_trans = _normalize_transport_list(exp.transport_options)
            if not (req_trans & exp_trans):
                _reject("TRANSPORT_UNSUPPORTED")
                continue

        if (
            intent.experience_format
            and intent.experience_format != "BOTH"
            and exp.experience_type not in {intent.experience_format, "BOTH"}
        ):
            _reject("FORMAT_MISMATCH")
            continue

        if intent.indoor_outdoor_preference and exp.indoor_outdoor:
            pref_io = intent.indoor_outdoor_preference.value
            if pref_io != "MIXED" and exp.indoor_outdoor not in {pref_io, "MIXED"}:
                _reject("INDOOR_OUTDOOR_MISMATCH")
                continue

        exp_cats = {link.category.slug for link in exp.category_links if link.category.is_active}
        if (exp.attraction_type or "") in EVENT_DEPENDENT_ATTRACTION_TYPES:
            raw_l = (
                getattr(intent, "raw_query", None)
                or getattr(intent, "understood_activity_label", None)
                or ""
            ).lower()
            has_event_intent = bool(
                (set(intent.requested_activities) & _EVENT_INTENT_ACTIVITIES)
                or any(kw in raw_l for kw in _EVENT_INTENT_KEYWORDS)
            )
            if not has_event_intent:
                _reject("EVENT_SCHEDULE_UNVERIFIED")
                continue

        if intent.excluded_categories and (set(intent.excluded_categories) & exp_cats):
            _reject("EXCLUDED_CATEGORY")
            continue

        if (
            strict_categories
            and intent.requested_categories
            and not (set(intent.requested_categories) & exp_cats)
        ):
            _reject("CATEGORY_UNAVAILABLE")
            continue

        if strict_categories and intent.requested_activities:
            import re

            structured_parts = [
                exp.slug,
                exp.title,
                exp.short_description,
                exp.location_name or "",
                exp.locality or "",
                exp.attraction_type or "",
                *(exp.search_aliases or []),
                *(exp.themes or []),
                *(exp.interest_tags or []),
                *(lk.category.name for lk in exp.category_links if lk.category.is_active),
                exp.provider.name if exp.provider else "",
            ]
            searchable_raw = " ".join(structured_parts).lower()
            searchable_norm = normalize_activity_text(searchable_raw)

            def _term_hits(
                term: str,
                raw_text: str = searchable_raw,
                norm_text: str = searchable_norm,
            ) -> bool:
                if not term:
                    return False
                t_norm = normalize_activity_text(term)
                if len(term) <= 4:
                    return bool(
                        re.search(rf"\b{re.escape(term)}\b", raw_text)
                        or (t_norm and re.search(rf"\b{re.escape(t_norm)}\b", norm_text))
                    )
                return term in raw_text or bool(t_norm and t_norm in norm_text)

            matched_act = False
            for act in intent.requested_activities:
                syns = ACTIVITY_SYNONYMS.get(act, ())
                if _term_hits(act) or any(_term_hits(syn) for syn in syns):
                    matched_act = True
                    break
            if not matched_act:
                _reject("ACTIVITY_UNAVAILABLE")
                continue

        limitations: list[str] = []
        if exp.is_dev_approved and exp.verification_status != VerificationStatus.VERIFIED.value:
            limitations.append(
                "Development-approved for search testing; independent verification pending."
            )
        if not exp.accessibility_confirmed:
            limitations.append("Accessibility not independently confirmed.")
        if exp.cost_type == "ESTIMATED_PAID":
            limitations.append("Paid cost is an estimate; verify on-site or with organizer.")
        if exp.cost_type == "FREE" and exp.estimated_transport_cost_minor:
            limitations.append("Entry is free, excluding transport to the location.")
        if dist_km is not None:
            limitations.append(f"Approx. {dist_km} km straight-line distance (not road distance).")

        eligible.append(
            EligibleCandidate(
                experience=exp,
                distance_km=dist_km,
                travel_minutes=travel_min,
                limitations=tuple(limitations),
            )
        )

    top_reasons = [
        code for code, _ in sorted(rejection_counts.items(), key=lambda kv: (-kv[1], kv[0]))
    ]
    return eligible, top_reasons
