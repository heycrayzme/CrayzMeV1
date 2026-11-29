"""Public platform metadata service."""

from app.core.config import Settings
from app.schemas.platform import PlatformConfigResponse, PlatformFeatures


def get_public_platform_config(settings: Settings) -> PlatformConfigResponse:
    """Build non-sensitive public configuration metadata."""
    return PlatformConfigResponse(
        product_name="CRAYZME",
        primary_tagline="Follow what you love.",
        secondary_tagline="Experiences beyond routine.",
        supported_geography=settings.supported_geography,
        api_version="v1",
        features=PlatformFeatures(
            guest_discovery=True,
            auth_enabled=settings.enable_auth,
            public_registration=settings.enable_public_registration,
            maps_enabled=False,
            ai_personalization_enabled=False,
        ),
    )
