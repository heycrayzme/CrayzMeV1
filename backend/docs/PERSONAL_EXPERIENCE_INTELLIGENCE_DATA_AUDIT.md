# CRAYZME V1 — End-to-End Personal Experience Intelligence and Event Traceability Audit

**Audit Date:** 2026-11-30  
**Scope:** Read-only architecture, source code, database schema, RLS, and test-evidence audit of `D:\crayzme_v1` (commit `4ec1341`, Alembic head `e2a3b4c5d6f7`).  
**Constraint Compliance:** No application code, database records, or migrations were modified. Zero private user messages, personal records, tokens, or database credentials are included in this report.

---

## 1. Executive Summary

CRAYZME V1 has strong **relational foundations**, **PostgreSQL Row-Level Security (`ENABLE` + `FORCE`)** on 16 user-owned tables, **append-only XP/verification ledgers**, and **deterministic personal interest affinity learning** (`UserInterestAffinity` + `UserExperienceSignal`).

However, the audit identified **critical traceability and behavioral-capture gaps** between the backend data model and actual runtime emission:

1. **Broken UI-to-Recommendation Provenance (P1):** `RecommendationCardPayload` (`backend/app/discovery/service.py`) does not return `recommendation_id`, and `JourneySaveButton` (`frontend/src/components/journeys/journey-save-button.tsx`) never passes `recommendation_id`. Consequently, `journeys.recommendation_id` and `experience_visits.recommendation_id` remain `NULL` in real Explore UI flows (only populated when supplied directly in API tests), breaking end-to-end attribution back to `recommendations` and `discovery_requests` and preventing Explore-driven `VERIFIED_WILDCARD_COMPLETION` (+50 XP) in UI flows.
2. **Generated vs. Displayed Recommendations Indistinguishable (P1):** `recommendations` has no `was_displayed` / `displayed_at` column, and `RECOMMENDATION_VIEWED` is never emitted by `frontend/src` or `backend/app`.
3. **Unemitted Events & Missing Click Telemetry (P1/P2):** `EXTERNAL_PROVIDER_LINK_OPENED` is never emitted from `frontend/src/app/experiences/[slug]/page.tsx`. `DISCOVERY_REQUESTED`, `RECOMMENDATION_VIEWED`, `ALTERNATIVE_ACCEPTED`, `CONSTRAINT_CLARIFICATION_REQUESTED`, and `VERIFICATION_STARTED` exist in `DiscoveryEventType` / DB constraints but have zero emissions in `backend/app`. Explicit recommendation `DISMISSED` is in `UserExperienceSignal`'s check constraint (`valid_experience_signal_type`) but has no UI or API emission path.
4. **Account Deletion & RLS Coverage Gaps (P0):**
   - `delete_user_account` (`backend/app/auth/service.py`) soft-deletes `users` (`status = 'DELETED'`) and deletes 14 child tables, **but leaves `discovery_requests.user_id` and `discovery_analytics_events.user_id` non-null**, because `ON DELETE SET NULL` never fires on a soft-delete.
   - Live PostgreSQL `pg_class` inspection confirmed `recommendations`, `discovery_analytics_events`, and `audit_events` have `relrowsecurity = false, relforcerowsecurity = false` (`policies = []`).
   - `discovery_messages` has **no retention TTL, `retained_until` column, or purge job** (unlike `verification_evidence`, which enforces `evidence_retention_days = 30`).
5. **Lifecycle Overwrites (P1):** `delete_saved_journey` hard-deletes the `Journey` row without emitting `EXPERIENCE_UNSAVED`, and `plan_journey` / `cancel_journey` / `correct_visit` mutate `Journey` / `ExperienceVisit` in place without a dedicated `journey_transition_logs` history table.

---

## 2. Event-by-Event Audit (27 Required Events)

