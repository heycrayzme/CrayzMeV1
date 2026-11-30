# RECOMMENDATION PROVENANCE

## Authoritative Chain
`User / Guest Session -> DiscoveryConversation -> DiscoveryRequest -> Recommendation (recommendation_id, bucket, rank_order) -> Journey (recommendation_id, recommendation_bucket, source_context) -> ExperienceVisit (recommendation_id) -> CompletionVerificationRequest -> PassportStamp -> VERIFIED_WILDCARD_COMPLETION (+50 XP)`

## Server-Side Validation
- `RecommendationCardPayload` returns server-generated `recommendation_id`.
- `save_journey` (`_validate_recommendation_provenance`) verifies `Recommendation` exists, `DiscoveryRequest.user_id == user.id`, and `Recommendation.experience_id == experience_id`, deriving `recommendation_bucket` authoritatively on the server.
- Retrospective visits (`is_retrospective=True`, `recommendation_id=NULL`) and direct detail saves (`source_context='EXPERIENCE_DETAIL'`) are explicitly distinguished.
- Historical dry-run classifier: `app/journeys/attribution_reconciliation.py`.
