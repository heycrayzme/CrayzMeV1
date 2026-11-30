# CRAYZME — Development Catalogue Bulk Approval & Search Acceptance Report

**Date:** 2026-11-30  
**Project:** `D:\crayzme_v1` (`main`, Alembic `c2d3e4f5a6b7 (head)`)  
**Environment:** `app_env=development`, `ALLOW_DEV_CATALOGUE_APPROVAL=true`, `AI_ENABLED=false`  
**Database:** `crayzme_v1_dev` (`127.0.0.1:5434`, role `crayzme_app`)

---

## 1. Source Inventory & Import Reconciliation

- **Master CSV:** `backend/data/imports/experiences_202611301651.csv` (`124` records, SHA-256 `a0ef2688a7d1f46ee9f30bbe4a7325b2836020a308306c22d9b55194cfaae547`).
- **Reconciliation:** `124` source records (`122` newly inserted + `2` matched existing seed records `legacy_id=10`, `legacy_id=77`, `0` missing, `0` invalid).
- **Total Database Experiences:** `156` (`124` legacy CSV origin + `32` seed origin).

---

## 2. Database Inventory Before & After Bulk Development Approval

| Metric | Before Bulk Approval | After Bulk Approval |
|---|---:|---:|
| Total experiences | `156` | `156` |
| `PUBLISHED` | `12` | `137` |
| `REVIEW_REQUIRED` | `116` | `0` |
| `DRAFT` | `9` | `0` |
| `EXPIRED` (excluded) | `16` | `16` |
| `ARCHIVED` (excluded) | `3` | `3` |
| Independently `VERIFIED` | `12` | `12` (100% preserved) |
| `is_dev_approved=true` | `0` | `125` |
| Discovery-eligible (`dev` mode) | `12` | `137` |
| Search-indexed (`search_tsv IS NOT NULL`) | `156` | `156` |

- **Idempotency Verified:** Second `--apply` run reported `Candidates to dev-approve & publish: 0` (`already_dev_approved: 125`, `already_verified_published: 12`, `excluded_archived: 3`, `excluded_expired: 16`).
- **Rollback Manifest:** Saved to [dev_approval_rollback_manifest.json](file:///D:/crayzme_v1/backend/docs/catalogue_import/dev_approval_rollback_manifest.json) (`125` records with full pre-approval fields).

---

## 3. Development-Only Controls & Safety Guardrails

- **Config Guard (`app/core/config.py`):** `ALLOW_DEV_CATALOGUE_APPROVAL=true` is rejected at startup if `APP_ENV=production`.
- **Schema (`c2d3e4f5a6b7`):** Added `is_dev_approved`, `dev_approved_at`, `dev_approval_reason` on `experiences`. Original `verification_status` (`NEEDS_REVIEW`/`PENDING`) and `last_verified_at` (`NULL`) are **never** fabricated.
- **Discovery Eligibility (`app/discovery/eligibility.py`, `service.py`, `hybrid_search.py`):** Development-approved records are only discoverable when `ALLOW_DEV_CATALOGUE_APPROVAL=true` and `APP_ENV != "production"`, and carry the limitation note: `"Development-approved for search testing; independent verification pending."`

---

## 4. Nandi Hills & Bhoga Nandeeshwara Validation (`AI_ENABLED=false`)

- **Nandi Hills (`nandi-hills`, `...-74`, `...-20`, `...-88`):** `PUBLISHED`, `is_dev_approved=true`, `search_aliases=['Nandi Betta', 'Nandhi Hills']`, `attraction_type='hill'`, `themes=['mountains', 'nature']`.
- **Bhoga Nandeeshwara Temple (`bhoga-nandeeshwara-temple`, `...-18`, `...-26`, `...-81`):** `PUBLISHED`, `is_dev_approved=true`, `search_aliases=['Bhoga Nandeswara', 'Nandishwara Temple']`, `attraction_type='temple'`, `themes=['spirituality', 'history']`.
- **Verified Queries:**
  - `nandi`, `nandi hills`, `nandhi` -> `nandi-hills` (`EXACT`), `nandi-hills-...-74`, `nandi-hills-...-20`
  - `bhoga`, `nandeeshwara`, `nandishwara`, `nandeswara` -> `bhoga-nandeeshwara-temple` (`EXACT`), `bhoga-...-18`, `bhoga-...-81`
  - `temple near nandi` -> `bhoga-...-18`, `bhoga-...-81`, `nandi-hills`

---

## 5. 29-Query Catalogue Search Matrix Highlights

- **Exact / Relevant Matches Returned (`26/29`):** `Trekking`, `Running`/`Jogging` (closest trails), `Water`, `Waterfalls`, `Lakes`, `Kayaking`, `Tufting` (`tufting-activity-7`), `Pottery` (`pottery-town-...-44`, `pottery-workshop-1`, `pottery-workshop-6`), `Temple`, `Heritage`, `Photography`, `Birdwatching`, `Sunrise`, `Adventure`, `Wildlife`, `Science`, `Cubbon`, `Lalbagh`, `Savanadurga`, `Antaragange`, `Shivagange`, `Avalabetta`, `Hesaraghatta`, `Mekedatu`, `Bannerghatta`.
- **Genuine Supply Gaps (`2/29`):** `Go karting` (`0` source records), `Skandagiri` (`0` source records).
- **Known Text Caveat (`Swimming`):** `hogenakkal-...-61` contains `"swimming"` in its `short_description` safety warning (`"No swimming..."`), causing a lexical hit alongside aquatic alternatives (`bangalore-kayak-club`, `bheemeshwari-kayaking`).

---

## 6. Browser Acceptance Screenshots & Regression Gates

- **Screenshots:** `backend/docs/screenshots/dev_bulk_approval/01_nandi_search.png` – `06_tufting_creative_search.png` (captured live against `http://127.0.0.1:3000/discover` + `http://127.0.0.1:8000` with `AI_ENABLED=false`).
- **Backend:** `ruff check`, `ruff format`, `alembic current` (`c2d3e4f5a6b7 (head)`), `pytest` (`98` passed, `90.86%` coverage including [test_dev_catalogue_approval.py](file:///D:/crayzme_v1/backend/tests/test_dev_catalogue_approval.py)).
- **Frontend:** `tsc --noEmit`, `eslint .`, `vitest run` (`13` files, `41` tests), `playwright test` (`5` passed).

---

## 7. Production Verification & Rollback Procedure

- **Production:** Keep `ALLOW_DEV_CATALOGUE_APPROVAL=false` (enforced by `Settings` invariant). None of the `125` `is_dev_approved` records can surface in production without genuine independent verification (`verification_status='VERIFIED'`, `last_verified_at` populated).
- **Rollback:** Restore original `publication_status`, `is_dev_approved=false`, `dev_approved_at=NULL`, and metadata for the `125` UUIDs listed in [dev_approval_rollback_manifest.json](file:///D:/crayzme_v1/backend/docs/catalogue_import/dev_approval_rollback_manifest.json).