| # | Event | Source Module | Database Table | Persisted Fields | Related Identifiers | Privacy Protection | Test Evidence | Status | Recommended Remediation |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Initial onboarding preferences & personality | `backend/app/onboarding/service.py` | `users`, `user_preferences`, `user_interest_affinities`, `xp_ledger`, `user_achievements` | `crayz_personality_type`, `secondary_personality_type`, `personality_result_json`, `preferred_categories`, `budget_*`, `adaptive_answers`, `affinity_score=0.5` | `user_id` | RLS (`FORCE`) on all 5 tables | `test_onboarding_and_gamification.py`, `test_personality_and_completeness.py` | **IMPLEMENTED** | Add `personality_history` snapshot if retakes must preserve prior profiles. |
| 2 | Structured discovery request | `backend/app/discovery/service.py` | `discovery_requests`, `discovery_analytics_events` | `city`, `starting_locality`, `budget_max_minor`, `available_minutes`, `companion_mode`, `transport_preference`, `experience_format`, `strategy_version`, `recommendation_count` | `discovery_request_id`, `user_id` or `session_key` | RLS (`FORCE`) on `discovery_requests`; **NO RLS on `discovery_analytics_events`** | `test_catalogue_admin_and_discovery.py` | **PARTIAL** | Populate `destination_locality`, `request_context`, `correlation_id`; enable RLS on analytics/unlink on account deletion. |
| 3 | Ask CRAYZ user message & response (subject to retention) | `backend/app/discovery/conversations.py` | `discovery_conversations`, `discovery_messages` | `role`, `content`, `extracted_intent_json`, `temporary_overrides`, `last_intent_json` | `conversation_id`, `message_id`, `user_id` or `session_key`, `discovery_request_id` | RLS (`FORCE`) on both tables; deleted on `delete_user_account` | `test_rls_isolation_and_conversations.py` | **PARTIAL** | **No retention policy/TTL exists** for `discovery_messages` (`evidence_retention_days` only covers `verification_evidence`). Add `retained_until` + scheduled purge job. |
| 4 | Normalized search intention | `backend/app/discovery/service.py` | `discovery_requests`, `discovery_analytics_events` | `normalized_intent` (4 keys), `mood_tags`, `metadata_json.requested_activities`, `motivations` | `discovery_request_id` | RLS on `discovery_requests` | `test_day3_synchronization_and_taxonomy.py` | **PARTIAL** | Persist `requested_activities`, `motivations`, `understood_activity_label`, and `travel_radius_km` directly in `discovery_requests.normalized_intent`. |
| 5 | Explicit, temporary, and permanent preferences | `backend/app/auth/service.py`, `discovery/conversations.py`, `personal_intelligence/service.py` | `user_preferences`, `discovery_conversations`, `user_interest_affinities` | `user_preferences.*` (permanent), `temporary_overrides` (session/turn), `excluded_by_user`, `excluded_activities` | `user_id`, `conversation_id`, `session_key` | RLS (`FORCE`) on all 3 tables | `test_profile_and_preferences.py`, `test_day3_batch_b_acceptance.py` | **IMPLEMENTED** | Add `preference_change_logs` if historical preference drift analysis is needed. |
| 6 | Recommendations generated | `backend/app/discovery/service.py` | `recommendations`, `discovery_analytics_events` | `bucket`, `rank_order`, `score`, `rationale`, `explanation`, `reason_codes`, `component_scores`, `limitations` | `recommendation_id`, `discovery_request_id`, `experience_id` | **NO RLS on `recommendations` or `discovery_analytics_events`** | `test_catalogue_admin_and_discovery.py` | **PARTIAL** | Enable RLS (`FORCE`) on `recommendations` via `discovery_request_id` ownership and return `recommendation_id` in API response. |
| 7 | Recommendations actually displayed | `frontend/src/app/discover/page.tsx`, `frontend/src/app/explore/page.tsx` | `discovery_analytics_events` (`RECOMMENDATION_VIEWED` defined, never written) | None persisted | None | N/A | None | **MISSING** | Add `was_displayed` / `displayed_at` on `recommendations` and emit `RECOMMENDATION_VIEWED` from UI impression hook. |
| 8 | Recommendation classification, rank, and scoring version | `backend/app/discovery/service.py` | `recommendations`, `discovery_requests` | `bucket` (`SAFE_BET`/`ADJACENT`/`WILDCARD`), `rank_order`, `score`, `component_scores`, `strategy_version` | `recommendation_id`, `discovery_request_id` | RLS on `discovery_requests`, missing on `recommendations` | `test_catalogue_admin_and_discovery.py` | **IMPLEMENTED** | Store `similarity_model_version` separately on `recommendations` alongside `strategy_version`. |
| 9 | Recommendation selection and detail opening | `backend/app/journeys/service.py`, `discovery/service.py`, `frontend/src/app/discover/page.tsx` | `discovery_analytics_events`, `user_experience_signals`, `journeys` | `EXPERIENCE_DETAIL_OPENED`, `VIEWED`, `RECOMMENDATION_SELECTED` | `experience_id`, `discovery_request_id`, `journey_id` (`recommendation_id` omitted by UI) | RLS on `journeys` & `user_experience_signals` | `test_day4_batch_a_journey_and_intelligence.py` | **PARTIAL** | Return `recommendation_id` in `RecommendationCardPayload`; pass it on `EXPERIENCE_DETAIL_OPENED`, `JourneySaveButton`, and `/explore` card clicks. |
| 10 | Explicit recommendation rejection or dismissal | `backend/app/models/discovery.py` (`DISMISSED` in constraint) | `user_experience_signals` | None emitted | None | RLS on `user_experience_signals` | None | **MISSING** | Add "Not for me" / dismiss endpoint + UI control emitting `DISMISSED` with reason code and `recommendation_id`. |
| 11 | Discovery refinement | `backend/app/discovery/conversations.py` | `discovery_conversations`, `discovery_messages`, `discovery_requests` | `extracted_intent_json`, `temporary_overrides`, `last_intent_json` | `conversation_id`, `message_id`, `discovery_request_id` | RLS (`FORCE`) | `test_day3_nearest_match.py`, `test_day3_synchronization_and_taxonomy.py` | **IMPLEMENTED** | Link `parent_discovery_request_id` on `discovery_requests` to trace multi-turn refinement chains directly. |
| 12 | Zero-result searches and rejection reasons | `backend/app/discovery/service.py` | `discovery_requests`, `discovery_analytics_events` | `recommendation_count=0`, `unfulfilled_reason_codes`, `NO_MATCHING_EXPERIENCE`, `activity_gap`, `conflict_detected` | `discovery_request_id`, `user_id` / `session_key` | RLS on `discovery_requests` | `test_day3_nearest_match.py` | **IMPLEMENTED** | Add `CONSTRAINT_CLARIFICATION_REQUESTED` emission when clarification chips are presented. |
| 13 | Closest-match alternatives offered and accepted | `backend/app/discovery/service.py` | `discovery_requests`, `discovery_analytics_events` | `match_summary_type` (`CLOSEST`/`ALTERNATIVE`), `exact_match_available`, `closest_match_available` (`ALTERNATIVE_ACCEPTED` never emitted) | `discovery_request_id` | RLS on `discovery_requests` | `test_day3_nearest_match.py` | **PARTIAL** | Closest-match **offered** is persisted; **accepted** (`ALTERNATIVE_ACCEPTED`) is never emitted when a user selects/saves a closest-match card. |
| 14 | Experience saved and unsaved | `backend/app/journeys/service.py` | `journeys`, `user_experience_signals`, `discovery_analytics_events`, `xp_ledger` | `status='SAVED'`, `EXPERIENCE_SAVED`, `EXPERIENCE_FIRST_SAVED` (+10 XP); `delete_saved_journey` calls `db.delete(journey)` | `journey_id`, `user_id`, `experience_id` | RLS (`FORCE`) on `journeys`, `user_experience_signals`, `xp_ledger` | `test_day4_batch_a_journey_and_intelligence.py`, `test_day5_batch_a_gamification.py` | **PARTIAL** | **Unsaved:** `delete_saved_journey` hard-deletes the `Journey` row without emitting `EXPERIENCE_UNSAVED` or analytics. Soft-archive + emit `EXPERIENCE_UNSAVED`. |
| 15 | Experience planned and rescheduled | `backend/app/journeys/service.py` | `journeys`, `user_experience_signals`, `discovery_analytics_events`, `xp_ledger` | `planned_for`, `planned_time`, `companion_mode`, `participant_count`, `EXPERIENCE_PLANNED` | `journey_id`, `user_id`, `experience_id` | RLS (`FORCE`) | `test_day4_batch_a_journey_and_intelligence.py` | **PARTIAL** | `dedup_key=f"journey:{journey.id}:PLANNED"` prevents recording reschedule signals, and `plan_journey` overwrites `planned_for` without transition history. |
| 16 | Experience started | `backend/app/journeys/service.py` | `journeys`, `user_experience_signals` | `status='GOING'`, `started_at`, `EXPERIENCE_STARTED` | `journey_id`, `user_id`, `experience_id` | RLS (`FORCE`) | `test_day4_batch_a_journey_and_intelligence.py` | **IMPLEMENTED** | Emit `EXPERIENCE_STARTED` to `discovery_analytics_events` as well for funnel completeness. |
| 17 | Experience completed | `backend/app/journeys/service.py` | `journeys`, `experience_visits`, `user_experience_signals`, `discovery_analytics_events` | `status='COMPLETED'`, `completed_at`, `ExperienceVisit` (`visit_number`, `completion_source`, `idempotency_key`), `EXPERIENCE_COMPLETED` | `journey_id`, `visit_id`, `experience_id`, `recommendation_id` | RLS (`FORCE`) | `test_day4_batch_a_journey_and_intelligence.py` | **IMPLEMENTED** | Ensure UI save/plan passes `recommendation_id` so `ExperienceVisit.recommendation_id` is populated. |
| 18 | Experience cancelled | `backend/app/journeys/service.py` | `journeys`, `experience_visits`, `user_experience_signals` | `status='CANCELLED'`, `cancelled_at`, `is_corrected`, `correction_reason`, `EXPERIENCE_CANCELLED` | `journey_id`, `visit_id`, `user_id` | RLS (`FORCE`) | `test_day4_batch_a_journey_and_intelligence.py` | **IMPLEMENTED** | Add `EXPERIENCE_CANCELLED` to `DiscoveryEventType` for aggregate drop-off analytics. |
| 19 | Retrospective visits | `backend/app/journeys/service.py` | `experience_visits`, `user_experience_signals`, `discovery_analytics_events` | `is_retrospective=True`, `completion_source='RETROSPECTIVE'`, `visited_at` | `visit_id`, `user_id`, `experience_id` (`journey_id=NULL`, `recommendation_id=NULL`) | RLS (`FORCE`) | `test_day4_batch_a_journey_and_intelligence.py` | **IMPLEMENTED** | Distinct from recommendation-driven visits via `is_retrospective` and `completion_source`. |
| 20 | Feedback and feedback corrections | `backend/app/journeys/service.py` | `feedback`, `user_experience_signals`, `discovery_analytics_events`, `xp_ledger` | `rating`, `would_repeat_choice`, `positive_characteristics`, `negative_characteristics`, `dissatisfaction_reason`, `skipped`, `FEEDBACK_SUBMITTED`, `FEEDBACK_UPDATED` | `feedback_id`, `visit_id`, `experience_id`, `user_id` | RLS (`FORCE`) on `feedback`, `user_experience_signals`, `xp_ledger` | `test_day4_batch_a_journey_and_intelligence.py`, `test_day5_batch_a_gamification.py` | **PARTIAL** | `Feedback` updates overwrite prior values in place; add `feedback_revision_logs` if audit of rating changes is needed. |
| 21 | Completion verification | `backend/app/passport/service.py` | `completion_verification_requests`, `verification_evidence`, `verification_decision_logs`, `reviewer_assignments`, `discovery_analytics_events`, `audit_events` | `verification_method`, `status`, `assurance_level`, `evidence_consent_at`, `retained_until`, `VerificationDecisionLog` | `verification_id`, `visit_id`, `experience_id`, `user_id`, `assigned_reviewer_id` | RLS (`FORCE`) on requests & evidence; EXIF stripped; `no-store` streaming; 30-day retention | `test_day4_batch_b_passport_and_verification.py` | **IMPLEMENTED** | Emit `VERIFICATION_STARTED` if draft/upload initiation tracking is desired. |
| 22 | Passport stamp issuance, revocation, and reinstatement | `backend/app/passport/service.py` | `passport_stamps`, `xp_ledger`, `reward_entitlements`, `user_achievements`, `audit_events`, `discovery_analytics_events` | `stamp_code`, `status` (`ACTIVE`/`REVOKED`), `verified_visit_count`, `issued_at`, `revoked_at`, `reinstated_at`, `revocation_reason` | `passport_stamp_id`, `first_verified_visit_id`, `canonical_experience_id`, `user_id` | RLS (`FORCE`) on `passport_stamps`, `xp_ledger`, `reward_entitlements`, `user_achievements` | `test_day4_batch_b_passport_and_verification.py`, `test_day5_batch_a_gamification.py` | **IMPLEMENTED** | Retain `stamp_status_history` if multiple revoke/reinstate cycles must preserve every timestamp. |
| 23 | Repeat experience participation | `backend/app/journeys/service.py`, `passport/service.py` | `experience_visits`, `passport_stamps`, `user_experience_signals`, `discovery_analytics_events` | `visit_number > 1`, `verified_visit_count`, `EXPERIENCE_REPEATED`, `REPEAT_VISIT_VERIFIED` | `visit_id`, `passport_stamp_id`, `experience_id`, `user_id` | RLS (`FORCE`) | `test_day4_batch_b_passport_and_verification.py` | **IMPLEMENTED** | Already cleanly modeled and tested. |
| 24 | Personal interest affinity changes | `backend/app/personal_intelligence/affinity.py`, `service.py` | `user_interest_affinities`, `user_experience_signals`, `user_preferences` | `affinity_score` (`0..1`), `source`, `sample_count`, `excluded_by_user`, `last_signal_at` | `user_id`, `category_slug` | RLS (`FORCE`) | `test_day4_batch_a_journey_and_intelligence.py` | **IMPLEMENTED** | Add `affinity_history` snapshot if time-series taste evolution charts are needed. |
| 25 | XP and achievement events | `backend/app/gamification/reward_engine.py`, `service.py` | `xp_ledger`, `reward_entitlements`, `user_achievements`, `discovery_analytics_events`, `users` | `xp_delta`, `source_type`, `entitlement_key`, `status`, `earned_at`, `revoked_at` | `user_id`, `source_id`, `canonical_experience_id`, `original_ledger_entry_id` | RLS (`FORCE`) on all 3 tables | `test_day5_batch_a_gamification.py` | **IMPLEMENTED** | Already append-only, concurrency-safe (20 threads), and reversible. |
| 26 | Provider link clicks | `frontend/src/app/experiences/[slug]/page.tsx` | `discovery_analytics_events` (`EXTERNAL_PROVIDER_LINK_OPENED` defined, never written) | None emitted | None | N/A | None | **MISSING** | Wrap external directions / provider links in a client click tracker posting `EXTERNAL_PROVIDER_LINK_OPENED` with `experience_id` and `discovery_request_id`. |
| 27 | Unfulfilled user demand | `backend/app/discovery/service.py`, `admin/service.py` | `discovery_requests`, `discovery_analytics_events` | `unfulfilled_reason_codes`, `activity_gap`, `requested_categories`, `exact_match_available` | `discovery_request_id` | Aggregated in `list_catalogue_gaps` without user PII | `test_day3_synchronization_and_taxonomy.py` | **IMPLEMENTED** | Add `broad_locality` & `budget_band` aggregation to `list_catalogue_gaps` for supply planning. |

