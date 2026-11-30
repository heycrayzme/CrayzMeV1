# CONVERSATION RETENTION POLICY

- **Authenticated Conversations:** `CONVERSATION_RETENTION_DAYS=90` (`retained_until = created_at + 90 days`).
- **Guest Sessions:** `GUEST_SESSION_RETENTION_DAYS=7` (`retained_until = created_at + 7 days`).
- **User Control:** Authenticated users can delete all conversations immediately via `DELETE /api/v1/discovery/conversations`.
- **Scheduled Cleanup:** Run `python -m app.discovery.retention` (supports `--dry-run`) via cron/scheduler. Cleanup is idempotent and preserves structured `UserExperienceSignal` / `UserInterestAffinity` independently from raw text.
