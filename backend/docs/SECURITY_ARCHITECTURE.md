# CRAYZME Security Architecture (RLS & Pool Isolation)

## PostgreSQL Row-Level Security (RLS)

- `ENABLE ROW LEVEL SECURITY` and `FORCE ROW LEVEL SECURITY` are enforced on all user-owned private tables: `users`, `user_identities`, `user_preferences`, `xp_ledger`, `user_achievements`, `journeys`, `experience_visits`, `feedback`, `passport_stamps`, `discovery_requests`, `discovery_conversations`, `discovery_messages`, `user_interest_affinities`, and `user_experience_signals`.
- Policies isolate rows by `app.current_user_id` (authenticated users) or `app.current_session_key` (guest discovery sessions).
- Narrow `app.rls_context = 'auth_bootstrap'` is used exclusively during Firebase token-to-user resolution and immediately cleared before route execution.

## Runtime Database Role Privileges

- Runtime application role `crayzme_app` has `rolsuper = false`, `rolcreaterole = false`, `rolbypassrls = false`.
- Because `FORCE ROW LEVEL SECURITY` is enabled, even table owners cannot bypass RLS at runtime.

## Connection-Pool Identity Isolation

- SQLAlchemy `checkin` listener (`_reset_pool_connection_rls` in `app/core/database.py`) and `get_db_session` `finally` block reset `app.current_user_id`, `app.current_session_key`, and `app.rls_context` to `''` and roll back any uncommitted transaction before returning connections to the pool.

## Media Upload & Serving Security (Day 3 Final Closure)
- Admin-only upload (`POST /api/v1/admin/experiences/{id}/media`) enforces `5 MB` limit, binary magic-byte validation (`PNG`, `JPEG`, `WebP` only), SVG/executable rejection, `100px–4096px` dimension bounds, JPEG EXIF/APPn metadata stripping, and UUID filename generation.
- Public serving (`GET /media/experiences/{slug}/{filename}`) enforces strict slug/UUID regex matching, path-traversal prevention, `X-Content-Type-Options: nosniff`, and `Cache-Control: public, max-age=86400`.
- Private user journey media storage (`backend/storage/private/user_journeys`) is isolated from public static serving.
