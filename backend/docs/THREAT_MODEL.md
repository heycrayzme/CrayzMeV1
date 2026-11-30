# THREAT MODEL (Day 5 Batch A.1)

- **Forged `recommendation_id` / Wildcard XP Farming:** Mitigated by `_validate_recommendation_provenance` (verifies `Recommendation` existence, `DiscoveryRequest.user_id == user.id`, `experience_id` match, and server-derived `bucket`) + `RewardEntitlement` unique constraints.
- **Cross-User / Cross-Session Data Leakage:** Mitigated by `ENABLE` + `FORCE ROW LEVEL SECURITY` on all 20 user/session/operational/analytics/audit tables and `checkin` pool identity reset.
- **Open Redirect on Provider Links:** Mitigated by `isApprovedExternalUrl` (`http:` / `https:` only) in `ExternalProviderLink`.
- **Analytics PII Leakage / Reconstruction After Deletion:** Mitigated by `sanitize_analytics_metadata` allowlist and `delete_user_account` unlinking/stripping identifiers.
- **Audit Log Tampering:** Mitigated by RLS `UPDATE`/`DELETE` `USING (false)` on `audit_events`.
