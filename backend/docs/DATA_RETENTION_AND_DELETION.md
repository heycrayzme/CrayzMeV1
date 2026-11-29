# Data Retention & Deletion

- **Conversation Reset (`POST /api/v1/discovery/conversations/{id}/reset`)**: Clears `temporary_overrides` and `last_intent_json` while appending a system marker; does not alter `UserPreference`.
- **Logout (`signOut`)**: Clears client-side `sessionStorage` discovery draft, discovery session key, and `localStorage` guest onboarding draft.
- **Account Deletion (`DELETE /api/v1/me`)**: Cascades or deletes `User` and linked private records (`user_preferences`, `user_identities`, `discovery_conversations`, `discovery_messages`, `user_interest_affinities`, `user_experience_signals`, `journeys`, `xp_ledger`, `user_achievements`) via `ON DELETE CASCADE` foreign keys.
