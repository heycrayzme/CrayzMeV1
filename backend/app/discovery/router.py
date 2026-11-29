"""Public and authenticated discovery recommendation, Ask CRAYZ conversation & analytics endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request

from app.api.deps import DbSessionDep, SettingsDep
from app.auth.dependencies import CurrentUserDep, OptionalUserDep, get_auth_rate_limiter
from app.auth.rate_limit import AuthRateLimiter
from app.discovery.conversations import (
    AskCrayzTurnRequest,
    AskCrayzTurnResponse,
    ConfirmPreferencesRequest,
    DiscoveryConversationStateResponse,
    confirm_permanent_preferences,
    get_active_conversation_state,
    process_ask_crayz_turn,
    reset_conversation_context,
)
from app.discovery.schemas import (
    DiscoveryAnalyticsEventRequest,
    DiscoveryRecommendationRequest,
    DiscoveryRecommendationResponse,
)
from app.discovery.service import generate_recommendations, record_discovery_analytics_event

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
