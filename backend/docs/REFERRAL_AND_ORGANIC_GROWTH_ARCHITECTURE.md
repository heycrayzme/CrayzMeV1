# Referral and Organic Growth Architecture (`attr-v1.0.0`)

- **No Incentivized Referrals**: CRAYZME never awards XP, cash, or discounts for referrals.
- **First-Touch Attribution**: Guest referral codes (`/r/{code}`) and campaign slugs (`/campaign/{slug}`) are stored in session context and claimed once on authentication via `POST /api/v1/public/attribution/claim` (self-referrals blocked).
- **Lifecycle Stages**: Attribution tracks `ONBOARDING_COMPLETED`, `FIRST_DISCOVERY`, and `FIRST_EXPERIENCE_COMPLETED` without exposing individual PII in aggregate admin analytics (`GET /api/v1/admin/growth/summary`).
- **RLS Isolation**: `public_shares`, `campaign_entitlements`, `referral_links`, and `acquisition_attributions` enforce PostgreSQL `ENABLE` + `FORCE ROW LEVEL SECURITY`.
