# CRAYZME Frontend Onboarding Experience (Day 2, Batch B)

## Routes & Components

- `/onboarding` (`src/app/onboarding/page.tsx`, `src/components/onboarding/onboarding-flow.tsx`, `personality-reveal.tsx`):
  - **Screen 1**: What makes you feel alive? (13 seeded interest categories, optional strongest interest picker, "Open to anything" toggle).
  - **Screen 2**: Who is coming along? (companions + social energy preferences).
  - **Screen 3**: Time & Budget (duration, budget scope/range, optional skip).
  - **Screen 4**: Starting City & Transport (city, travel radius, transport modes).
  - **Screen 5**: Vibe, Novelty & Accessibility (experience format, exploration novelty, optional adaptive follow-up questions max 2, optional accessibility notes).
  - **Personality Reveal**: Displays primary + secondary CRAYZ personality, template narrative, SVG achievement/XP preview, and primary CTA to `/discover`.
- **Ask CRAYZ** (`src/components/discovery/ask-crayz-panel.tsx`, `ask-crayz-launcher.tsx`):
  - Homepage section ("What's your CRAYZ today?") and floating launcher collecting structured discovery intent (`mood`, `duration`, `budget`, `companions`, `query`) and navigating to `/discover`.
- **Personalized Home & Profile**:
  - `src/components/landing/home-personalized-banner.tsx` adapts homepage messaging by auth/onboarding status.
  - `src/app/profile/page.tsx` integrates `XPProgress` and `AchievementCard` (`src/components/gamification/`) alongside personality actions.

## Guest Privacy & Reduced Motion

- Guest drafts in `localStorage` (`crayzme_guest_onboarding_v1`) expire after 24 hours and exclude auth tokens and accessibility notes.
- Animations respect `prefers-reduced-motion` (`motion-reduce:*` utilities).
