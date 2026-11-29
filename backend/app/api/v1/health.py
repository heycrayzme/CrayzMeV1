"""Health and readiness endpoints."""

from fastapi import APIRouter, Response, status

from app.api.deps import EngineDep, SettingsDep
from app.schemas.health import HealthResponse, ReadinessResponse
from app.services.health_service import get_health_status, get_readiness_status

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, summary="Application liveness check")
def health_check(settings: SettingsDep) -> HealthResponse:
    """Report application liveness without exposing sensitive configuration."""
    return get_health_status(settings)


@router.get("/ready", response_model=ReadinessResponse, summary="Database readiness check")
def readiness_check(engine: EngineDep, response: Response) -> ReadinessResponse:
    """Verify PostgreSQL database connectivity."""
    readiness = get_readiness_status(engine)
    if readiness.status != "ready":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return readiness
