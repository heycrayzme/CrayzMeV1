"""Server-side authentication and authorization boundaries for Day 2+."""

from dataclasses import dataclass
from uuid import UUID

from fastapi import status

from app.core.exceptions import AppError


@dataclass(frozen=True, slots=True)
class AuthenticatedActor:
    """Verified server-side actor identity populated once Firebase auth is enabled in Day 2."""

    user_id: UUID
    provider: str
    external_subject: str


class AuthenticationNotConfiguredError(AppError):
    """Raised if a protected boundary is invoked before Day 2 Firebase auth is enabled."""

    def __init__(self) -> None:
        super().__init__(
            message="Authentication is not enabled in this release.",
            code="authentication_unavailable",
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
        )


def require_authenticated_actor() -> AuthenticatedActor:
    """Explicit server-side authorization boundary with no development bypass."""
    raise AuthenticationNotConfiguredError()
