# Experience Completion Verification

## State Machine (`CompletionVerificationStatus`)
- `NOT_SUBMITTED` → `PENDING` (user submits verification with explicit reviewer consent)
- `PENDING` → `VERIFIED` | `REJECTED` | `NEEDS_INFORMATION` | `WITHDRAWN`
- `NEEDS_INFORMATION` → `PENDING` (user resubmits) | `VERIFIED` | `REJECTED` | `WITHDRAWN`
- `REJECTED` / `WITHDRAWN` → `PENDING` (eligible resubmission)
- `VERIFIED` → `REVOKED` (when underlying visit is corrected/invalidated)

## Supported Verification Methods (`VerificationMethod`)
- `PHOTO_EVIDENCE` (assurance: `STANDARD`)
- `PARTICIPATION_RECEIPT` (assurance: `HIGH`)
- `PROVIDER_ATTESTATION` (assurance: `HIGH`)
- `REVIEWER_ATTESTATION` (assurance: `STANDARD`)

User-uploaded photos/receipts are evidence for authorized review, never automatic verification. At most one active (`PENDING` or `NEEDS_INFORMATION`) request is enforced per `visit_id` via partial unique index `uq_active_verification_per_visit`.
