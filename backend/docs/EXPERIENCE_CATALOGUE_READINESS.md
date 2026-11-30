# Bengaluru Experience Catalogue Readiness (Day 6 Audit)

Audited directly against `crayzme_v1_dev` (`34` total records):
- **`12` `PUBLISHED` & `VERIFIED`** (`last_verified_at: 2026-11-30`): All 12 have complete descriptions, duration, cost (`FREE`, `CONFIRMED_PAID`, `ESTIMATED_PAID`), transport options, safety notes, and 1 verified source. 10/12 have DIY instructions (2 are hosted/ticketed tours: `bengaluru-palace` and `jawaharlal-nehru-planetarium`, each with provider attribution).
- **`13` `REVIEW_REQUIRED` & `NEEDS_REVIEW`**: Have descriptions, duration, safety, and transport, but **0 sources**, **no `last_verified_at`**, **no DIY instructions**, and **6 have `cost_type=UNKNOWN`** (`antaragange-caves`, `koramangala-botanical-watercolour`, `makalidurga-fort-trek`, `ramanagara-ramadevara-betta`, `savandurga`, plus `bhoga-nandeeshwara-temple`? no, `bhoga-nandeeshwara-temple` is `FREE`).
- **`9` `DRAFT` & `PENDING`**: Early stub records (`cost_type=UNKNOWN`, `duration=null`, no DIY, no safety, no transport, 0 sources, `locality=null`). **5 overlap** with `REVIEW_REQUIRED` entries (`antaragange`, `hesaraghatta`, `makalidurga`, `ramanagara`, `shivagange`).

## Category Coverage Gap in Published Set
Currently **0 `PUBLISHED` experiences** exist for: `adventure`, `music-entertainment`, `social-experiences`.

## Prioritized Remediation Checklist
1. **Archive/merge the 5 overlapping `DRAFT` stubs** (`antaragange`, `hesaraghatta`, `makalidurga`, `ramanagara`, `shivagange`) into their `REVIEW_REQUIRED` counterparts.
2. **Complete field verification & sources** for the `13` `REVIEW_REQUIRED` entries (confirm pricing for `UNKNOWN` cost items, add DIY steps where applicable, attach primary source URLs/notes) — do not auto-publish without verification.
3. **Prioritize publishing at least 1–2 verified experiences** in `adventure`, `social-experiences`, and `music-entertainment` before public Bengaluru launch.
