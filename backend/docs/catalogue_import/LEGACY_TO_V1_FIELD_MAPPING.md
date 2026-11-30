# Legacy CSV to V1 Schema Field Mapping

| Legacy Field / Metadata | V1 Target | Rule |
|---|---|---|
| `id` | Confidential `ExperienceSource` | Preserved internally; never V1 PK |
| `title`, `description` | `Experience.title`, descriptions | Direct normalized map |
| `category`, `subcategory` | `ExperienceCategory` (13 cats) | `FAMILY` -> companions |
| `price_min`, `price_max` | `estimated_cost_min/max_minor` | INR * 100; blank=UNKNOWN |
| `duration_min`, `duration_max` | `estimated_duration_minutes` | Separate from travel |
| `travel_time_*` | `estimated_travel_duration_minutes` | Separate from duration |
| `metadata` JSON | Enriched venue/safety/provider + notes | Contradictions flagged |
