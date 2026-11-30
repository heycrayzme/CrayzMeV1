# CRAYZME — Live Discovery Root Cause & Runtime Fix Report

**Date:** 2026-11-30  
**Project:** `D:\crayzme_v1` (`main`, Alembic `b1c2d3e4f5a6 (head)`, `AI_ENABLED=false`)

---

## Mandatory Summary Metrics

| Metric | Before fix | After fix |
|---|---|---|
| Total database experiences | 156 | 156 |
| Master records imported | 124 (122 inserted, 2 enriched) | 124 (122 inserted, 2 enriched) |
| Published experiences | 12 | 12 |
| Discovery-eligible experiences | 12 | 12 |
| Nandi Hills database matches | 4 (`1 DRAFT`, `3 REVIEW_REQUIRED`) | 4 (`1 DRAFT`, `3 REVIEW_REQUIRED`) |
| Bhoga Nandeeshwara database matches | 4 (`4 REVIEW_REQUIRED`) | 4 (`4 REVIEW_REQUIRED`) |
| Search results for `nandi` | `0` (missing search index + unverified DB state) | `0` (`CATALOGUE_UNPUBLISHED_OR_PENDING`; `7` indexed unpublished matches) |
| Search results for `bhoga` | `0` (missing search index + unverified DB state) | `0` (`CATALOGUE_UNPUBLISHED_OR_PENDING`; `4` indexed unpublished matches) |

> **Note:** `nandeswara` previously returned `1` false-positive `pg_trgm` match (`0.30` threshold); raising the `pg_trgm` threshold to `0.55` (`len <= 5`) / `0.48` (`len > 5`) eliminated the false positive so `nandeswara` accurately reports `0` verified matches (`4` unpublished DB matches).

---

## Confirmed Root Causes (Section 5 Classification)

1. **`D. NOT_PUBLISHED` & `E. VERIFICATION_PENDING` (Primary Blocker for `nandi` & `bhoga`)**:
   - All `156` experiences (`124` legacy CSV + `32` seed) are in `crayzme_v1_dev` and ALL `156` are FTS-indexed (`search_tsv IS NOT NULL = 156`).
   - All `4` **Nandi Hills** records (`nandi-hills` `DRAFT:PENDING`; `...-20`, `...-74`, `...-88` `REVIEW_REQUIRED:NEEDS_REVIEW`) and all `4` **Bhoga Nandeeshwara Temple** records (`bhoga-nandeeshwara-temple`, `...-18`, `...-26`, `...-81` `REVIEW_REQUIRED:NEEDS_REVIEW`) are **unverified and unpublished**.
   - By product safety/verification rules, unpublished/unverified experiences are excluded from consumer recommendations.
2. **`H. CANDIDATE_RETRIEVAL_FAILURE` (`pg_trgm` false positive & locality carry-over)**:
   - `pg_trgm` `word_similarity >= 0.30` (`len > 5`) produced a false-positive hit on `nandeswara`; calibrated to `0.55` / `0.48`.
   - `conversations.py` retained `understood_activity_label` from the previous turn when transitioning to a locality-matched destination like `"lalbagh"` after `"cubbon"`. Fixed in `conversations.py`.

---

## Verified Runtime & Executed SQL

- **Frontend:** `node.exe` (`next start`, `127.0.0.1:3000`, `API_INTERNAL_URL=http://127.0.0.1:8000`)
- **Backend:** `uvicorn.exe` (`app.main:app`, `127.0.0.1:8000`, `D:\crayzme_v1\backend`)
- **PostgreSQL:** `127.0.0.1:5434`, database `crayzme_v1_dev`, role `crayzme_app`
- **SQL Results:**
  - `SELECT current_database(), inet_server_port(), current_user;` -> `('crayzme_v1_dev', 5434, 'crayzme_app')`
  - `SELECT COUNT(*) AS total_experiences FROM experiences;` -> `156`
  - `SELECT COUNT(*) FROM experiences WHERE search_tsv IS NOT NULL;` -> `156`
  - `WHERE CAST(experiences AS TEXT) ILIKE '%nandi%' OR ... '%nande%' OR ... '%bhoga%'` -> `13` rows (all `DRAFT`/`REVIEW_REQUIRED`).

---

## Remaining Catalogue Blockers (Administrative Action Required)

To make Nandi Hills and Bhoga Nandeeshwara Temple discoverable without bypassing verification:
1. Complete editorial review & verification (`verification_status -> VERIFIED`, `last_verified_at` set, coordinates/duration/access verified) and publish (`publication_status -> PUBLISHED`) for canonical **Nandi Hills** (`nandi-hills` or `legacy_id=20`) and **Bhoga Nandeeshwara Temple** (`bhoga-nandeeshwara-temple` or `legacy_id=18`).
2. Deduplicate overlapping legacy imports (`20`, `74`, `88` for Nandi Hills; `18`, `26`, `81` for Bhoga Nandeeshwara Temple).

---

## Screenshots & Regression Evidence
- **Browser Acceptance Screenshots:** `backend/docs/screenshots/live_acceptance/01_nandi.png` – `13_go_karting.png` (captured against `http://127.0.0.1:3000/discover` + `http://127.0.0.1:8000` with `AI_ENABLED=false`).
- **Files Changed:** `backend/app/discovery/hybrid_search.py`, `backend/app/discovery/conversations.py`, `backend/docs/LIVE_DISCOVERY_ROOT_CAUSE_AND_FIX_REPORT.md`.
