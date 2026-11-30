# Phase 2 Controlled CSV Import Summary (`crayzme_v1_dev`)

- **Applied File**: `data/imports/experiences_202611301651.csv`
- **SHA-256**: `a0ef2688a7d1f46ee9f30bbe4a7325b2836020a308306c22d9b55194cfaae547`
- **First `--apply`**: `{'inserted': 122, 'enriched': 2, 'skipped_idempotent': 0}`
- **Second `--apply` (Idempotency Check)**: `{'inserted': 0, 'enriched': 0, 'skipped_idempotent': 124}`

## Final `crayzme_v1_dev` Catalogue Inventory
- **Total Experiences**: `156`
  - `PUBLISHED`: `12` (100% preserved existing verified pilot experiences)
  - `REVIEW_REQUIRED`: `116` (`13` existing + `103` imported)
  - `EXPIRED`: `16` (expired one-time legacy events, non-public)
  - `DRAFT`: `9` (preserved existing)
  - `ARCHIVED`: `3` (inactive legacy records IDs `2`, `3`, `19`, non-public)
- **Verification Status**: `VERIFIED: 12`, `NEEDS_REVIEW: 132`, `PENDING: 12`
- **Active Categories**: `13`
- **Providers**: `91` (`2` existing + `89` extracted)
- **Sources**: `136` (`12` existing public + `124` confidential internal legacy migration sources)
- **Media Assets**: `25` (`ILLUSTRATION`)
