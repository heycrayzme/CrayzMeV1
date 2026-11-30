# DATA RETENTION AND DELETION

| Data Domain | Retention Policy | Deletion / Cleanup Mechanism |
|---|---|---|
| Raw `discovery_messages` & `discovery_conversations` (authenticated) | `CONVERSATION_RETENTION_DAYS = 90` | `cleanup_expired_conversations_and_guests` + `DELETE /api/v1/discovery/conversations` + `DELETE /api/v1/me` |
| Guest `discovery_conversations`, `discovery_messages`, `discovery_requests` | `GUEST_SESSION_RETENTION_DAYS = 7` | `cleanup_expired_conversations_and_guests` |
| `verification_evidence` | `EVIDENCE_RETENTION_DAYS = 30` | `cleanup_expired_evidence` + `DELETE /api/v1/me` |
| `user_experience_signals`, `user_interest_affinities`, `journeys`, `experience_visits`, `feedback`, `passport_stamps`, `xp_ledger`, `reward_entitlements`, `user_achievements` | Active account lifetime | Deleted on `DELETE /api/v1/me` (or `reset_personal_intelligence` for learning signals) |
| `discovery_analytics_events` | Aggregate demand lifetime | Anonymized on `DELETE /api/v1/me` |
| `audit_events` | Security audit retention | Immutable (`UPDATE`/`DELETE` denied by RLS) |

**Backup Limitation:** Point-in-time database backups expire on the infrastructure backup rotation schedule and are not selectively rewritten on user deletion.
