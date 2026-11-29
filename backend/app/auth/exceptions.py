"""Domain exceptions for authentication, registration, and account authorization."""

from fastapi import status

from app.core.exceptions import AppError


class InvalidTokenError(AppError):
    def __init__(self, message: str = "Authentication credentials are invalid.") -> None:
        super().__init__(
            message=message,
            code="invalid_token",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )


class ExpiredTokenError(AppError):
    def __init__(self) -> None:
        super().__init__(
            message="Authentication session has expired. Please sign in again.",
            code="expired_token",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )


class RevokedTokenError(AppError):
    def __init__(self) -> None:
        super().__init__(
            message="Authentication session has been revoked. Please sign in again.",
            code="revoked_token",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )


class UnverifiedEmailError(AppError):
    def __init__(self) -> None:
        super().__init__(
            message="A verified Google email address is required.",
            code="unverified_email",
            status_code=status.HTTP_403_FORBIDDEN,
        )


class IdentityNotProvisionedError(AppError):
    def __init__(self) -> None:
        super().__init__(
            message="Authenticated identity does not have a provisioned CRAYZME account.",
            code="identity_not_provisioned",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class RegistrationDisabledError(AppError):
    def __init__(self) -> None:
        super().__init__(
            message="New account registration is currently disabled.",
            code="registration_disabled",
            status_code=status.HTTP_403_FORBIDDEN,
        )


class RegistrationConsentRequiredError(AppError):
    def __init__(self, message: str) -> None:
        super().__init__(
            message=message,
            code="registration_consent_required",
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )


class AccountSuspendedError(AppError):
    def __init__(self) -> None:
        super().__init__(
            message="This account is currently suspended.",
            code="account_suspended",
            status_code=status.HTTP_403_FORBIDDEN,
        )


class AccountDeletedError(AppError):
    def __init__(self) -> None:
        super().__init__(
            message="This account has been deleted and cannot be accessed.",
            code="account_deleted",
            status_code=status.HTTP_403_FORBIDDEN,
        )


class RecentAuthRequiredError(AppError):
    def __init__(self) -> None:
        super().__init__(
            message="Please sign in again recently before performing this sensitive action.",
            code="recent_auth_required",
            status_code=status.HTTP_403_FORBIDDEN,
        )


class ForbiddenRoleError(AppError):
    def __init__(self) -> None:
        super().__init__(
            message="You do not have permission to perform this action.",
            code="forbidden",
            status_code=status.HTTP_403_FORBIDDEN,
        )


class AuthDependencyUnavailableError(AppError):
    def __init__(self, message: str = "Authentication service is temporarily unavailable.") -> None:
        super().__init__(
            message=message,
            code="auth_unavailable",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )


class RateLimitExceededError(AppError):
    def __init__(self) -> None:
        super().__init__(
            message="Too many authentication requests. Please wait a moment and try again.",
            code="rate_limit_exceeded",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        )
