"""SQLAlchemy models for experience-led commerce, materials, partner products, referral clicks, and home completions."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin, TimestampMixin, UUIDPrimaryKeyMixin


class ExperienceMaterial(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Structured material requirement for an experience (essential, optional, household alternative, or kit)."""

    __tablename__ = "experience_materials"
    __table_args__ = (
        Index("ix_exp_materials_exp_id", "experience_id"),
    )

    experience_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("experiences.id", ondelete="CASCADE"),
        nullable=False,
    )
    material_name: Mapped[str] = mapped_column(String(180), nullable=False)
    requirement_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="ESSENTIAL"
    )  # ESSENTIAL | OPTIONAL | HOUSEHOLD_ALTERNATIVE | KIT
    household_alternative: Mapped[str | None] = mapped_column(String(240), nullable=True)
    estimated_cost_minor: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class PartnerProduct(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Approved partner product, kit, or rental item."""

    __tablename__ = "partner_products"
    __table_args__ = (
        UniqueConstraint("slug", name="uq_partner_products_slug"),
        Index("ix_partner_products_status", "status"),
        Index("ix_partner_products_partner", "partner_id"),
    )

    partner_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    price_minor: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    stock_status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="UNKNOWN"
    )  # IN_STOCK | LOW_STOCK | OUT_OF_STOCK | UNKNOWN
    delivery_days_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    delivery_days_max: Mapped[int | None] = mapped_column(Integer, nullable=True)
    purchase_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    rental_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_rental: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_sponsored: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_affiliate: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    disclosure_label: Mapped[str | None] = mapped_column(String(240), nullable=True)
    commission_rate_bps: Mapped[int | None] = mapped_column(Integer, nullable=True)
    category_slugs: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    age_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    age_max: Mapped[int | None] = mapped_column(Integer, nullable=True)
    safety_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    offer_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="PENDING_REVIEW"
    )  # PENDING_REVIEW | APPROVED | REJECTED
    dedup_risk: Mapped[str] = mapped_column(String(16), nullable=False, default="LOW")
    dedup_matches: Mapped[list[dict[str, object]]] = mapped_column(JSONB, nullable=False, default=list)
    safety_review_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ExperienceProductMapping(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Many-to-many mapping between experiences, materials, and partner products."""

    __tablename__ = "experience_product_mappings"
    __table_args__ = (
        UniqueConstraint("experience_id", "product_id", name="uq_exp_prod_mapping"),
        Index("ix_exp_prod_exp_id", "experience_id"),
    )

    experience_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("experiences.id", ondelete="CASCADE"),
        nullable=False,
    )
    material_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("experience_materials.id", ondelete="SET NULL"),
        nullable=True,
    )
    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("partner_products.id", ondelete="CASCADE"),
        nullable=False,
    )
    mapping_role: Mapped[str] = mapped_column(
        String(32), nullable=False, default="ESSENTIAL"
    )  # ESSENTIAL | OPTIONAL_ACCESSORY | READY_KIT | RENTAL
    suitability_score: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)


class CommerceReferralClick(UUIDPrimaryKeyMixin, Base):
    """Pseudonymous referral click & confirmed conversion tracking (no unnecessary PII)."""

    __tablename__ = "commerce_referral_clicks"
    __table_args__ = (
        Index("ix_comm_ref_prod_id", "product_id"),
    )

    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("partner_products.id", ondelete="CASCADE"),
        nullable=False,
    )
    experience_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("experiences.id", ondelete="SET NULL"),
        nullable=True,
    )
    actor_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    link_type: Mapped[str] = mapped_column(String(24), nullable=False, default="PURCHASE")
    clicked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    conversion_confirmed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    conversion_ref: Mapped[str | None] = mapped_column(String(120), nullable=True)


class HomeProjectCompletion(UUIDPrimaryKeyMixin, Base):
    """Home-based DIY/STEM project completion with checklist & parental attestation (private by default)."""

    __tablename__ = "home_project_completions"
    __table_args__ = (
        Index("ix_home_comp_user_id", "user_id"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    experience_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("experiences.id", ondelete="CASCADE"),
        nullable=False,
    )
    checklist_completed: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    parental_attestation: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    photo_ref: Mapped[str | None] = mapped_column(String(400), nullable=True)
    is_private: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    badge_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="HOME_PROJECT_BADGE"
    )
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
