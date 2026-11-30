# Verification Reviewer Guide

## Role & Least Privilege (`COMPLETION_REVIEWER`)
- Reviewers only see `CompletionVerificationRequest` rows explicitly assigned to them (`assigned_reviewer_id == reviewer.id` AND `user_id != reviewer.id`).
- PostgreSQL RLS (`FORCE ROW LEVEL SECURITY`) blocks unassigned reviewers, catalogue admins, and self-reviews at the database layer.
- Reviewers see pseudonymous submitter references (`EXP-<prefix>`), experience title/location, claimed date, method, submitter notes, and authorized evidence images — never saved journeys, plans, conversations, or learned interests.

## Decisions
- `APPROVE`: marks visit `VERIFIED`, issues/updates/reinstates Passport stamp, emits `EXPERIENCE_COMPLETION_VERIFIED`.
- `REJECT`: marks visit `REJECTED` with `decision_reason_code` (preserves user's self-reported visit history).
- `NEEDS_INFORMATION`: requests clarification; user can resubmit.
- `RETURN_FOR_REASSIGNMENT`: clears assignment and revokes active `ReviewerAssignment`.
