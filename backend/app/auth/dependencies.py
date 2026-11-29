"""Reusable FastAPI authentication and authorization dependencies."""

from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.api.deps import DbSessionDep, SettingsDep
from app.auth.exceptions import ForbiddenRoleError, InvalidTokenError
from app.auth.firebase_provider import AuthIdentityProvider, FirebaseAuthProvider
from app.auth.rate_limit import AuthRateLimiter
from app.auth.schemas import VerifiedExternalIdentity
from app.auth.service import resolve_required_active_user
from app.core.config import Settings
from app.core.database import bind_rls_context
from app.models.users import User

_bearer_scheme = HTTPBearer(auto_error=False)


def get_auth_provider(request: Request) -> AuthIdentityProvider:
    """Return the configured AuthIdentityProvider from app state."""
    provider: AuthIdentityProvider | None = getattr(request.app.state, "auth_provider", None)
    if provider is None:
        settings: Settings = request.app.state.settings
        provider = FirebaseAuthProvider(settings)
        request.app.state.auth_provider = provider
    return provider


def get_auth_rate_limiter(request: Request) -> AuthRateLimiter:
    """Return the auth rate limiter instance from app state."""
    limiter: AuthRateLimiter | None = getattr(request.app.state, "auth_rate_limiter", None)
    if limiter is None:
        limiter = AuthRateLimiter()
        request.app.state.auth_rate_limiter = limiter
    return limiter


def _extract_bearer_token(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)],
) -> str | None:
    if credentials is None:
        return None
    if credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise InvalidTokenError()
    return credentials.credentials


def enforce_auth_rate_limit(
    request: Request,
    settings: SettingsDep,
    limiter: Annotated[AuthRateLimiter, Depends(get_auth_rate_limiter)],
) -> None:
    """Apply sliding-window rate limiting to authentication endpoints."""
    client_host = request.client.host if request.client else "unknown"
    limiter.check_and_record(
        f"auth:{client_host}",
        limit=settings.auth_rate_limit_per_minute,
    )


def get_verified_identity(
    token: Annotated[str | None, Depends(_extract_bearer_token)],
    auth_provider: Annotated[AuthIdentityProvider, Depends(get_auth_provider)],
) -> VerifiedExternalIdentity:
    """Require and verify a bearer ID token via the encapsulated auth provider."""
    if not token:
        raise InvalidTokenError("Missing authentication bearer token.")
    return auth_provider.verify_id_token(token, check_revoked=True)


def get_optional_verified_identity(
    token: Annotated[str | None, Depends(_extract_bearer_token)],
    auth_provider: Annotated[AuthIdentityProvider, Depends(get_auth_provider)],
) -> VerifiedExternalIdentity | None:
    """Verify bearer token if provided; return None for anonymous guest requests."""
    if not token:
        return None
    return auth_provider.verify_id_token(token, check_revoked=True)


def get_current_active_user(
    db: DbSessionDep,
    verified: Annotated[VerifiedExternalIdentity, Depends(get_verified_identity)],
) -> User:
    """Resolve and require an active, provisioned internal User and bind RLS user_id."""
    bind_rls_context(db, auth_bootstrap=True)
    try:
        user = resolve_required_active_user(db, verified)
    except Exception:
        bind_rls_context(db)
        raise
    bind_rls_context(db, user_id=user.id)
    return user


def get_optional_current_user(
    db: DbSessionDep,
    verified: Annotated[VerifiedExternalIdentity | None, Depends(get_optional_verified_identity)],
) -> User | None:
    """Return active User when authenticated & provisioned (binding RLS), or None for guests."""
    if verified is None:
        return None
    bind_rls_context(db, auth_bootstrap=True)
    try:
        user = resolve_required_active_user(db, verified)
    except Exception:
        bind_rls_context(db)
        return None
    bind_rls_context(db, user_id=user.id)
    return user


def require_role(*allowed_roles: str):
    """Dependency factory enforcing server-side role authorization."""

    def _role_guard(
        current_user: Annotated[User, Depends(get_current_active_user)],
    ) -> User:
        if current_user.role not in allowed_roles:
            raise ForbiddenRoleError()
        return current_user

    return _role_guard


AuthProviderDep = Annotated[AuthIdentityProvider, Depends(get_auth_provider)]
VerifiedIdentityDep = Annotated[VerifiedExternalIdentity, Depends(get_verified_identity)]
CurrentUserDep = Annotated[User, Depends(get_current_active_user)]
OptionalUserDep = Annotated[User | None, Depends(get_optional_current_user)]
