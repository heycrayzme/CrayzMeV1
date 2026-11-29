# Discovery Zero-Recommendation Root-Cause Analysis

## Diagnostic Funnel (Before Fix on `crayzme_v1_dev`)

1. **Total catalogue records**: `34`
2. **Published & verified records**: `12`
3. **Active authenticated user profile**: `onboarding_status = COMPLETED`, `crayz_personality_type = ADRENALINE_SEEKER`, `preferred_categories = ['nature', 'adventure', 'heritage', 'local-exploration', 'wildlife']`, `preferred_companion_modes = ['FLEXIBLE']`, `preferred_transport = ['MOTORCYCLE']`, `budget_max_minor = 25000` (`₹250`, `TOTAL_WITH_TRAVEL`).
4. **Records remaining after hard constraints**: `0`
   - **Primary root cause**: `_normalize_intent()` promoted saved onboarding preferences (`preferred_companion_modes[0] = 'FLEXIBLE'`, `preferred_transport = ['MOTORCYCLE']`, `budget_max_minor = 25000`) into **hard eligibility filters**. `evaluate_eligibility()` then checked `'FLEXIBLE' in suitable_companions` (which only contains `SOLO`, `PARTNER`, `FAMILY`, `FRIENDS`), rejecting **all 12/12 published experiences** (`COMPANION_INCOMPATIBLE`), followed by `TRANSPORT_UNSUPPORTED` (`MOTORCYCLE` vs `BIKE`) and `BUDGET_EXCEEDED`.
   - **Secondary UX cause**: `/explore` rendered a 6-column constraints form by default instead of proactive onboarding-driven 3-choice cards.

## Resolution

- Separated **hard constraints** (explicit current request / session overrides) from **soft preferences** (saved onboarding preferences, `UserInterestAffinity` learned interests, personality).
- Treated `FLEXIBLE` / `ANY` / `OPEN` companion modes and `Any Bengaluru area` as unset (`None`), and normalized transport aliases (`MOTORCYCLE` → `BIKE`).
- Redesigned `/explore` to auto-generate 3 personalized picks (`cubbon-park`, `basavanagudi-heritage-walk`, `malleswaram-heritage-and-coffee-walk` for the pilot user) with detailed filters hidden behind **Refine preferences**.
