"""Public and authenticated discovery recommendation & analytics endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.api.deps import DbSessionDep
from app.auth.dependencies import OptionalUserDep, get_auth_rate_limiter
from app.auth.rate_limit import AuthRateLimiter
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
