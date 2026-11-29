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
from app.models.enums import UserStatus


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Core user account record."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "status IN ('ACTIVE', 'SUSPENDED', 'DELETED')",
            name="valid_user_status",
        ),
        Index("ix_users_status", "status"),
    )

    display_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default=UserStatus.ACTIVE.value)
    crayz_personality_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    onboarding_completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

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
            "preferred_difficulty IS NULL OR preferred_difficulty IN "
            "('EASY', 'MODERATE', 'CHALLENGING', 'EXPERT')",
            name="valid_preferred_difficulty",
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    preferred_city: Mapped[str] = mapped_column(String(120), nullable=False, default="Bengaluru")
    preferred_categories: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    preferred_companion_modes: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    budget_min_minor: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    budget_max_minor: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    budget_currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    max_travel_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    preferred_difficulty: Mapped[str | None] = mapped_column(String(32), nullable=True)
    accessibility_needs: Mapped[dict[str, object]] = mapped_column(
        JSONB, nullable=False, default=dict
    )

    user: Mapped["User"] = relationship(back_populates="preferences")
