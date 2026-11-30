# CRAYZME — Journey Privacy, Security, Authorization & Threat Controls

- **PostgreSQL RLS**: All `journeys`, `experience_visits`, `feedback`, `completion_verification_requests`, and `passport_stamps` queries bind `app.current_user_id` via `bind_rls_context(db, user_id=user.id)`.
- **Private Fields**: `booking_reference`, `booking_amount_minor`, `booking_notes`, `notes`, and `verification_evidence` are excluded from analytics events, public shares, and cross-user queries.
- **Provenance & Confirmation**: Forged `recommendation_id` values return `422`. Ask CRAYZ lifecycle mutations require single-use HMAC-signed confirmation tokens bound to `(user_id, action, exp_id, date_iso, exp)`.
- **Account Deletion**: `delete_my_account` deletes all `Journey`, `ExperienceVisit`, `Feedback`, `CompletionVerificationRequest`, `VerificationEvidence`, `PassportStamp`, and `PublicShare` rows.
