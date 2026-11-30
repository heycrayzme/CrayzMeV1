# Personal Learning Rules (`LEARNING_RULE_VERSION = "pi-v1.0.0"`)

## Signal Weights (`SIGNAL_WEIGHTS`)
- `VIEWED` / `EXPERIENCE_VIEWED`: `+0.5` (capped at `MAX_VIEWS_PER_CATEGORY = 3`)
- `SAVED_FOR_LATER` / `EXPERIENCE_SAVED`: `+2.0`
- `EXPERIENCE_UNSAVED` / `EXPERIENCE_CANCELLED`: `-2.0`
- `EXPERIENCE_PLANNED` / `EXPERIENCE_STARTED` / `EXPERIENCE_REPEATED`: `+3.0` (repeats capped at `MAX_REPEATS_PER_EXPERIENCE = 3`)
- `COMPLETED` / `EXPERIENCE_COMPLETED`: `+5.0`
- `EXPERIENCE_COMPLETION_VERIFIED`: `+1.5` (confidence boost only; never double-counts completion and suppressed to `0.0` if visit has negative feedback `<= 2`)
- `EXPLICIT_INTEREST_CONFIRMED`: `+15.0`
- `EXPLICIT_INTEREST_REMOVED`: `-10.0`

## Feedback Attribution (`compute_feedback_weight`)
- `skipped=True`: `0.0` (never penalizes user preferences)
- Rating 5: `+10.0` (or `+5.0` if `would_repeat_choice == "NO"`)
- Rating 4: `+6.0` (if `YES`) or `+5.0`
- Rating 3: `+1.0`
- Rating 1–2 with non-activity `dissatisfaction_reason` (`PROVIDER_QUALITY`, `COST_DISSATISFACTION`, `ACCESSIBILITY_ISSUE`, `LOGISTICS_ISSUE`, `WEATHER_OR_CROWD`): `0.0` (does not suppress the activity category!)
- Rating 1–2 (`ACTIVITY_NOT_ENJOYED` or unspecified): `-8.0` (rating 1) or `-4.0` (rating 2)

## Recency & Bounded Normalization
- `<= 30 days`: `1.0x` | `<= 90 days`: `0.75x` | `> 90 days`: `0.50x`
- `normalize_affinity_score(base_score, weighted_delta)` clamps all derived scores strictly within `[0.05, 0.99]`.
