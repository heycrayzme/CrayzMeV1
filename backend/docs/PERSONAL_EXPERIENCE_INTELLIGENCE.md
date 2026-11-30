# Personal Experience Intelligence (`pi-v1.0.0`)

`app/personal_intelligence/` provides a deterministic, transparent, LLM-free personal preference model stored privately per user.

## Signal Sources & Precedence
1. Current explicit discovery request (highest precedence).
2. Safety, age/companion, and verified-catalogue eligibility gates.
3. Active session overrides.
4. Explicit user exclusions (`excluded_by_user`, `excluded_activities`).
5. Learned category affinities (only when `behavior_personalization_enabled=True`).
6. Onboarding preferences & personality baseline.
7. Novelty & diversity balancing.

## User Transparency & Controls
- **View**: `GET /me/personal-intelligence` returns `"Your CRAYZ is evolving"` summary without exposing raw private notes.
- **Correct / Exclude**: `PATCH /me/personal-intelligence/preferences` supports `BOOST`, `REDUCE`, `EXCLUDE`, `INCLUDE`, plus `behavior_personalization_enabled` toggle and `excluded_activities`.
- **Reset**: `POST /me/personal-intelligence/reset` resets learned affinities back to onboarding baseline, marks `personalization_reset_at`, deactivates prior behavioral signals, and preserves all `ExperienceVisit` history.
