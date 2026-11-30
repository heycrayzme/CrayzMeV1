# CRAYZME V1 — Experience Similarity Rules (`v1.0.0`)

## 1. Characteristic Dimensions
`app/discovery/similarity.py` models 12 deterministic characteristics without vector DBs or mandatory LLMs:
- `outdoor_exploration`, `physical_activity`, `nature_immersion`, `novelty`, `cultural_discovery`, `heritage_exploration`, `creativity`, `social_interaction`, `relaxation`, `learning`, `photography`, `food_exploration`.

## 2. Attribute-Grounded Guardrails
- Category relationships (`RELATED_CATEGORIES`) are indicative, not unconditional.
- `extract_experience_characteristics()` adjusts characteristics using verified `Experience` fields (`indoor_outdoor`, `difficulty`, `risk_level`, `estimated_duration_minutes`, `interest_tags`).
- Indoor easy venues (`indoor_outdoor == "INDOOR"`, `difficulty == "EASY"`) are never classified as `outdoor_exploration` or `physical_activity` for adventure queries.
- Minimum similarity threshold (`0.25`) prevents filling empty slots with irrelevant experiences.
