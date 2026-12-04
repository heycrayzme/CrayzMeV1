"""SQLAlchemy models for CRAYZ Mobility partner services and CRAYZ Pulse engagement metrics."""

from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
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

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class MobilityPartnerService(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Partner-configured mobility, rental, or group transport service."""

    __tablename__ = "mobility_partner_services"
    __table_args__ = (
        Index("ix_mob_svc_status", "status"),
        Index("ix_mob_svc_mode", "mode"),
    )

    partner_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    provider_name: Mapped[str] = mapped_column(String(180), nullable=False)
    mode: Mapped[str] = mapped_column(
        String(32), nullable=False
    )  # CAB, AUTO_RICKSHAW, BICYCLE_RENTAL, etc.
    vehicle_type: Mapped[str | None] = mapped_column(String(120), nullable=True)
    service_areas: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    passenger_capacity_min: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    passenger_capacity_max: Mapped[int] = mapped_column(Integer, nullable=False, default=4)
    pricing_model: Mapped[str] = mapped_column(String(24), nullable=False, default="ESTIMATED")
    base_fare_minor: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    per_km_minor: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    operating_hours: Mapped[str | None] = mapped_column(String(160), nullable=True)
    booking_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    rental_conditions: Mapped[str | None] = mapped_column(Text, nullable=True)
    accessibility_supported: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="PENDING_REVIEW")
    last_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class PulseEngagementEvent(UUIDPrimaryKeyMixin, Base):
    """Date-specific, anonymized, deduplicated CRAYZ Pulse engagement event."""

    __tablename__ = "pulse_engagement_events"
    __table_args__ = (
        UniqueConstraint("dedup_key", name="uq_pulse_dedup_key"),
        Index("ix_pulse_exp_type_date", "experience_id", "event_type", "activity_date_ist"),
        Index("ix_pulse_tx_date", "experience_id", "event_type", "transaction_date_ist"),
    )

    experience_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("experiences.id", ondelete="CASCADE"),
        nullable=False,
    )
    event_type: Mapped[str] = mapped_column(String(32), nullable=False)
    actor_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    dedup_key: Mapped[str] = mapped_column(String(180), nullable=False)
    activity_date_ist: Mapped[date] = mapped_column(Date, nullable=False)
    transaction_date_ist: Mapped[date] = mapped_column(Date, nullable=False)
    satisfaction_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_bot_filtered: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
