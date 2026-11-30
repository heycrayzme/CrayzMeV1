"""Configurable, attribute-grounded experience similarity and motivation matching."""

from __future__ import annotations

from dataclasses import dataclass

from app.discovery.taxonomy import (
    ACTIVITY_RELATED_ACTIVITIES,
    ACTIVITY_RELATED_CATEGORIES,
    ACTIVITY_SYNONYMS,
)
from app.models.catalogue import Experience

SIMILARITY_MODEL_VERSION = "v1.1.0"

# Canonical characteristic dimensions used for deterministic similarity without LLMs/vectors.
CATEGORY_CHARACTERISTICS: dict[str, tuple[str, ...]] = {
    "adventure": (
        "outdoor_exploration",
        "physical_activity",
        "novelty",
        "nature_immersion",
    ),
    "nature": (
        "outdoor_exploration",
        "nature_immersion",
        "relaxation",
        "photography",
    ),
    "wildlife": (
        "outdoor_exploration",
        "nature_immersion",
        "photography",
        "learning",
    ),
    "local-exploration": (
        "outdoor_exploration",
        "cultural_discovery",
        "heritage_exploration",
        "novelty",
    ),
    "heritage": (
        "heritage_exploration",
        "cultural_discovery",
        "learning",
        "photography",
    ),
    "culture": (
        "cultural_discovery",
        "heritage_exploration",
        "creativity",
        "learning",
    ),
    "creative-experiences": (
        "creativity",
        "novelty",
        "cultural_discovery",
        "learning",
    ),
    "photography": (
        "photography",
        "creativity",
        "outdoor_exploration",
        "cultural_discovery",
    ),
    "food": (
        "food_exploration",
        "cultural_discovery",
        "heritage_exploration",
        "social_interaction",
    ),
    "wellness": (
        "relaxation",
        "nature_immersion",
        "outdoor_exploration",
    ),
    "science-learning": (
        "learning",
        "novelty",
        "creativity",
    ),
    "social-experiences": (
        "social_interaction",
        "novelty",
        "cultural_discovery",
    ),
    "music-entertainment": (
        "cultural_discovery",
        "social_interaction",
        "creativity",
    ),
}

# Indicative related categories (must still be verified against actual experience attributes).
RELATED_CATEGORIES: dict[str, tuple[str, ...]] = {
    "adventure": ("nature", "wildlife", "local-exploration"),
    "heritage": ("culture", "photography", "local-exploration", "food"),
    "wellness": ("nature", "local-exploration"),
    "creative-experiences": ("photography", "culture", "science-learning"),
    "food": ("culture", "heritage", "local-exploration", "social-experiences"),
    "nature": ("wildlife", "wellness", "local-exploration", "photography"),
    "wildlife": ("nature", "photography", "local-exploration"),
    "culture": ("heritage", "creative-experiences", "photography", "food"),
    "photography": ("local-exploration", "nature", "heritage", "creative-experiences"),
    "local-exploration": ("heritage", "nature", "food", "photography"),
    "science-learning": ("creative-experiences", "culture"),
    "social-experiences": ("food", "music-entertainment", "local-exploration"),
    "music-entertainment": ("culture", "social-experiences", "creative-experiences"),
}

MOTIVATION_CHARACTERISTICS: dict[str, tuple[str, ...]] = {
    "EXCITEMENT": ("novelty", "physical_activity", "outdoor_exploration"),
    "RELAXATION": ("relaxation", "nature_immersion"),
    "ESCAPE_ROUTINE": ("novelty", "outdoor_exploration", "nature_immersion"),
    "FAMILY_TIME": ("learning", "nature_immersion", "cultural_discovery"),
    "LEARNING": ("learning", "heritage_exploration", "cultural_discovery"),
    "CHALLENGE": ("physical_activity", "novelty", "outdoor_exploration"),
    "UNFAMILIAR_PLACES": ("outdoor_exploration", "heritage_exploration", "novelty"),
    "PHYSICAL_ACTIVITY": ("physical_activity", "outdoor_exploration"),
    "SOCIAL_CONNECTION": ("social_interaction", "food_exploration", "cultural_discovery"),
    "TRY_SOMETHING_NEW": ("novelty", "creativity", "learning"),
}

CHARACTERISTIC_LABELS: dict[str, str] = {
    "outdoor_exploration": "outdoor exploration",
    "physical_activity": "an active walk or outing",
    "nature_immersion": "green open-air immersion",
    "novelty": "a fresh change of pace",
    "cultural_discovery": "local cultural discovery",
    "heritage_exploration": "local heritage stories",
    "creativity": "creative expression",
    "social_interaction": "shared social atmosphere",
    "relaxation": "a calm, unhurried pace",
    "learning": "hands-on discovery and learning",
    "photography": "visual & photography moments",
    "food_exploration": "local food & coffee culture",
}


@dataclass(frozen=True)
class SimilarityAssessment:
    """Attribute-grounded similarity outcome for closest/alternative matching."""

    score: float
    match_type: str  # "CLOSEST" | "ALTERNATIVE"
    matched_attributes: list[str]
    explanation: str