---

## 3. End-to-End Traceability Matrix

| Link in Chain | Upstream FK / ID | Downstream FK / ID | Actual Runtime Status |
|---|---|---|---|
| **Guest / User -> Conversation** | `users.id` / `session_key` | `discovery_conversations.user_id` / `session_key` | **Connected** |
| **Conversation -> Message -> Request** | `discovery_conversations.id` -> `discovery_messages.id` | `discovery_messages.discovery_request_id` -> `discovery_requests.id` | **Connected** |
| **Request -> Recommendation** | `discovery_requests.id` | `recommendations.discovery_request_id` + `experience_id` | **Connected** (at generation time) |
| **Recommendation -> Journey** | `recommendations.id` | `journeys.recommendation_id` | **BROKEN IN UI** (`RecommendationCardPayload` omits `recommendation_id`; `JourneySaveButton` never sends it) |
| **Journey -> Visit** | `journeys.id` | `experience_visits.journey_id` + `experience_visits.recommendation_id` | **Connected** (when `recommendation_id` exists on `Journey`) |
| **Visit -> Feedback** | `experience_visits.id` | `feedback.visit_id` (`UNIQUE (user_id, visit_id)`) | **Connected** |
| **Visit -> Verification -> Stamp** | `experience_visits.id` | `completion_verification_requests.visit_id` -> `passport_stamps.first_verified_visit_id` | **Connected** |
| **Stamp -> XP / Achievements** | `passport_stamps.id` / `canonical_experience_id` | `reward_entitlements`, `xp_ledger.canonical_experience_id`, `user_achievements` | **Connected** |
| **Cross-Request `correlation_id`** | HTTP `X-Correlation-ID` | Only persisted on `audit_events.correlation_id` | **GAP** (`discovery_requests`, `discovery_messages`, `discovery_analytics_events`, `journeys`, `experience_visits` lack `correlation_id`) |

