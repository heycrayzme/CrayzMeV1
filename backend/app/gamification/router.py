"""Gamification progression, XP history, levels, achievements, and preferences endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import DbSessionDep
from app.auth.dependencies import CurrentUserDep, get_auth_rate_limiter
from app.auth.rate_limit import AuthRateLimiter
from app.gamification.schemas import (
    AchievementCatalogItem,
    ExplorationEventRequest,
    ExplorationEventResponse,
    GamificationLevelsResponse,
    GamificationPreferencesPatch,
    GamificationPreferencesRead,
    GamificationSummaryResponse,
    XPHistoryResponse,
)
from app.gamification.service import (
    get_achievement_detail,
    get_gamification_levels,
    get_gamification_preferences,
    get_gamification_summary,
    get_xp_history,
    list_achievements_catalog,
    record_exploration_interaction,
    update_gamification_preferences,
)

gamification_router = APIRouter(prefix="/me/gamification", tags=["gamification"])


def enforce_exploration_rate_limit(
    request: Request,
    limiter: Annotated[AuthRateLimiter, Depends(get_auth_rate_limiter)],
) -> None:
    client_host = request.client.host if request.client else "unknown"
    limiter.check_and_record(f"gamif-explore:{client_host}", limit=60)


@gamification_router.get(
    "/summary",
    response_model=GamificationSummaryResponse,
    summary="Get authenticated user XP, level progress, and earned achievements",
)
def read_gamification_summary(
    db: DbSessionDep,
    current_user: CurrentUserDep,
) -> GamificationSummaryResponse:
    return get_gamification_summary(db, current_user.id)


@gamification_router.get(
    "/xp-history",
    response_model=XPHistoryResponse,
    summary="Get paginated private XP ledger history including reversals",
)
def read_xp_history(
    db: DbSessionDep,
    current_user: CurrentUserDep,
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> XPHistoryResponse:
    return get_xp_history(db, user_id=current_user.id, limit=limit, offset=offset)


@gamification_router.get(
    "/levels",
    response_model=GamificationLevelsResponse,
    summary="Get Explorer level tiers and current progress",
)
def read_gamification_levels(
    db: DbSessionDep,
    current_user: CurrentUserDep,
) -> GamificationLevelsResponse:
    return get_gamification_levels(db, user_id=current_user.id)


@gamification_router.get(
    "/achievements",
    response_model=list[AchievementCatalogItem],
    summary="List all achievements with earned/locked status and progress",
)
def read_gamification_achievements(
    db: DbSessionDep,
    current_user: CurrentUserDep,
) -> list[AchievementCatalogItem]:
    return list_achievements_catalog(db, user_id=current_user.id)


@gamification_router.get(
    "/achievements/{achievement_code}",
    response_model=AchievementCatalogItem,
    summary="Get achievement detail and qualification progress",
)
def read_gamification_achievement_detail(
    achievement_code: str,
    db: DbSessionDep,
    current_user: CurrentUserDep,
) -> AchievementCatalogItem:
    return get_achievement_detail(db, user_id=current_user.id, achievement_code=achievement_code)


@gamification_router.get(
    "/preferences",
    response_model=GamificationPreferencesRead,
    summary="Get user-controlled healthy gamification display preferences",
)
def read_gamification_preferences(
    db: DbSessionDep,
    current_user: CurrentUserDep,
) -> GamificationPreferencesRead:
    return get_gamification_preferences(db, user_id=current_user.id)


@gamification_router.patch(
    "/preferences",
    response_model=GamificationPreferencesRead,
    summary="Update user-controlled healthy gamification display preferences",
)
def patch_gamification_preferences(
    payload: GamificationPreferencesPatch,
    db: DbSessionDep,
    current_user: CurrentUserDep,
) -> GamificationPreferencesRead:
    return update_gamification_preferences(db, user_id=current_user.id, payload=payload)


@gamification_router.post(
    "/exploration-events",
    response_model=ExplorationEventResponse,
    dependencies=[Depends(enforce_exploration_rate_limit)],
    summary="Record genuine authenticated experience exploration for daily-capped 5 XP",
)
def post_exploration_event(
    payload: ExplorationEventRequest,
    db: DbSessionDep,
    current_user: CurrentUserDep,
) -> ExplorationEventResponse:
    return record_exploration_interaction(
        db, user_id=current_user.id, experience_id=payload.experience_id
    )
