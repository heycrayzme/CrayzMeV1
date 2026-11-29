"""Experience catalogue, category, media, and source verification models."""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, CreatedAtMixin, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import ExperienceType, PublicationStatus, VerificationStatus


class Category(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Top-level experience classification category."""

    __tablename__ = "categories"
    __table_args__ = (
        UniqueConstraint("slug", name="uq_categories_slug"),
        UniqueConstraint("name", name="uq_categories_name"),
        CheckConstraint("display_order >= 0", name="display_order_nonnegative"),
        Index("ix_categories_active_order", "is_active", "display_order"),
    )

    slug: Mapped[str] = mapped_column(String(80), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    icon_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    experience_links: Mapped[list["ExperienceCategory"]] = relationship(
        back_populates="category", cascade="all, delete-orphan"
    )


class Experience(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Structured real-world experience catalogue entry."""

    __tablename__ = "experiences"
    __table_args__ = (
        UniqueConstraint("slug", name="uq_experiences_slug"),
        CheckConstraint(
            "experience_type IN ('DIY', 'HOSTED', 'BOTH')",
            name="valid_experience_type",
        ),
        CheckConstraint(
            "estimated_cost_min_minor IS NULL OR estimated_cost_min_minor >= 0",
            name="cost_min_nonnegative",
        ),
        CheckConstraint(
            "estimated_cost_max_minor IS NULL OR estimated_cost_max_minor >= 0",
            name="cost_max_nonnegative",
        ),
        CheckConstraint(
            "estimated_cost_min_minor IS NULL OR estimated_cost_max_minor IS NULL OR "
            "estimated_cost_max_minor >= estimated_cost_min_minor",
            name="cost_range_valid",
        ),
        CheckConstraint(
            "estimated_duration_minutes IS NULL OR estimated_duration_minutes > 0",
            name="duration_positive",
        ),
        CheckConstraint(
            "estimated_travel_duration_minutes IS NULL OR estimated_travel_duration_minutes >= 0",
            name="travel_duration_nonnegative",
        ),
        CheckConstraint(
            "latitude IS NULL OR (latitude >= -90 AND latitude <= 90)",
            name="latitude_range",
        ),
        CheckConstraint(
            "longitude IS NULL OR (longitude >= -180 AND longitude <= 180)",
            name="longitude_range",
        ),
        CheckConstraint(
            "(latitude IS NULL AND longitude IS NULL) OR "
            "(latitude IS NOT NULL AND longitude IS NOT NULL)",
            name="coordinates_paired",
        ),
        CheckConstraint(
            "difficulty IS NULL OR difficulty IN ('EASY', 'MODERATE', 'CHALLENGING', 'EXPERT')",
            name="valid_difficulty",
        ),
        CheckConstraint(
            "verification_status IN ('PENDING', 'VERIFIED', 'REJECTED', 'NEEDS_REVIEW')",
            name="valid_verification_status",
        ),
        CheckConstraint(
            "publication_status IN "
            "('DRAFT', 'REVIEW_REQUIRED', 'VERIFIED', 'PUBLISHED', 'ARCHIVED')",
            name="valid_publication_status",
        ),
        CheckConstraint(
            "publication_status != 'PUBLISHED' OR "
            "(verification_status = 'VERIFIED' AND last_verified_at IS NOT NULL "
            "AND estimated_duration_minutes IS NOT NULL AND estimated_duration_minutes > 0)",
            name="published_requires_verification",
        ),
        Index("ix_experiences_city_pub", "city", "publication_status", "verification_status"),
    )

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str] = mapped_column(String(160), nullable=False)
    short_description: Mapped[str] = mapped_column(String(400), nullable=False)
    detailed_description: Mapped[str] = mapped_column(Text, nullable=False)

    city: Mapped[str] = mapped_column(String(120), nullable=False)
    state: Mapped[str] = mapped_column(String(120), nullable=False)
    country: Mapped[str] = mapped_column(String(120), nullable=False, default="India")
    location_name: Mapped[str] = mapped_column(String(200), nullable=False)
    latitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6), nullable=True)
    longitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6), nullable=True)

    experience_type: Mapped[str] = mapped_column(
        String(16), nullable=False, default=ExperienceType.DIY.value
    )
    estimated_cost_min_minor: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    estimated_cost_max_minor: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")

    estimated_duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    estimated_travel_duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    travel_duration_assumptions: Mapped[str | None] = mapped_column(Text, nullable=True)
    difficulty: Mapped[str | None] = mapped_column(String(32), nullable=True)

    suitable_companions: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    transport_options: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    best_time_to_visit: Mapped[str | None] = mapped_column(String(255), nullable=True)
    seasonality: Mapped[str | None] = mapped_column(String(255), nullable=True)
    opening_hours: Mapped[dict[str, object] | None] = mapped_column(JSONB, nullable=True)
    access_restrictions: Mapped[str | None] = mapped_column(Text, nullable=True)
    safety_information: Mapped[str | None] = mapped_column(Text, nullable=True)
    accessibility_information: Mapped[str | None] = mapped_column(Text, nullable=True)
    diy_instructions: Mapped[str | None] = mapped_column(Text, nullable=True)
    external_booking_links: Mapped[list[dict[str, str]]] = mapped_column(
        JSONB, nullable=False, default=list
    )

    verification_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=VerificationStatus.PENDING.value
    )
    last_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    publication_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=PublicationStatus.DRAFT.value
    )
    media_attribution: Mapped[list[dict[str, str]]] = mapped_column(
        JSONB, nullable=False, default=list
    )

    category_links: Mapped[list["ExperienceCategory"]] = relationship(
        back_populates="experience", cascade="all, delete-orphan"
    )
    media_items: Mapped[list["ExperienceMedia"]] = relationship(
        back_populates="experience", cascade="all, delete-orphan"
    )
    sources: Mapped[list["ExperienceSource"]] = relationship(
        back_populates="experience", cascade="all, delete-orphan"
    )


