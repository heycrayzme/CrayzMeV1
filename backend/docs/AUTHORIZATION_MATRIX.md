# AUTHORIZATION MATRIX (Day 5 Batch A.1)

| Resource / Action | Guest | Explorer (`USER`) | Catalogue Admin (`ADMIN`) | Completion Reviewer | `auth_bootstrap` Service |
|---|---|---|---|---|---|
| Public Catalogue (`GET /experiences`) | Read | Read | Read / Manage | Read | Read |
| Own Discovery & Recommendations | Session-scoped | Owner-scoped | Own only | Own only | Service ops |
| Own Journeys, Visits, Feedback, Passport, XP | Denied | Owner-scoped | Own only | Own only | Service ops |
| Assigned Verification Queue & Evidence | Denied | Denied | Assign only | Assigned only | Service ops |
| `discovery_analytics_events` | Insert own session | Insert/Read own | Aggregate gaps via service | Denied | Aggregate / Anonymize |
| `audit_events` | Denied | Denied | Denied | Denied | `SELECT` + `INSERT` only |
