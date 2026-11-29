"""Onboarding configuration, guest preview, progress, and completion endpoints."""

from fastapi import APIRouter, Depends

from app.api.deps import DbSessionDep
from app.auth.dependencies import CurrentUserDep, enforce_auth_rate_limit
from app.onboarding.schemas import (
    DisplayPersonalityUpdate,
    OnboardingCompleteRequest,
    OnboardingCompleteResponse,
    OnboardingConfigResponse,
    OnboardingPreferencePayload,
    OnboardingProgressRequest,
    OnboardingStateResponse,
    PersonalityPreviewResponse,
)
from app.onboarding.service import (
    complete_user_onboarding,
    get_onboarding_config,
    get_user_onboarding_state,
    preview_guest_personality,
    recalculate_user_personality,
    save_onboarding_progress,
    update_display_personality,
)

onboarding_public_router = APIRouter(prefix="/onboarding", tags=["onboarding"])
onboarding_me_router = APIRouter(prefix="/me/onboarding", tags=["onboarding"])


@onboarding_public_router.get(
    "/config",
    response_model=OnboardingConfigResponse,
    summary="Get public onboarding configuration and personality definitions",
)
def read_onboarding_config(db: DbSessionDep) -> OnboardingConfigResponse:
    return get_onboarding_config(db)


@onboarding_public_router.post(
    "/personality/preview",
    response_model=PersonalityPreviewResponse,
    summary="Compute deterministic personality preview for guests without saving XP",
    dependencies=[Depends(enforce_auth_rate_limit)],
)
def preview_personality(
    payload: OnboardingPreferencePayload,
    db: DbSessionDep,
) -> PersonalityPreviewResponse:
    return preview_guest_personality(db, payload)


@onboarding_me_router.get(
    "",
    response_model=OnboardingStateResponse,
    summary="Get authenticated user onboarding state, completeness, and personality",
)
def read_my_onboarding(
    db: DbSessionDep,
    current_user: CurrentUserDep,
) -> OnboardingStateResponse:
    return get_user_onboarding_state(db, current_user)


@onboarding_me_router.patch(
    "/progress",
    response_model=OnboardingStateResponse,
    summary="Persist confirmed onboarding step progress",
)
def patch_onboarding_progress(
    payload: OnboardingProgressRequest,
    db: DbSessionDep,
    current_user: CurrentUserDep,
) -> OnboardingStateResponse:
    return save_onboarding_progress(db, user=current_user, request=payload)


@onboarding_me_router.post(
    "/complete",
    response_model=OnboardingCompleteResponse,
    summary="Complete onboarding, classify personality, and award initial XP idempotently",
)
def post_complete_onboarding(
    payload: OnboardingCompleteRequest,
    db: DbSessionDep,
    current_user: CurrentUserDep,
) -> OnboardingCompleteResponse:
    return complete_user_onboarding(db, user=current_user, request=payload)


@onboarding_me_router.post(
    "/recalculate-personality",
    response_model=OnboardingStateResponse,
    summary="Recalculate CRAYZ personality from saved preferences without duplicate XP",
)
def post_recalculate_personality(
    db: DbSessionDep,
    current_user: CurrentUserDep,
) -> OnboardingStateResponse:
    return recalculate_user_personality(db, user=current_user)


@onboarding_me_router.patch(
    "/display-personality",
    response_model=OnboardingStateResponse,
    summary="Set user's preferred display personality",
)
def patch_display_personality(
    payload: DisplayPersonalityUpdate,
    db: DbSessionDep,
    current_user: CurrentUserDep,
) -> OnboardingStateResponse:
    return update_display_personality(db, user=current_user, payload=payload)
