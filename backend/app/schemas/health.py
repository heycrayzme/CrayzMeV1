"""Health and readiness response schemas."""

from typing import Literal

from app.schemas.common import StrictSchema


class HealthResponse(StrictSchema):
    """Liveness probe response."""

    status: Literal["ok"]
    service: str
    environment: str


class ReadinessChecks(StrictSchema):
    """Dependency readiness breakdown."""

    database: Literal["ok", "unavailable"]


class ReadinessResponse(StrictSchema):
    """Readiness probe response."""

    status: Literal["ready", "not_ready"]
    checks: ReadinessChecks
