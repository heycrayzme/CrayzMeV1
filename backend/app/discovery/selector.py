"""Safe Bet, Adjacent, and Wildcard deterministic selection with diversity & explanations."""

import random
from dataclasses import dataclass

from app.discovery.eligibility import EligibleCandidate
from app.discovery.schemas import NormalizedIntentSummary
from app.discovery.scoring import score_experience
from app.models.enums import RecommendationBucket

_RNG = random.SystemRandom()

CATEGORY_ADJACENCY: dict[str, tuple[str, ...]] = {
    "nature": ("wildlife", "photography", "adventure", "wellness"),
    "wildlife": ("nature", "photography"),
    "adventure": ("nature", "wildlife", "local-exploration"),
    "photography": ("heritage", "nature", "local-exploration", "creative-experiences"),
    "heritage": ("culture", "local-exploration", "photography"),
    "culture": ("heritage", "food", "creative-experiences", "music-entertainment"),
    "food": ("creative-experiences", "culture", "local-exploration"),
    "creative-experiences": ("culture", "photography", "music-entertainment"),
    "science-learning": ("heritage", "culture", "creative-experiences"),
    "wellness": ("nature", "mindful-traveler", "creative-experiences"),
    "music-entertainment": ("culture", "social-experiences", "creative-experiences"),
    "social-experiences": ("food", "music-entertainment", "creative-experiences"),
    "local-exploration": ("heritage", "food", "photography"),
}


@dataclass(frozen=True, slots=True)
class ScoredCandidate:
    candidate: EligibleCandidate
    score: float
    components: dict[str, float]
    reason_codes: list[str]
    primary_category: str | None
    all_categories: set[str]


@dataclass(frozen=True, slots=True)
class SelectedRecommendation:
    bucket: RecommendationBucket
    rank_order: int
    scored: ScoredCandidate
    explanation: str


def _build_explanation(bucket: RecommendationBucket, scored: ScoredCandidate) -> str:
    exp = scored.candidate.experience
    cat_name = next(
        (link.category.name for link in exp.category_links if link.is_primary),
        "local",
    ).lower()
    reasons = set(scored.reason_codes)

    if bucket == RecommendationBucket.SAFE_BET:
        if "FITS_AVAILABLE_TIME" in reasons and "WITHIN_BUDGET" in reasons:
            return (
                f"This matches your interest in {cat_name} and fits your available time and budget."
            )
        if "FITS_AVAILABLE_TIME" in reasons:
            return f"This matches your interest in {cat_name} and fits your available time."
        return f"Strong match for your {cat_name} preferences with verified practical details."

    if bucket == RecommendationBucket.ADJACENT:
        return (
            f"This complements your preferences with a verified {cat_name} experience "
            "while respecting all your constraints."
        )

    return (
        f"This introduces a fresh {cat_name} activity while remaining within your "
        "budget, time, and safety constraints."
    )


def select_three_choices(
    candidates: list[EligibleCandidate],
    *,
    intent: NormalizedIntentSummary,
    personality_categories: tuple[str, ...],
) -> list[SelectedRecommendation]:
    """Select at most 3 distinct recommendations: Safe Bet, Adjacent, Wildcard."""
    if not candidates:
        return []

    scored_list: list[ScoredCandidate] = []
    for cand in candidates:
        total, comps, reasons = score_experience(
            cand.experience,
            intent=intent,
            distance_km=cand.distance_km,
            travel_minutes=cand.travel_minutes,
            personality_categories=personality_categories,
        )
        primary_cat = next(
            (link.category.slug for link in cand.experience.category_links if link.is_primary),
            None,
        )
        all_cats = {
            link.category.slug for link in cand.experience.category_links if link.category.is_active
        }
        scored_list.append(
            ScoredCandidate(
                candidate=cand,
                score=total,
                components=comps,
                reason_codes=reasons,
                primary_category=primary_cat,
                all_categories=all_cats,
            )
        )

    scored_list.sort(
        key=lambda s: (
            -(s.score + _RNG.uniform(-0.035, 0.035)),
            s.candidate.experience.slug,
        )
    )

    selected: list[SelectedRecommendation] = []
    used_ids = set()
    used_titles = set()
    used_primary_cats: set[str] = set()

    # 1. Safe Bet: highest-scoring eligible candidate
    safe_bet = scored_list[0]
    used_ids.add(safe_bet.candidate.experience.id)
    used_titles.add(safe_bet.candidate.experience.title.strip().lower())
    if safe_bet.primary_category:
        used_primary_cats.add(safe_bet.primary_category)
    selected.append(
        SelectedRecommendation(
            bucket=RecommendationBucket.SAFE_BET,
            rank_order=1,
            scored=safe_bet,
            explanation=_build_explanation(RecommendationBucket.SAFE_BET, safe_bet),
        )
    )

    remaining = [
        s
        for s in scored_list
        if s.candidate.experience.id not in used_ids
        and s.candidate.experience.title.strip().lower() not in used_titles
    ]
    if not remaining:
        return selected

    # 2. Adjacent: complementary category from CATEGORY_ADJACENCY (or second distinct category)
    anchor_cats = set(intent.requested_categories) | set(intent.interests) | used_primary_cats
    adjacent_targets: set[str] = set()
    for cat in anchor_cats:
        adjacent_targets.update(CATEGORY_ADJACENCY.get(cat, ()))

    adjacent_pick = next(
        (
            s
            for s in remaining
            if (s.all_categories & adjacent_targets) and s.primary_category not in used_primary_cats
        ),
        None,
    ) or next(
        (s for s in remaining if s.primary_category not in used_primary_cats),
        None,
    )

    if adjacent_pick is not None:
        used_ids.add(adjacent_pick.candidate.experience.id)
        used_titles.add(adjacent_pick.candidate.experience.title.strip().lower())
        if adjacent_pick.primary_category:
            used_primary_cats.add(adjacent_pick.primary_category)
        selected.append(
            SelectedRecommendation(
                bucket=RecommendationBucket.ADJACENT,
                rank_order=2,
                scored=adjacent_pick,
                explanation=_build_explanation(RecommendationBucket.ADJACENT, adjacent_pick),
            )
        )

    remaining = [
        s
        for s in scored_list
        if s.candidate.experience.id not in used_ids
        and s.candidate.experience.title.strip().lower() not in used_titles
    ]
    if not remaining:
        return selected

    # 3. Wildcard: meaningful novelty (different primary category when possible, else novel format)
    wildcard_pick = next(
        (s for s in remaining if s.primary_category not in used_primary_cats),
        None,
    )
    if wildcard_pick is None and len(intent.requested_categories) == 1:
        # Within-category novelty when user strictly requested a single category
        safe_type = safe_bet.candidate.experience.experience_type
        wildcard_pick = next(
            (s for s in remaining if s.candidate.experience.experience_type != safe_type),
            remaining[0],
        )
    elif wildcard_pick is None:
        wildcard_pick = remaining[0]

    selected.append(
        SelectedRecommendation(
            bucket=RecommendationBucket.WILDCARD,
            rank_order=len(selected) + 1,
            scored=wildcard_pick,
            explanation=_build_explanation(RecommendationBucket.WILDCARD, wildcard_pick),
        )
    )
    return selected
