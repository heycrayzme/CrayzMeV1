# ANALYTICS PRIVACY ARCHITECTURE

- `discovery_analytics_events` enforces `FORCE ROW LEVEL SECURITY`: consumers cannot read other users' events, and `UPDATE`/`DELETE` require `auth_bootstrap`.
- `sanitize_analytics_metadata` strips all non-allowlisted keys so raw text, emails, tokens, and precise coordinates never enter analytics.
- On account deletion (`delete_user_account`), `user_id`, `session_key`, `correlation_id`, `discovery_request_id`, `recommendation_id`, and `dedup_key` are cleared on `discovery_analytics_events`, retaining only non-identifying aggregate demand attributes (`requested_categories`, `requested_activities`, `activity_gap`, `budget_band`, `time_band`, `match_summary_type`).
