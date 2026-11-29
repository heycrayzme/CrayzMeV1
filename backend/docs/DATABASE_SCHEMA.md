# CRAYZME Database Schema

## Overview

- Engine: PostgreSQL (tested on PostgreSQL 18.6)
- Primary keys: UUIDv4 across all 19 entities
- Timestamps: `TIMESTAMPTZ` stored in UTC
- Monetary fields: `BIGINT` minor units (e.g., INR paise) — no floating-point columns
- Local development databases: `crayzme_v1_dev` and `crayzme_v1_test` owned by role `crayzme_app`

## Entities and Relationships

1. `users`: Core user accounts (`status`, `crayz_personality_type`, `onboarding_completed_at`).
2. `user_identities`: External auth subjects (`users.id` FK). Unique `(provider, provider_project_id, external_subject)`.
3. `user_preferences`: One preference profile per user (`users.id` unique FK). Enforces non-negative budget bounds and positive travel duration.
4. `categories`: Experience categories (`slug` unique, `name` unique).
5. `experiences`: Structured real-world experience catalogue with location, coordinates, cost bounds, duration, difficulty, companions, transport, hours, safety, accessibility, DIY instructions, and verification/publication state.
   - Publication gate constraint: `PUBLISHED` requires `verification_status = 'VERIFIED'`, `last_verified_at IS NOT NULL`, and `estimated_duration_minutes > 0`.
6. `experience_categories`: Many-to-many join between `experiences` and `categories` with `is_primary`.
7. `experience_media`: Attribution-tracked media items (`experiences.id` FK).
8. `experience_sources`: Verification evidence provenance (`experiences.id` FK).
9. `discovery_requests`: Guest or user discovery constraints (`users.id` nullable FK).
10. `recommendations`: `SAFE_BET`, `ADJACENT`, and `WILDCARD` outputs per `discovery_requests.id`.
11. `journeys`: Planned/active lifecycle (`SELECTED`, `GOING`, `COMPLETED`, `CANCELLED`).
12. `experience_visits`: Multiple visits allowed per `(user_id, experience_id)`, with separate `completion_verification_status` (`PENDING`, `VERIFIED`, `REJECTED`).
13. `feedback`: Post-visit ratings (`1..5` check constraint) linked to user, experience, and optional visit.
14. `passport_stamps`: Lifetime stamp per `(user_id, experience_id)` linked to `first_verified_visit_id`.
15. `xp_ledger`: Immutable XP transactions with unique `(user_id, idempotency_key)` and nonzero `xp_delta`.
16. `achievements`: Achievement definitions (`code` unique, `xp_reward >= 0`).
17. `user_achievements`: Unique `(user_id, achievement_id)` earned records.
18. `audit_events`: Internal audit log (never exposed through public APIs).
19. `information_reports`: Community/editorial issue reports on catalogue entries.
