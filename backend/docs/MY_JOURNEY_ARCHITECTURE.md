# My Journey Architecture (Day 4 Batch A)

CRAYZME transforms from an onboarding-only recommender into a private, continuous personal experience companion centered around `/journey`.

## Core Components
- **Backend Modules**:
  - `app/journeys/` (`schemas.py`, `service.py`, `router.py`): Validated lifecycle transitions, retrospective visits, controlled visit corrections, lightweight feedback, and `/me/discovery/next-experience`.
  - `app/personal_intelligence/` (`learning_rules.py`, `signals.py`, `affinity.py`, `service.py`): Deterministic, explainable affinity engine (`pi-v1.0.0`) with user review/correction/exclusion/toggle/reset controls.
  - `app/discovery/` (`service.py`, `conversations.py`): Respects `behavior_personalization_enabled`, `excluded_by_user`, `excluded_activities`, and `is_corrected` visit exclusions, plus 8 journey-aware deterministic Ask CRAYZ intents.
- **Database Tables**:
  - `journeys`, `experience_visits`, `feedback`, `user_experience_signals`, `user_interest_affinities`, and `user_preferences` (all protected by PostgreSQL RLS + `FORCE ROW LEVEL SECURITY` via `app.current_user_id`).
- **Frontend**:
  - `/journey` (`JourneyDashboard`): Private dashboard with `Discover my next CRAYZ`, `Going Now`, `Planned`, `Saved`, 3-step Completion & Feedback flow, chronological `Experience History`, and `Your CRAYZ is evolving` controls.
  - `JourneySaveButton`: Reusable `Save for later` / `Saved` toggle on `RecommendationCard` and `/experiences/[slug]`, redirecting guests cleanly to `/login?next=...`.
