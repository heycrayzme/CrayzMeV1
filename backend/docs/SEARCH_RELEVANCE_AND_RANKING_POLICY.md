# Search Relevance and Ranking Policy

**Modules:** `backend/app/discovery/hybrid_search.py`, `backend/app/discovery/service.py`, `backend/app/discovery/similarity.py`

## Precedence Hierarchy

1. **Exact Destination / Title Match** (`1.00`)
2. **Verified Exact Alias** (`0.96`, or `0.89` for alias token match)
3. **Strong Title Prefix / Partial-Name Match** (`0.86–0.92`)
4. **FTS / Phonetic / `pg_trgm` Match** (`0.50–0.84`)
5. **Token / Activity / Theme Match** (`0.78`)
6. **Geographic Complement** (`+0.04` boost or `0.56` nearby complement)
7. **Stage 2/3 Similarity Fallback** (`CLOSEST` / `ALTERNATIVE`) — gated so standalone activities (`go-karting`, `swimming`, `tufting`, `pottery`, `trekking`, `running`) never fall back to unrelated categories.

## Product Slots (Max 3)
- **Safe Bet**: Highest-ranked eligible direct destination/activity match.
- **Adjacent**: Eligible approximate-name match, related activity, or nearby geographic complement.
- **Wildcard**: Complementary verified option when appropriate; empty slots are never filled with unrelated experiences.

## Truthful Explanations
- `EXACT_NAME`, `ALIAS`, `PARTIAL_NAME` -> `match_type = "EXACT"`
- `PHONETIC_FUZZY`, `FTS`, `GEO_COMPLEMENT` -> `match_type = "CLOSEST"` with transparent explanation (e.g. `"Approximate name or spelling similarity"`).