**Distinguishing Origin Types:**
- **Retrospective visits:** `experience_visits.is_retrospective = true`, `completion_source = 'RETROSPECTIVE'`, `journey_id IS NULL`, `recommendation_id IS NULL`.
- **Direct catalogue selections:** `journeys.recommendation_id IS NULL`, `source_context = 'EXPERIENCE_DETAIL'` (though `source_context` is logged only in analytics/request, not persisted on `journeys`!).
- **Recommendation-driven visits:** Intended via `journeys.recommendation_id` and `experience_visits.recommendation_id`, currently `NULL` from UI until `RecommendationCardPayload` exposes `recommendation_id`.

---

## 4. Database Relationship & Lifecycle Assessment

1. **Catalogue & Preference Drift Resilience:**
   - `journeys.experience_title_snapshot` and `passport_stamps.experience_title_snapshot` + `category_snapshot` preserve display names/categories if catalogue entries are later edited.
   - `recommendations` stores `score`, `bucket`, `rank_order`, `reason_codes`, `component_scores`, and `limitations` at generation time, surviving future preference/catalogue changes.
   - `experiences` uses `ON DELETE RESTRICT` on `journeys`, `experience_visits`, `feedback`, `passport_stamps`, and `completion_verification_requests`, preventing accidental history deletion.
