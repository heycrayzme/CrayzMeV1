# CRAYZME Gamification Rules (Day 2, Batch B)

Implemented in `backend/app/gamification/` (`xp_rules.py`, `achievement_rules.py`, `service.py`, `router.py`).

## XP & Level Thresholds

| Level | Required XP |
|---|---|
| Curious Soul | 0 |
| Explorer | 100 |
| Adventurer | 500 |
| Trailblazer | 1000 |
| Pathfinder | 2500 |
| CRAYZ Legend | 5000 |

## Onboarding Completion Reward

- **XP Amount**: `50` (`ONBOARDING_XP_AMOUNT = 50`)
- **Source Type**: `XPSourceType.ONBOARDING_COMPLETED`
- **Idempotency Key**: `"onboarding:first_completion"` (`ONBOARDING_IDEMPOTENCY_KEY`)
- **First Achievement**: `CRAYZ_JOURNEY_BEGINS` ("The CRAYZ Journey Begins"), seeded idempotently in `backend/app/seeds/seed_data.py`.

## Concurrency & Idempotency Guarantees

- `award_onboarding_completion_rewards` runs inside the same database transaction as onboarding completion.
- Duplicate completion requests, concurrent requests, and quiz retakes never award duplicate XP or duplicate `CRAYZ_JOURNEY_BEGINS` achievements.
- `GET /api/v1/me/gamification/summary` returns current XP balance, level name, next level threshold, progress percentage, and earned achievements.