def extract_experience_characteristics(
    exp: Experience,
    exp_category_slugs: set[str],
) -> set[str]:
    """Derive actual experience characteristics grounded in verified attributes."""
    chars: set[str] = set()
    for slug in exp_category_slugs:
        chars.update(CATEGORY_CHARACTERISTICS.get(slug, ()))

    # Grounded attribute adjustments (never classify indoor passive venues as active outdoor).
    if exp.indoor_outdoor == "INDOOR":
        chars.discard("outdoor_exploration")
        chars.discard("nature_immersion")
    elif exp.indoor_outdoor in {"OUTDOOR", "MIXED"}:
        chars.add("outdoor_exploration")

    if exp.difficulty in {"MODERATE", "CHALLENGING", "EXPERT"} or (
        exp.estimated_duration_minutes is not None
        and exp.estimated_duration_minutes >= 90
        and exp.indoor_outdoor != "INDOOR"
    ):
        chars.add("physical_activity")
    elif exp.indoor_outdoor == "INDOOR" and exp.difficulty == "EASY":
        chars.discard("physical_activity")

    tags_lower = " ".join(t.lower() for t in (exp.interest_tags or []))
    if any(k in tags_lower for k in ("walk", "trail", "lake", "botanical", "bird", "cycle")):
        chars.add("outdoor_exploration")
    if any(k in tags_lower for k in ("art", "photo", "craft", "design", "mural")):
        chars.add("creativity")
    if any(k in tags_lower for k in ("calm", "peaceful", "morning", "garden", "lake")):
        chars.add("relaxation")
    if any(k in tags_lower for k in ("coffee", "food", "breakfast", "dosa")):
        chars.add("food_exploration")
    return chars


def compute_similarity_match(
    exp: Experience,
    exp_category_slugs: set[str],
    *,
    requested_categories: list[str],
    requested_activities: list[str] = (),
    motivations: list[str],
    novelty_preference: str | None,
) -> SimilarityAssessment | None:
    """Score attribute-grounded similarity for non-exact matches. Returns None if irrelevant."""
    exp_chars = extract_experience_characteristics(exp, exp_category_slugs)

    if requested_activities:
        searchable = " ".join(
            [exp.slug, exp.title, exp.short_description, *(exp.interest_tags or [])]
        ).lower()
        rel_acts: set[str] = set()
        rel_cats: set[str] = set()
        for act in requested_activities:
            rel_acts.update(ACTIVITY_RELATED_ACTIVITIES.get(act, ()))
            rel_cats.update(ACTIVITY_RELATED_CATEGORIES.get(act, ()))

        act_hit = any(
            (ra in searchable or any(syn in searchable for syn in ACTIVITY_SYNONYMS.get(ra, ())))
            for ra in rel_acts
        )
        cat_hit = bool(rel_cats & exp_category_slugs)
        if not act_hit and not cat_hit:
            return None
        # For adult/evening social activities (pub, nightlife), never match daytime heritage/parks.
        if (
            any(a in {"pub-activity", "nightlife"} for a in requested_activities)
            and not act_hit
            and (exp_category_slugs & {"nature", "heritage", "wildlife"})
        ):
            return None
        if act_hit:
            from app.discovery.taxonomy import ACTIVITY_LABELS

            rel_labels = [
                ACTIVITY_LABELS.get(ra, ra.replace("-", " ")) for ra in sorted(rel_acts)[:2]
            ]
            return SimilarityAssessment(
                score=0.78,
                match_type="CLOSEST",
                matched_attributes=list(rel_acts)[:3],
                explanation=(
                    f"Offers a closely related {' or '.join(rel_labels)} experience."
                    if rel_labels
                    else "Offers a closely related experience."
                ),
            )
        # Specific standalone activities must not fall back to generic category overlap alone.
        strict_rel_acts = {
            "go-karting",
            "motorsport",
            "swimming",
            "boating",
            "water-parks",
            "kayaking",
            "trekking",
            "tufting",
            "pottery",
            "painting",
            "running",
        }
        if any(a in strict_rel_acts for a in requested_activities):
            return None

    desired_chars: list[str] = []
    related_cat_set: set[str] = set()
    for req_cat in requested_categories:
        desired_chars.extend(CATEGORY_CHARACTERISTICS.get(req_cat, ()))
        related_cat_set.update(RELATED_CATEGORIES.get(req_cat, ()))
    for mot in motivations:
        desired_chars.extend(MOTIVATION_CHARACTERISTICS.get(mot, ()))

    desired_unique = list(dict.fromkeys(desired_chars))
    if not desired_unique and novelty_preference == "ADVENTUROUS":
        desired_unique = ["novelty", "outdoor_exploration", "creativity"]

    if not desired_unique:
        return None

    overlap = [c for c in desired_unique if c in exp_chars]
    cat_overlap = bool(related_cat_set & exp_category_slugs)

    # Guardrail: if adventure/outdoor was requested, an indoor easy museum is not a closest match.
    if (
        "adventure" in requested_categories
        and exp.indoor_outdoor == "INDOOR"
        and "physical_activity" not in exp_chars
    ):
        return None

    char_ratio = len(overlap) / max(len(desired_unique), 1)
    score = char_ratio * 0.75 + (0.25 if cat_overlap else 0.0)
    if exp.risk_level == "MODERATE" and "adventure" in requested_categories:
        score += 0.1

    if score < 0.25 or not overlap:
        return None

    match_type = "CLOSEST" if (cat_overlap or len(overlap) >= 2 or score >= 0.45) else "ALTERNATIVE"
    matched_labels = [CHARACTERISTIC_LABELS[c] for c in overlap[:3] if c in CHARACTERISTIC_LABELS]

    if matched_labels:
        joined = (
            f"{matched_labels[0]} and {matched_labels[1]}"
            if len(matched_labels) >= 2
            else matched_labels[0]
        )
        explanation = f"Offers {joined}."
    else:
        explanation = "Aligned with your current outing mood."

    return SimilarityAssessment(
        score=round(min(score, 0.99), 4),
        match_type=match_type,
        matched_attributes=overlap[:4],
        explanation=explanation,
    )
