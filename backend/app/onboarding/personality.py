"""Deterministic CRAYZ personality classification engine (zero LLM dependency)."""

from dataclasses import dataclass

from app.onboarding.personality_rules import (
    PERSONALITY_BY_ID,
    PERSONALITY_DEFINITIONS,
    PERSONALITY_RULE_VERSION,
    PersonalityDefinition,
)


@dataclass(frozen=True, slots=True)
class PersonalityInput:
    """Only non-sensitive exploration dimensions; excludes budget, city, and accessibility."""

    interests: tuple[str, ...]
    open_to_anything: bool = False
    difficulty: str | None = None
    experience_format: str | None = None
    exploration_preference: str | None = None
    companions: tuple[str, ...] = ()
    social_preferences: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class PersonalityClassification:
    primary_id: str
    primary_name: str
    secondary_id: str | None
    secondary_name: str | None
    short_description: str
    template_description: str
    icon_name: str
    visual_theme: str
    suggested_categories: tuple[str, ...]
    affinity_scores: dict[str, float]
    reason_codes: tuple[str, ...]
    rule_version: str


def _score_personality(defn: PersonalityDefinition, data: PersonalityInput) -> float:
    # Weights: Interests 60%, Experience Style 15%, Novelty 15%, Social 10%
    interest_score = 0.0
    if data.interests:
        matched = sum(1 for item in data.interests if item in defn.associated_interests)
        denom = max(1, min(len(data.interests), len(defn.associated_interests)))
        interest_score = min(1.0, matched / denom)
    elif data.open_to_anything and defn.id in {"CURIOUS_NOMAD", "WILDCARD_EXPLORER"}:
        interest_score = 0.7

    style_tokens = {tok for tok in (data.difficulty, data.experience_format) if tok is not None}
    style_score = 0.0
    if style_tokens:
        style_matches = sum(1 for tok in style_tokens if tok in defn.preferred_styles)
        style_score = style_matches / len(style_tokens)

    novelty_score = 0.0
    if data.exploration_preference and (
        data.exploration_preference in defn.novelty_affinities
        or (data.exploration_preference == "ADVENTUROUS" and defn.id == "WILDCARD_EXPLORER")
    ):
        novelty_score = 1.0

    social_tokens = set(data.companions) | set(data.social_preferences)
    social_score = 0.0
    if social_tokens:
        social_matches = sum(1 for tok in social_tokens if tok in defn.social_affinities)
        social_score = min(1.0, social_matches / max(1, len(social_tokens)))

    total = 0.60 * interest_score + 0.15 * style_score + 0.15 * novelty_score + 0.10 * social_score
    return round(total, 4)


def classify_crayz_personality(data: PersonalityInput) -> PersonalityClassification:
    """Deterministically classify a user's CRAYZ exploration personality."""
    has_signal = bool(
        data.interests
        or data.open_to_anything
        or data.exploration_preference
        or data.difficulty
        or data.experience_format
        or data.companions
    )

    scores: dict[str, float] = {
        defn.id: _score_personality(defn, data) for defn in PERSONALITY_DEFINITIONS
    }

    if not has_signal:
        nomad = PERSONALITY_BY_ID["CURIOUS_NOMAD"]
        return PersonalityClassification(
            primary_id=nomad.id,
            primary_name=nomad.display_name,
            secondary_id=None,
            secondary_name=None,
            short_description=nomad.short_description,
            template_description=nomad.template_description,
            icon_name=nomad.icon_name,
            visual_theme=nomad.visual_theme,
            suggested_categories=nomad.suggested_categories,
            affinity_scores=scores,
            reason_codes=("INSUFFICIENT_PREFERENCE_SIGNAL",),
            rule_version=PERSONALITY_RULE_VERSION,
        )

    ranked = sorted(
        PERSONALITY_DEFINITIONS,
        key=lambda d: (-scores[d.id], d.tie_order, d.id),
    )
    primary = ranked[0]
    second = ranked[1]

    # Do not fabricate a secondary personality if signal is weak or score is too low
    meaningful_secondary = (
        second
        if (len(data.interests) >= 2 or data.open_to_anything) and scores[second.id] >= 0.20
        else None
    )

    reasons: list[str] = []
    if data.interests:
        matched_interests = [i for i in data.interests if i in primary.associated_interests]
        if matched_interests:
            reasons.append(f"INTEREST_MATCH:{','.join(matched_interests)}")
    elif data.open_to_anything:
        reasons.append("OPEN_TO_ANYTHING_CURIOSITY")
    if data.exploration_preference:
        reasons.append(f"NOVELTY:{data.exploration_preference}")
    if data.experience_format:
        reasons.append(f"FORMAT:{data.experience_format}")
    if data.difficulty:
        reasons.append(f"EFFORT:{data.difficulty}")

    return PersonalityClassification(
        primary_id=primary.id,
        primary_name=primary.display_name,
        secondary_id=meaningful_secondary.id if meaningful_secondary else None,
        secondary_name=meaningful_secondary.display_name if meaningful_secondary else None,
        short_description=primary.short_description,
        template_description=primary.template_description,
        icon_name=primary.icon_name,
        visual_theme=primary.visual_theme,
        suggested_categories=primary.suggested_categories,
        affinity_scores=scores,
        reason_codes=tuple(reasons) if reasons else ("BALANCED_PROFILE_MATCH",),
        rule_version=PERSONALITY_RULE_VERSION,
    )
