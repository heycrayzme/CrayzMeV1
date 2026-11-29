# CRAYZME V1 — Discovery UI Guidelines

## 1. Recommendation Cards
- **Maximum cards**: Always render at most 3 recommendations (`Safe Bet`, `Adjacent`, `Wildcard`).
- **Friendly bucket subtitles**:
  - `SAFE_BET`: `"Something you'll love."`
  - `ADJACENT`: `"Explore a related interest."`
  - `WILDCARD`: `"Try something different."`
- **Card hierarchy**:
  1. `16:9` `<ExperienceImage />` with `Branded Illustration` / `Photograph` kind badge, bucket badge, and `DIY` / `Hosted` badge.
  2. Experience title & concise location.
  3. Compact duration & cost row.
  4. One concise personalized explanation.
  5. Prominent safety/limitation notice only when relevant (`risk_level !== "LOW"` or `limitations.length > 0`).
  6. `View Experience` primary CTA.
- Extensive logistics, companion suitability, verification timestamps, and full attribution live on `/experiences/[slug]`.

## 2. ExperienceImage Fallback Rules
- Explicit `width={800}` `height={450}` and `aspect-[16/9]` prevent CLS.
- `loading="eager"` for above-the-fold recommendation/hero images, `loading="lazy"` otherwise.
- Missing or errored primary URLs fall back once to `/images/experiences/<category>.svg`, and if that fails, render an inline branded CRAYZME fallback container — zero retry loops and zero broken-image icons.
