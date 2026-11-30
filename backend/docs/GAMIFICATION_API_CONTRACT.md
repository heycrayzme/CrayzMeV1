# GAMIFICATION API CONTRACT (`/api/v1/me/gamification`)

All endpoints require an authenticated `CURRENT_USER` (Explorer):
- `GET /api/v1/me/gamification/summary`: XP balance, current/next level, progress %, earned achievements, healthy preferences.
- `GET /api/v1/me/gamification/xp-history?limit=30&offset=0`: Paginated append-only ledger entries including `XP_REVERSAL` and `XP_REINSTATEMENT`.
- `GET /api/v1/me/gamification/levels`: Full 6-tier Explorer level roadmap.
- `GET /api/v1/me/gamification/achievements`: Full 24-achievement catalog with live `current_progress` / `target_progress`.
- `GET /api/v1/me/gamification/achievements/{code}`: Single achievement detail.
- `GET /api/v1/me/gamification/preferences` & `PATCH /api/v1/me/gamification/preferences`: Read/update healthy gamification toggles.
- `POST /api/v1/me/gamification/exploration-events`: Rate-limited unique experience exploration tracker (+5 XP, max 5/day).
