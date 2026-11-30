# INSIGHTS DATA READINESS

All 16 analytical dimensions (demand by activity/category/locality, unfulfilled demand, exact-match rate, alternative acceptance rate, recommendation display-to-view-to-selection conversion, selection-to-completion & verified conversion, provider referrals, budget & distance bands, satisfaction, repeat participation, category diversity, and supply gaps) are now supported via:
- `discovery_requests` (`normalized_intent`, `unfulfilled_reason_codes`, `starting_locality`, `budget_max_minor`, `available_minutes`)
- `recommendations` (`was_displayed`, `displayed_at`, `bucket`, `rank_order`)
- `discovery_analytics_events` (`RECOMMENDATION_DISPLAYED`, `RECOMMENDATION_VIEWED`, `RECOMMENDATION_SELECTED`, `ALTERNATIVE_OFFERED`, `ALTERNATIVE_ACCEPTED`, `EXTERNAL_PROVIDER_LINK_OPENED`)
- `journeys`, `experience_visits`, `feedback`, `passport_stamps`

**Cohort Privacy Guard:** Future Insights queries must aggregate with minimum cohort thresholds (`>= 5` distinct sessions/users) and must never expose individual journeys or search histories to providers.
