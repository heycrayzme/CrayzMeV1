"""Public platform configuration endpoint."""

from fastapi import APIRouter

from app.api.deps import SettingsDep
from app.schemas.platform import PlatformConfigResponse
from app.services.platform_service import get_public_platform_config

router = APIRouter(prefix="/platform", tags=["platform"])


@router.get(
    "/config",
    response_model=PlatformConfigResponse,
    summary="Public platform configuration",
)
def read_platform_config(settings: SettingsDep) -> PlatformConfigResponse:
    """Return safe, non-secret public platform configuration."""
    return get_public_platform_config(settings)
