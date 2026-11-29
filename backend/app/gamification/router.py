"""Gamification summary API endpoint."""

from fastapi import APIRouter

from app.api.deps import DbSessionDep
from app.auth.dependencies import CurrentUserDep
from app.gamification.schemas import GamificationSummaryResponse
from app.gamification.service import get_gamification_summary

gamification_router = APIRouter(prefix="/me/gamification", tags=["gamification"])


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
