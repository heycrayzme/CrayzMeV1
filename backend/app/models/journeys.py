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
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin, TimestampMixin, UUIDPrimaryKeyMixin, utc_now
from app.models.enums import BookingStatus, CompletionVerificationStatus, JourneyStatus


class Journey(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """User's saved, planned, active, or historical relationship with an experience."""

    __tablename__ = "journeys"
    __table_args__ = (
        CheckConstraint(
            "status IN ('SAVED', 'SELECTED', 'PLANNED', 'GOING', 'COMPLETED', 'CANCELLED')",
            name="valid_journey_status",
        ),
        CheckConstraint(
            "booking_status IN ('NOT_APPLICABLE', 'NOT_BOOKED', 'BOOKING_LINK_OPENED', "
            "'USER_CONFIRMED', 'PROVIDER_CONFIRMED', 'CANCELLED')",
            name="valid_journey_booking_status",
        ),
        UniqueConstraint(
            "user_id",
            "idempotency_key",
            name="uq_journeys_user_idempotency",
        ),
        Index("ix_journeys_user_status", "user_id", "status"),
        Index("ix_journeys_experience_id", "experience_id"),
        Index("ix_journeys_planned_for", "user_id", "planned_for"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    experience_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("experiences.id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default=JourneyStatus.SAVED.value
    )
    recommendation_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("recommendations.id", ondelete="SET NULL"),
        nullable=True,
    )
    recommendation_bucket: Mapped[str | None] = mapped_column(String(24), nullable=True)
    planned_for: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    planned_time: Mapped[str | None] = mapped_column(String(32), nullable=True)
    companion_mode: Mapped[str | None] = mapped_column(String(32), nullable=True)
    participant_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    reminder_preference: Mapped[str | None] = mapped_column(String(32), nullable=True)
    experience_title_snapshot: Mapped[str | None] = mapped_column(String(255), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    source_context: Mapped[str] = mapped_column(
        String(32), nullable=False, default="EXPLORE", server_default="EXPLORE"
    )
    correlation_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_archived: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    transport_preference: Mapped[str | None] = mapped_column(String(32), nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    booking_status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default=BookingStatus.NOT_BOOKED.value,
        server_default=BookingStatus.NOT_BOOKED.value,
    )
    booking_link_opened_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    booking_confirmed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    booking_provider_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    booking_reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    booking_amount_minor: Mapped[int | None] = mapped_column(Integer, nullable=True)
    booking_participant_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    booking_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    booking_cancelled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class ExperienceVisit(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Individual visit record supporting repeat visits and separate verification status."""

    __tablename__ = "experience_visits"
    __table_args__ = (
        CheckConstraint("visit_number >= 1", name="visit_number_positive"),
        CheckConstraint(
            "completion_verification_status IN "
            "('NOT_SUBMITTED', 'PENDING', 'NEEDS_INFORMATION', "
            "'VERIFIED', 'REJECTED', 'WITHDRAWN', 'REVOKED')",
            name="valid_completion_verification_status",
        ),
        UniqueConstraint(
            "user_id",
            "idempotency_key",
            name="uq_experience_visits_user_idempotency",
        ),
        Index("ix_experience_visits_user_exp", "user_id", "experience_id"),
        Index("ix_experience_visits_journey_id", "journey_id"),
        Index("ix_experience_visits_visited_at", "user_id", "visited_at"),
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
    recommendation_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("recommendations.id", ondelete="SET NULL"),
        nullable=True,
    )
    visit_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    visited_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    completion_source: Mapped[str] = mapped_column(
        String(32), nullable=False, default="USER_CONFIRMED", server_default="USER_CONFIRMED"
    )
    is_retrospective: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    actual_duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    actual_cost_minor: Mapped[int | None] = mapped_column(Integer, nullable=True)
    companion_mode: Mapped[str | None] = mapped_column(String(32), nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    completion_verification_status: Mapped[str] = mapped_column(
        String(24),
        nullable=False,
        default=CompletionVerificationStatus.NOT_SUBMITTED.value,
        server_default=CompletionVerificationStatus.NOT_SUBMITTED.value,
    )
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    verification_method: Mapped[str | None] = mapped_column(String(64), nullable=True)
    is_corrected: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    correction_reason: Mapped[str | None] = mapped_column(String(300), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    correlation_id: Mapped[str | None] = mapped_column(String(120), nullable=True)


class JourneyTransitionLog(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Immutable lifecycle transition history for journeys (preserves schedule & status history)."""

    __tablename__ = "journey_transition_logs"
    __table_args__ = (
        Index("ix_journey_transition_logs_journey", "journey_id", "created_at"),
        Index("ix_journey_transition_logs_user", "user_id", "created_at"),
    )

    journey_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("journeys.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    from_status: Mapped[str | None] = mapped_column(String(24), nullable=True)
    to_status: Mapped[str] = mapped_column(String(24), nullable=False)
    planned_for_snapshot: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    planned_time_snapshot: Mapped[str | None] = mapped_column(String(32), nullable=True)
    reason: Mapped[str | None] = mapped_column(String(300), nullable=True)
    correlation_id: Mapped[str | None] = mapped_column(String(120), nullable=True)


class Feedback(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Post-experience user rating, characteristics, and private reflection."""

    __tablename__ = "feedback"
    __table_args__ = (
        CheckConstraint("rating >= 1 AND rating <= 5", name="valid_rating_range"),
        UniqueConstraint("user_id", "visit_id", name="uq_feedback_user_visit"),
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
    would_repeat_choice: Mapped[str | None] = mapped_column(String(16), nullable=True)
    positive_characteristics: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default="[]"
    )
    negative_characteristics: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default="[]"
    )
    dissatisfaction_reason: Mapped[str | None] = mapped_column(String(64), nullable=True)
    skipped: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
