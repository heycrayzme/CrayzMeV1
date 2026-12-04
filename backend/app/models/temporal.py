"""SQLAlchemy models for confirmed experience occurrences and live context/geographic advisories."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class ExperienceOccurrence(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Confirmed or historical dated occurrence separated from master experience identity."""

    __tablename__ = "experience_occurrences"
    __table_args__ = (
        Index(
            "ix_exp_occ_exp_status_dates",
            "experience_id",
            "occurrence_status",
            "start_at",
            "end_at",
        ),
    )

    experience_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("experiences.id", ondelete="CASCADE"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    occurrence_status: Mapped[str] = mapped_column(String(24), nullable=False, default="CONFIRMED")
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ritual_highlight_start: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    ritual_highlight_end: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    operating_hours_ist: Mapped[str | None] = mapped_column(String(120), nullable=True)
    auto_recurrence_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    source_urls: Mapped[list[dict[str, str]]] = mapped_column(JSONB, nullable=False, default=list)
    verification_metadata: Mapped[dict[str, object]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    last_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class LiveContextAdvisory(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Experience-level or locality-level live advisory with effective period & source."""

    __tablename__ = "live_context_advisories"
    __table_args__ = (
        Index(
            "ix_live_adv_scope_active_dates",
            "scope_type",
            "is_active",
            "effective_start_at",
            "effective_end_at",
        ),
        Index("ix_live_adv_locality", "locality"),
        Index("ix_live_adv_exp", "experience_id"),
    )

    scope_type: Mapped[str] = mapped_column(String(24), nullable=False, default="LOCALITY")
    experience_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("experiences.id", ondelete="CASCADE"),
        nullable=True,
    )
    locality: Mapped[str | None] = mapped_column(String(160), nullable=True)
    latitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6), nullable=True)
    longitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6), nullable=True)
    radius_km: Mapped[float | None] = mapped_column(Float, nullable=True)
    advisory_type: Mapped[str] = mapped_column(String(32), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False, default="MEDIUM")
    outcome_hint: Mapped[str] = mapped_column(
        String(32), nullable=False, default="ACCEPT_WITH_ADVISORY"
    )
    headline: Mapped[str] = mapped_column(String(240), nullable=False)
    details: Mapped[str] = mapped_column(Text, nullable=False)
    recommended_transport: Mapped[str | None] = mapped_column(String(120), nullable=True)
    affected_roads: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    effective_start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    effective_end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    source_title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.9)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    raw_metadata: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False, default=dict)
