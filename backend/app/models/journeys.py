"""Journey lifecycle, repeat experience visits, and user feedback models."""

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, utc_now
from app.models.enums import CompletionVerificationStatus, JourneyStatus


class Journey(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """User's planned or active experience journey."""

    __tablename__ = "journeys"
    __table_args__ = (
        CheckConstraint(
            "status IN ('SELECTED', 'GOING', 'COMPLETED', 'CANCELLED')",
            name="valid_journey_status",
        ),
        Index("ix_journeys_user_status", "user_id", "status"),
        Index("ix_journeys_experience_id", "experience_id"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    experience_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("experiences.id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default=JourneyStatus.SELECTED.value
    )
    planned_for: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ExperienceVisit(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Individual visit record supporting repeat visits and separate verification status."""

    __tablename__ = "experience_visits"
    __table_args__ = (
        CheckConstraint("visit_number >= 1", name="visit_number_positive"),
        CheckConstraint(
            "completion_verification_status IN ('PENDING', 'VERIFIED', 'REJECTED')",
            name="valid_completion_verification_status",
        ),
        Index("ix_experience_visits_user_exp", "user_id", "experience_id"),
        Index("ix_experience_visits_journey_id", "journey_id"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    experience_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("experiences.id", ondelete="RESTRICT"), nullable=False
    )
    journey_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("journeys.id", ondelete="SET NULL"), nullable=True
    )
    visit_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    visited_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    completion_verification_status: Mapped[str] = mapped_column(
        String(24),
        nullable=False,
        default=CompletionVerificationStatus.PENDING.value,
    )
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    verification_method: Mapped[str | None] = mapped_column(String(64), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class Feedback(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Post-experience user rating and reflection."""

    __tablename__ = "feedback"
    __table_args__ = (
        CheckConstraint("rating >= 1 AND rating <= 5", name="valid_rating_range"),
        Index("ix_feedback_user_exp", "user_id", "experience_id"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    experience_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("experiences.id", ondelete="RESTRICT"), nullable=False
    )
    visit_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("experience_visits.id", ondelete="SET NULL"), nullable=True
    )
    rating: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    would_repeat: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
