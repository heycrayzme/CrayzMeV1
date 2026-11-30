# CRAYZME Privacy & Personal Experience Intelligence Architecture

## 3-Choice-Only Consumer Model

- Unrestricted consumer catalogue browsing (`GET /api/v1/experiences`) is disabled (`410 Gone`).
- `/discover` and `/explore` both deliver at most **3 personalized recommendations** (`Safe Bet`, `Adjacent`, `Wildcard`) grounded in onboarding/profile preferences and Ask CRAYZ context.

## Persistent Ask CRAYZ & Preference Lifecycle

- **Private Session Context**: `discovery_conversations` and `discovery_messages` retain turns per authenticated `user_id` or guest `session_key`, isolated by PostgreSQL RLS.
- **Temporary vs. Permanent Changes**: Ask CRAYZ constraints update `temporary_overrides` on the conversation only. `UserPreference` is updated **only** when the user explicitly confirms (`POST /api/v1/discovery/conversations/{id}/confirm-preferences`).
- **Zero Runtime LLM**: Deterministic keyword/pattern extraction (`extract_deterministic_intent`) runs with zero external LLM calls.

## Personal Experience Intelligence Foundations (Day 4+ Readiness)

- `user_interest_affinities`: Stores deterministic category affinity scores (`ONBOARDING`, `COMPLETION`, `EXPLICIT`). Seeded on onboarding completion and explicit preference confirmation; completion-driven updates activate in Day 4+.
- `user_experience_signals`: Captures private user interaction signals (`VIEWED`, `DISMISSED`, `SAVED_FOR_LATER`, `COMPLETED`) without exposing private consumer history to admins or public APIs.

## Unfulfilled Demand Intelligence (Privacy-Preserving)
- `DiscoveryAnalyticsEvent` records `requested_categories`, `motivations`, `broad_locality`, `budget_band`, `time_band`, `exact_match_available`, `closest_match_available`, `match_summary_type`, and `unfulfilled_reason_codes` without storing raw conversation text or exposing individual user journeys.
