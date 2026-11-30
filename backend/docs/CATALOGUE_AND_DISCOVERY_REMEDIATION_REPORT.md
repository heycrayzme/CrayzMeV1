# CRAYZME — P0 Master Catalogue and Intelligent Discovery Remediation Report

**Date:** 2026-11-30  
**Project:** `D:\crayzme_v1` (branch `main`, Alembic head `a4b5c6d7e8f9`)  
**AI Mode:** `AI_ENABLED=false` (deterministic pipeline verified; AI gateway preserved for optional NL interpretation)

---

## 1. Executive Summary & Classification

- **Catalogue Population Status:** **COMPLETE (Phase 2 Controlled Import into `crayzme_v1_dev`) — Verification & Publication Pending Editorial Review.**  
  All `124` legacy CSV records (`backend/data/imports/experiences_202611301651.csv`, SHA-256 `a0ef2688a7d1f46ee9f30bbe4a7325b2836020a308306c22d9b55194cfaae547`) are present in `crayzme_v1_dev` (`156` total experiences = `124` legacy CSV origin + `32` seed origin). Only the `12` pre-existing Bengaluru pilot seed experiences are `PUBLISHED` and `VERIFIED`, because the `103` newly imported active records are intentionally held in `REVIEW_REQUIRED` / `NEEDS_REVIEW` (`16` `EXPIRED`, `3` `ARCHIVED`, `2` matched existing seed records).
- **Discovery Functionality Status:** **REMEDIATED & VERIFIED (`AI_ENABLED=false`).**  
  Separated exact aliases from related activities and broad thematic intents, decoupled `temple-visits` from `palaces-monuments`, added aquatic/thematic intent handling (`water`, `water-sports`, `swimming`, `mountains`, `art`, `music`, `animals`, `history`, `spirituality`, `sports`, `relaxation`, `romantic`, `educational`, `family`), eliminated false-positive `social dining` / `park` fallbacks, fixed flexible-filter empty-state suggestions, and verified all 30 matrix inputs + live browser screenshots.

---

## 2. Confirmed Root Causes

1. **Temple Conflation (`taxonomy.py:166`)**: `"temple"` was mapped inside `ACTIVITY_SYNONYMS["palaces-monuments"]` (display label `"palaces & monuments"`), and `"temples"` (plural) was omitted.
2. **Broad Themes Treated as Unknown Literal Activities (`conversations.py`, `taxonomy.py`)**: `"water"` fell through to `detect_explicit_activity_phrase()` as a literal activity, producing `"I couldn't find a verified water right now."`
3. **Unrelated Fallback Suggestions (`conversations.py:1853`, `similarity.py:228`)**: Zero-result activity replies hardcoded `"Would you like to explore social dining, local exploration, or another activity?"` (e.g., for `swimming`), and `similarity.py` returned `"Offers closely related social or evening entertainment."` for non-social activities.
4. **False Budget / Time Suggestions on Flexible Searches (`service.py:435`, `discover/page.tsx:694-713`)**: Backend fell back to `"Broaden one filter (category, budget, or locality)"` and frontend unconditionally rendered `"Allow flexible budget"` and `"Allow more time"` buttons even when `budget_max_minor` and `available_minutes` were `null`.
5. **Unpublished Legacy Catalogue (`crayzme_v1_dev`)**: `122` newly inserted legacy records remain `REVIEW_REQUIRED` / `NEEDS_REVIEW` (`0` published), so `tufting`, `trekking`, `pottery`, `live-music`, `kayaking`, and dedicated `temples` have `0` eligible public matches (`go-karting` and `pub-activity` have `0` source records).

---

## 3. Database Inventory & Reconciliation (`crayzme_v1_dev` at `127.0.0.1:5434`)

