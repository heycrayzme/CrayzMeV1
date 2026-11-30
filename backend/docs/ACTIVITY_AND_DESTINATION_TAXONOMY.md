# Activity, Theme, and Destination Taxonomy

**Module:** `backend/app/discovery/taxonomy.py`

## Granular Activities Below the 13 Categories
- **Heritage**: `temple-visits` (`temple`, `temples`, `temple visit`, `mandir`, `shrine`), `palaces-monuments` (`palace`, `palaces`, `monument`, `monuments`), `fort-visits` (`fort`, `forts`), `heritage-walks`, `cultural-walks`.
- **Adventure**: `trekking`, `cycling`, `kayaking`, `swimming`, `boating`, `water-parks`, `rock-climbing`, `ziplining`, `go-karting`, `motorsport`, `camping`.
- **Creative Experiences**: `tufting`, `pottery`, `painting`, `crafts`, `woodworking`, `dance`.
- **Wellness**: `running` (`run`, `running`, `jog`, `jogging`), `mindful-walks`, `yoga-meditation`.
- **Nature / Wildlife / Science / Social / Music / Food / Photography / Local Exploration**: Preserved and mapped to the 13 active DB categories.

## Broad Thematic Intents (`THEME_SPECS`)
Supports cross-category themes (`water-sports`, `water`, `mountains`, `art`, `music`, `animals`, `history`, `spirituality`, `sports`, `relaxation`, `adventurous`, `romantic`, `educational`, `family`) with grounded clarification prompts.

## Catalogue-Driven Extensibility
`experiences.search_aliases`, `experiences.attraction_type`, and `experiences.themes` allow administrators to add aliases and attraction classifications in PostgreSQL without modifying application code.
