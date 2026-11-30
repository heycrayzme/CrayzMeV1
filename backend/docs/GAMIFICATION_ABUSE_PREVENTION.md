# GAMIFICATION ABUSE PREVENTION

- **Concurrent race protection**: Per-user `SELECT ... FOR UPDATE` on `users.id` + `uq_reward_entitlements_user_key` prevents duplicate rewards under 20+ concurrent requests.
- **Daily caps (IST)**: Exploration capped at 5/day (25 XP); feedback capped at 2/day (60 XP).
- **Anti-farming**: Save/unsave/re-save and plan/cancel/re-plan never re-award XP for the same experience.
- **Self-report immunity**: Self-reported completions and pending verification requests yield 0 XP.
- **Rate limiting**: `POST /exploration-events` is protected by endpoint rate limiting.
