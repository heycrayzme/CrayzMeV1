# CRAYZME Experience Verification & Risk Rules

Implemented in `backend/app/admin/vetting.py` and `backend/app/admin/service.py`.

## Workflow & State Separation

- `verification_status`: `PENDING`, `NEEDS_REVIEW`, `VERIFIED`, `REJECTED`
- `publication_status`: `DRAFT`, `REVIEW_REQUIRED`, `VERIFIED`, `PUBLISHED`, `REJECTED`, `SUSPENDED`, `EXPIRED`, `ARCHIVED`
- Workflow: `DRAFT` → `REVIEW_REQUIRED` → `VERIFIED` → `PUBLISHED`.
- Every decision records an immutable `ExperienceReview` row (`reviewer_user_id`, `decision`, `reason`, `evidence_references`, previous/new states) and an `AuditEvent`.

## Risk Classification (`RiskLevel`)

- `LOW`, `MODERATE`, `HIGH`, `RESTRICTED` determined via `classify_risk_level(...)` considering category, difficulty, indoor/outdoor, and format.
- `HIGH` risk experiences require at least one verified `ExperienceSource` before publication and are excluded from discovery when user suitability is restricted/unknown (`FAMILY`, `accessibility_required`, `EASY` difficulty, or `age_of_youngest < 14`).
- `RESTRICTED` experiences cannot be published (enforced at both service and PostgreSQL `CHECK` constraint level).

## Material-Change Reverification & Import

- Editing material fields (`location`, `safety`, `cost`, `age`, `provider_id`, `validity`, `risk_level`) on a `VERIFIED` or `PUBLISHED` experience automatically resets `verification_status=NEEDS_REVIEW`, `publication_status=REVIEW_REQUIRED`, and logs `REVERIFY_TRIGGERED`.
- `POST /api/v1/admin/experiences/import` supports JSON and CSV with `dry_run`, duplicate detection by `slug`, row-level errors, and strict draft-only creation (never auto-publishes or overwrites verified records).
