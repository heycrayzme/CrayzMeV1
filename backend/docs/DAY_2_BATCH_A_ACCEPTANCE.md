# CRAYZME Day 2 Batch A Acceptance

- [x] Alembic migration `3f846726cb68_auth_profile_preferences.py` applied cleanly to `crayzme_v1_dev` and `crayzme_v1_test`.
- [x] `firebase-admin` provider boundary, token verification, revocation check, and rate limiting implemented.
- [x] Atomic user provisioning, returning-user resolution, registration flag, and PostgreSQL concurrency tests pass (`34/34` tests, `91.63%` coverage).
- [x] Profile, preferences (`PUT`/`PATCH`), onboarding readiness, and durable account deletion implemented and tested.
- [x] Frontend Firebase SDK integration, `/login`, `/signup`, `/profile`, `/profile/preferences`, `/profile/settings`, `/onboarding` welcome, and protected route guards implemented.
- [ ] Live Google browser sign-in pending dedicated `CRAYZME V1` Firebase project credentials (`backend/docs/FIREBASE_SETUP.md`).
