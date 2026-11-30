# EXPLORER LEVELS (`levels-v1.0.0`)

| Level | Min XP | Code |
|---|---:|---|
| Curious Soul | 0 | `CURIOUS_SOUL` |
| Explorer | 100 | `EXPLORER` |
| Adventurer | 500 | `ADVENTURER` |
| Trailblazer | 1,000 | `TRAILBLAZER` |
| Pathfinder | 2,500 | `PATHFINDER` |
| CRAYZ Legend | 5,000 | `CRAYZ_LEGEND` |

XP continues accumulating beyond 5,000 (`progress_percent = 100`, `xp_to_next_level = 0`).
`User.highest_level_reached` records the highest tier achieved, while `current_level` always reflects live `xp_balance`.
