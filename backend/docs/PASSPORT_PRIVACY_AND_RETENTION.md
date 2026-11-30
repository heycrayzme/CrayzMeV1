# Passport Privacy & Retention

- **Private by Default**: No public Passport URLs, social profiles, or public stamp sharing exist in Day 4 Batch B.
- **Zero External LLM / Analytics Leakage**: Evidence images, reviewer notes, and private user notes are never sent to LLMs or analytics systems.
- **Retention Policy (`evidence_retention_days = 30`)**:
  - Pending evidence is retained while verification is active.
  - Post-decision (`VERIFIED`/`REJECTED`), `retained_until` is set to `now + 30 days`.
  - `cleanup_expired_evidence` idempotently deletes expired files from private storage and marks `is_deleted = true`, `deleted_at = now`.
- **Account Deletion (`DELETE /api/v1/me`)**: Deletes private evidence files from disk and scrubs `VerificationEvidence`, `VerificationDecisionLog`, `ReviewerAssignment`, `CompletionVerificationRequest`, and `PassportStamp`. (Database backups follow standard backup rotation.)
