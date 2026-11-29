"""Public platform configuration schemas."""

from app.schemas.common import StrictSchema


class PlatformFeatures(StrictSchema):
    """Publicly safe feature availability flags."""

    guest_discovery: bool
    auth_enabled: bool
    public_registration: bool
    maps_enabled: bool
    ai_personalization_enabled: bool


class PlatformConfigResponse(StrictSchema):
    """Public platform metadata returned to consumer clients."""

    product_name: str
    primary_tagline: str
    secondary_tagline: str
    supported_geography: str
    api_version: str
    features: PlatformFeatures
