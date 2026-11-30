"""Public sharing, referral links, growth campaigns, and acquisition attribution models."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin, TimestampMixin, UUIDPrimaryKeyMixin, utc_now


class PublicShare(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Explicitly consented, allowlisted public share projection with opaque token digest."""

    __tablename__ = "public_shares"
    __table_args__ = (
        UniqueConstraint("token_digest", name="uq_public_shares_token_digest"),
        CheckConstraint(
            "share_type IN ('PERSONALITY_CARD', 'PASSPORT_STAMP', 'ACHIEVEMENT_CARD', "
            "'EXPERIENCE_RECOMMENDATION', 'FOUNDING_EXPLORER')",
            name="valid_public_share_type",
        ),
        CheckConstraint(
            "status IN ('ACTIVE', 'REVOKED', 'EXPIRED')",
            name="valid_public_share_status",
        ),
        Index("ix_public_shares_owner_status", "owner_user_id", "status"),
        Index("ix_public_shares_source", "source_entity_type", "source_entity_id", "status"),
        Index("ix_public_shares_expires_at", "expires_at"),
    )

    owner_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    share_type: Mapped[str] = mapped_column(String(40), nullable=False)
    source_entity_type: Mapped[str] = mapped_column(String(48), nullable=False)
    source_entity_id: Mapped[str] = mapped_column(String(128), nullable=False)
    token_digest: Mapped[str] = mapped_column(String(128), nullable=False)
    public_payload: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False, default=dict)
    payload_schema_version: Mapped[str] = mapped_column(
        String(24), nullable=False, default="share-v1.0.0", server_default="share-v1.0.0"
    )
    card_template_version: Mapped[str] = mapped_column(
        String(24), nullable=False, default="card-v1.0.0", server_default="card-v1.0.0"
    )
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="ACTIVE", server_default="ACTIVE"
    )
    consent_policy_version: Mapped[str] = mapped_column(
        String(24), nullable=False, default="consent-v1.0.0", server_default="consent-v1.0.0"
    )
    consented_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revocation_reason_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    campaign_code: Mapped[str | None] = mapped_column(String(64), nullable=True)


class GrowthCampaign(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Authorized organic growth and Bengaluru launch campaign configuration."""

    __tablename__ = "growth_campaigns"
    __table_args__ = (
        UniqueConstraint("campaign_code", name="uq_growth_campaigns_code"),
        UniqueConstraint("campaign_slug", name="uq_growth_campaigns_slug"),
        CheckConstraint(
            "campaign_type IN ('FOUNDING_EXPLORER', 'PERSONALITY_DISCOVERY', "
            "'APARTMENT_COMMUNITY', 'PROVIDER_PARTNER', 'AMBASSADOR', "
            "'CORPORATE', 'COLLEGE', 'ORGANIC_SOCIAL', 'DIRECT_REFERRAL')",
            name="valid_growth_campaign_type",
        ),
        CheckConstraint(
            "status IN ('INACTIVE', 'ACTIVE', 'PAUSED', 'ENDED')",
            name="valid_growth_campaign_status",
        ),
        CheckConstraint("capacity IS NULL OR capacity >= 0", name="campaign_capacity_nonnegative"),
        CheckConstraint("issued_count >= 0", name="campaign_issued_count_nonnegative"),
    )

    campaign_code: Mapped[str] = mapped_column(String(64), nullable=False)
    campaign_slug: Mapped[str] = mapped_column(String(96), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    campaign_type: Mapped[str] = mapped_column(String(40), nullable=False)
    channel: Mapped[str] = mapped_column(String(48), nullable=False, default="ORGANIC")
    public_description: Mapped[str] = mapped_column(Text, nullable=False)
    cta_label: Mapped[str] = mapped_column(
        String(80), nullable=False, default="Discover my CRAYZ", server_default="Discover my CRAYZ"
    )
    starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="INACTIVE", server_default="INACTIVE"
    )
    capacity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    issued_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    landing_config: Mapped[dict[str, object]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default="{}"
    )
    attribution_policy_version: Mapped[str] = mapped_column(
        String(24), nullable=False, default="attr-v1.0.0", server_default="attr-v1.0.0"
    )
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )


class CampaignEntitlement(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Unique per-user campaign entitlement (e.g., Founding Explorer 1000)."""

    __tablename__ = "campaign_entitlements"
    __table_args__ = (
        UniqueConstraint(
            "campaign_id",
            "user_id",
            name="uq_campaign_entitlements_campaign_user",
        ),
        CheckConstraint(
            "status IN ('ACTIVE', 'REVOKED')", name="valid_campaign_entitlement_status"
        ),
        Index("ix_campaign_entitlements_user", "user_id", "status"),
    )

    campaign_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("growth_campaigns.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    entitlement_code: Mapped[str] = mapped_column(String(64), nullable=False)
    sequence_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="ACTIVE", server_default="ACTIVE"
    )
    awarded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revocation_reason: Mapped[str | None] = mapped_column(String(200), nullable=True)


class ReferralLink(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Cryptographically opaque, revocable personal invitation link."""

    __tablename__ = "referral_links"
    __table_args__ = (
        UniqueConstraint("code_digest", name="uq_referral_links_code_digest"),
        CheckConstraint(
            "status IN ('ACTIVE', 'REVOKED', 'EXPIRED')",
            name="valid_referral_link_status",
        ),
        Index("ix_referral_links_owner_status", "owner_user_id", "status"),
    )

    owner_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    code_digest: Mapped[str] = mapped_column(String(128), nullable=False)
    code_hint: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="ACTIVE", server_default="ACTIVE"
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    campaign_code: Mapped[str | None] = mapped_column(String(64), nullable=True)


class AcquisitionAttribution(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Single primary acquisition attribution per registered account (30-day window)."""

    __tablename__ = "acquisition_attributions"
    __table_args__ = (
        UniqueConstraint("user_id", name="uq_acquisition_attributions_user_id"),
        CheckConstraint(
            "attribution_type IN ('REFERRAL', 'CAMPAIGN', 'PUBLIC_SHARE')",
            name="valid_attribution_type",
        ),
        Index("ix_acquisition_attributions_session", "session_key"),
    )

    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    session_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    attribution_type: Mapped[str] = mapped_column(String(32), nullable=False)
    referral_link_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("referral_links.id", ondelete="SET NULL"), nullable=True
    )
    campaign_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("growth_campaigns.id", ondelete="SET NULL"), nullable=True
    )
    public_share_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("public_shares.id", ondelete="SET NULL"), nullable=True
    )
    attribution_policy_version: Mapped[str] = mapped_column(
        String(24), nullable=False, default="attr-v1.0.0", server_default="attr-v1.0.0"
    )
    first_touch_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    attributed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    onboarding_completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    first_discovery_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    first_completed_experience_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    is_synthetic: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
