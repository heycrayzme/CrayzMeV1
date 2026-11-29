# CRAYZME Deterministic Personality & Completeness Rules

Rule version: `v1` (`backend/app/onboarding/personality_rules.py`, `backend/app/onboarding/completeness.py`).

## 9 CRAYZ Personality Types

1. `NATURE_EXPLORER` — Nature Explorer (tie order 1)
2. `ADRENALINE_SEEKER` — Adrenaline Seeker (tie order 2)
3. `CULTURE_HUNTER` — Culture Hunter (tie order 3)
4. `CREATIVE_SOUL` — Creative Soul (tie order 4)
5. `FOOD_WANDERER` — Food Wanderer (tie order 5)
6. `SPONTANEOUS_SPIRIT` — Spontaneous Spirit (tie order 6)
7. `MINDFUL_TRAVELER` — Mindful Traveler (tie order 7)
8. `SOCIAL_SPARK` — Social Spark (tie order 8)
9. `CURIOUS_OBSERVER` — Curious Observer (tie order 9, default fallback when no signals are provided)

## Weighted Scoring Model (100% Deterministic)

- **Interests (`60%`)**: Matches selected interests against each personality's `associated_interests`, with extra weight for `top_interest` and balanced distribution when `open_to_anything` is enabled.
- **Style (`15%`)**: Matches `experience_format` (`DIY`, `HOSTED`, `BOTH`) and `challenge_level` against `preferred_styles`.
- **Novelty (`15%`)**: Matches `exploration_preference` (`FAMILIAR`, `BALANCED`, `ADVENTUROUS`) against `novelty_affinities`.
- **Social (`10%`)**: Matches `companions` and `social_preferences` against `social_affinities`.
- **Excluded from Personality**: Budget, starting city, and accessibility needs are never used to classify personality.
- **Tie-breaking**: Highest total score wins; ties break deterministically by `tie_order`. Secondary personality is the next highest-scoring type.

## Profile Completeness Weights (Total = 100)

| Dimension | Weight |
|---|---|
| `interests` | 25 |
| `time_budget` | 15 |
| `budget` | 15 |
| `companions` | 10 |
| `starting_city` | 10 |
| `transport` | 10 |
| `novelty_preference` | 10 |
| `experience_format` | 5 |

Accessibility, exact address, marketing consent, and demographic data are excluded from completeness scoring.