2. **Lifecycle Overwrites vs. History:**
   - `VerificationDecisionLog` preserves immutable verification state transitions.
   - `XPLedger` preserves immutable append-only XP awards, reversals (`XP_REVERSAL`), and reinstatements (`XP_REINSTATEMENT`).
   - **Gaps:** `journeys` overwrites `status`, `planned_for`, `planned_time`, and `notes` on reschedule/re-plan (`delete_saved_journey` deletes the row altogether); `feedback` overwrites ratings/comments on `PATCH`; `passport_stamps` overwrites `status` / `revoked_at` / `reinstated_at` in place.

---

## 5. Privacy, RLS, and Security Assessment

Live PostgreSQL inspection (`crayzme_v1_dev` via `crayzme_app` without `auth_bootstrap`) confirmed:
- **RLS + `FORCE RLS` Active (`relrowsecurity=true, relforcerowsecurity=true`):** `users`, `user_preferences`, `discovery_requests`, `discovery_conversations`, `discovery_messages`, `user_experience_signals`, `user_interest_affinities`, `journeys`, `experience_visits`, `feedback`, `completion_verification_requests`, `verification_evidence`, `passport_stamps`, `xp_ledger`, `reward_entitlements`, `user_achievements`.
- **Connection-Pool Identity Reset:** Verified in `backend/app/core/database.py` (`_reset_pool_connection_rls` on SQLAlchemy `"checkin"` event + `finally` reset in `get_db_session`).
- **Opt-Out & Reset:** `behavior_personalization_enabled = false` pauses behavioral affinity updates; `reset_personal_intelligence` marks prior `UserExperienceSignal.is_active_for_learning = false` and clears `excluded_by_user`/`excluded_activities` without deleting Journey/Passport history.
- **Public API Isolation:** No private journey, conversation, XP, or verification data is exposed via public endpoints.
- **Privacy Gaps Found:**
  1. **P0 — `recommendations`, `discovery_analytics_events`, `audit_events` lack PostgreSQL RLS (`relrowsecurity=false`).**
  2. **P0 — `delete_user_account` leaves `discovery_requests.user_id` and `discovery_analytics_events.user_id` intact** (because `users` is soft-deleted, `ON DELETE SET NULL` never triggers).
  3. **P0 — `discovery_messages` has no retention TTL / purge job** for raw conversational text.
  4. **P1 — Unconstrained `metadata_json` on `DiscoveryAnalyticsEvent`:** `record_discovery_analytics_event` accepts client-supplied `metadata` dict without an allowlist sanitizer stripping raw text.

