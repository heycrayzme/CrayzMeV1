# CRAYZME V1 — Experience Media Architecture

## 1. Root Cause of Broken Images
- All 12 published pilot experiences referenced `/images/experiences/<category>.svg` in `experience_media` (`media_type='ILLUSTRATION'`).
- 10 of the 13 category SVG files in `frontend/public/images/experiences/` contained unescaped `&` characters in `aria-label` and `<text>` elements (e.g., `Nature & Parks`, `Heritage & History`, `Food & Coffee`).
- Browsers parse `image/svg+xml` strictly as XML; the unescaped `&` caused a fatal XML parse error (`not well-formed (invalid token)`), resulting in HTTP `200` responses that failed to decode (`naturalWidth === 0`) and displayed the browser's broken-image icon and alt text.

## 2. Schema & Storage Architecture
- Reused `experience_media` via Alembic revision `b8e4f912c301` (`caption`, `creator_name`, `source_url`, `width`, `height`, `publication_status`, `verification_status`, `storage_backend`, `visibility`), preserving all 25 existing rows.
- **Public catalogue storage**:
  - Branded category SVGs live in `frontend/public/images/experiences/<slug>.svg` and are XML-validated.
  - Admin-uploaded raster assets (`PNG`, `JPEG`, `WebP`) are stored under `backend/storage/public/experiences/<experience_slug>/<uuid>.<ext>` via `app/services/media_storage.py`, served by FastAPI `GET /media/experiences/{experience_slug}/{filename}` with `Cache-Control: public, max-age=86400` and `X-Content-Type-Options: nosniff`, and proxied on the frontend origin via `next.config.ts` `/media/:path*` rewrite.
- **Public vs Private boundary (Day 4+ readiness)**:
  - `backend/storage/private/user_journeys` is strictly separate and never mounted on `/media` or `frontend/public`.
  - Future private user journey media will require user ownership checks, authorization, short-lived signed access URLs, separate storage namespaces, explicit sharing/revocation controls, and EXIF/location stripping.
- **Planned production migration**:
  - Replace `LocalStaticMediaStorage` with an S3-compatible / GCS object-storage adapter behind a CDN, keeping `experience_media.url` as relative or CDN-backed paths without Windows absolute paths or hardcoded domains.
