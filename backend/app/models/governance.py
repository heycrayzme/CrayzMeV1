"""Audit trail and catalogue information report models."""

import uuid

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import InformationReportStatus


class AuditEvent(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Internal security and operational audit event log (never exposed publicly)."""

    __tablename__ = "audit_events"
    __table_args__ = (
        CheckConstraint(
            "actor_type IN ('SYSTEM', 'USER', 'COMPLETION_REVIEWER', 'ADMIN', 'SEED')",
            name="valid_actor_type",
        ),
        Index("ix_audit_events_target", "target_entity", "target_id"),
        Index("ix_audit_events_created_at", "created_at"),
    )

    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    actor_type: Mapped[str] = mapped_column(String(32), nullable=False)
    event_type: Mapped[str] = mapped_column(String(120), nullable=False)
    target_entity: Mapped[str] = mapped_column(String(80), nullable=False)
    target_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    correlation_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    metadata_json: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False, default=dict)


class InformationReport(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Community or editorial inaccuracy/safety reports on experience entries."""

    __tablename__ = "information_reports"
    __table_args__ = (
        CheckConstraint(
            "report_type IN ('INACCURATE_HOURS', 'SAFETY_CONCERN', "
            "'ACCESS_CLOSED', 'COST_CHANGE', 'OTHER')",
            name="valid_report_type",
        ),
        CheckConstraint(
            "status IN ('OPEN', 'TRIAGED', 'RESOLVED', 'DISMISSED')",
            name="valid_report_status",
        ),
        Index("ix_information_reports_exp_status", "experience_id", "status"),
    )

    experience_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("experiences.id", ondelete="CASCADE"), nullable=False
    )
    reporter_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    report_type: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=InformationReportStatus.OPEN.value
    )
    resolution_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
