# Founding Explorer 1,000 Campaign Specification

- **Campaign Code**: `FOUNDING_EXPLORER_1000` (slug: `founding-explorer-1000`).
- **Default State**: All 7 seeded Bengaluru launch campaign templates start `INACTIVE` by default and must be explicitly activated by an admin.
- **Concurrency & Capacity**: `try_award_founding_explorer` acquires a PostgreSQL row lock (`SELECT ... FOR UPDATE`) on the `GrowthCampaign` row, enforces `issued_count < capacity` (`1000`), prevents duplicate entitlements via unique `(campaign_id, user_id)`, and grants the `FOUNDING_EXPLORER` achievement.
