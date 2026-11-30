# EVENT SCHEMA CONTRACT (`evt-v1.0.0`)

`DiscoveryAnalyticsEvent` persists:
- `id`, `event_type`, `schema_version` (`evt-v1.0.0`), `created_at`
- Relational IDs (only when applicable): `user_id`, `session_key`, `discovery_request_id`, `recommendation_id`, `experience_id`, `correlation_id`, `dedup_key`
- `metadata_json`: Strictly filtered by `ALLOWED_ANALYTICS_METADATA_KEYS` in `app/analytics/events.py`. Raw chat messages, tokens, GPS coordinates, emails, evidence photos, and private notes are stripped before persistence.
