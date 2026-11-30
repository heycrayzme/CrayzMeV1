# Launch Acceptance & Campaign Activation Checklist

## 1. Pre-Launch Technical & Operational Gates
- [x] Backend full regression (`87` tests, `90.60%+` coverage) & Ruff clean.
- [x] Frontend build, `tsc`, ESLint, Vitest (`41` tests), Playwright (`5` tests) clean.
- [ ] Upgrade `fastapi` / `starlette` (`>=0.49.1`) to resolve `pip_audit` Starlette CVEs (Day 6 Batch B).
- [ ] Configure staging Firebase project and pass Day 6 Batch C live Google OAuth browser acceptance.
- [ ] Provision managed PostgreSQL, HTTPS hosting, Secret Manager, GCS private evidence bucket, malware scan, and scheduled retention cron.
- [ ] Complete legal review of Privacy Policy & Terms of Use.
- [ ] Publish verified experiences for `adventure`, `social-experiences`, and `music-entertainment`.

## 2. Separate Growth Campaign Activation Checklist (Requires Explicit User Approval)
*Current state: All 7 campaigns are `INACTIVE` with `0` entitlements.*
- [ ] Confirm staging/production database contains zero test/synthetic accounts without `is_synthetic` / `@example.invalid`.
- [ ] Explicitly approve activating `FOUNDING_EXPLORER_1000` (`capacity=1000`) via `PATCH /api/v1/admin/campaigns/{id}` (`status="ACTIVE"`).
- [ ] Verify `/campaign/founding-explorer-1000` renders active copy and `/api/v1/admin/growth/summary` reports clean baseline counts.
- [ ] Never enable marketing sends or referral incentives without separate explicit approval.
