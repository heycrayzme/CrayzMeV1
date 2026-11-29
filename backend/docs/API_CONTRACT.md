# CRAYZME Day 1 API Contract

Base local URL: `http://127.0.0.1:8000`

All responses include `X-Correlation-ID` and strict security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`).

## Endpoints

### `GET /health`
Returns liveness status without sensitive config:
```json
{"status": "ok", "service": "CRAYZME API", "environment": "development"}
```

### `GET /ready`
Verifies live PostgreSQL connectivity (`SELECT 1`). Returns `200` with `{"status": "ready", "checks": {"database": "ok"}}` or `503` when unreachable.

### `GET /api/v1/platform/config`
Returns non-secret public platform metadata, supported geography (`Bengaluru, India`), and feature availability flags.

### `GET /api/v1/categories`
Returns active categories ordered by `display_order ASC, name ASC` with `published_experience_count` counting only verified, published experiences.

### `GET /api/v1/experiences`
Query parameters:
- `page` (int, default `1`, `1..1000`)
- `page_size` (int, default `12`, `1..50`)
- `category` (optional slug matching `^[a-z0-9-]+$`)
- `city` (optional string)
- `experience_type` (optional `DIY | HOSTED | BOTH`)

Returns paginated `ExperienceSummary` items where `publication_status = 'PUBLISHED'`, `verification_status = 'VERIFIED'`, and `last_verified_at IS NOT NULL`.

### `GET /api/v1/experiences/{slug}`
Returns `ExperienceDetail` for a verified, published experience, or `404` (`{"error": {"code": "not_found", ...}}`) for nonexistent, draft, review-required, or archived entries.
