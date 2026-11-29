# CRAYZME Threat Model (Day 3 Continuation)

| Threat | Mitigation | Verification |
|---|---|---|
| Cross-user IDOR on conversations, preferences, or journeys | Ownership checks in service + PostgreSQL `FORCE ROW LEVEL SECURITY` | `test_rls_isolation_and_conversations.py` |
| Catalogue Admin reading private consumer data | `ADMIN` role has zero RLS bypass; `app.current_user_id` binds only to admin's own UUID | Tested with `ADMIN` token & RLS binding |
| Connection-pool identity leakage across requests | SQLAlchemy `checkin` listener + `get_db_session` `finally` reset `app.current_user_id` / `app.current_session_key` / `app.rls_context` | Verified pool reuse test in `test_rls_isolation_and_conversations.py` |
| Unrestricted catalogue scraping | `GET /api/v1/experiences` returns `410`; `/explore` capped at 3 personalized picks | `test_experiences_api.py` + Playwright |
| Silent permanent preference mutation from chat | Ask CRAYZ writes only `temporary_overrides` until explicit `/confirm-preferences` | `test_ask_crayz_persistent_context_temp_vs_confirmed_and_cross_user_api_isolation` |
| Unpublished/expired/unsafe experience exposure | Publication gate + eligibility filter + `404` on direct slug | `test_catalogue_admin_and_discovery.py` |
