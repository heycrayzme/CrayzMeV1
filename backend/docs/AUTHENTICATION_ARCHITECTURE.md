# CRAYZME Authentication Architecture (Day 2 Batch A)

## Overview

- **Provider**: Firebase Authentication (`google.com` sign-in provider) encapsulated in `app/auth/firebase_provider.py` behind `AuthIdentityProvider`.
- **Verification**: Backend verifies Firebase ID tokens via `firebase_admin.auth.verify_id_token(..., check_revoked=True)` validating signature, expiry, `aud` (expected `FIREBASE_PROJECT_ID`), `sign_in_provider == "google.com"`, and `email_verified == True`.
- **Identity Mapping**: Authoritative key is `(provider, provider_project_id, external_subject)` in `user_identities`. Users are never merged by email alone.

## Atomic Provisioning & Concurrency

- `POST /api/v1/auth/bootstrap` creates `users`, `user_identities`, `user_preferences`, and `audit_events` inside a single atomic savepoint transaction.
- Concurrent registration requests for the same Firebase identity are protected by `uq_user_identities_provider_project_subject` in PostgreSQL and resolve cleanly to one internal user.
- When `PUBLIC_REGISTRATION_ENABLED=false`, returning users can still sign in, while new identities receive `403 registration_disabled`.

## Session, Logout & Deletion

- **Local Sign-out**: `POST /api/v1/auth/logout` acknowledges client-side SDK sign-out; existing bearer ID tokens remain valid until expiry unless globally revoked.
- **Account Deletion**: `DELETE /api/v1/me` requires explicit `"DELETE MY ACCOUNT"` confirmation and recent authentication (`auth_time <= RECENT_AUTH_MAX_AGE_SECONDS`). It marks `users.status = 'DELETED'`, clears PII, deletes `user_preferences`, sets `user_identities.revoked_at`, and deletes the Firebase user. Deleted accounts cannot be silently reprovisioned.

## Ask CRAYZ Readiness (Day 3)

- `GET /api/v1/me/onboarding` and `user_preferences` expose structured explicit fields (`preferred_categories`, `preferred_companion_modes`, `preferred_duration_minutes`, `budget_min_minor`/`max_minor`, `preferred_transport`, `exploration_preference`, `preferred_experience_format`) separately from `inferred_preferences`.
