# CRAYZME Authentication & Profile API Contract

All endpoints below require `Authorization: Bearer <firebase-id-token>` unless noted.

- `POST /api/v1/auth/bootstrap` — Verify Firebase ID token, resolve returning user or atomically provision new user (requires `terms_accepted`, `privacy_acknowledged`, `adult_eligibility_confirmed`). Rate-limited (`429`).
- `GET /api/v1/auth/session` — Verify token and return `{ authenticated, provisioned, provider, user }`.
- `POST /api/v1/auth/logout` — Acknowledge local client sign-out (`signed_out_locally`).
- `GET /api/v1/me` — Return authenticated user profile (`401` unauthenticated, `403` deleted/suspended).
- `PATCH /api/v1/me` — Update permitted fields (`display_name`, `home_city`, `locality`, `marketing_consent`). Protected fields rejected with `422`.
- `DELETE /api/v1/me` — Durable account deletion requiring `"DELETE MY ACCOUNT"` and recent authentication (`403 recent_auth_required` if stale).
- `GET /api/v1/me/preferences` — Retrieve saved preference profile.
- `PUT /api/v1/me/preferences` — Replace validated preference profile (categories validated against active `categories` table).
- `PATCH /api/v1/me/preferences` — Partially update selected preferences while preserving unspecified fields.
- `GET /api/v1/me/onboarding` — Return `{ onboarding_status, onboarding_version, completed_sections, missing_core_fields, ready_for_recommendations }`.