---

## 6. Future CRAYZME Insights Readiness

| Analytical Dimension | Current Readiness | Notes & Prerequisites |
|---|---|---|
| Demand by activity & category | **Ready** | `discovery_analytics_events.metadata_json` (`requested_categories`, `requested_activities`, `motivations`). |
| Unfulfilled demand & supply gaps | **Ready** | `list_catalogue_gaps` already aggregates `exact_match_available = false` + `activity_gap`. |
| Demand by approximate locality | **Ready** | `broad_locality` in analytics + `starting_locality` on `discovery_requests`. |
| Budget & travel-distance preferences | **Partial** | `budget_band` / `time_band` in analytics; `travel_radius_km` exists on `user_preferences` but is not normalized onto `discovery_requests`. |
| Recommendation -> Selection -> Completion conversion | **Blocked** | Requires `recommendation_id` in `RecommendationCardPayload` + `RECOMMENDATION_VIEWED` impression tracking. |
| Experience satisfaction & repeat participation | **Ready** | `feedback` (`rating`, `would_repeat_choice`, characteristics) + `experience_visits` (`visit_number > 1`). |
| Provider referrals | **Blocked** | `EXTERNAL_PROVIDER_LINK_OPENED` is never emitted from the frontend. |

**Separation Principle:** Keep `user_interest_affinities`, `user_experience_signals`, `journeys`, `feedback`, and `discovery_messages` strictly private per-user (RLS); feed Insights exclusively from pseudonymized `discovery_analytics_events` (with `user_id` stripped/hashed and raw text excluded) and aggregate catalogue/visit counts.

