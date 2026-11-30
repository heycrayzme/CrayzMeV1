# CRAYZME — P0 Hybrid Search, Catalogue Reconciliation & Intelligent Discovery Implementation Report

**Date:** 2026-11-30  
**Project:** `D:\crayzme_v1` (`main`)  
**Alembic Revision:** `b1c2d3e4f5a6 (head)`  
**AI Mode:** `AI_ENABLED=false` (100% deterministic core search pipeline)

---

## A. Confirmed Root Causes
1. Queries not in `ACTIVITY_SYNONYMS` (e.g. `nandi`, `nandeeshwara`, `run`) fell back to unknown activity tags (`ACTIVITY_UNAVAILABLE`) without searching destination names, aliases, FTS, `pg_trgm`, or phonetics.
2. `eligibility.py:117` strictly enforced `exp.city == "Bengaluru"`, which would reject Bengaluru-region destinations (`Chikkaballapur`, `Ramanagara`, `Bengaluru Rural`) such as Nandi Hills, Bhoga Nandeeshwara Temple, and Savandurga even when published.
3. `"temple"` was mapped to `"palaces-monuments"` (`taxonomy.py`), `"water"` was treated as a literal activity, `"swimming"` suggested `"social dining"`, and `"nandi hills"` was hijacked by `"hills"` in `THEME_SPECS`.

## B. Actual Running Environment
- **Frontend:** `http://127.0.0.1:3000` (`next start`, `D:\crayzme_v1\frontend`, `API_INTERNAL_URL=http://127.0.0.1:8000`)
- **Backend:** `http://127.0.0.1:8000` (`uvicorn app.main:app`, `D:\crayzme_v1\backend`)
- **PostgreSQL:** `127.0.0.1:5434`, database `crayzme_v1_dev` (`D:\crayzme_v1\backend\.pgdata`), `pg_trgm 1.6` enabled.

## C–F. Master Catalogue Reconciliation, DB Inventory & Nandi/Bhoga Status
- **Source CSV:** `backend/data/imports/experiences_202611301651.csv` (`124` records, all `124` present in `experience_sources`).
- **Database Inventory (`crayzme_v1_dev`):** `156` total (`124` legacy + `32` seed), `12` `PUBLISHED`, `12` `VERIFIED`, `12` discovery-eligible, `116` `REVIEW_REQUIRED`, `9` `DRAFT`, `16` `EXPIRED`, `3` `ARCHIVED`, `0` `is_suspended`.
- **Nandi Hills (`4` DB records):** `nandi-hills` (`DRAFT`/`PENDING`) + `3` legacy CSV records (`20`, `74`, `88` in `REVIEW_REQUIRED`/`NEEDS_REVIEW`). `0` published.
- **Bhoga Nandeeshwara Temple (`4` DB records):** `bhoga-nandeeshwara-temple` (`REVIEW_REQUIRED`/`NEEDS_REVIEW`, coords `13.394100, 77.694200`) + `3` legacy CSV records (`18`, `26`, `81` in `REVIEW_REQUIRED`/`NEEDS_REVIEW`). `0` published.

## G–L. Hybrid Search, Normalization, Phonetics, Geo & Ranking
- **Migration `b1c2d3e4f5a6`:** Enabled `pg_trgm`, added `search_aliases`, `attraction_type`, `themes`, `search_document_text`, weighted `search_tsv` (`A`/`B`/`C`/`D`), GIN indexes (`ix_experiences_search_tsv_gin`, `ix_experiences_title_trgm_gin`, `ix_experiences_search_text_trgm_gin`), and `trg_experiences_search_sync` trigger.
- **Normalization & Phonetics (`app/discovery/normalization.py`):** NFKD Unicode folding, punctuation/hyphen normalization, conservative singularization, `indian_phonetic_key` (`Nandi == Nandhi`, `Nandeeshwara == Nandishwara == Nandeswara`, `Shivagange == Sivagange`, `Savandurga ~ Savanadurga`).
- **Unified Retrieval & Ranking (`app/discovery/hybrid_search.py`):** Merges Exact Name (`1.00`), Alias (`0.89–0.96`), Partial Name (`0.85–0.92`), Phonetic/Fuzzy (`0.50–0.83`), FTS (`0.58–0.84`), Token (`0.78`), and Geo Complement (`+0.04` / `0.56` via `haversine_km`), then enforces full `evaluate_eligibility()` rules.
- **Admin Diagnostics:** `backend/scripts/diagnose_discovery_search.py --query "<term>"` (read-only).

## M–Q. Evaluation, Matrix, Browser Screenshots & Performance
- **65-Query Regression Matrix:** `39 SEARCH_PASS`, `18 VERIFICATION_OR_PUBLICATION_BLOCKED`, `8 CATALOGUE_SUPPLY_GAP`, `0 SEARCH_FAILURE` (`min=25.2ms`, `median=39.0ms`, `max=161.4ms`).
- **PostgreSQL `EXPLAIN ANALYZE`:** FTS `Bitmap Index Scan` on `ix_experiences_search_tsv_gin` (`0.080 ms`); `pg_trgm` `word_similarity` (`1.230 ms`).
- **Browser Acceptance Screenshots:** `backend/docs/screenshots/hybrid_search/01_tufting.png` – `10_temple_near_nandi_hills.png`.
- **Related Docs:** [HYBRID_SEARCH_ARCHITECTURE.md](file:///D:/crayzme_v1/backend/docs/HYBRID_SEARCH_ARCHITECTURE.md), [SEARCH_NORMALIZATION_AND_PHONETIC_MATCHING.md](file:///D:/crayzme_v1/backend/docs/SEARCH_NORMALIZATION_AND_PHONETIC_MATCHING.md), [SEARCH_RELEVANCE_AND_RANKING_POLICY.md](file:///D:/crayzme_v1/backend/docs/SEARCH_RELEVANCE_AND_RANKING_POLICY.md), [ACTIVITY_AND_DESTINATION_TAXONOMY.md](file:///D:/crayzme_v1/backend/docs/ACTIVITY_AND_DESTINATION_TAXONOMY.md), [CATALOGUE_SEARCH_INDEX_MANAGEMENT.md](file:///D:/crayzme_v1/backend/docs/CATALOGUE_SEARCH_INDEX_MANAGEMENT.md), [SEARCH_QUALITY_EVALUATION.md](file:///D:/crayzme_v1/backend/docs/SEARCH_QUALITY_EVALUATION.md).

## R–T. Catalogue Gaps, Verification Requirements & Quality Gates
- **Catalogue Supply & Verification:** `103` `REVIEW_REQUIRED` legacy records (including Nandi Hills, Bhoga Nandeeshwara Temple, Savandurga, Tufting, Pottery, Treks, Kayaking) await editorial verification & publication; `go-karting`, `running`, and `pub-activity` have `0` source records.
- **Acceptance Status:** Hybrid Search & Discovery Engineering: **PASS**; Full Catalogue Publication Coverage: **PARTIAL (awaiting editorial verification/publication)**.
