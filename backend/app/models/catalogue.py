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
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, CreatedAtMixin, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import (
    CostBasis,
    CostType,
    ExperienceType,
    OfferingType,
    ProviderEligibilityStatus,
    PublicationStatus,
    RiskLevel,
    VerificationStatus,
)


class Provider(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Lightweight provider/organizer reference preparing for CRAYZ Partners."""

    __tablename__ = "providers"
    __table_args__ = (
        CheckConstraint(
            "eligibility_status IN ('PENDING', 'ELIGIBLE', 'SUSPENDED')",
            name="valid_provider_eligibility_status",
        ),
        Index("ix_providers_name", "name"),
    )

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    website: Mapped[str | None] = mapped_column(String(500), nullable=True)
    public_contact: Mapped[str | None] = mapped_column(String(255), nullable=True)
    external_reference: Mapped[str | None] = mapped_column(String(160), nullable=True)
    eligibility_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=ProviderEligibilityStatus.PENDING.value
    )
    verification_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidential_evidence_json: Mapped[dict[str, object]] = mapped_column(
        JSONB, nullable=False, default=dict
    )

    experiences: Mapped[list["Experience"]] = relationship(back_populates="provider")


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
            "('DRAFT', 'REVIEW_REQUIRED', 'VERIFIED', 'PUBLISHED', "
            "'REJECTED', 'SUSPENDED', 'EXPIRED', 'ARCHIVED')",
            name="valid_publication_status",
        ),
        CheckConstraint(
            "offering_type IN ('PERMANENT', 'RECURRING', 'ONE_TIME')",
            name="valid_offering_type",
        ),
        CheckConstraint(
            "cost_basis IN ('PER_PERSON', 'PER_GROUP')",
            name="valid_cost_basis",
        ),
        CheckConstraint(
            "cost_type IN ('FREE', 'ESTIMATED_PAID', 'CONFIRMED_PAID', 'UNKNOWN')",
            name="valid_cost_type",
        ),
        CheckConstraint(
            "risk_level IN ('LOW', 'MODERATE', 'HIGH', 'RESTRICTED')",
            name="valid_risk_level",
        ),
        CheckConstraint(
            "indoor_outdoor IS NULL OR indoor_outdoor IN ('INDOOR', 'OUTDOOR', 'MIXED')",
            name="valid_indoor_outdoor",
        ),
        CheckConstraint(
            "duration_max_minutes IS NULL OR estimated_duration_minutes IS NULL OR "
            "duration_max_minutes >= estimated_duration_minutes",
            name="duration_range_valid",
        ),
        CheckConstraint(
            "publication_status != 'PUBLISHED' OR "
            "(((verification_status = 'VERIFIED' AND last_verified_at IS NOT NULL) "
            "OR (is_dev_approved IS TRUE AND dev_approved_at IS NOT NULL)) "
            "AND estimated_duration_minutes IS NOT NULL AND estimated_duration_minutes > 0 "
            "AND risk_level != 'RESTRICTED' AND is_suspended IS FALSE)",
            name="published_requires_verification",
        ),
        Index("ix_experiences_city_pub", "city", "publication_status", "verification_status"),
        Index("ix_experiences_locality_pub", "locality", "publication_status"),
        Index("ix_experiences_offering_validity", "offering_type", "validity_end_at"),
    )

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str] = mapped_column(String(160), nullable=False)
    short_description: Mapped[str] = mapped_column(String(400), nullable=False)
    detailed_description: Mapped[str] = mapped_column(Text, nullable=False)

    city: Mapped[str] = mapped_column(String(120), nullable=False)
    state: Mapped[str] = mapped_column(String(120), nullable=False)
    country: Mapped[str] = mapped_column(String(120), nullable=False, default="India")
    locality: Mapped[str | None] = mapped_column(String(160), nullable=True)
    location_name: Mapped[str] = mapped_column(String(200), nullable=False)
    address_or_meeting_point: Mapped[str | None] = mapped_column(Text, nullable=True)
    geographic_coverage: Mapped[str | None] = mapped_column(String(160), nullable=True)
    location_precision: Mapped[str | None] = mapped_column(String(32), nullable=True)
    latitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6), nullable=True)
    longitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6), nullable=True)

    interest_tags: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    search_aliases: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    attraction_type: Mapped[str | None] = mapped_column(String(80), nullable=True)
    themes: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    search_document_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    search_tsv: Mapped[str | None] = mapped_column(TSVECTOR, nullable=True)
    experience_type: Mapped[str] = mapped_column(
        String(16), nullable=False, default=ExperienceType.DIY.value
    )
    offering_type: Mapped[str] = mapped_column(
        String(16), nullable=False, default=OfferingType.PERMANENT.value
    )
    schedule_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    operating_days: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    event_start_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    event_end_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    validity_start_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    validity_end_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    provider_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("providers.id", ondelete="SET NULL"), nullable=True
    )

    estimated_cost_min_minor: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    estimated_cost_max_minor: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    cost_basis: Mapped[str] = mapped_column(
        String(16), nullable=False, default=CostBasis.PER_PERSON.value
    )
    cost_type: Mapped[str] = mapped_column(
        String(24), nullable=False, default=CostType.UNKNOWN.value
    )
    entry_fee_minor: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    equipment_fee_minor: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    booking_fee_minor: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    estimated_transport_cost_minor: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    cost_inclusions: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    cost_exclusions: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    pricing_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    pricing_source: Mapped[str | None] = mapped_column(String(255), nullable=True)
    pricing_confidence: Mapped[str | None] = mapped_column(String(16), nullable=True)

    estimated_duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    duration_max_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    preparation_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    estimated_travel_duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    travel_duration_assumptions: Mapped[str | None] = mapped_column(Text, nullable=True)
    difficulty: Mapped[str | None] = mapped_column(String(32), nullable=True)

    suitable_companions: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    age_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    age_max: Mapped[int | None] = mapped_column(Integer, nullable=True)
    age_suitability_confirmed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    accessibility_confirmed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    fitness_requirements: Mapped[str | None] = mapped_column(Text, nullable=True)
    indoor_outdoor: Mapped[str | None] = mapped_column(String(16), nullable=True)
    weather_sensitive: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_dev_approved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    dev_approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    dev_approval_reason: Mapped[str | None] = mapped_column(String(240), nullable=True)
    transport_options: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    best_time_to_visit: Mapped[str | None] = mapped_column(String(255), nullable=True)
    seasonality: Mapped[str | None] = mapped_column(String(255), nullable=True)
    opening_hours: Mapped[dict[str, object] | None] = mapped_column(JSONB, nullable=True)
    access_restrictions: Mapped[str | None] = mapped_column(Text, nullable=True)
    safety_information: Mapped[str | None] = mapped_column(Text, nullable=True)
    safety_precautions: Mapped[str | None] = mapped_column(Text, nullable=True)
    accessibility_information: Mapped[str | None] = mapped_column(Text, nullable=True)
    how_to_reach: Mapped[str | None] = mapped_column(Text, nullable=True)
    public_transport_guidance: Mapped[str | None] = mapped_column(Text, nullable=True)
    parking_info: Mapped[str | None] = mapped_column(Text, nullable=True)
    what_to_carry: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    preparation_instructions: Mapped[str | None] = mapped_column(Text, nullable=True)
    diy_instructions: Mapped[str | None] = mapped_column(Text, nullable=True)
    execution_mode: Mapped[str] = mapped_column(String(24), nullable=False, default="IN_PERSON")
    grade_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    grade_max: Mapped[int | None] = mapped_column(Integer, nullable=True)
    supervision_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    learning_outcomes: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    completion_criteria: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    booking_instructions: Mapped[str | None] = mapped_column(Text, nullable=True)
    cancellation_policy: Mapped[str | None] = mapped_column(Text, nullable=True)
    external_booking_links: Mapped[list[dict[str, str]]] = mapped_column(
        JSONB, nullable=False, default=list
    )

    risk_level: Mapped[str] = mapped_column(String(16), nullable=False, default=RiskLevel.LOW.value)
    verification_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=VerificationStatus.PENDING.value
    )
    last_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    verified_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    verification_scope: Mapped[str | None] = mapped_column(String(120), nullable=True)
    verification_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    next_review_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    evidence_confidence: Mapped[str | None] = mapped_column(String(16), nullable=True)
    publication_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=PublicationStatus.DRAFT.value
    )
    publication_decision_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_suspended: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    media_attribution: Mapped[list[dict[str, str]]] = mapped_column(
        JSONB, nullable=False, default=list
    )

    provider: Mapped["Provider | None"] = relationship(back_populates="experiences")
    category_links: Mapped[list["ExperienceCategory"]] = relationship(
        back_populates="experience", cascade="all, delete-orphan"
    )
    media_items: Mapped[list["ExperienceMedia"]] = relationship(
        back_populates="experience", cascade="all, delete-orphan"
    )
    sources: Mapped[list["ExperienceSource"]] = relationship(
        back_populates="experience", cascade="all, delete-orphan"
    )
    reviews: Mapped[list["ExperienceReview"]] = relationship(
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
    caption: Mapped[str | None] = mapped_column(String(300), nullable=True)
    creator_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    attribution_text: Mapped[str | None] = mapped_column(String(300), nullable=True)
    license_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height: Mapped[int | None] = mapped_column(Integer, nullable=True)
    publication_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="PUBLISHED", server_default="PUBLISHED"
    )
    verification_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="VERIFIED", server_default="VERIFIED"
    )
    storage_backend: Mapped[str] = mapped_column(
        String(32), nullable=False, default="LOCAL_STATIC", server_default="LOCAL_STATIC"
    )
    visibility: Mapped[str] = mapped_column(
        String(32), nullable=False, default="PUBLIC_CATALOGUE", server_default="PUBLIC_CATALOGUE"
    )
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
    observed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_confidential: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    experience: Mapped["Experience"] = relationship(back_populates="sources")


class ExperienceReview(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Immutable editorial/verification decision history for an experience."""

    __tablename__ = "experience_reviews"
    __table_args__ = (
        CheckConstraint(
            "decision IN ('SUBMIT_REVIEW', 'APPROVE_VERIFY', 'REQUEST_CHANGES', "
            "'REJECT', 'PUBLISH', 'SUSPEND', 'ARCHIVE', 'REVERIFY_TRIGGERED')",
            name="valid_review_decision",
        ),
        Index("ix_experience_reviews_exp_created", "experience_id", "created_at"),
    )

    experience_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("experiences.id", ondelete="CASCADE"), nullable=False
    )
    reviewer_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_references: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    previous_verification_status: Mapped[str] = mapped_column(String(32), nullable=False)
    new_verification_status: Mapped[str] = mapped_column(String(32), nullable=False)
    previous_publication_status: Mapped[str] = mapped_column(String(32), nullable=False)
    new_publication_status: Mapped[str] = mapped_column(String(32), nullable=False)

    experience: Mapped["Experience"] = relationship(back_populates="reviews")
