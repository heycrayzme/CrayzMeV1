# DATA INTELLIGENCE ARCHITECTURE (Day 5 Batch A.1)

CRAYZME separates behavioural data into three strictly isolated planes:
1. **Private Personal Intelligence (`user_experience_signals`, `user_interest_affinities`, `journeys`, `experience_visits`, `feedback`)**: `FORCE ROW LEVEL SECURITY` per `user_id`; supports opt-out (`behavior_personalization_enabled=false`) and `reset_personal_intelligence`.
2. **Product & Demand Analytics (`discovery_analytics_events`)**: Schema-versioned (`evt-v1.0.0`), metadata-sanitized (`backend/app/analytics/events.py`), deduplicated via `(event_type, dedup_key)`, `FORCE ROW LEVEL SECURITY` (`SELECT` restricted to owner or `auth_bootstrap`; `UPDATE`/`DELETE` `auth_bootstrap`-only).
3. **Security & Operational Audit (`audit_events`, `verification_decision_logs`, `journey_transition_logs`)**: Append-only operational logs; `audit_events` `SELECT` is `auth_bootstrap`-only and `UPDATE`/`DELETE` are denied (`false`).
