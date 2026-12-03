"""Versioned deterministic recommendation scoring (zero commission/LLM bias)."""

from datetime import UTC, datetime

from app.discovery.schemas import NormalizedIntentSummary
from app.models.catalogue import Experience

SCORING_VERSION = "v1"

SCORE_WEIGHTS = {
    "request_interest_match": 0.35,
    "time_budget_fit": 0.20,
    "geographic_convenience": 0.15,
    "companion_style_fit": 0.10,
    "saved_personality_affinity": 0.10,
    "evidence_freshness": 0.10,
}


def score_experience(
    exp: Experience,
    *,
    intent: NormalizedIntentSummary,
    distance_km: float | None,
    travel_minutes: int | None,
    personality_categories: tuple[str, ...],
    now: datetime | None = None,
) -> tuple[float, dict[str, float], list[str]]:
    """Compute normalized [0,1] component scores and weighted relevance score."""
    ref_now = now or datetime.now(UTC)
    reason_codes: list[str] = []

    exp_cats = {link.category.slug for link in exp.category_links if link.category.is_active}
    primary_cat = next(
        (link.category.slug for link in exp.category_links if link.is_primary),
        None,
    )
    exp_tags = set(exp.interest_tags or [])
    requested = set(intent.requested_categories) | set(intent.interests)

    # 1. Request & interest match (0.35)
    if not requested:
        req_score = 0.65
    else:
        overlap = len(requested & (exp_cats | exp_tags))
        req_score = min(1.0, overlap / max(1, min(len(requested), 2)))
        if primary_cat and primary_cat in requested:
            req_score = min(1.0, req_score + 0.2)
            reason_codes.append("PRIMARY_INTEREST_MATCH")
        elif overlap > 0:
            reason_codes.append("INTEREST_TAG_MATCH")

    # 2. Time & budget fit (0.20) - uses explicit or soft preference for ranking
    tb_parts: list[float] = []
    eff_minutes = intent.available_minutes or intent.soft_available_minutes
    if eff_minutes and exp.estimated_duration_minutes:
        total_min = exp.estimated_duration_minutes + (travel_minutes or 0)
        ratio = total_min / eff_minutes
        if ratio <= 0.85:
            tb_parts.append(1.0)
            reason_codes.append("FITS_AVAILABLE_TIME")
        else:
            tb_parts.append(max(0.35, 1.0 - (ratio - 0.85)))
            if ratio <= 1.0:
                reason_codes.append("FITS_AVAILABLE_TIME")
    else:
        tb_parts.append(0.65)

    eff_budget = (
        intent.budget_max_minor
        if intent.budget_max_minor is not None
        else intent.soft_budget_max_minor
    )
    if eff_budget is not None:
        if exp.cost_type == "FREE" or (exp.estimated_cost_max_minor or 0) == 0:
            tb_parts.append(1.0)
            reason_codes.append("FREE_EXPERIENCE")
        elif exp.estimated_cost_max_minor is not None:
            ratio = exp.estimated_cost_max_minor / max(1, eff_budget)
            tb_parts.append(max(0.3, 1.0 - 0.4 * ratio))
            if ratio <= 1.0:
                reason_codes.append("WITHIN_BUDGET")
    else:
        tb_parts.append(0.65)
    time_budget_score = sum(tb_parts) / len(tb_parts)

    # 3. Geographic convenience (0.15)
    if distance_km is None:
        geo_score = 0.6
    elif distance_km <= 5.0:
        geo_score = 1.0
        reason_codes.append("NEARBY_LOCATION")
    elif distance_km <= 15.0:
        geo_score = 0.8
    elif distance_km <= 40.0:
        geo_score = 0.6
    else:
        geo_score = 0.4

    # 4. Companion & style fit (0.10)
    cs_parts: list[float] = []
    if intent.companion_mode:
        cs_parts.append(1.0 if intent.companion_mode in exp.suitable_companions else 0.3)
        if intent.companion_mode in exp.suitable_companions:
            reason_codes.append("COMPANION_SUITABLE")
    else:
        cs_parts.append(0.65)

    if intent.experience_format and intent.experience_format != "BOTH":
        cs_parts.append(1.0 if exp.experience_type in {intent.experience_format, "BOTH"} else 0.3)
    else:
        cs_parts.append(0.75)
    companion_style_score = sum(cs_parts) / len(cs_parts)

    # 5. Saved personality affinity (0.10) - neutral 0.6 for guests without personality
    if not personality_categories:
        pers_score = 0.6
    else:
        pers_overlap = len(set(personality_categories) & exp_cats)
        pers_score = 1.0 if pers_overlap > 0 else 0.45
        if pers_overlap > 0:
            reason_codes.append("PERSONALITY_AFFINITY")

    # 6. Evidence quality & freshness (0.10)
    if exp.last_verified_at is not None:
        age_days = max(0, (ref_now - exp.last_verified_at).days)
        freshness = 1.0 if age_days <= 30 else 0.85 if age_days <= 90 else 0.65
    else:
        freshness = 0.5
    conf_bonus = {"HIGH": 1.0, "MEDIUM": 0.85, "LOW": 0.65}.get(exp.evidence_confidence or "", 0.75)
    evidence_score = round((freshness + conf_bonus) / 2, 4)

    components = {
        "request_interest_match": round(req_score, 4),
        "time_budget_fit": round(time_budget_score, 4),
        "geographic_convenience": round(geo_score, 4),
        "companion_style_fit": round(companion_style_score, 4),
        "saved_personality_affinity": round(pers_score, 4),
        "evidence_freshness": round(evidence_score, 4),
    }
    total = sum(components[k] * SCORE_WEIGHTS[k] for k in SCORE_WEIGHTS)
    if intent.starting_locality and distance_km is not None:
        if distance_km <= 3.0:
            total += 0.20
        elif distance_km <= 6.0:
            total += 0.08
    if (
        intent.novelty_preference == "ADVENTUROUS"
        or "TRY_SOMETHING_NEW" in (intent.motivations or [])
    ) and "nature" not in intent.requested_categories:
        if exp.experience_type == "HOSTED":
            total += 0.18
        att_lower = f"{exp.attraction_type or ''} {exp.title}".lower()
        if exp.cost_type == "FREE" and any(
            w in att_lower for w in ("park", "lake", "garden", "walk")
        ):
            total -= 0.35
    return round(max(0.0, min(1.2, total)), 4), components, list(dict.fromkeys(reason_codes))
