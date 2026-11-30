"""Schemas for referrals, campaigns, attribution, and aggregate growth analytics."""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import Field

from app.models.enums import CampaignStatus, CampaignType
from app.schemas.common import StrictSchema


class ReferralCreateRequest(StrictSchema):
    campaign_code: str | None = Field(default=None, max_length=64)


class ReferralLinkRead(StrictSchema):
    id: UUID
    code_hint: str
    status: str
    expires_at: datetime
    revoked_at: datetime | None = None
    campaign_code: str | None = None
    created_at: datetime


class ReferralCreatedResponse(ReferralLinkRead):
    opaque_code: str
    referral_url: str


class PublicReferralResolutionResponse(StrictSchema):
    valid: bool
    status: Literal["ACTIVE", "UNAVAILABLE"]
    cta_label: str = "Discover your CRAYZ"
    cta_href: str = "/onboarding"
    message: str


class AttributionClaimRequest(StrictSchema):
    session_key: str | None = Field(default=None, max_length=128)
    referral_code: str | None = Field(default=None, max_length=128)
    campaign_slug: str | None = Field(default=None, max_length=96)


class AttributionClaimResponse(StrictSchema):
    attributed: bool
    attribution_type: str | None = None
    attribution_policy_version: str = "attr-v1.0.0"


class CampaignCreateRequest(StrictSchema):
    campaign_code: str = Field(min_length=3, max_length=64)
    campaign_slug: str = Field(min_length=3, max_length=96)
    name: str = Field(min_length=3, max_length=160)
    campaign_type: CampaignType
    channel: str = Field(default="ORGANIC", max_length=48)
    public_description: str = Field(min_length=5, max_length=1000)
    cta_label: str = Field(default="Discover my CRAYZ", max_length=80)
    status: CampaignStatus = CampaignStatus.INACTIVE
    capacity: int | None = Field(default=None, ge=0)
    starts_at: datetime | None = None
    ends_at: datetime | None = None


class CampaignUpdateRequest(StrictSchema):
    name: str | None = Field(default=None, min_length=3, max_length=160)
    public_description: str | None = Field(default=None, min_length=5, max_length=1000)
    cta_label: str | None = Field(default=None, max_length=80)
    status: CampaignStatus | None = None
    capacity: int | None = Field(default=None, ge=0)
    starts_at: datetime | None = None
    ends_at: datetime | None = None


class CampaignRead(StrictSchema):
    id: UUID
    campaign_code: str
    campaign_slug: str
    name: str
    campaign_type: CampaignType
    channel: str
    public_description: str
    cta_label: str
    status: CampaignStatus
    capacity: int | None = None
    issued_count: int = 0
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    attribution_policy_version: str
    created_at: datetime


class PublicCampaignResponse(StrictSchema):
    active: bool
    campaign_code: str
    campaign_slug: str
    name: str
    campaign_type: CampaignType
    public_description: str
    cta_label: str
    cta_href: str
    remaining_spots: int | None = None
    capacity: int | None = None
