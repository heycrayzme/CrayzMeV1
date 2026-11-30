# CRAYZME V1 — Intelligent Nearest-Match Discovery

## 1. Root Cause of Zero Results for `"some adventure"`
1. In `crayzme_v1_dev`, none of the `12` verified and published pilot experiences currently carry the `adventure` category (`adventure` records exist only among the `22` unpublished draft experiences).
2. `_parse_deterministic_turn()` previously mapped `"some adventure"` to `requested_categories=["adventure"]` without distinguishing exploratory phrasing from a strict requirement.
3. `generate_recommendations()` passed `strict_categories=True` to `evaluate_eligibility()`, rejecting all `12/12` published experiences with `CATEGORY_UNAVAILABLE` and returning a dead-end empty response.

## 2. Four-Stage Recommendation Strategy (`v1.2.0`)
1. **Stage 1 — Exact Match (`EXACT`)**: Verified, published, safe experiences matching all requested categories and hard constraints.
2. **Stage 2 — Closest Match (`CLOSEST`)**: When `< 3` exact matches exist and `category_intent_strength != "HARD_REQUIREMENT"` (or `budget_is_hard=False`), evaluates eligible verified experiences against `similarity.py` (`v1.0.0`) using attribute-grounded category relationships and characteristics (`outdoor_exploration`, `physical_activity`, `novelty`, `nature_immersion`, etc.).
3. **Stage 3 — Alternative Discovery (`ALTERNATIVE`)**: Identifies eligible experiences matching underlying `motivations` or `novelty_preference` while keeping all safety, age, accessibility, exclusion, and hard limits intact.
4. **Stage 4 — Conversational Resolution (`NONE`)**: When `0` eligible matches exist under strict requirements (e.g., `"Only trekking"`), explains the blocking constraint, suggests 1–2 specific adjustments, sets `requires_user_confirmation=True`, and re-runs discovery only after confirmation.

## 3. Real Pilot Result for `"some adventure"`
- Returns `match_summary_type="CLOSEST"`, `3` verified outdoor experiences (`jakkur-lake`, `kr-market-flower-photography-walk`, `lalbagh-botanical-garden`), grounded explanations, and a constructive assistant reply.
- Zero unpublished records, zero indoor passive venues misclassified as outdoor adventure, and `AI_ENABLED=false` works deterministically.
