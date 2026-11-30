# Deployment Readiness Checklist

| Area | Status | Notes |
|---|---|---|
| Backend regression & >=90% coverage | PASS | 87 tests passing, >=90.6% coverage |
| Frontend build, Vitest, Playwright | PASS | 41 Vitest + 5 Playwright passing |
| PostgreSQL RLS & FORCE RLS | PASS | Enforced on all user-owned & growth tables |
| Production config fail-safe validation | PASS | Verified in `test_production_config_safety.py` |
| Growth campaigns INACTIVE by default | PASS | 7 campaigns INACTIVE, 0 entitlements |
| Starlette security upgrade (`>=0.49.1`) | PENDING | Identified by `pip_audit`; schedule Day 6 Batch B |
| Live Firebase Staging Project & OAuth | PENDING | Awaiting user-approved staging project creation |
| Private Evidence Cloud Storage (S3/GCS) | PENDING | Local filesystem storage not suitable for multi-instance prod |
| Malware scan + EXIF strip on evidence upload | PENDING | Required before public evidence acceptance |
| Legal review of Privacy Policy & Terms | PENDING | Replace draft notices before public launch |
| Scheduled retention cleanup cron | PENDING | Wire `cleanup_expired_and_revoked_shares` + conversation retention |
