# Passport Stamp Rules

## Lifetime Uniqueness Invariant
- `PassportStamp` enforces `uq_passport_stamps_user_canonical_exp` on `(user_id, canonical_experience_id)` and `uq_passport_stamps_user_experience` on `(user_id, experience_id)` at the PostgreSQL layer.
- Future duplicate catalogue merges will map merged experiences to the surviving `canonical_experience_id` without issuing duplicate stamps.

## Transactional Issuance & Repeat Visits
- Approval locks `CompletionVerificationRequest`, `ExperienceVisit`, and `PassportStamp` with `SELECT ... FOR UPDATE` inside a single PostgreSQL transaction.
- First verified visit issues 1 `ACTIVE` stamp (`verified_visit_count = 1`).
- Subsequent verified visits for the same experience retain the original stamp identity (`id`, `stamp_code`) and increment `verified_visit_count`.
- Concurrent approval retries are idempotent and cannot create duplicate stamps.

## Revocation & Reinstatement
- Invalidating a verified visit (`correct_visit(..., mark_cancelled=True)`) reassesses remaining `VERIFIED` non-corrected visits:
  - If >= 1 remains: stamp stays `ACTIVE`, `verified_visit_count` updates, and `first_verified_visit_id` updates if the earliest visit was invalidated.
  - If 0 remain: stamp transitions to `REVOKED` (`verified_visit_count = 0`, `PASSPORT_STAMP_REVOKED` audit logged).
- A later verified visit reinstates the SAME stamp identity (`status = "ACTIVE"`, `PASSPORT_STAMP_REINSTATED` logged).
