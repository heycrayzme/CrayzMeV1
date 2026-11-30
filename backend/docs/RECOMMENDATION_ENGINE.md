# CRAYZME Deterministic 3-Choice Recommendation Engine

Implemented in `backend/app/discovery/` (`schemas.py`, `geo.py`, `eligibility.py`, `scoring.py`, `selector.py`, `service.py`, `router.py`). Zero runtime LLM calls.

## Preference Precedence

1. Explicit current request (`intent`)
2. Confirmed guest session preferences (`session_preferences`)
3. Saved authenticated user preferences (`UserPreference` / `User.home_city`)
4. Neutral defaults (`starting_city="Bengaluru"`, `novelty_preference="BALANCED"`)

Personality (`crayz_personality_type`) contributes only as a 10% soft affinity weight and never restricts explicit category requests.

## Hard Constraint Filtering (`eligibility.py`)

Evaluated strictly before scoring without silent relaxation:
- Verification, publication, non-suspended, non-expired, and `ELIGIBLE` hosted provider
- City, optional straight-line Haversine distance (`geo.py`, never labeled road distance), and conservative travel + activity duration
- Maximum budget (excludes `UNKNOWN` cost when budget is constrained)
- Companions, confirmed age suitability, confirmed accessibility, difficulty, transport, format (`DIY`/`HOSTED`/`BOTH`), explicit categories, safety guardrails, and explicit exclusions

## Scoring (`SCORING_VERSION = "v1"`) & 3-Choice Selection (`selector.py`)

- **Weights**: `request_interest_match` (`0.35`), `time_budget_fit` (`0.20`), `geographic_convenience` (`0.15`), `companion_style_fit` (`0.10`), `saved_personality_affinity` (`0.10`), `evidence_freshness` (`0.10`). Zero commission/sponsorship bias.
- **3-Choice Output**: Maximum `3` distinct experiences (`SAFE_BET`, `ADJACENT` via `CATEGORY_ADJACENCY`, `WILDCARD`), returning `< 3` or `0` with user-controlled clarifications if insufficient eligible inventory exists.

## Nearest-Match & Similarity Extension (`v1.2.0` / `v1.0.0`)
- Added 4-stage discovery (`EXACT` -> `CLOSEST` -> `ALTERNATIVE` -> `CONVERSATIONAL RESOLUTION`) in `app/discovery/service.py` and `app/discovery/similarity.py`.
- Non-negotiable eligibility, publication/verification status, safety, age, accessibility, exclusions, and explicit hard limits are never relaxed automatically.
- Combined recommendations across all stages remain capped at 3 distinct experiences (`Safe Bet`, `Adjacent`, `Wildcard`).

## Activity-Level Nearest-Match Thresholds (`v1.1.0`)
- When `requested_activities` is populated, Stage 1 (`EXACT`) requires verified activity tag/title/description support, and Stage 2 (`CLOSEST`) requires `ACTIVITY_RELATED_ACTIVITIES` or `ACTIVITY_RELATED_CATEGORIES` relevance (never substituting parks or heritage walks for pub/nightlife queries).
