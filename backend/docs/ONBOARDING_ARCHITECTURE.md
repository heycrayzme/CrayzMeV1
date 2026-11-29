# CRAYZME Onboarding Architecture (Day 2, Batch B)

## Journeys Supported

1. **Guest Onboarding**:
   - Guest navigates to `/onboarding` via **Discover my CRAYZ**.
   - Draft state is persisted locally in `localStorage` with a 24-hour TTL (`crayzme_guest_onboarding_v1`), storing only non-sensitive preference choices (no tokens, no accessibility notes).
   - Guest personality preview is computed server-side via `POST /api/v1/onboarding/personality/preview` without writing user rows.
   - Guest can continue to `/discover` or sign in with Google; upon login, a safe transfer banner on `/onboarding` lets the user apply their draft to their authenticated account.
2. **Authenticated Onboarding**:
   - Logged-in users without completed onboarding are directed to `/onboarding`.
   - Step progress is saved via `PATCH /api/v1/me/onboarding/progress` with optimistic concurrency (`onboarding_state_version`).
   - Completion runs inside a single PostgreSQL transaction (`POST /api/v1/me/onboarding/complete`): persists preferences, computes personality + completeness, sets `onboarding_completed = True`, and awards initial XP + achievement idempotently.
3. **Returning User**:
   - `GET /api/v1/me/onboarding` returns persisted state, personality result, and completeness.
   - Completed users are not forced back through onboarding and can edit preferences, recalculate personality, or retake the quiz from `/profile`.

## Endpoints

- `GET /api/v1/onboarding/config` (public): Returns interest taxonomy, 9 personality definitions, level thresholds, and adaptive question definitions.
- `POST /api/v1/onboarding/personality/preview` (public): Stateless deterministic personality + completeness preview for guests.
- `GET /api/v1/me/onboarding` (authenticated): Returns user onboarding state, personality, completeness, and gamification summary.
- `PATCH /api/v1/me/onboarding/progress` (authenticated): Saves partial step progress, tracks `onboarding_last_step` and `onboarding_skipped_sections`, increments `onboarding_state_version`.
- `POST /api/v1/me/onboarding/complete` (authenticated): Finalizes onboarding transactionally and awards first-completion rewards once.
- `POST /api/v1/me/onboarding/recalculate-personality` (authenticated): Re-evaluates personality from saved preferences without re-awarding onboarding XP.
- `PATCH /api/v1/me/onboarding/display-personality` (authenticated): Updates `preferred_display_personality` (`PRIMARY` or `SECONDARY`).

## Data & Concurrency Safeguards

- `User.onboarding_state_version` guards against out-of-order/stale progress updates.
- `POST /api/v1/me/onboarding/complete` uses `SELECT ... FOR UPDATE` on the user row plus unique DB constraints on `xp_ledger` (`idempotency_key`) and `user_achievements` (`user_id, achievement_id`).
- `backend/app/discovery/schemas.py` defines `StructuredDiscoveryIntent` for Day 3 recommendation integration.