---

## 7. Prioritized Implementation Backlog

### P0 — Security, Privacy & Critical Data Integrity
1. **Unlink/Anonymize `discovery_requests` and `discovery_analytics_events` in `delete_user_account`** (`user_id = NULL`, `session_key = NULL` on account deletion).
2. **Enable `ENABLE` + `FORCE ROW LEVEL SECURITY`** on `recommendations` (via `discovery_requests` ownership) and restrict `discovery_analytics_events` / `audit_events` access via RLS policies.
3. **Implement `discovery_messages` retention policy** (e.g., `conversation_retention_days` setting, `retained_until` column, and scheduled cleanup job matching `cleanup_expired_evidence`).

### P1 — Essential Personal Intelligence & Journey Traceability
4. **Return `recommendation_id` in `RecommendationCardPayload`** and pass it from `Explore` / `Discover` into `JourneySaveButton` and `EXPERIENCE_DETAIL_OPENED`.
5. **Emit `RECOMMENDATION_VIEWED`** and add `was_displayed` / `displayed_at` on `recommendations` to separate generated vs. displayed picks.
6. **Soft-archive unsaved journeys & emit `EXPERIENCE_UNSAVED`** in `delete_saved_journey` instead of hard-deleting `Journey` rows.
7. **Add `journey_transition_logs` (or reschedule signal keys)** so `plan_journey` reschedules and status transitions preserve full history.
8. **Add explicit recommendation dismissal (`DISMISSED`)** UI + endpoint and `ALTERNATIVE_ACCEPTED` / `CONSTRAINT_CLARIFICATION_REQUESTED` analytics emissions.
9. **Persist `correlation_id`** on `discovery_requests`, `discovery_messages`, `journeys`, and `experience_visits`, plus full `normalized_intent` fields (`requested_activities`, `motivations`, `travel_radius_km`).

