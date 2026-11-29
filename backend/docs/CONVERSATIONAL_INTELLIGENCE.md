# Conversational Intelligence & Preference Lifecycle

Implemented in `backend/app/discovery/conversations.py`.

- **Supported Actions (`ConversationalAction`)**: `NEW_DISCOVERY`, `REFINE_DISCOVERY`, `REQUEST_DIFFERENT_RECOMMENDATIONS`, `VIEW_CURRENT_PREFERENCES`, `PROPOSE_PERMANENT_PREFERENCE_CHANGE`, `ASK_EXPERIENCE_QUESTION`, `EXPLAIN_RECOMMENDATION`, `ASK_CLARIFICATION`, `RESET_CONVERSATION`, `UNSUPPORTED_REQUEST`.
- **Multi-Turn Constraint Retention**: Refinements merge into `DiscoveryConversation.temporary_overrides` so unchanged constraints (e.g., family, budget, indoor/outdoor) persist across turns without repetition.
- **Temporary vs. Permanent Separation**: Temporary overrides never mutate `UserPreference`. Permanent change requests generate a single-use `confirmation_id` bound to the exact proposed change; stale or replayed confirmations are rejected with `409`.
- **Grounded Experience Q&A**: Answers cost, duration, transport, accessibility, safety, and DIY/booking questions strictly from verified published `Experience` fields.
