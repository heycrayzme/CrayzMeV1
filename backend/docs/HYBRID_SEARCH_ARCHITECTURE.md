# CRAYZME Hybrid Search Architecture

**Version:** `1.0`  
**Module:** `backend/app/discovery/hybrid_search.py`  
**AI Mode:** `AI_ENABLED=false` (deterministic core pipeline; optional AI gateway preserved)

## Overview

CRAYZME's discovery engine uses a unified multi-strategy retrieval architecture over PostgreSQL (`crayzme_v1_dev`) rather than relying solely on static activity-keyword matching.

## Retrieval Strategies

1. **Exact Destination / Title Match (`EXACT_NAME`, `1.00`)**: Normalized query matches `title`, `location_name`, or `slug`.
2. **Catalogue Alias Match (`ALIAS`, `0.89–0.96`)**: Normalized query matches `experiences.search_aliases` or `CANONICAL_LOCALE_SYNONYMS`.
3. **Partial-Name & Prefix Match (`PARTIAL_NAME`, `0.85–0.92`)**: Token/prefix matches across `title` and `location_name` (e.g. `"nandi"` -> `"Nandi Hills"`, `"cubbon"` -> `"Cubbon Park"`).
4. **PostgreSQL Full-Text Search (`FTS`, `0.58–0.84`)**: Weighted `search_tsv` column (`A`: title, location_name, search_aliases; `B`: tags, attraction_type, slug; `C`: themes, locality, city; `D`: descriptions) indexed with `ix_experiences_search_tsv_gin`.
5. **PostgreSQL `pg_trgm` Fuzzy Search (`PHONETIC_FUZZY`, `0.50–0.80`)**: `word_similarity` with length-calibrated thresholds (`>= 0.45` for `len <= 5`, `>= 0.30` for `len > 5`) backed by GIN trigram indexes.
6. **Indian Place-Name Phonetic Matching (`PHONETIC_FUZZY`, `0.74–0.83`)**: Transliteration-aware `indian_phonetic_key` + bigram similarity (`>= 0.80`).
7. **Token / Activity / Theme Match (`TOKEN`)**: Searches `interest_tags`, `themes`, `attraction_type`, `locality`, and `ACTIVITY_SYNONYMS`.
8. **Geographic Complement (`GEO_COMPLEMENT`, `+0.04` boost / `0.56` standalone)**: Haversine distance (`app/discovery/geo.py`) from strong destination anchors (`<= 25 km` boost, `<= 15 km` complement).
9. **Optional Semantic Embedding Interface (`SemanticSearchProvider`)**: Extensible protocol (`DisabledSemanticProvider` when `AI_ENABLED=false`).

## Eligibility Separation

Candidate retrieval never weakens eligibility: every retrieved candidate passes through `evaluate_eligibility()` enforcing `PUBLISHED`, `VERIFIED`, `last_verified_at IS NOT NULL`, `is_suspended=false`, safety/risk, schedule, budget, time, companion, and accessibility rules.
