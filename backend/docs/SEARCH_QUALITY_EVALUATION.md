# Search Quality & Performance Evaluation

**Test Environment:** `crayzme_v1_dev` (`156` experiences, `12` `PUBLISHED`+`VERIFIED`) & `crayzme_v1_test` (`AI_ENABLED=false`)

## Before vs After

| Metric | Before | After |
|---|---|---|
| `nandi` / `nandhi` / `nandi betta` (on published fixtures) | `0` hits (fell back to unknown activity / `cubbon-park`) | **100% Top-1 `Nandi Hills`** (`PARTIAL_NAME` / `ALIAS`), `Bhoga Nandeeshwara Temple` as Adjacent |
| `nandeeshwara` / `nandishwara` / `nandeswara` | `0` hits | **100% Top-1 `Bhoga Nandeeshwara Temple`** (`PARTIAL_NAME` / `PHONETIC_FUZZY`) |
| `temple` / `temples` | Mapped to `"palaces & monuments"` | Mapped to `"temple visits"`, `basavanagudi-heritage-walk` at #1 |
| `swimming` | Suggested `"social dining"` | `0` false matches; suggests water-related activities |
| `water` | `"I couldn't find a verified water right now."` | Broad theme clarification + verified lakeside options |
| False default-profile fallback rate | High on unrecognized queries | **0%** across 65-query regression suite |

## 65-Query Regression Matrix Outcomes (`crayzme_v1_dev`, `AI_ENABLED=false`)
- `SEARCH_PASS`: `39`
- `VERIFICATION_OR_PUBLICATION_BLOCKED`: `18` (e.g. `nandi`, `nandi hills`, `bhoga`, `skandagiri`, `savandurga`, `shivagange`, `antaragange`, `avalabetta`, `mekedatu`, `tufting`, `pottery`, `kayaking`, `live music`)
- `CATALOGUE_SUPPLY_GAP`: `8` (`go karting`, `gokarting`, `karting`, `swimming`, `pub`, `nightlife`, etc.)
- `SEARCH_FAILURE`: **`0`**

## Latency & PostgreSQL `EXPLAIN ANALYZE`
- **End-to-end 65-query latency**: `min = 25.2 ms`, `median = 39.0 ms`, `max = 161.4 ms`.
- **FTS (`ix_experiences_search_tsv_gin`)**: `Bitmap Index Scan`, **Execution Time: `0.080 ms`**.
- **`pg_trgm` (`word_similarity`)**: **Execution Time: `1.230 ms`** on `156` rows.
