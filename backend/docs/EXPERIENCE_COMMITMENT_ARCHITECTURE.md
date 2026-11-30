# CRAYZME — Experience Commitment & Lifecycle Architecture (Day 5 Batch C)

- **Lifecycle Flow**: `Discover → Commit (Save / I'm Going!) → Plan → External Booking Handoff → Experience (I'm here now) → Complete → Feedback → Verify → Passport Stamp → Share`
- **Separated State Models**:
  - `Journey.status`: `SAVED | SELECTED | PLANNED | GOING | COMPLETED | CANCELLED`
  - `Journey.booking_status`: `NOT_APPLICABLE | NOT_BOOKED | BOOKING_LINK_OPENED | USER_CONFIRMED | PROVIDER_CONFIRMED | CANCELLED`
  - `ExperienceVisit.completion_verification_status`: `NOT_SUBMITTED | PENDING | NEEDS_INFORMATION | VERIFIED | REJECTED | WITHDRAWN | REVOKED`
  - `PassportStamp.status`: `ACTIVE | REVOKED` (1 lifetime canonical stamp per experience)
- **Deterministic AI-Independent Core**: All planning, booking handoff, visit recording, verification, Passport issuance, and Ask CRAYZ lifecycle commands execute deterministically with `AI_ENABLED=false`.
