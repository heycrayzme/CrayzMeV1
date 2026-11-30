# XP REWARD POLICY (`xp-v1.0.0`)

## Eligible Actions & XP
| Action | Source Type | XP | Uniqueness / Cap |
|---|---|---:|---|
| Onboarding completed | `ONBOARDING_COMPLETED` | +50 | Once per user |
| Profile completed (`display_name`, `home_city`, `locality`) | `PROFILE_COMPLETED` | +25 | Once per user |
| Genuine unique experience detail explored | `UNIQUE_EXPERIENCE_EXPLORED` | +5 | Once per experience, max 5/day (25 XP/day IST) |
| First save of a unique experience | `EXPERIENCE_FIRST_SAVED` | +10 | Once per experience (unsave/re-save yields 0) |
| First plan of a unique experience | `EXPERIENCE_FIRST_PLANNED` | +20 | Once per experience (cancel/re-plan yields 0) |
| Eligible feedback submitted | `ELIGIBLE_FEEDBACK_SUBMITTED` | +30 | Once per visit, sentiment-neutral, max 2/day IST |
| Unique lifetime Passport stamp earned | `UNIQUE_PASSPORT_STAMP_EARNED` | +100 | Once per unique experience |
| First verified primary category | `FIRST_VERIFIED_CATEGORY` | +50 | Once per category |
| Verified Wildcard completion (server-proven Recommendation) | `VERIFIED_WILDCARD_COMPLETION` | +50 | Once per unique experience |

## Zero-XP Actions
Login, page refreshes, Ask CRAYZ messages, self-reported completions, pending verifications, and repeat verified visits earn **0 XP**. XP carries zero monetary value.
