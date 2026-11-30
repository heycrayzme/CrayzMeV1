# Experience Lifecycle State Machine

## Validated States (`JourneyStatus`)
- `SAVED` / `SELECTED`: Saved or picked from Explore or Experience Detail.
- `PLANNED`: Scheduled with optional date (`planned_for`), time window (`planned_time`), companion mode, participant count, and private notes.
- `GOING`: Active outing (`started_at` recorded).
- `COMPLETED`: Terminal state for a `Journey` record; creates a `ExperienceVisit` (`completion_verification_status = "NOT_SUBMITTED"`).
- `CANCELLED`: Terminal state for an aborted `Journey` (`cancelled_at` recorded).

## Allowed Transitions (`ALLOWED_TRANSITIONS`)
- `SAVED` -> `PLANNED`, `GOING`, `COMPLETED`, `CANCELLED`
- `SELECTED` -> `SAVED`, `PLANNED`, `GOING`, `COMPLETED`, `CANCELLED`
- `PLANNED` -> `PLANNED` (update plan), `GOING`, `COMPLETED`, `CANCELLED`
- `GOING` -> `PLANNED` (reschedule), `COMPLETED`, `CANCELLED`
- `COMPLETED` / `CANCELLED` -> terminal (`409 Conflict` on invalid transitions).

## Repeat Visits, Idempotency & Controlled Corrections
- **Repeat Visits**: Completing a journey marks that `Journey` `COMPLETED`; saving/repeating the same experience later creates a new `Journey` and increments `ExperienceVisit.visit_number`.
- **Idempotency & Concurrency**: `complete_journey` uses `SELECT ... FOR UPDATE` row locking and `(user_id, idempotency_key)` uniqueness so retries never duplicate visits or signals.
- **No Premature Rewards**: Day 4 Batch A sets `completion_verification_status = "NOT_SUBMITTED"` and issues zero `PassportStamp` or `XPLedger` entries.
- **Retrospective Visits**: `POST /me/visits` records past completions (`is_retrospective=True`, future dates rejected with `422`).
- **Controlled Corrections**: `POST /me/visits/{visit_id}/correct` logs an `AuditEvent` (`VISIT_CORRECTED`), optionally marks `is_corrected=True` + `Journey.status="CANCELLED"`, deactivates visit learning signals, and recalculates affinities.
