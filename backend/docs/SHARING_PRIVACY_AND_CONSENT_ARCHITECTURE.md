# Sharing Privacy and Consent Architecture (`share-v1.0.0`)

## Core Principles
- **Private by default**: CRAYZ Passport, My Journey, preferences, conversations, verification evidence, and XP history are never publicly accessible.
- **Explicit opt-in consent**: Creating any public share link requires `consent_confirmed=true`, displays 4 explicit notices, and keeps optional fields (`include_display_name`, `include_month_year`) disabled by default.
- **Allowlisted public projections**: Only minimal public payloads for `PERSONALITY_CARD`, `PASSPORT_STAMP`, `ACHIEVEMENT_CARD`, `EXPERIENCE_RECOMMENDATION`, and `FOUNDING_EXPLORER` are persisted.
- **Opaque tokens & immediate revocation**: Share tokens use `secrets.token_urlsafe(24)` stored as SHA-256 digests (`token_digest`). Owners can revoke anytime (`POST /api/v1/me/shares/{id}/revoke`), and stamp/achievement/experience revocation or account deletion cascades immediately.
- **No search indexing**: Public share responses include `Cache-Control: no-store` and `X-Robots-Tag: noindex, nofollow`.
