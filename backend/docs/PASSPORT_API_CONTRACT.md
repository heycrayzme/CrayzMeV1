# Passport & Verification API Contract (`/api/v1`)

## Consumer Endpoints (`CurrentUserDep`)
- `GET /me/passport`: Private Passport dashboard (`active_stamps_count`, `total_verified_visits`, `stamps`, `pending_verifications`).
- `GET /me/passport/stamps`: Paginated lifetime stamps.
- `GET /me/passport/stamps/{stamp_id}`: Stamp detail + authorized verified repeat visit history.
- `GET /me/verifications`: User's verification requests.
- `POST /me/visits/{visit_id}/verification`: Submit visit for verification (`Idempotency-Key` supported, requires `consent_granted=true`).
- `GET /me/verifications/{verification_id}`: Verification request detail.
- `POST /me/verifications/{verification_id}/evidence`: Upload sanitized JPEG/PNG/WebP evidence (max 3).
- `GET /me/verifications/{verification_id}/evidence/{evidence_id}`: Owner private evidence stream.
- `POST /me/verifications/{verification_id}/withdraw`: Withdraw pending verification.
- `POST /me/verifications/{verification_id}/resubmit`: Resubmit after `NEEDS_INFORMATION`/`REJECTED`/`WITHDRAWN`.

## Reviewer Endpoints (`COMPLETION_REVIEWER` + Assignment)
- `GET /reviewer/verifications`: Assigned active verification queue.
- `GET /reviewer/verifications/{verification_id}`: Assigned verification detail.
- `GET /reviewer/verifications/{verification_id}/evidence/{evidence_id}`: Assigned reviewer private evidence stream.
- `POST /reviewer/verifications/{verification_id}/decision`: Rate-limited (`60/min`) atomic decision (`APPROVE`, `REJECT`, `NEEDS_INFORMATION`, `RETURN_FOR_REASSIGNMENT`).

## Admin Assignment Endpoints (`ADMIN`)
- `POST /admin/verifications/{verification_id}/assign`: Assign `COMPLETION_REVIEWER` (blocks self-assignment).
- `POST /admin/reviewers/{user_id}/role`: Grant/revoke `COMPLETION_REVIEWER` role.
