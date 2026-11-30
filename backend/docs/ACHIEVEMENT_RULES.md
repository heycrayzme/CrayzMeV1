# ACHIEVEMENT RULES (`ach-v1.0.0`)

25 deterministic achievements evaluated server-side from verified Passport stamps, onboarding state, and eligible launch campaigns:

- **Onboarding**: `CRAYZ_JOURNEY_BEGINS`
- **Milestones**: `FIRST_CRAYZ` (1), `FIVE_STAMPS` (5), `TEN_STAMPS` (10), `TWENTY_FIVE_STAMPS` (25), `FIFTY_STAMPS` (50), `CENTURY_EXPLORER` (100)
- **Category Mastery (5 unique active stamps across all 13 active categories)**: `NATURE_LOVER`, `ADVENTURE_SEEKER`, `HERITAGE_KEEPER`, `CULTURE_SEEKER`, `PHOTOGRAPHY_EXPLORER`, `FOOD_WANDERER`, `MINDFUL_WANDERER`, `CREATIVE_SOUL`, `LOCAL_EXPLORER`, `WILDLIFE_EXPLORER`, `MUSIC_ENTHUSIAST`, `SOCIAL_EXPLORER`, `CURIOUS_MIND`
- **Wildcard**: `WILDCARD_HERO` (3 unique verified Wildcard completions)
- **Diversity (13-category catalogue)**: `BEYOND_ROUTINE` (5 categories), `CURIOUS_NOMAD` (10 categories), `EVERY_KIND_OF_CRAYZ` (13 categories)
- **Repeat**: `REDISCOVERER` (3 verified visits to the same experience)
- **Campaign**: `FOUNDING_EXPLORER` (first 1,000 eligible Bengaluru explorers while `FOUNDING_EXPLORER_1000` is active; awarded under row-level locking)

Revoking a stamp re-evaluates qualifications and marks un-qualified achievements `REVOKED` (restored on reinstatement), cascading revocation to any public share referencing that stamp or achievement.
