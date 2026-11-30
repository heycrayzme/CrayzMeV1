# Conversational Intelligence & Preference Lifecycle

Implemented in `backend/app/discovery/conversations.py`.

- **Supported Actions (`ConversationalAction`)**: `NEW_DISCOVERY`, `REFINE_DISCOVERY`, `REQUEST_DIFFERENT_RECOMMENDATIONS`, `VIEW_CURRENT_PREFERENCES`, `PROPOSE_PERMANENT_PREFERENCE_CHANGE`, `ASK_EXPERIENCE_QUESTION`, `EXPLAIN_RECOMMENDATION`, `ASK_CLARIFICATION`, `RESET_CONVERSATION`, `UNSUPPORTED_REQUEST`.
- **Multi-Turn Constraint Retention**: Refinements merge into `DiscoveryConversation.temporary_overrides` so unchanged constraints (e.g., family, budget, indoor/outdoor) persist across turns without repetition.
- **Temporary vs. Permanent Separation**: Temporary overrides never mutate `UserPreference`. Permanent change requests generate a single-use `confirmation_id` bound to the exact proposed change; stale or replayed confirmations are rejected with `409`.
- **Grounded Experience Q&A**: Answers cost, duration, transport, accessibility, safety, and DIY/booking questions strictly from verified published `Experience` fields.

## Intent Strength, Motivations & Grounded Replies
- `_parse_deterministic_turn()` distinguishes `EXPLORATORY` (`"some adventure"`), `PREFERENCE` (`"preferably outdoors"`), and `HARD_REQUIREMENT` (`"only trekking"`, `"strictly under ₹500"`), plus `budget_is_hard` (`"around ₹500"` vs `"strictly under ₹500"`) and 10 consumer motivations.
- `_build_grounded_reply()` generates contextual responses strictly grounded in `match_summary_type`, verified cards, and `suggested_constraint_changes`.

## Activity Extraction & Conflict Detection
- `extract_activity_intent()` parses 43 granular activities across 13 categories with synonym, plural, and natural phrasing support.
- `FAMILY_WITH_AGE_RESTRICTED_ACTIVITY` prevents recommending 18+/21+ pub/nightlife venues to family outings and asks whether the outing is for friends, a partner, or solo without modifying permanent preferences.