| Metric | Count |
|---|---:|
| Total `experiences` | `156` |
| `PUBLISHED` | `12` |
| `VERIFIED` | `12` |
| Discovery-eligible (`PUBLISHED` + `VERIFIED` + `is_suspended=false` + unexpired) | `12` |
| `REVIEW_REQUIRED` | `116` (`103` legacy + `13` existing) |
| `DRAFT` | `9` |
| `EXPIRED` | `16` |
| `ARCHIVED` | `3` |
| Legacy CSV origin (`experience_sources`) | `124` (`122` inserted + `2` enriched: `legacy_id=10`, `legacy_id=77`) |
| Seed origin | `32` |

Full 124-record reconciliation: [MASTER_CATALOGUE_RECONCILIATION.csv](file:///D:/crayzme_v1/backend/docs/catalogue_import/MASTER_CATALOGUE_RECONCILIATION.csv) and [MASTER_CATALOGUE_DISCOVERY_AUDIT.md](file:///D:/crayzme_v1/backend/docs/catalogue_import/MASTER_CATALOGUE_DISCOVERY_AUDIT.md).

---

## 4. Generalized Activity, Alias, and Thematic Architecture

- **Specific Activities & Exact Aliases (`backend/app/discovery/taxonomy.py`)**:
  - `temple-visits`: `("temple", "temples", "temple visit", "temple visits", "mandir", "shrine")` -> display label `"temple visits"` (separated from `palaces-monuments`).
  - `go-karting`: `("go karting", "go-karting", "gokarting", "go kart", "karting")` -> related `("motorsport",)`.
  - `swimming`: `("swimming", "swim", "lap pool", "pool swim")` -> related `("kayaking", "boating", "water-parks")`, never `social-experiences`.
  - `tufting`: `("tufting", "rug tufting", "rug making", "punch needle")` -> separate from `pottery`.
- **Broad Thematic Intents (`THEME_SPECS`, `extract_theme_intent`)**:
  - `water-sports`, `water`, `mountains`, `art`, `music`, `animals`, `history`, `spirituality`, `sports`, `relaxation`, `adventure` (`adventurous`), `romantic`, `educational`, `family`.
  - Maps broad themes to relevant categories, related activities, and grounded clarification questions without treating them as literal unknown activities.
- **Catalogue-Driven Extensibility (`eligibility.py`)**:
  - Searches `slug`, `title`, `short_description`, `detailed_description`, `diy_instructions`, `location_name`, `locality`, `interest_tags`, `category.name`, and `provider.name` directly from PostgreSQL on every request (zero in-memory catalogue cache).

---

## 5. 30-Query Search Acceptance Matrix (`POST /api/v1/discovery/ask`, `AI_ENABLED=false`)

| # | Input | Recognized Intent / Activity or Theme | Eligible Returned | Match Type | Consumer-Facing Message |
|---|---|---|---|---|---|
| 1 | Temple | `acts=['temple-visits'], cats=['heritage'], label=temple visits` | basavanagudi-heritage-walk, malleswaram-heritage-and-coffee-walk, kr-market-flower-photography-walk | MIXED (3) | Found 2 exact matches and 1 alternative. |
| 2 | Temples | `acts=['temple-visits'], cats=['heritage'], label=temple visits` | basavanagudi-heritage-walk, malleswaram-heritage-and-coffee-walk, kr-market-flower-photography-walk | MIXED (3) | Found 2 exact matches and 1 alternative. |
| 3 | Palace | `acts=['palaces-monuments'], cats=['heritage'], label=palaces & monuments` | bengaluru-palace, tipu-sultans-summer-palace, kr-market-flower-photography-walk | MIXED (3) | Found 2 exact matches and 1 alternative. |
| 4 | Heritage walk | `acts=['heritage-walks'], cats=['nature', 'heritage'], label=heritage walks` | basavanagudi-heritage-walk, tipu-sultans-summer-palace | EXACT (2) | We found 2 verified experiences matching your requirements. |
| 5 | Trekking | `acts=['trekking'], cats=['adventure'], label=trekking` | cubbon-park | CLOSEST (1) | I couldn't find a verified trekking experience right now, but these are the closest related experiences available. |
| 6 | Go karting | `acts=['go-karting'], cats=['adventure'], label=go-karting` | (none) | NONE (0) | I couldn't find a verified go-karting experience right now. Would you like to explore motorsport, or try another activity? |
| 7 | Gokarting | `acts=['go-karting'], cats=['adventure'], label=go-karting` | (none) | NONE (0) | I couldn't find a verified go-karting experience right now. Would you like to explore motorsport, or try another activity? |
| 8 | Tufting | `acts=['tufting'], cats=['creative-experiences'], label=tufting` | (none) | NONE (0) | I couldn't find a verified tufting experience right now. Would you like to explore crafts or painting, or try another activity? |
| 9 | Pottery | `acts=['pottery'], cats=['creative-experiences'], label=pottery` | (none) | NONE (0) | I couldn't find a verified pottery experience right now. Would you like to explore crafts or painting, or try another activity? |
| 10 | Painting | `acts=['painting'], cats=['creative-experiences'], label=painting` | indiranagar-street-art-and-cafe-walk | CLOSEST (1) | I couldn't find a verified painting experience right now, but these are the closest related experiences available. |
| 11 | Swimming | `acts=['swimming'], cats=['adventure'], label=swimming` | (none) | NONE (0) | I couldn't find a verified swimming experience right now. Would you like to explore other water-related activities? |
| 12 | Water | `acts=['lakeside-walks', 'kayaking', 'boating', 'waterfalls', 'water-parks', 'swimming', 'birdwatching'], cats=['nature', 'adventure', 'wildlife'], label=water-related experiences` | jakkur-lake, lalbagh-botanical-garden, sankey-tank | MIXED (3) | What kind of water-related experience are you interested in? Here are verified options matching water-related experiences. |
| 13 | Water sports | `acts=['kayaking', 'boating', 'swimming', 'water-parks'], cats=['adventure'], label=water sports` | jakkur-lake, lalbagh-botanical-garden, sankey-tank | CLOSEST (3) | Which water sport would you like to try? Here are verified options matching water sports. |
| 14 | Kayaking | `acts=['kayaking'], cats=['adventure'], label=kayaking` | jakkur-lake, lalbagh-botanical-garden, sankey-tank | CLOSEST (3) | I couldn't find a verified kayaking experience right now, but these are the closest related experiences available. |
| 15 | Waterfalls | `acts=['waterfalls'], cats=['nature'], label=waterfalls` | cubbon-park, jakkur-lake, lalbagh-botanical-garden | CLOSEST (3) | I couldn't find a verified waterfalls experience right now, but these are the closest related experiences available. |
| 16 | Lakes | `acts=['lakeside-walks'], cats=['nature'], label=lakeside walks` | lalbagh-botanical-garden, sankey-tank | EXACT (2) | We found 2 verified experiences matching your requirements. |
| 17 | Mountains | `acts=['trekking', 'nature-trails'], cats=['adventure', 'nature'], label=mountains & hills` | cubbon-park | CLOSEST (1) | Would you like a hill trek or a scenic nature walk? Here are verified options matching mountains & hills. |
| 18 | Birdwatching | `acts=['birdwatching'], cats=['wildlife'], label=birdwatching` | jakkur-lake | EXACT (1) | We found 1 verified experience matching your requirements. |
| 19 | Wildlife | `acts=[], cats=['wildlife'], label=None` | jakkur-lake, ... | MIXED (3) | Found 1 exact match and 2 alternatives. |
| 20 | Photography | `acts=[], cats=['photography'], label=None` | bengaluru-palace, cubbon-park, kr-market-flower-photography-walk | EXACT (3) | Here are 3 tailored CRAYZ recommendations for your outing. |
| 21 | Live music | `acts=['live-music'], cats=['music-entertainment'], label=live music` | (none) | NONE (0) | I couldn't find any verified music & entertainment right now. What kind of music experience would you like? |
| 22 | Pub | `acts=['pub-activity'], cats=['social-experiences'], label=pub activity` | (none) | NONE (0) | I couldn't find a verified pub activity experience right now. Would you like to explore nightlife or live music, or try another activity? |
| 23 | Nightlife | `acts=['nightlife'], cats=['social-experiences'], label=nightlife` | (none) | NONE (0) | I couldn't find a verified nightlife experience right now. Would you like to explore pub activity or live music, or try another activity? |
| 24 | Science | `acts=['science-museums'], cats=['science-learning'], label=science museums` | jawaharlal-nehru-planetarium, visvesvaraya-industrial-and-technological-museum, basavanagudi-heritage-walk | MIXED (3) | Found 2 exact matches and 1 alternative. |
| 25 | Museums | `acts=['science-museums'], cats=['science-learning'], label=science museums` | jawaharlal-nehru-planetarium, visvesvaraya-industrial-and-technological-museum, basavanagudi-heritage-walk | MIXED (3) | Found 2 exact matches and 1 alternative. |
| 26 | Something romantic | `acts=['lakeside-walks', 'rooftop-dining', 'cafe-exploration', 'heritage-walks'], cats=['nature', 'food', 'heritage'], label=romantic outings` | basavanagudi-heritage-walk, lalbagh-botanical-garden, malleswaram-heritage-and-coffee-walk | EXACT (3) | Would you like a scenic lakeside walk or heritage & coffee outing? Here are verified options matching romantic outings. |
| 27 | Family activity | `acts=['science-museums', 'planetarium', 'park-walks', 'botanical-gardens'], cats=['science-learning', 'nature', 'creative-experiences'], label=family & children activities` | visvesvaraya-industrial-and-technological-museum, cubbon-park, jawaharlal-nehru-planetarium | EXACT (3) | Would you like a science museum, planetarium, or garden outing? Here are verified options matching family & children activities. |
| 28 | Something adventurous | `acts=['trekking', 'kayaking', 'cycling', 'rock-climbing'], cats=['adventure', 'wildlife'], label=adventurous outings` | cubbon-park, jakkur-lake, lalbagh-botanical-garden | CLOSEST (3) | What kind of adventure are you looking for? Here are verified options matching adventurous outings. |
| 29 | Something different | `acts=[], cats=[], label=None` | basavanagudi-heritage-walk, cubbon-park, jawaharlal-nehru-planetarium | EXACT (3) | Let's explore something outside your usual interests. |
| 30 | Surprise me | `acts=[], cats=[], label=None` | basavanagudi-heritage-walk, cubbon-park, jawaharlal-nehru-planetarium | EXACT (3) | Let's explore something outside your usual interests. |

---

## 6. Live Browser Acceptance Screenshots

Captured against `http://127.0.0.1:3000/discover` + live FastAPI backend (`127.0.0.1:8000`) with `AI_ENABLED=false`:
- `backend/docs/screenshots/p0_remediation/01_temple_search.png` (`Showing results for: temple visits.`)
- `backend/docs/screenshots/p0_remediation/02_tufting_search.png` (`No verified matches for: tufting.`)
- `backend/docs/screenshots/p0_remediation/03_swimming_search.png` (`No verified matches for: swimming.`, water-related refinement, no false budget/time buttons)
- `backend/docs/screenshots/p0_remediation/04_water_search.png` (`Showing results for: water-related experiences.`)
- `backend/docs/screenshots/p0_remediation/05_gokarting_nomatch.png` (`No verified matches for: go-karting.`)
- `backend/docs/screenshots/p0_remediation/06_trekking_alternatives.png` (`Showing results for: trekking.`)

---

## 7. Remaining Catalogue Supply & Verification Requirements

- `103` `REVIEW_REQUIRED` legacy records (including `tufting-activity-7`, `pottery-town-...-44`, `makalidurga-trek-4`, `savandurga`, `gavi-gangadhareshwara-temple-...-36`, `ghati-subramanya-...-38`, `bangalore-kayak-club-...-69`) require editorial verification & publication before consumers can see them.
- `go-karting` and `pub-activity` have `0` records in both the master CSV and `crayzme_v1_dev` and need curated venue onboarding.
