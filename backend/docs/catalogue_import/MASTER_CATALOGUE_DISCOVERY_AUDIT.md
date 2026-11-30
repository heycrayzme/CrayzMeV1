# CRAYZME — Master Catalogue Import and Discovery Data Audit

**Audit Date:** 2026-11-30  
**Scope:** Read-only diagnostic audit of `D:\crayzme_v1` (source CSV, PostgreSQL `crayzme_v1_dev`, discovery engine, and live API/frontend behavior).  
**Reconciliation Companion File:** [MASTER_CATALOGUE_RECONCILIATION.csv](file:///D:/crayzme_v1/backend/docs/catalogue_import/MASTER_CATALOGUE_RECONCILIATION.csv)

---

## A. Actual Running Environment

| Component | Verified Value |
|---|---|
| Project Root | `D:\crayzme_v1` (confirmed NOT running `D:\crayzme`) |
| Git Commit (`HEAD`) | `8b0f2de6efff099fcae2756929c37c09a05ec52e` (`8b0f2de` on `main`) |
| Frontend Process & Port | `node.exe` (PID `17428`, `next start --hostname 127.0.0.1 --port 3000`) |
| Frontend API Base URL | `NEXT_PUBLIC_API_BASE_URL=` (empty, proxied via `API_INTERNAL_URL=http://127.0.0.1:8000`) |
| Backend Process & Port | `uvicorn.exe` (PID `31052`) / `python.exe` (PID `24300`), `app.main:app --host 127.0.0.1 --port 8000` |
| Backend Working Directory | `D:\crayzme_v1\backend` |
| PostgreSQL Host & Port | `127.0.0.1:5434` (`postgres.exe` PID `12936`, data dir `D:\crayzme_v1\backend\.pgdata`) |
| Database Name | `crayzme_v1_dev` (`postgresql+psycopg://crayzme_app:***@127.0.0.1:5434/crayzme_v1_dev`) |
| Alembic Revision | `a4b5c6d7e8f9 (head)` |
| `AI_ENABLED` Config | `false` (`Settings.ai_enabled = False`, not overridden in `.env`) |
| DB Alignment | Backend is connected to the exact same `crayzme_v1_dev` database used during the Phase 2 CSV import. |

---

## B. Source CSV Inventory

- **File:** `backend/data/imports/experiences_202611301651.csv`
- **SHA-256:** `a0ef2688a7d1f46ee9f30bbe4a7325b2836020a308306c22d9b55194cfaae547`
- **Total Records:** `124` (unique legacy IDs `1`–`124`)
- **Active vs Inactive in Source:** `121` active, `3` inactive (`2`, `3`, `19`)
- **Legacy `verification_status`:** All `124` have `REVIEW_REQUIRED` (`6` legacy `verified=true` conflict with `REVIEW_REQUIRED`).

---

## C. Database Inventory (`crayzme_v1_dev`)

Executed with `SET LOCAL app.rls_bypass = 'true'` inside a read-only transaction:

| Metric | SQL Query | Exact Count |
|---|---|---:|
| Total experiences | `SELECT COUNT(*) FROM experiences` | `156` |
| Published experiences | `SELECT COUNT(*) FROM experiences WHERE publication_status = 'PUBLISHED'` | `12` |
| Verified experiences | `SELECT COUNT(*) FROM experiences WHERE verification_status = 'VERIFIED'` | `12` |
| Draft experiences | `SELECT COUNT(*) FROM experiences WHERE publication_status = 'DRAFT'` | `9` |
| Review-required experiences | `SELECT COUNT(*) FROM experiences WHERE publication_status = 'REVIEW_REQUIRED'` | `116` |
| Archived experiences | `SELECT COUNT(*) FROM experiences WHERE publication_status = 'ARCHIVED'` | `3` |
| Suspended experiences | `SELECT COUNT(*) FROM experiences WHERE is_suspended = true` | `0` |
| Expired experiences | `SELECT COUNT(*) FROM experiences WHERE publication_status = 'EXPIRED' OR (event_end_at IS NOT NULL AND event_end_at < NOW()) OR (validity_end_at IS NOT NULL AND validity_end_at < NOW())` | `16` |
| Eligible for discovery | `SELECT COUNT(*) FROM experiences WHERE is_suspended = false AND publication_status = 'PUBLISHED' AND verification_status = 'VERIFIED' AND (event_end_at IS NULL OR event_end_at >= NOW()) AND (validity_end_at IS NULL OR validity_end_at >= NOW())` | `12` |
| Originating from legacy CSV | `SELECT COUNT(DISTINCT experience_id) FROM experience_sources WHERE source_title ILIKE '%legacy%' OR notes ILIKE '%legacy_id%'` | `124` |
| Originating from seed data | `SELECT COUNT(*) FROM experiences e WHERE NOT EXISTS (SELECT 1 FROM experience_sources es WHERE es.experience_id = e.id AND (es.source_title ILIKE '%legacy%' OR es.notes ILIKE '%legacy_id%'))` | `32` |

### Why Only 12 Experiences Are Discoverable

Every one of the `124` legacy CSV records IS present in `crayzme_v1_dev`, but **zero newly inserted legacy records have been verified or published**. Only the `12` pre-existing Bengaluru pilot seed experiences (`PUBLISHED` + `VERIFIED`) are eligible for public discovery:
1. `basavanagudi-heritage-walk` (`Basavanagudi Old-Bengaluru DIY Walk`)
2. `bengaluru-palace` (`Bengaluru Palace Heritage Tour`)
3. `cubbon-park` (`Cubbon Park`)
4. `indiranagar-street-art-and-cafe-walk` (`Indiranagar Street Art & Indie Walk`)
5. `jakkur-lake` (`Jakkur Lake Birding Loop`)
6. `jawaharlal-nehru-planetarium` (`Jawaharlal Nehru Planetarium Sky Theatre`)
7. `kr-market-flower-photography-walk` (`KR Market Morning Flower Walk`)
8. `lalbagh-botanical-garden` (`Lalbagh Botanical Garden`)
9. `malleswaram-heritage-and-coffee-walk` (`Malleswaram Heritage & Filter Coffee Walk`)
10. `sankey-tank` (`Sankey Tank Lakeside Walk`)
11. `tipu-sultans-summer-palace` (`Tipu Sultan's Summer Palace`)
12. `visvesvaraya-industrial-and-technological-museum` (`Visvesvaraya Industrial & Technological Museum`)

---

## D. Import Execution Status

| Stage | Status | Evidence |
|---|---|---|
| A. CSV validation | **COMPLETE** | `124` records validated; SHA-256 `a0ef2688a7d1f46ee9f30bbe4a7325b2836020a308306c22d9b55194cfaae547`. |
| B. Dry-run preparation | **COMPLETE** | Dry-run & duplicate reconciliation reports generated; normalized workbook written. |
| C. Actual database insertion | **COMPLETE** | `122` new experience records inserted into `experiences` + `124` `experience_sources` (`[legacy_csv_id:N]`). Second `--apply` was 100% idempotent (`skipped_idempotent: 124`). |
| D. Existing record enrichment | **COMPLETE** | `2` pre-existing records enriched: `legacy_id=10` (`visvesvaraya-industrial-and-technological-museum`, `PUBLISHED`/`VERIFIED`) and `legacy_id=77` (`savandurga`, `REVIEW_REQUIRED`/`NEEDS_REVIEW`). |
| E. Verification | **NOT_EXECUTED** | By design for Phase 2 safety: `103` imported records remain `NEEDS_REVIEW`, `16` `EXPIRED`, `3` `ARCHIVED` (`verification_status` never promoted to `VERIFIED`). |
| F. Publication | **NOT_EXECUTED** | Zero newly imported legacy records have `publication_status = 'PUBLISHED'`. |

---

## E. Reconciliation of All 124 Master Records

Full record-level table is in [MASTER_CATALOGUE_RECONCILIATION.csv](file:///D:/crayzme_v1/backend/docs/catalogue_import/MASTER_CATALOGUE_RECONCILIATION.csv).

| Reconciliation Classification | Count | Notes |
|---|---:|---|
| `IMPORTED_REVIEW_REQUIRED` | `103` | Inserted into DB; `publication_status=REVIEW_REQUIRED`, `verification_status=NEEDS_REVIEW`. |
| `EXPIRED` | `16` | One-time legacy events past end date (`publication_status=EXPIRED`). |
| `INACTIVE` | `3` | Inactive legacy IDs `2`, `3`, `19` (`publication_status=ARCHIVED`). |
| `MATCHED_EXISTING` | `2` | `legacy_id=10` (`visvesvaraya-industrial-and-technological-museum`, discoverable) and `legacy_id=77` (`savandurga`, `REVIEW_REQUIRED`). |
| `IMPORTED_AND_DISCOVERABLE` | `0` | No newly inserted legacy record has been verified & published yet. |
| `NOT_IMPORTED` / `IMPORT_FAILED` | `0` | All `124` source IDs accounted for in `experience_sources`. |
| **Total** | **124** | **100% accounted for** |

---

## F. Activity-Specific Inventory

| Activity | Source CSV | Target DB | Published | Discovery-Eligible | Discovery-Eligible Slugs / Notes |
|---|---:|---:|---:|---:|---|
| Temple visits | 33 | 23 | 2 | 2 | `basavanagudi-heritage-walk` (has `temple` tag), `malleswaram-heritage-and-coffee-walk` (`heritage` walk). Dedicated temples (e.g. `gavi-gangadhareshwara-temple-...-36`, `ghati-subramanya-...-38`, `bhoga-nandeeshwara-temple-...-18`) are `REVIEW_REQUIRED`. |
| Palace visits | 27 | 3 | 2 | 2 | `bengaluru-palace`, `tipu-sultans-summer-palace`. Legacy `tipu-sultan-summer-palace-...-67` is `REVIEW_REQUIRED`. |
| Heritage walks | 9 | 10 | 2 | 2 | `basavanagudi-heritage-walk`, `malleswaram-heritage-and-coffee-walk`. |
| Monuments | 29 | 18 | 1 | 1 | `tipu-sultans-summer-palace` (`asi-monument`). Forts (`devanahalli-fort`, `gandikota-...`, `gudibande-...`) are `REVIEW_REQUIRED`/`DRAFT`. |
| Trekking | 32 | 28 | 0 | 0 | All 28 (`makalidurga-trek-4`, `savandurga`, `antaragange-...`, `kabbaladurga-...`, etc.) are `REVIEW_REQUIRED`/`DRAFT`. |
| Go-karting | 0 | 0 | 0 | 0 | Not present in source CSV or `crayzme_v1_dev`. |
| Tufting | 1 | 1 | 0 | 0 | `tufting-activity-7` (`REVIEW_REQUIRED`/`NEEDS_REVIEW`). |
| Pottery | 13 | 5 | 0 | 0 | `pottery-workshop-1`, `pottery-workshop-6`, `pottery-town-...-44`, `beginner-pottery-workshop-2` (`REVIEW_REQUIRED`/`ARCHIVED`). |
| Birdwatching | 12 | 14 | 2 | 2 | `jakkur-lake`, `sankey-tank`. |
| Photography | 20 | 34 | 8 | 8 | `bengaluru-palace`, `cubbon-park`, `indiranagar-street-art-and-cafe-walk`, `jakkur-lake`, `kr-market-flower-photography-walk`, `lalbagh-botanical-garden`, `sankey-tank`, `tipu-sultans-summer-palace`. |
| Live music | 14 | 14 | 0 | 0 | All 14 (`indira-gandhi-musical-fountain-11`, `chowdiah-utsava-*`, etc.) are `REVIEW_REQUIRED` or `EXPIRED`. |
| Pub activities | 0 | 0 | 0 | 0 | Not present in source CSV or `crayzme_v1_dev`. |
| Kayaking | 15 | 4 | 0 | 0 | `bangalore-kayak-club-...-69`, `bheemeshwari-kayaking-...-90`, `bheemeshwari-...-34`, `hogenakkal-...-61` (`REVIEW_REQUIRED`). |
| Science museums | 6 | 8 | 2 | 2 | `jawaharlal-nehru-planetarium`, `visvesvaraya-industrial-and-technological-museum`. |

---

## G. Temple Classification Root Cause

Tracing `"temple"` end-to-end:
1. **Intent & Alias Resolution (`backend/app/discovery/taxonomy.py:166`)**: `ACTIVITY_SYNONYMS` maps `"temple"` directly into `"palaces-monuments"`:
   ```python
   "palaces-monuments": ("palace", "palaces", "fort", "monument", "temple"),
   ```
   (Note: plural `"temples"` is omitted from line 166, so `"temples"` falls through to `detect_explicit_activity_phrase()` as `requested_activities=["temples"]`.)
2. **Display Label (`taxonomy.py:110`)**: `ACTIVITY_DISPLAY_LABELS["palaces-monuments"]` is `"palaces & monuments"`, which sets `normalized_intent.understood_activity_label = "palaces & monuments"`.
3. **Category Mapping (`taxonomy.py:56`, `conversations.py:42`)**: `"palaces-monuments"` and `"temple"` map to category `"heritage"`.
4. **Candidate Retrieval & Scoring (`service.py:252-292`)**: Queries the `12` `PUBLISHED`+`VERIFIED` experiences. `basavanagudi-heritage-walk` (has `temple` tag + `heritage` category), `malleswaram-heritage-and-coffee-walk` (`heritage` category), and `bengaluru-palace` (`heritage` category) match and are returned.
5. **Frontend Rendering (`frontend/src/app/discover/page.tsx:399-402`)**: Reads `response.normalized_intent.understood_activity_label` (`"palaces & monuments"`) and renders: `"Showing results for: palaces & monuments."`

**Conclusion:** Merging `"temple"` into `"palaces-monuments"` in `taxonomy.py` causes temple searches to be mislabeled as `"palaces & monuments"` and ranked alongside palaces and walks, while dedicated temple experiences remain unverified in `REVIEW_REQUIRED`.

---

## H. Candidate Rejection Analysis

| Query | Source Matches | DB Matches | Published Matches | Candidates Retrieved | Rejected by Verification | Rejected by Publication (after verification) | Rejected by Schedule/Expiry | Rejected by Activity Relevance / Other | Final Recommendations |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `temple` | 33 | 23 | 2 | 12 (`PUBLISHED`+`VERIFIED`) | 21 | 0 | 0 | 9 (non-heritage/non-temple seed items) | `basavanagudi-heritage-walk`, `malleswaram-heritage-and-coffee-walk`, `bengaluru-palace` |
| `trekking` | 31 | 27 | 0 | 12 (`PUBLISHED`+`VERIFIED`) | 27 | 0 | 0 | 9 (Stage 2/3 `CLOSEST` returns 3 nature walks) | `jakkur-lake`, `lalbagh-botanical-garden`, `cubbon-park` |
| `tufting` | 1 | 1 | 0 | 12 (`PUBLISHED`+`VERIFIED`) | 1 | 0 | 0 | 10 (Stage 2/3 `CLOSEST` returns 2 creative/indoor items) | `indiranagar-street-art-and-cafe-walk`, `visvesvaraya-industrial-and-technological-museum` |
| `go-karting` | 0 | 0 | 0 | 12 (`PUBLISHED`+`VERIFIED`) | 0 | 0 | 0 | 12 (all 12 seed items fail Stage 2/3 relevance gate) | `[]` (`0` recommendations) |

---

## I. Backend vs Frontend Comparison (`POST /api/v1/discovery/ask`, `AI_ENABLED=false`)

Live API calls against `http://127.0.0.1:8000/api/v1/discovery/ask`:

| Query | Backend `requested_activities` | Backend `requested_categories` | Backend `recommendations` | Matches Frontend Behaviour? |
|---|---|---|---|---|
| `temple` | `['palaces-monuments']` | `['heritage']` | `basavanagudi-heritage-walk`, `malleswaram-heritage-and-coffee-walk`, `bengaluru-palace` | **Yes** — backend returns these exact 3 items and `understood_activity_label="palaces & monuments"`. |
| `temples` | `['temples']` | `[]` | `basavanagudi-heritage-walk`, `malleswaram-heritage-and-coffee-walk` | **Yes** — plural bypasses `"palaces-monuments"` synonym. |
| `temple visit` | `['palaces-monuments']` | `['heritage']` | `basavanagudi-heritage-walk`, `malleswaram-heritage-and-coffee-walk`, `bengaluru-palace` | **Yes** — same alias bug as `temple`. |
| `trekking` | `['trekking']` | `['adventure']` | `jakkur-lake`, `lalbagh-botanical-garden`, `cubbon-park` | **Yes** — Stage 2/3 `CLOSEST` fallback matches nature/park walks because 0 treks are published. |
| `tufting` | `['tufting']` | `['creative-experiences']` | `indiranagar-street-art-and-cafe-walk`, `visvesvaraya-industrial-and-technological-museum` | **Yes** — Stage 2/3 `CLOSEST` fallback matches creative/indoor items because `tufting-activity-7` is `REVIEW_REQUIRED`. |
| `go karting` | `['go-karting']` | `['adventure']` | `[]` | **Yes** — 0 DB records and strict relevance gate blocks unrelated parks/walks. |
| `pottery` | `['pottery']` | `['creative-experiences']` | `basavanagudi-heritage-walk`, `kr-market-flower-photography-walk`, `malleswaram-heritage-and-coffee-walk` | **Yes** — Stage 2/3 `CLOSEST` fallback because all 5 pottery DB rows are `REVIEW_REQUIRED`/`ARCHIVED`. |
| `palace` | `['palaces-monuments']` | `['heritage']` | `basavanagudi-heritage-walk`, `malleswaram-heritage-and-coffee-walk`, `bengaluru-palace` | **Yes**. |
| `heritage walk` | `['heritage-walks']` | `['nature', 'heritage']` | `basavanagudi-heritage-walk`, `tipu-sultans-summer-palace` | **Yes**. |

**Verdict:** The frontend is **not** displaying stale data — it renders the exact recommendations and `understood_activity_label` returned live by the backend.

---

## J. Catalogue Freshness Findings

- `backend/app/discovery/service.py` (`lines 252–266`) queries PostgreSQL live on every discovery request (`select(Experience).where(...)`) with eager-loaded `category_links`, `media_items`, and `provider`.
- There is **no** in-memory catalogue snapshot, **no** Redis/TTL cache, **no** static seed fallback, and **no** pre-relevance SQL `LIMIT`.
- Newly verified and published experiences become discoverable **immediately on the next API request** without code changes or server restarts.

---

## K. Confirmed Defects

1. **Catalogue Publication Bottleneck (Data State):** All `124` legacy CSV experiences were imported, but `103` remain `REVIEW_REQUIRED`/`NEEDS_REVIEW` (and `16` `EXPIRED`, `3` `ARCHIVED`), leaving only `12` seed experiences visible in discovery. Thus `trekking`, `tufting`, `pottery`, `live music`, `kayaking`, and dedicated `temples` have `0` published matches.
2. **Temple Taxonomy Conflation (`taxonomy.py:166`, `conversations.py:42`):** `"temple"` is mapped into `"palaces-monuments"` (`"palaces & monuments"`), conflating temple visits with palaces/monuments, while `"temples"` (plural) is not mapped at all.
3. **Broad `CLOSEST` Fallback on Specific Activities (`trekking`, `pottery`):** When `0` exact verified matches exist for `trekking` or `pottery`, Stage 2/3 `CLOSEST` similarity still surfaces generic parks (`cubbon-park`, `jakkur-lake`) or walks (`basavanagudi-heritage-walk`) with `match_summary_type=CLOSEST`.
4. **Missing Activities in Catalogue:** `go-karting` and `pub activities` have `0` records in both the source CSV and `crayzme_v1_dev`.

---

## L. Recommended Corrective Actions

1. **Separate Temple Taxonomy:** Split `"temple-visits"` (`"temple"`, `"temples"`, `"temple visit"`, `"mandir"`, `"shrine"`) into its own canonical activity in `taxonomy.py` with display label `"temple visits"`, distinct from `"palaces-monuments"` and `"heritage-walks"`.
2. **Editorial Verification & Publication Wave:** Prioritize reviewer verification and publication of clean, high-demand `REVIEW_REQUIRED` records in `crayzme_v1_dev` (starting with `tufting-activity-7`, `pottery-town-...-44`, top Bengaluru treks like `savandurga` / `makalidurga-trek-4`, and dedicated temples like `gavi-gangadhareshwara-temple-...-36` / `ghati-subramanya-...-38`).
3. **Deduplicate Legacy vs Seed Overlaps Before Publishing:** Resolve duplicates (`Tipu Sultan Summer Palace` `67` vs `tipu-sultans-summer-palace`, `Visvesvaraya Museum` `33` vs `visvesvaraya-industrial-and-technological-museum`, `Pottery Workshop` `1` vs `6`, `Makalidurga` `4` vs `62`, `Chunchi Falls` `5` vs `60`).
4. **Source New Verified Venues for Missing Categories:** Add verified Bengaluru `go-karting` and `pub activities` experiences if those categories are part of launch scope.

---

## M. Outstanding Verification and Publication Requirements

- `103` `REVIEW_REQUIRED` records require editorial verification (`verification_status -> VERIFIED`, `last_verified_at` populated, `publication_status -> PUBLISHED`) via the reviewer/admin workflow before they can appear in discovery.
- `16` `EXPIRED` one-time event records should remain non-public unless updated with future verified dates.
- `3` `ARCHIVED` inactive legacy records (`2`, `3`, `19`) should remain excluded.
