# CRAYZ Passport Architecture (Day 4 Batch B)

The CRAYZ Passport is a private, lifetime digital collection of independently verified real-world experiences.

## Separation of Concerns
- **Catalogue Verification** (`Experience.verification_status`): confirms an experience listing is accurate and eligible for discovery.
- **Completion Verification** (`ExperienceVisit.completion_verification_status`, `CompletionVerificationRequest`): confirms an individual user's participation in a specific `ExperienceVisit`.
- A published catalogue experience never automatically marks a user's completion as verified.
- Catalogue admins (`ADMIN`) do not gain automatic access to private completion evidence; completion reviewers (`COMPLETION_REVIEWER`) do not gain catalogue admin privileges.

## Core Modules
- `app/passport/models` in `app/models/gamification.py`: `PassportStamp`, `CompletionVerificationRequest`, `VerificationEvidence`, `VerificationDecisionLog`, `ReviewerAssignment`.
- `app/passport/evidence_storage.py`: Private filesystem boundary (`private_evidence/`) with magic-byte validation, EXIF/GPS metadata stripping, SHA-256 checksums, path traversal protection, and idempotent retention cleanup.
- `app/passport/service.py` & `router.py`: Atomic stamp issuance, repeat-visit counting, revocation/reinstatement, least-privilege reviewer queue, and Day 5 event hooks (`FIRST_VERIFIED_EXPERIENCE`, `UNIQUE_PASSPORT_STAMP_ISSUED`, `VERIFIED_REPEAT_VISIT`, `FIRST_VERIFIED_CATEGORY`, `VERIFIED_WILDCARD_COMPLETION`, `PASSPORT_STAMP_REVOKED`, `PASSPORT_STAMP_REINSTATED`).
- Frontend: `/passport`, `StampArtwork` (13 original category SVGs), `VerificationSubmitModal` in `/journey`, and `/reviewer/verifications` + `/reviewer/verifications/[id]`.
