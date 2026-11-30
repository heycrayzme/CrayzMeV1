# Journey Privacy & Security

## Private by Default
- All `/me/journey*`, `/me/visits*`, `/me/personal-intelligence*`, and `/me/discovery/next-experience` endpoints require `CurrentUserDep` (Firebase-verified JWT; unauthenticated requests return `401`).
- No public profile, social feed, or cross-user journey sharing exists in Day 4 Batch A.

## Database Isolation (PostgreSQL RLS)
- `journeys`, `experience_visits`, `feedback`, `user_experience_signals`, `user_interest_affinities`, and `user_preferences` enforce `ENABLE ROW LEVEL SECURITY` and `FORCE ROW LEVEL SECURITY`.
- Every service entry point calls `bind_rls_context(db, user_id=user.id)` and filters explicitly by `user_id == user.id`.
- Connection-pool reset hygiene (`RESET app.current_user_id`) ensures zero cross-user leakage across pooled connections.

## Account Deletion & Privacy Boundaries
- `delete_user_account` (`DELETE /api/v1/me`) deletes all `Feedback`, `ExperienceVisit`, `Journey`, `UserExperienceSignal`, `UserInterestAffinity`, and `DiscoveryConversation` rows for the user.
- Private journey notes and feedback comments are never included in recommendation explanations or AI prompts.