### P2 — Product Analytics & Future Market Intelligence
10. **Track `EXTERNAL_PROVIDER_LINK_OPENED`** on experience detail external links.
11. **Enforce strict allowlist sanitization on `DiscoveryAnalyticsEvent.metadata_json`** to guarantee zero raw user text enters aggregate analytics.
12. **Extend `list_catalogue_gaps`** with `broad_locality`, `budget_band`, and `time_band` breakdowns for anonymized market opportunity analysis.


---

## 8. Day 5 Batch A.1 Remediation Status

| Finding ID | Original Severity | Root Cause | Implemented Remediation | Status |
|---|---|---|---|---|
| F-01 | P1 | `RecommendationCardPayload` omitted `recommendation_id` | Added `recommendation_id` to `RecommendationCardPayload` and `JourneySaveButton` / `?rec=` | **CLOSED** |
| F-02 | P1 | `RECOMMENDATION_DISPLAYED` / `was_displayed` missing | Added `was_displayed`/`displayed_at`, `POST /recommendations/displayed`, UI hook | **CLOSED** |
| F-03 | P1/P2 | `RECOMMENDATION_VIEWED`, `DISMISSED`, `EXTERNAL_PROVIDER_LINK_OPENED`, `ALTERNATIVE_ACCEPTED`, `CONSTRAINT_CLARIFICATION_REQUESTED`, `DISCOVERY_REQUESTED`, `DISCOVERY_REFINED` unemitted | Implemented centralized `emit_analytics_event`, dismissal UI/API, `ExternalProviderLink`, and backend emissions | **CLOSED** |
| F-04 | P0 | `recommendations`, `discovery_analytics_events`, `audit_events` lacked RLS | Enabled + forced operation-specific RLS policies in Alembic `f3b4c5d6e7a8` | **CLOSED** |
| F-05 | P0 | `delete_user_account` left `discovery_requests.user_id` & `discovery_analytics_events.user_id` | Updated `delete_user_account` to delete `DiscoveryRequest`/`Recommendation` and anonymize `DiscoveryAnalyticsEvent` | **CLOSED** |
| F-06 | P0 | `discovery_messages` lacked retention TTL & purge job | Added `CONVERSATION_RETENTION_DAYS=90`, `GUEST_SESSION_RETENTION_DAYS=7`, `app/discovery/retention.py`, and `DELETE /discovery/conversations` | **CLOSED** |
| F-07 | P1 | `delete_saved_journey` hard-deleted without `EXPERIENCE_UNSAVED`; `plan_journey` overwrote reschedules | Emitted `EXPERIENCE_UNSAVED` / `EXPERIENCE_RESCHEDULED` and added `journey_transition_logs` | **CLOSED** |
