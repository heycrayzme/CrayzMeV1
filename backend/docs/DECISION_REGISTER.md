# CRAYZME V1 — Architecture & Security Decision Register

| ID | Decision | Rationale |
|---|---|---|
| ADR-001 | AI-enabled, not AI-dependent (`AI_ENABLED=false` default) | Core discovery, onboarding, Passport, XP, sharing, and referrals work deterministically without LLM latency or cost. |
| ADR-002 | PostgreSQL `ENABLE` + `FORCE ROW LEVEL SECURITY` with `crayzme_app` | Defense-in-depth tenant isolation on all user-owned, journey, passport, and growth tables. |
| ADR-003 | Pure-Python deterministic PNG + SVG card renderer | Eliminates external SSRF/fetch risks, Pillow/headless-browser overhead, and EXIF/user metadata leakage. |
| ADR-004 | Explicit-consent revocable shares with `SOURCE_INVALIDATED` lock | Stamp/achievement/experience revocation permanently revokes dependent shares; reinstatement never auto-republishes. |
| ADR-005 | OS Root CA trust (`--use-system-ca` / `truststore`) for audits | Resolves corporate/Windows root CA validation cleanly without weakening TLS (`strict-ssl=false` forbidden). |
| ADR-006 | `INACTIVE` default for all 7 growth campaigns | Prevents accidental Founding Explorer or referral issuance before explicit user approval. |
