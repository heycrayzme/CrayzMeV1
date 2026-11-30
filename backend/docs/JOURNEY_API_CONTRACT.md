# Journey & Personal Intelligence API Contract (`/api/v1/me`)

All endpoints require `Authorization: Bearer <firebase_id_token>`.

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/me/journey` | Return private `saved`, `planned`, `going`, `completed_visits`, `cancelled`, and `stats`. |
| `GET` | `/me/journey/{journey_id}` | Return one owned journey item (`404` if not owned). |
| `POST` | `/me/journey/save` | Save/select a verified experience (`201`, idempotent on active journey). |
| `DELETE` | `/me/journey/{journey_id}` | Remove an uncompleted journey (`409` if `COMPLETED`). |
| `POST` | `/me/journey/{journey_id}/plan` | Transition to `PLANNED` with date/time/companions/notes. |
| `POST` | `/me/journey/{journey_id}/start` | Transition to `GOING`. |
| `POST` | `/me/journey/{journey_id}/cancel` | Transition to `CANCELLED`. |
| `POST` | `/me/journey/{journey_id}/complete` | Complete journey (`Idempotency-Key` supported, `NOT_SUBMITTED` verification). |
| `POST` | `/me/visits` | Log retrospective visit (`201`, rejects future dates `422`). |
| `GET` | `/me/visits` | List chronological completed visits + feedback. |
| `GET` | `/me/visits/{visit_id}` | Return one owned visit (`404` if not owned). |
| `POST` | `/me/visits/{visit_id}/correct` | Controlled visit correction + `AuditEvent` (`VISIT_CORRECTED`). |
| `POST` | `/me/visits/{visit_id}/feedback` | Submit lightweight feedback or mark `skipped=true` (`201`). |
| `PATCH` | `/me/visits/{visit_id}/feedback` | Update existing visit feedback (`200`). |
| `GET` | `/me/personal-intelligence` | Return `"Your CRAYZ is evolving"` summary and controls. |
| `PATCH` | `/me/personal-intelligence/preferences` | Toggle behavior personalization, exclude activities, or `BOOST`/`REDUCE`/`EXCLUDE`/`INCLUDE` category. |
| `POST` | `/me/personal-intelligence/reset` | Reset learned personalization while preserving visit history. |
| `POST` | `/me/discovery/next-experience` | Generate up to 3 personalized next picks excluding completed experiences. |
