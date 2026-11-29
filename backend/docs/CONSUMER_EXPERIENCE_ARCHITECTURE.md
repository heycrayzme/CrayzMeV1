# Consumer Experience Architecture (Day 3, Batch B)

- **Consolidated Primary Route**: `/explore` is the single primary consumer discovery destination; duplicate `Discover` navbar link was removed while `/discover` remains compatible.
- **5-Section Personalized Explore Dashboard**:
  - **A. Greeting**: `"What's your CRAYZ today?"` / `"Your next experience starts here."`
  - **B. 3-Choice Recommendations**: Auto-generated `Safe Bet`, `Adjacent`, `Wildcard` cards (`<= 3`).
  - **C. Why these experiences?**: Plain-language explanation + compact preference chips + hidden-by-default `"Refine preferences"` drawer.
  - **D. Conversational Refinement**: Persistent `AskCrayzPanel` (`"Tell us what you feel like doing..."`) synchronized with Explore cards via `DISCOVERY_SYNC_EVENT` and monotonic request sequencing.
  - **E. Journey Awareness**: Honest link to `/journey` without fabricated history.
- **Global Persistent Companion**: `AskCrayzLauncher` across all consumer pages (desktop side dialog, mobile bottom sheet) with page/experience context awareness.
