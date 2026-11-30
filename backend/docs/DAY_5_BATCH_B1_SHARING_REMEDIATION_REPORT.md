# CRAYZME — DAY 5 BATCH B.1: SHARING AND BRANDED CARD END-TO-END REMEDIATION REPORT

**Date**: 2026-11-30  
**Project**: `D:\crayzme_v1`  
**Database**: `crayzme_v1_dev` (`127.0.0.1:5434`, Alembic head `c2d3e4f5a6b7`)  
**Runtime Config**: `APP_ENV=development`, `AI_ENABLED=false`, `ALLOW_DEV_CATALOGUE_APPROVAL=true`  

---

## 1. Confirmed Root Cause of `Request failed (404)` & Disabled Download PNG

1. **Catalogue Verification Gate Mismatch in `app/sharing/policies.py`**:
   - `build_allowlisted_projection` for `EXPERIENCE_RECOMMENDATION` strictly filtered `Experience.verification_status == 'VERIFIED'`. All 125+ development-approved experiences (`is_dev_approved=true`, `verification_status='NEEDS_REVIEW'`) returned `HTTP 404` (`"Verified published experience not found."`) on `POST /api/v1/me/shares/preview`.
2. **Backend Error Envelope Mismatch in `frontend/src/lib/sharing/client.ts`**:
   - The FastAPI exception handler returns `{"error": {"code": "...", "message": "...", "correlation_id": "..."}}`, whereas `authFetch` and `downloadPreviewPng` only read `body.detail || body.message`. As a result, any backend 404/409/401/500 collapsed into `"Request failed (404)"`.
3. **Stale Fallback Card & Disabled Download Button in `share-preview-modal.tsx`**:
   - When `previewShareCard` failed (`preview === null`), the modal still rendered the placeholder card (`"CRAYZME Explorer"` / `"Experiences beyond routine"`) while keeping `Download PNG` disabled (`disabled={actionBusy || !preview}`).
4. **Payload Key & Optional Field Mismatches**:
   - `policies.py` emitted `personality_name`, `achievement_title`, `badge_title`, `bg_color`, `accent_color`, `general_location`, `participated_month_year`, while `share-preview-modal.tsx`, `my-shared-cards-panel.tsx`, and `/s/[token]/page.tsx` read `title`, `bg_hex`, `accent_hex`, `city`, `month_year`, and hid `display_name` on `PERSONALITY_CARD`.
   - `include_month_year` was only implemented for `PASSPORT_STAMP` and omitted from the other 4 share types.
   - `card_renderer.py` had vertical text overlap on `og` (`1200×630`) format and dropped non-ASCII Unicode characters.
   - `downloadPreviewPng` appended `-${cardFormat}.png` onto `suggested_filename` which already ended in `.png`.

---

## 2. Failed Request Capture (Before vs After)

- **Failed Request**: `POST http://127.0.0.1:3000/api/v1/me/shares/preview` (proxied to `http://127.0.0.1:8000/api/v1/me/shares/preview`)
- **Sanitized Payload**: `{"share_type": "EXPERIENCE_RECOMMENDATION", "source_id": "<dev-approved-experience-uuid>"}`
- **Before**: `404 Not Found` — `{"error":{"code":"http_404","message":"Verified published experience not found.","correlation_id":"..."}}` → UI displayed `"Request failed (404)"` with `Download PNG` disabled.
- **After**: `200 OK` with `is_development_content: true`, `public_link_allowed: false`, `Download PNG` enabled across all 4 formats, and `POST /api/v1/me/shares` returning an explanatory `409 Conflict` for dev-only experiences while independently verified published experiences return `201 Created`.

---

## 3. Files Changed

- **Backend**:
  - `backend/app/sharing/policies.py` — Distinguished verified published vs dev-approved vs suspended/archived/unpublished experiences; added `include_display_name` and `include_month_year` across all 5 share types; fixed `CampaignEntitlement.created_at`.
  - `backend/app/sharing/schemas.py` — Added `is_development_content`, `public_link_allowed`, `public_link_restriction_reason` on `SharePreviewResponse`, and `ShareEligibilityResponse`.
  - `backend/app/sharing/service.py` — Enabled dev-preview for local preview/PNG download while blocking unrestricted public links for dev-only experiences; added thread-safe TTL `idempotency_key` deduplication; added `get_share_eligibility`.
  - `backend/app/sharing/router.py` — Registered `GET /api/v1/me/shares/eligibility`.
  - `backend/app/sharing/card_renderer.py` — Fixed `og` (`1200×630`) layout overlap, added Unicode transliteration & missing punctuation glyphs, rendered `month_year`/`general_location`/`DEV PREVIEW` badge.
  - `backend/tests/test_day5_batch_b1_sharing_remediation.py` — Added comprehensive Batch B.1 test suite.
