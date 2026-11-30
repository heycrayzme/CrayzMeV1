# Security and Privacy Readiness Assessment

## 1. Verified Technical Controls (PASS)
- **PostgreSQL RLS & FORCE RLS**: Enforced on all user-owned and growth tables (`public_shares`, `campaign_entitlements`, `referral_links`, `acquisition_attributions`, plus Day 2–5 tables) under non-superuser runtime role `crayzme_app`.
- **Public Share Privacy**: Explicit `consent_confirmed=true` required; optional fields off by default; opaque `secrets.token_urlsafe(24)` tokens stored as SHA-256 `token_digest`; `Cache-Control: no-store` & `X-Robots-Tag: noindex, nofollow`.
- **Cascade Invalidation**: Stamp revocation, achievement revocation, suspended/archived experience, and account deletion permanently revoke dependent shares (`SOURCE_INVALIDATED`); reinstatement never auto-republishes.
- **PNG Metadata Removal**: Pure-Python renderer produces zero `tEXt`, `iTXt`, `zTXt`, or `eXIf` chunks.
- **Production Config Hardening**: `Settings` rejects wildcard CORS/hosts, `ENABLE_API_DOCS=true`, `LOG_LEVEL=DEBUG`, auth emulators, dev DB markers, localhost origins, and non-HTTPS `PUBLIC_SITE_URL` when `APP_ENV=production` (`tests/test_production_config_safety.py`).
- **Synthetic Account Exclusion & Campaign Integrity**: Synthetic accounts excluded from `FOUNDING_EXPLORER`; capacity enforced via `SELECT ... FOR UPDATE`.

## 2. Legal, Operational & Remaining Security Blockers
- **Legal Review Pending**: Privacy Policy and Terms of Use pages (`/privacy`, `/terms`) still contain draft notices; formal legal sign-off is required before public launch (automated tests do not establish legal compliance).
- **Dependency Upgrade Pending**: `starlette 0.41.3` has 7 known CVEs (`pip_audit`); schedule controlled FastAPI/Starlette upgrade in Day 6 Batch B.
- **Evidence Pipeline Pending**: Cloud object storage (GCS/S3), malware scanning, and EXIF stripping for user-uploaded evidence required before production verification intake.
