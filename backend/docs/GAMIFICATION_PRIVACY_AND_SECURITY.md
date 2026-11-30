# GAMIFICATION PRIVACY AND SECURITY

- **Private by default**: No public gamification endpoints, profiles, or leaderboards exist.
- **PostgreSQL RLS**: `xp_ledger`, `user_achievements`, and `reward_entitlements` all enforce `ENABLE ROW LEVEL SECURITY` and `FORCE ROW LEVEL SECURITY`, isolated by `app.current_user_id` (or `app.rls_context = 'auth_bootstrap'`).
- **Connection-pool isolation**: Request/session teardown resets `app.current_user_id` and `app.rls_context`.
- **Account deletion**: `DELETE /api/v1/me` removes `reward_entitlements`, `xp_ledger`, and `user_achievements` atomically.
- **Server-proven Wildcard**: `VERIFIED_WILDCARD_COMPLETION` requires a server-side `Recommendation` row with `bucket = 'WILDCARD'` owned by the user's `DiscoveryRequest`.
