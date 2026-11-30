# CRAYZME V1 — Granular Activity Taxonomy (`v1.0.0`)

`app/discovery/taxonomy.py` preserves all `13` top-level categories while adding `43` granular activity types and synonym matching:
- **Social Experiences**: `pub-activity`, `nightlife`, `karaoke`, `board-games`, `meetups`, `social-clubs`, `group-activities`.
- **Music & Entertainment**: `live-music`, `stand-up-comedy`, `theatre`, `concerts`, `open-mic`.
- **Adventure**: `trekking`, `cycling`, `kayaking`, `camping`, `rock-climbing`, `ziplining`.
- **Creative Experiences**: `pottery`, `painting`, `crafts`, `woodworking`, `dance`.
- **Food**: `food-walks`, `cooking-classes`, `cafe-exploration`, `rooftop-dining`.
- **Nature / Wildlife / Heritage / Culture / Photography / Wellness / Local Exploration / Science & Learning**: `park-walks`, `botanical-gardens`, `lakeside-walks`, `birdwatching`, `nature-trails`, `heritage-walks`, `palaces-monuments`, `cultural-walks`, `street-art`, `photo-walks`, `sunrise-photography`, `mindful-walks`, `yoga-meditation`, `neighbourhood-walks`, `market-exploration`, `science-museums`, `planetarium`.

## Activity-Specific Nearest-Match Rules (`similarity.py` `v1.1.0`)
- Activity queries require actual activity tag/attribute overlap or explicitly mapped related activities (`ACTIVITY_RELATED_ACTIVITIES` / `ACTIVITY_RELATED_CATEGORIES`).
- `pub-activity` only relates to `nightlife`, `live-music`, `karaoke`, `rooftop-dining`, `social-clubs`, `stand-up-comedy` — never parks or daytime heritage walks.
- Adult-restricted activities (`pub-activity`, `nightlife`) trigger `FAMILY_WITH_AGE_RESTRICTED_ACTIVITY` conflict detection when `companion_mode == "FAMILY"` or `age_of_youngest < 18`.
