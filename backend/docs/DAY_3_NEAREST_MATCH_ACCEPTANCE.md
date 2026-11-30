# CRAYZME V1 — Day 3 Nearest-Match Discovery Acceptance

- **Strategy & Similarity Versions**: `v1.2.0` (`similarity.py` `v1.0.0`).
- **Real Pilot Catalogue**: `34` total experiences, `12` verified & published preserved; `"some adventure"` returns `3` `CLOSEST` verified outdoor experiences (`jakkur-lake`, `kr-market-flower-photography-walk`, `lalbagh-botanical-garden`).
- **24 Acceptance Scenarios**: Verified in `backend/tests/test_day3_nearest_match.py` (`54` total backend tests passed, `90.03%` coverage, `0` Ruff violations).
- **Frontend & Playwright**: `tsc`, `eslint`, `vitest` (`28` passed), `next build` (`22` routes), and `playwright` (`3` passed, including `"some adventure"` closest-match banner and `naturalWidth > 0` image checks).
- **Catalogue Limitations**: No verified & published `adventure` or `wellness`-primary experiences are published yet in the 12-item pilot; strict `"Only trekking"` appropriately triggers Stage 4 conversational resolution rather than silently substituting.
