"""Authentication, profile, preference, and onboarding readiness API endpoints."""

from fastapi import APIRouter, Depends

from app.api.deps import DbSessionDep, SettingsDep
from app.auth.dependencies import (
    AuthProviderDep,
    CurrentUserDep,
    VerifiedIdentityDep,
    enforce_auth_rate_limit,
)
from app.auth.schemas import (
    AccountDeleteRequest,
    AccountDeleteResponse,
    AuthSessionResponse,
    BootstrapRequest,
    BootstrapResponse,
    LogoutResponse,
    UserPreferencesPublic,
    UserPreferencesUpdate,
    UserProfilePublic,
    UserProfileUpdate,
)
from app.auth.service import (
    bootstrap_authenticated_user,
    delete_user_account,
    get_or_create_preferences,
    resolve_authenticated_session,
    update_user_preferences,
    update_user_profile,
)
from app.core.database import bind_rls_context

auth_router = APIRouter(prefix="/auth", tags=["auth"])
me_router = APIRouter(prefix="/me", tags=["profile"])


@auth_router.post(
    "/bootstrap",
    response_model=BootstrapResponse,
    summary="Verify Google identity and provision or resolve internal user account",
    dependencies=[Depends(enforce_auth_rate_limit)],
)
def bootstrap_account(
    payload: BootstrapRequest,
    db: DbSessionDep,
    settings: SettingsDep,
    verified: VerifiedIdentityDep,
) -> BootstrapResponse:
    bind_rls_context(db, auth_bootstrap=True)
    try:
        return bootstrap_authenticated_user(
            db, verified=verified, payload=payload, settings=settings
        )
    finally:
        bind_rls_context(db)


@auth_router.get(
    "/session",
    response_model=AuthSessionResponse,
    summary="Inspect verified session and internal provisioning status",
    dependencies=[Depends(enforce_auth_rate_limit)],
)
def read_auth_session(
    db: DbSessionDep,
    verified: VerifiedIdentityDep,
) -> AuthSessionResponse:
    bind_rls_context(db, auth_bootstrap=True)
    try:
        return resolve_authenticated_session(db, verified)
    finally:
        bind_rls_context(db)


@auth_router.post(
    "/logout",
    response_model=LogoutResponse,
    summary="Acknowledge local client-side sign-out",
)
def local_logout() -> LogoutResponse:
    return LogoutResponse(
        status="signed_out_locally",
        note=(
            "Bearer ID tokens are cleared locally by the Firebase client SDK; "
            "existing unexpired tokens remain valid until expiry unless globally revoked."
        ),
    )


@me_router.get("", response_model=UserProfilePublic, summary="Get authenticated user profile")
def read_my_profile(current_user: CurrentUserDep) -> UserProfilePublic:
    return UserProfilePublic.model_validate(current_user)


@me_router.patch("", response_model=UserProfilePublic, summary="Update permitted profile fields")
def patch_my_profile(
    payload: UserProfileUpdate,
    db: DbSessionDep,
    current_user: CurrentUserDep,
) -> UserProfilePublic:
    return update_user_profile(db, user=current_user, payload=payload)


@me_router.delete("", response_model=AccountDeleteResponse, summary="Delete user account")
def delete_my_account(
    payload: AccountDeleteRequest,
    db: DbSessionDep,
    settings: SettingsDep,
    current_user: CurrentUserDep,
    verified: VerifiedIdentityDep,
    auth_provider: AuthProviderDep,
) -> AccountDeleteResponse:
    return delete_user_account(
        db,
        user=current_user,
        verified=verified,
        payload=payload,
        auth_provider=auth_provider,
        settings=settings,
    )


@me_router.get(
    "/preferences",
    response_model=UserPreferencesPublic,
    summary="Get authenticated user preferences",
)
def read_my_preferences(
    db: DbSessionDep,
    current_user: CurrentUserDep,
) -> UserPreferencesPublic:
    pref = get_or_create_preferences(db, current_user)
    return UserPreferencesPublic.model_validate(pref)


@me_router.put(
    "/preferences",
    response_model=UserPreferencesPublic,
    summary="Create or replace validated user preference profile",
)
def put_my_preferences(
    payload: UserPreferencesUpdate,
    db: DbSessionDep,
    current_user: CurrentUserDep,
) -> UserPreferencesPublic:
    return update_user_preferences(db, user=current_user, payload=payload, replace=True)


@me_router.patch(
    "/preferences",
    response_model=UserPreferencesPublic,
    summary="Partially update selected user preferences",
)
def patch_my_preferences(
    payload: UserPreferencesUpdate,
    db: DbSessionDep,
    current_user: CurrentUserDep,
) -> UserPreferencesPublic:
    return update_user_preferences(db, user=current_user, payload=payload, replace=False)
