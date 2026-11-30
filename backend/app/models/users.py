"""User, identity, and preference ORM models."""

import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import OnboardingStatus, UserRole, UserStatus


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Core user account record."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "status IN ('ACTIVE', 'SUSPENDED', 'DELETED')",
            name="valid_user_status",
        ),
        CheckConstraint(
            "role IN ('EXPLORER', 'REVIEWER', 'COMPLETION_REVIEWER', 'ADMIN')",
            name="valid_user_role",
        ),
        CheckConstraint(
            "onboarding_status IN ('NOT_STARTED', 'IN_PROGRESS', 'COMPLETED')",
            name="valid_onboarding_status",
        ),
        Index("ix_users_status", "status"),
    )

    display_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    avatar_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    home_city: Mapped[str] = mapped_column(String(120), nullable=False, default="Bengaluru")
    locality: Mapped[str | None] = mapped_column(String(160), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default=UserStatus.ACTIVE.value)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default=UserRole.EXPLORER.value)
    crayz_personality_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    secondary_personality_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    preferred_display_personality: Mapped[str | None] = mapped_column(String(64), nullable=True)
    personality_rule_version: Mapped[str | None] = mapped_column(String(16), nullable=True)
    personality_result_json: Mapped[dict[str, object]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default="{}"
    )
    onboarding_status: Mapped[str] = mapped_column(
        String(24), nullable=False, default=OnboardingStatus.NOT_STARTED.value
    )
    onboarding_version: Mapped[str] = mapped_column(String(16), nullable=False, default="v1")
    onboarding_last_step: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    onboarding_started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    onboarding_skipped_sections: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default="[]"
    )
    onboarding_state_version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default="1"
    )
    onboarding_completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    adult_eligibility_confirmed: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    terms_accepted_version: Mapped[str | None] = mapped_column(String(32), nullable=True)
    terms_accepted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    privacy_acknowledged_version: Mapped[str | None] = mapped_column(String(32), nullable=True)
    privacy_acknowledged_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    marketing_consent: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    marketing_consent_updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deletion_reason: Mapped[str | None] = mapped_column(String(120), nullable=True)

    identities: Mapped[list["UserIdentity"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    preferences: Mapped["UserPreference | None"] = relationship(
        back_populates="user", cascade="all, delete-orphan", uselist=False
    )


class UserIdentity(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """External authentication identity linked to a user."""

    __tablename__ = "user_identities"
    __table_args__ = (
        UniqueConstraint(
            "provider",
            "provider_project_id",
            "external_subject",
            name="uq_user_identities_provider_project_subject",
        ),
        Index("ix_user_identities_user_id", "user_id"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    provider: Mapped[str] = mapped_column(String(64), nullable=False)
    provider_project_id: Mapped[str] = mapped_column(String(128), nullable=False)
    external_subject: Mapped[str] = mapped_column(String(255), nullable=False)
    email_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    last_authenticated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped["User"] = relationship(back_populates="identities")


class UserPreference(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Persistent personalization preferences (strictly one profile per user)."""

    __tablename__ = "user_preferences"
    __table_args__ = (
        UniqueConstraint("user_id", name="uq_user_preferences_user_id"),
        CheckConstraint(
            "budget_min_minor IS NULL OR budget_min_minor >= 0",
            name="budget_min_nonnegative",
        ),
        CheckConstraint(
            "budget_max_minor IS NULL OR budget_max_minor >= 0",
            name="budget_max_nonnegative",
        ),
        CheckConstraint(
            "budget_min_minor IS NULL OR budget_max_minor IS NULL OR "
            "budget_max_minor >= budget_min_minor",
            name="budget_range_valid",
        ),
        CheckConstraint(
            "max_travel_minutes IS NULL OR max_travel_minutes > 0",
            name="max_travel_positive",
        ),
        CheckConstraint(
            "preferred_duration_minutes IS NULL OR preferred_duration_minutes > 0",
            name="preferred_duration_positive",
        ),
        CheckConstraint(
            "preferred_difficulty IS NULL OR preferred_difficulty IN "
            "('EASY', 'MODERATE', 'CHALLENGING', 'EXPERT')",
            name="valid_preferred_difficulty",
        ),
        CheckConstraint(
            "exploration_preference IS NULL OR exploration_preference IN "
            "('FAMILIAR', 'BALANCED', 'ADVENTUROUS')",
            name="valid_exploration_preference",
        ),
        CheckConstraint(
            "preferred_experience_format IS NULL OR preferred_experience_format IN "
            "('DIY', 'HOSTED', 'BOTH')",
            name="valid_preferred_experience_format",
        ),
        CheckConstraint(
            "travel_radius_km IS NULL OR travel_radius_km > 0",
            name="travel_radius_positive",
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    preferred_city: Mapped[str] = mapped_column(String(120), nullable=False, default="Bengaluru")
    preferred_locality: Mapped[str | None] = mapped_column(String(160), nullable=True)
    preferred_categories: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    preferred_companion_modes: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    preferred_transport: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    budget_min_minor: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    budget_max_minor: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    budget_currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    preferred_duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    max_travel_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    travel_radius_km: Mapped[int | None] = mapped_column(Integer, nullable=True)
    budget_scope: Mapped[str | None] = mapped_column(String(32), nullable=True)
    exploration_preference: Mapped[str | None] = mapped_column(String(24), nullable=True)
    preferred_difficulty: Mapped[str | None] = mapped_column(String(32), nullable=True)
    preferred_experience_format: Mapped[str | None] = mapped_column(String(16), nullable=True)
    open_to_anything: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    social_preferences: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default="[]"
    )
    adaptive_answers: Mapped[dict[str, object]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default="{}"
    )
    accessibility_needs: Mapped[dict[str, object]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    inferred_preferences: Mapped[dict[str, object]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    behavior_personalization_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    personalization_reset_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    excluded_activities: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default="[]"
    )
    hide_xp_display: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    hide_achievement_progress: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    disable_celebratory_animations: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    disable_achievement_notifications: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    preference_source: Mapped[str] = mapped_column(String(32), nullable=False, default="EXPLICIT")

    user: Mapped["User"] = relationship(back_populates="preferences")
