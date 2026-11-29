"""CRAYZ Passport stamps, XP ledger, and achievements models."""

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin, TimestampMixin, UUIDPrimaryKeyMixin, utc_now


class PassportStamp(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Lifetime verified CRAYZ Passport stamp (max one per user and experience)."""

    __tablename__ = "passport_stamps"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "experience_id",
            name="uq_passport_stamps_user_experience",
        ),
        UniqueConstraint("stamp_code", name="uq_passport_stamps_stamp_code"),
        Index("ix_passport_stamps_user_issued", "user_id", "issued_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    experience_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("experiences.id", ondelete="RESTRICT"), nullable=False
    )
    first_verified_visit_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("experience_visits.id", ondelete="RESTRICT"),
        nullable=False,
    )
    stamp_code: Mapped[str] = mapped_column(String(80), nullable=False)
    issued_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class XPLedger(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Immutable XP transaction ledger with per-user idempotency protection."""

    __tablename__ = "xp_ledger"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "idempotency_key",
            name="uq_xp_ledger_user_idempotency",
        ),
        CheckConstraint(
            "source_type IN ('ONBOARDING_COMPLETED', 'VISIT_VERIFIED', 'PASSPORT_STAMP', "
            "'ACHIEVEMENT', 'FEEDBACK', 'ADMIN_ADJUSTMENT')",
            name="valid_xp_source_type",
        ),
        CheckConstraint("xp_delta != 0", name="xp_delta_nonzero"),
        Index("ix_xp_ledger_user_created", "user_id", "created_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    source_type: Mapped[str] = mapped_column(String(64), nullable=False)
    source_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    idempotency_key: Mapped[str] = mapped_column(String(160), nullable=False)
    xp_delta: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)


class Achievement(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Achievement definition catalogue."""

    __tablename__ = "achievements"
    __table_args__ = (
        UniqueConstraint("code", name="uq_achievements_code"),
        CheckConstraint("xp_reward >= 0", name="xp_reward_nonnegative"),
    )

    code: Mapped[str] = mapped_column(String(80), nullable=False)
    title: Mapped[str] = mapped_column(String(140), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    xp_reward: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    criteria_summary: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class UserAchievement(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Earned achievement record (at most once per user and achievement definition)."""

    __tablename__ = "user_achievements"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "achievement_id",
            name="uq_user_achievements_user_achievement",
        ),
        Index("ix_user_achievements_user_earned", "user_id", "earned_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    achievement_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("achievements.id", ondelete="RESTRICT"), nullable=False
    )
    earned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
