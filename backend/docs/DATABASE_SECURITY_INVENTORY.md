# DATABASE SECURITY INVENTORY (Day 5 Batch A.1)

Runtime role `crayzme_app` has `rolsuper = false` and `rolbypassrls = false`.

| Table | Classification | RLS + FORCE | SELECT Policy | INSERT / UPDATE / DELETE | Account Deletion |
|---|---|---|---|---|---|
| `categories`, `providers`, `experiences`, `experience_categories`, `experience_media`, `experience_sources`, `experience_reviews` | Public catalogue / reference | No (public read) | Public / Admin | Admin-only service | Preserved |
| `users`, `user_identities`, `user_preferences` | Private user-owned | Yes (`FORCE`) | Owner / `auth_bootstrap` | Owner / `auth_bootstrap` | Soft-deleted + PII cleared |
| `discovery_conversations`, `discovery_messages`, `discovery_requests` | Private / Guest session-owned | Yes (`FORCE`) | Owner / matching `session_key` / `auth_bootstrap` | Owner / matching `session_key` / `auth_bootstrap` | Deleted on account deletion |
| `recommendations` | Private / Guest session-owned | Yes (`FORCE`) | Via owning `discovery_requests` / `auth_bootstrap` | Via owning `discovery_requests` / `auth_bootstrap` | Deleted via `discovery_requests` |
| `user_experience_signals`, `user_interest_affinities`, `journeys`, `journey_transition_logs`, `experience_visits`, `feedback`, `passport_stamps`, `xp_ledger`, `reward_entitlements`, `user_achievements` | Private user-owned | Yes (`FORCE`) | Owner / `auth_bootstrap` | Owner / `auth_bootstrap` | Deleted on account deletion |
| `completion_verification_requests`, `verification_evidence`, `reviewer_assignments`, `verification_decision_logs` | Restricted operational | Yes (`FORCE` on requests & evidence) | Owner / assigned reviewer / `auth_bootstrap` | Controlled workflow | Deleted + evidence files wiped |
| `discovery_analytics_events` | Aggregate analytics | Yes (`FORCE`) | Owner / matching `session_key` / `auth_bootstrap` | Controlled `INSERT`; `UPDATE`/`DELETE` `auth_bootstrap`-only | Unlinked & anonymized |
| `audit_events` | Security audit | Yes (`FORCE`) | `auth_bootstrap`-only | Controlled `INSERT`; `UPDATE`/`DELETE` denied (`false`) | Retained per audit policy |
| `achievements` | Reference data | No | Authenticated/Public read | Seed / Admin | Preserved |
