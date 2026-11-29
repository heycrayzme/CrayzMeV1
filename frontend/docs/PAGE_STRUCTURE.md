# CRAYZME Frontend Page Structure

## Functional Day 1 Routes

- `/` — Consumer landing page (Hero, Categories from backend, Safe Bet / Adjacent / Wildcard explanation, How CRAYZME Works, CRAYZ Passport preview, Bengaluru-first CTA, Footer).
- `/explore` — Live catalogue backed by `/api/v1/categories` and `/api/v1/experiences` with category/mode filtering, pagination, loading skeletons, honest empty state, and API retry error state.
- `/experiences/[slug]` — Public detail view for verified, published experiences (returns 404 for drafts or missing slugs).
- `/about` — Platform philosophy (DIY + hosted, AI-enabled not AI-dependent, verification standards).
- `/support` — Verification policy and support contact details.

## Day 1 Feature Preview & Draft Legal Routes

- `/discover` — Day 2+ constraint-aware discovery preview.
- `/onboarding` — Day 2 gamified onboarding preview (`noindex`).
- `/journey` — Day 3+ journey lifecycle preview (`noindex`).
- `/passport` — Day 4+ verified Passport preview (`noindex`).
- `/profile` — Day 2 Google sign-in & preferences preview (`noindex`).
- `/privacy` — Marked **DRAFT — Pending Legal Review**.
- `/terms` — Marked **DRAFT — Pending Legal Review**.
