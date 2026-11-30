"""Discovery recommendation, Ask CRAYZ conversation, and analytics endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request

from app.api.deps import DbSessionDep, SettingsDep
from app.auth.dependencies import CurrentUserDep, OptionalUserDep, get_auth_rate_limiter
from app.auth.rate_limit import AuthRateLimiter
from app.core.database import bind_rls_context
from app.discovery.conversations import (
    AskCrayzTurnRequest,
    AskCrayzTurnResponse,
    ConfirmPreferencesRequest,
    DiscoveryConversationStateResponse,
    confirm_permanent_preferences,
    delete_user_conversations,
    get_active_conversation_state,
    process_ask_crayz_turn,
    reset_conversation_context,
)
from app.discovery.lifecycle_commands import (
    ConfirmLifecycleRequest,
    ConfirmLifecycleResponse,
    confirm_lifecycle_action,
)
from app.discovery.schemas import (
    DiscoveryAnalyticsEventRequest,
    DiscoveryRecommendationRequest,
    DiscoveryRecommendationResponse,
    GuestSessionClaimRequest,
    RecommendationDismissRequest,
    RecommendationDisplayedRequest,
)
from app.discovery.service import (
    claim_guest_discovery_session,
    dismiss_recommendation,
    generate_recommendations,
    mark_recommendations_displayed,
    record_discovery_analytics_event,
)

router = APIRouter(prefix="/discovery", tags=["discovery"])


def enforce_discovery_rate_limit(
    request: Request,
    limiter: Annotated[AuthRateLimiter, Depends(get_auth_rate_limiter)],
) -> None:
    client_host = request.client.host if request.client else "unknown"
    limiter.check_and_record(f"discovery:{client_host}", limit=60)


@router.post(
    "/recommendations",
    response_model=DiscoveryRecommendationResponse,
    dependencies=[Depends(enforce_discovery_rate_limit)],
    summary="Generate up to 3 deterministic recommendations (Safe Bet, Adjacent, Wildcard)",
)
def post_discovery_recommendations(
    db: DbSessionDep,
    payload: DiscoveryRecommendationRequest,
    user: OptionalUserDep,
) -> DiscoveryRecommendationResponse:
    return generate_recommendations(db, request=payload, user=user)


@router.get(
    "/conversations/active",
    response_model=DiscoveryConversationStateResponse,
    summary="Get or initialize the active private Ask CRAYZ conversation",
)
def get_active_conversation(
    db: DbSessionDep,
    user: OptionalUserDep,
    x_discovery_session: Annotated[str | None, Header(max_length=128)] = None,
) -> DiscoveryConversationStateResponse:
    return get_active_conversation_state(db, user=user, session_key=x_discovery_session)


@router.post(
    "/ask",
    response_model=AskCrayzTurnResponse,
    dependencies=[Depends(enforce_discovery_rate_limit)],
    summary="Submit an Ask CRAYZ message, retain private context, and return up to 3 picks",
)
def post_ask_crayz(
    db: DbSessionDep,
    settings: SettingsDep,
    payload: AskCrayzTurnRequest,
    user: OptionalUserDep,
) -> AskCrayzTurnResponse:
    return process_ask_crayz_turn(db, payload=payload, user=user, settings=settings)


@router.post(
    "/conversations/{conversation_id}/confirm-preferences",
    response_model=DiscoveryConversationStateResponse,
    summary="Commit confirmed temporary conversation overrides to permanent user preferences",
)
def post_confirm_preferences(
    db: DbSessionDep,
    conversation_id: UUID,
    payload: ConfirmPreferencesRequest,
    user: CurrentUserDep,
) -> DiscoveryConversationStateResponse:
    return confirm_permanent_preferences(
        db, conversation_id=conversation_id, payload=payload, user=user
    )


@router.post(
    "/conversations/{conversation_id}/confirm-lifecycle",
    response_model=ConfirmLifecycleResponse,
    summary="Confirm and execute an Ask CRAYZ lifecycle action",
)
def post_confirm_lifecycle(
    db: DbSessionDep,
    conversation_id: UUID,
    payload: ConfirmLifecycleRequest,
    user: CurrentUserDep,
) -> ConfirmLifecycleResponse:
    _ = conversation_id
    return confirm_lifecycle_action(db, user=user, payload=payload)


@router.post(
    "/conversations/{conversation_id}/reset",
    response_model=DiscoveryConversationStateResponse,
    summary="Clear temporary session overrides for the conversation",
)
def post_reset_conversation(
    db: DbSessionDep,
    conversation_id: UUID,
    user: OptionalUserDep,
    x_discovery_session: Annotated[str | None, Header(max_length=128)] = None,
) -> DiscoveryConversationStateResponse:
    return reset_conversation_context(
        db, conversation_id=conversation_id, user=user, session_key=x_discovery_session
    )


@router.post(
    "/analytics/events",
    status_code=204,
    dependencies=[Depends(enforce_discovery_rate_limit)],
    summary="Record a discovery interaction or unfulfilled-demand event",
)
def post_discovery_analytics_event(
    db: DbSessionDep,
    payload: DiscoveryAnalyticsEventRequest,
    user: OptionalUserDep,
) -> None:
    record_discovery_analytics_event(db, payload=payload, user=user)


@router.post(
    "/recommendations/displayed",
    status_code=204,
    dependencies=[Depends(enforce_discovery_rate_limit)],
    summary="Record actual UI display/exposure of generated recommendation cards",
)
def post_recommendations_displayed(
    db: DbSessionDep,
    payload: RecommendationDisplayedRequest,
    user: OptionalUserDep,
) -> None:
    mark_recommendations_displayed(db, payload=payload, user=user)


@router.post(
    "/recommendations/{recommendation_id}/dismiss",
    status_code=204,
    dependencies=[Depends(enforce_discovery_rate_limit)],
    summary="Record optional 'Not for me' dismissal with structured reason",
)
def post_dismiss_recommendation(
    recommendation_id: UUID,
    db: DbSessionDep,
    payload: RecommendationDismissRequest,
    user: OptionalUserDep,
) -> None:
    dismiss_recommendation(db, recommendation_id=recommendation_id, payload=payload, user=user)


@router.post(
    "/claim-guest-session",
    summary="Transfer guest discovery requests to the authenticated user",
)
def post_claim_guest_session(
    db: DbSessionDep,
    payload: GuestSessionClaimRequest,
    user: CurrentUserDep,
) -> dict[str, int]:
    transferred = claim_guest_discovery_session(db, payload=payload, user=user)
    return {"transferred_requests": transferred}


@router.delete(
    "/conversations",
    status_code=204,
    summary="Delete all Ask CRAYZ conversations and messages for the authenticated user",
)
def delete_my_conversations(
    db: DbSessionDep,
    user: CurrentUserDep,
) -> None:
    bind_rls_context(db, user_id=user.id)
    delete_user_conversations(db, user=user)
