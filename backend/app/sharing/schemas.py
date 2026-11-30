"""Strict schemas for share preview, consent, creation, management, and public resolution."""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import Field

from app.models.enums import ShareStatus, ShareType
from app.schemas.common import StrictSchema

CardFormat = Literal["square", "portrait", "story", "og"]
ExpiryDays = Literal[7, 30, 90]

CONSENT_NOTICES: tuple[str, ...] = (
    "Only the information shown here will be included.",
    "Anyone with this link may view the shared card.",
    "Your full Passport, journey and preferences remain private.",
    "Previously downloaded or forwarded copies cannot be recalled.",
)


class ShareOptionalFields(StrictSchema):
    """Explicit opt-in fields (all disabled by default)."""

    include_display_name: bool = False
    include_month_year: bool = False


class SharePreviewRequest(StrictSchema):
    share_type: ShareType
    source_id: str | None = Field(default=None, max_length=128)
    optional_fields: ShareOptionalFields = Field(default_factory=ShareOptionalFields)
    campaign_code: str | None = Field(default=None, max_length=64)


class ShareCreateRequest(SharePreviewRequest):
    consent_confirmed: bool = False
    expires_in_days: ExpiryDays = 90
    idempotency_key: str | None = Field(default=None, max_length=128)


class SharePreviewResponse(StrictSchema):
    share_type: ShareType
    source_entity_type: str
    source_entity_id: str
    payload_schema_version: str = "share-v1.0.0"
    card_template_version: str = "card-v1.0.0"
    public_payload: dict[str, object]
    consent_notices: list[str] = Field(default_factory=lambda: list(CONSENT_NOTICES))
    suggested_filename: str
    is_development_content: bool = False
    public_link_allowed: bool = True
    public_link_restriction_reason: str | None = None


class ShareEligibilityResponse(StrictSchema):
    has_personality: bool = False
    has_founding_explorer: bool = False


class ShareSummaryRead(StrictSchema):
    id: UUID
    share_type: ShareType
    status: ShareStatus
    source_entity_type: str
    source_entity_id: str
    public_payload: dict[str, object]
    consented_at: datetime
    expires_at: datetime
    revoked_at: datetime | None = None
    created_at: datetime
    suggested_filename: str


class ShareCreatedResponse(ShareSummaryRead):
    opaque_token: str
    public_url: str


class PublicShareResolutionResponse(StrictSchema):
    available: bool
    share_type: ShareType | None = None
    status: Literal["ACTIVE", "UNAVAILABLE"] = "ACTIVE"
    public_payload: dict[str, object] | None = None
    cta_label: str = "Discover your CRAYZ"
    cta_href: str = "/onboarding"
    message: str | None = None
    suggested_filename: str | None = None
