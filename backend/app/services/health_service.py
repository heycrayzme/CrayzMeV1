"""Health and database readiness service."""

from sqlalchemy import Engine

from app.core.config import Settings
from app.core.database import check_database_connectivity
from app.schemas.health import HealthResponse, ReadinessChecks, ReadinessResponse


def get_health_status(settings: Settings) -> HealthResponse:
    """Return non-sensitive application liveness information."""
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        environment=settings.app_env,
    )


def get_readiness_status(engine: Engine) -> ReadinessResponse:
    """Check required database connectivity and return readiness status."""
    db_ok = check_database_connectivity(engine)
    return ReadinessResponse(
        status="ready" if db_ok else "not_ready",
        checks=ReadinessChecks(database="ok" if db_ok else "unavailable"),
    )