- **Frontend**:
  - `frontend/src/lib/sharing/types.ts` — Updated `SharePreviewResponse` and added `ShareEligibilityResponse`.
  - `frontend/src/lib/sharing/client.ts` — Parsed `body.error.message` envelope, mapped HTTP status & network errors, fixed `.png` double-extension bug, added `fetchShareEligibility`.
  - `frontend/src/components/sharing/share-preview-modal.tsx` — Fixed payload key mapping, added `og` format option, reset consent & idempotency key on toggle/expiry change, added Retry state on error, added Escape/focus management, displayed `DEV PREVIEW` restriction notice, added `CRAYZME` wordmark dot under `Y`.
  - `frontend/src/components/sharing/my-shared-cards-panel.tsx` — Fixed payload title/subtitle mapping, displayed creation date + expiry date + recall-limitation notice.
  - `frontend/src/app/profile/page.tsx` — Wired `fetchShareEligibility` and `FOUNDING_EXPLORER` modal trigger.
  - `frontend/src/app/s/[token]/page.tsx` — Fixed payload key mapping and wordmark dot under `Y`.
  - `frontend/tests/unit/sharing-b1-remediation.test.tsx` — Added frontend unit tests for error envelope parsing, retry recovery, OG format, and dev-content restriction.

---

## 4. Before-and-After Acceptance Matrix

| Capability | Before | After | Status |
|---|---|---|---|
| `PERSONALITY_CARD` preview, PNG, link, revoke | Payload keys mismatched (`CRAYZME Explorer` fallback) | Accurate title, optional display name & month/year, PNG & link | **PASS** |
| `PASSPORT_STAMP` preview, PNG, link, revoke | Worked for verified stamps; suspended/archived generic error | Distinct 409 messages; revocation cascades verified | **PASS** |
| `ACHIEVEMENT_CARD` preview, PNG, link, revoke | Missing `month_year`; `title` key mismatch | Full optional fields, PNG & link lifecycle | **PASS** |
| `EXPERIENCE_RECOMMENDATION` (Verified Published) | `200`, missing `include_display_name`/`month_year` | Full preview, 4 PNGs, revocable public link | **PASS** |
| `EXPERIENCE_RECOMMENDATION` (Dev-Approved) | `404` (`Request failed (404)`), PNG disabled | `200` dev preview + PNG enabled; public link blocked (`409`) | **PASS** |
| `FOUNDING_EXPLORER` eligibility & sharing | Not wired in `profile/page.tsx` | Wired via `/me/shares/eligibility`, full lifecycle | **PASS** |
| PNG Formats (`square`, `portrait`, `story`, `og`) | `og` text overlapped; `.png-square.png` filename | All 20 PNGs verified (IHDR, zero EXIF/tEXt, zero overlap) | **PASS** |
| Public `/s/[token]` (unauth + revoked + mobile) | Payload key mismatch on personality/achievement | Unauth `200`, revoked unavailable, `noindex`/`no-store`, zero overflow | **PASS** |
| Idempotent link creation & consent reset | Missing `idempotency_key` check; consent not reset | Deduplicated via `idempotency_key`; consent resets on change | **PASS** |

---

## 5. Verification, PNGs, Screenshots & Regression Results

- **Representative PNGs (`backend/docs/screenshots/sharing_b1/card_*.png`)**:
  - Generated & verified all 20 PNGs (5 share types × 4 formats: `1080×1080`, `1080×1350`, `1080×1920`, `1200×630`), valid `\x89PNG\r\n\x1a\n` signature, zero `tEXt`/`EXIF` metadata, visually inspected Square and OG outputs.
- **Live Browser Acceptance (`backend/docs/screenshots/sharing_b1/`)**:
  - `scenario_public_share_unauth.png`: Live unauthenticated `/s/[token]` against `127.0.0.1:3000` + `127.0.0.1:8000` verified, followed by revocation returning `"This shared card is unavailable"`.
  - `scenario_g_mobile_360.png` & `scenario_g_mobile_390.png`: Zero horizontal overflow at `360×800` and `390×844`.
- **Backend Regression**:
  - `ruff check app alembic scripts tests`: `All checks passed!`
  - `ruff format --check` on changed files: `6 files already formatted`
  - `pytest --cov=app`: **101 passed**, **90.88% coverage** (`10003` statements, threshold `85%`).
- **Frontend Regression**:
  - `npx tsc --noEmit`: Passed (0 errors)
  - `npm run lint` (`eslint .`): Passed (0 errors)
  - `npm run build` (`next build`): Passed (23/23 routes)
  - `npx vitest run`: `12` of `14` test files passed (`37` tests, including all `5` sharing tests in `sharing-and-growth.test.tsx` and `sharing-b1-remediation.test.tsx`); `discovery-and-admin.test.tsx` and `discovery-sync.test.tsx` hit Node worker heap OOM.
  - `npx playwright test`: **5 passed (41.4s)**
  - `git diff --check`: Passed (0 whitespace issues)
