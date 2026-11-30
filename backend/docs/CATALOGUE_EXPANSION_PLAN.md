# CRAYZME V1 — Bengaluru Catalogue Expansion Plan (Target: 150 Verified Experiences)

## 1. Current Baseline (`34` Records: `12` Published, `22` Unpublished)
All `34` existing records are inventoried in `backend/docs/CATALOGUE_CANDIDATE_REGISTER.csv`. Unpublished records remain `DRAFT` or `REVIEW_REQUIRED` until sources, provider eligibility, safety, and media are independently verified.

## 2. Primary-Category Planning Targets (150 Total)
| Category | Target | Current Published | Gap |
| :--- | :---: | :---: | :---: |
| Nature | 20 | 3 | 17 |
| Adventure | 20 | 0 | 20 |
| Heritage | 15 | 3 | 12 |
| Culture | 10 | 1 | 9 |
| Photography | 10 | 1 | 9 |
| Food | 15 | 1 | 14 |
| Wellness | 10 | 0 | 10 |
| Creative Experiences | 10 | 1 | 9 |
| Local Exploration | 10 | 0 | 10 |
| Wildlife | 5 | 1 | 4 |
| Music & Entertainment | 10 | 0 | 10 |
| Social Experiences | 10 | 0 | 10 |
| Science & Learning | 5 | 1 | 4 |

## 3. Demand-Driven Prioritization
- Prioritize verifying the `22` existing unpublished records before sourcing net-new entries.
- Use `GET /api/v1/admin/catalogue-gaps` (backed by privacy-preserving `DiscoveryAnalyticsEvent` `activity_gap` aggregates) to prioritize high-demand missing activities (`pub-activity`, `live-music`, `pottery`, `kayaking`, `trekking`).