class ExperienceCategory(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Many-to-many association linking experiences and categories."""

    __tablename__ = "experience_categories"
    __table_args__ = (
        UniqueConstraint(
            "experience_id",
            "category_id",
            name="uq_experience_categories_experience_category",
        ),
        Index("ix_experience_categories_category_id", "category_id"),
    )

    experience_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("experiences.id", ondelete="CASCADE"), nullable=False
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("categories.id", ondelete="CASCADE"), nullable=False
    )
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    experience: Mapped["Experience"] = relationship(back_populates="category_links")
    category: Mapped["Category"] = relationship(back_populates="experience_links")


class ExperienceMedia(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Attribution-tracked media assets associated with an experience."""

    __tablename__ = "experience_media"
    __table_args__ = (
        CheckConstraint(
            "media_type IN ('IMAGE', 'ILLUSTRATION', 'VIDEO')",
            name="valid_media_type",
        ),
        CheckConstraint("display_order >= 0", name="display_order_nonnegative"),
        Index("ix_experience_media_experience_id", "experience_id"),
    )

    experience_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("experiences.id", ondelete="CASCADE"), nullable=False
    )
    media_type: Mapped[str] = mapped_column(String(32), nullable=False)
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    alt_text: Mapped[str] = mapped_column(String(300), nullable=False)
    attribution_text: Mapped[str | None] = mapped_column(String(300), nullable=True)
    license_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    experience: Mapped["Experience"] = relationship(back_populates="media_items")


class ExperienceSource(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Evidence and provenance source records supporting experience verification."""

    __tablename__ = "experience_sources"
    __table_args__ = (
        CheckConstraint(
            "source_type IN ('OFFICIAL_SITE', 'FIELD_VERIFICATION', "
            "'GOVERNMENT_NOTICE', 'EDITORIAL_RESEARCH')",
            name="valid_source_type",
        ),
        Index("ix_experience_sources_experience_id", "experience_id"),
    )

    experience_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("experiences.id", ondelete="CASCADE"), nullable=False
    )
    source_type: Mapped[str] = mapped_column(String(64), nullable=False)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    source_title: Mapped[str] = mapped_column(String(255), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    experience: Mapped["Experience"] = relationship(back_populates="sources")
