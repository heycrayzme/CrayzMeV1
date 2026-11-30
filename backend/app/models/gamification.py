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
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin, TimestampMixin, UUIDPrimaryKeyMixin, utc_now


class PassportStamp(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Lifetime verified CRAYZ Passport stamp (max one per user and canonical experience)."""

    __tablename__ = "passport_stamps"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "experience_id",
            name="uq_passport_stamps_user_experience",
        ),
        UniqueConstraint(
            "user_id",
            "canonical_experience_id",
            name="uq_passport_stamps_user_canonical_exp",
        ),
        UniqueConstraint("stamp_code", name="uq_passport_stamps_stamp_code"),
        CheckConstraint(
            "status IN ('ACTIVE', 'REVOKED')",
            name="valid_passport_stamp_status",
        ),
        CheckConstraint("verified_visit_count >= 0", name="verified_visit_count_nonnegative"),
        Index("ix_passport_stamps_user_issued", "user_id", "issued_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    experience_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("experiences.id", ondelete="RESTRICT"), nullable=False
    )
    canonical_experience_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("experiences.id", ondelete="RESTRICT"), nullable=False
    )
    first_verified_visit_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("experience_visits.id", ondelete="RESTRICT"),
        nullable=False,
    )
    stamp_code: Mapped[str] = mapped_column(String(80), nullable=False)
    category_snapshot: Mapped[str | None] = mapped_column(String(80), nullable=True)
    experience_title_snapshot: Mapped[str | None] = mapped_column(String(255), nullable=True)
    stamp_design_version: Mapped[str] = mapped_column(
        String(24), nullable=False, default="stamp-v1", server_default="stamp-v1"
    )
    verification_method: Mapped[str | None] = mapped_column(String(48), nullable=True)
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="ACTIVE", server_default="ACTIVE"
    )
    verified_visit_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default="1"
    )
    first_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    revocation_reason: Mapped[str | None] = mapped_column(String(300), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reinstated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    issued_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    def __init__(self, **kwargs: object) -> None:
        if "canonical_experience_id" not in kwargs and "experience_id" in kwargs:
            kwargs["canonical_experience_id"] = kwargs["experience_id"]
        super().__init__(**kwargs)


class CompletionVerificationRequest(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Independent completion verification request for a user's ExperienceVisit."""

    __tablename__ = "completion_verification_requests"
    __table_args__ = (
        CheckConstraint(
            "verification_method IN ('REVIEWER_ATTESTATION', 'PHOTO_EVIDENCE', "
            "'PARTICIPATION_RECEIPT', 'PROVIDER_ATTESTATION')",
            name="valid_verification_method",
        ),
        CheckConstraint(
            "status IN ('PENDING', 'NEEDS_INFORMATION', 'VERIFIED', "
            "'REJECTED', 'WITHDRAWN', 'REVOKED')",
            name="valid_verification_request_status",
        ),
        CheckConstraint(
            "assurance_level IN ('STANDARD', 'HIGH')",
            name="valid_assurance_level",
        ),
        UniqueConstraint(
            "user_id",
            "idempotency_key",
            name="uq_verification_requests_user_idempotency",
        ),
        Index(
            "uq_active_verification_per_visit",
            "visit_id",
            unique=True,
            postgresql_where=text("status IN ('PENDING', 'NEEDS_INFORMATION')"),
        ),
        Index("ix_verif_req_user_status", "user_id", "status"),
        Index("ix_verif_req_reviewer_status", "assigned_reviewer_id", "status"),
        Index("ix_verif_req_submitted_at", "submitted_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    visit_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("experience_visits.id", ondelete="CASCADE"), nullable=False
    )
    experience_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("experiences.id", ondelete="RESTRICT"), nullable=False
    )
    verification_method: Mapped[str] = mapped_column(String(48), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="PENDING")
    claimed_visit_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    user_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    assigned_reviewer_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    decision_reason_code: Mapped[str | None] = mapped_column(String(80), nullable=True)
    reviewer_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    evidence_consent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    evidence_policy_version: Mapped[str] = mapped_column(
        String(32), nullable=False, default="ev-policy-v1"
    )
    verification_rule_version: Mapped[str] = mapped_column(
        String(32), nullable=False, default="ver-v1"
    )
    assurance_level: Mapped[str] = mapped_column(String(24), nullable=False, default="STANDARD")
    suspicious_reason_code: Mapped[str | None] = mapped_column(String(80), nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)


class VerificationEvidence(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Private completion verification evidence metadata (no public URLs or filesystem paths)."""

    __tablename__ = "verification_evidence"
    __table_args__ = (
        UniqueConstraint("storage_key", name="uq_verification_evidence_storage_key"),
        CheckConstraint("file_size_bytes > 0", name="evidence_file_size_positive"),
        Index("ix_verification_evidence_verif", "verification_id"),
        Index("ix_verification_evidence_checksum", "sha256_checksum"),
    )

    verification_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("completion_verification_requests.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    storage_key: Mapped[str] = mapped_column(String(128), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(64), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    width: Mapped[int] = mapped_column(Integer, nullable=False)
    height: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256_checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    is_deleted: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    retained_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class VerificationDecisionLog(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Immutable audit log of verification status changes and reviewer decisions."""

    __tablename__ = "verification_decision_logs"
    __table_args__ = (Index("ix_verif_decision_log_verif", "verification_id", "created_at"),)

    verification_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("completion_verification_requests.id", ondelete="CASCADE"),
        nullable=False,
    )
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    actor_role: Mapped[str] = mapped_column(String(32), nullable=False)
    from_status: Mapped[str] = mapped_column(String(32), nullable=False)
    to_status: Mapped[str] = mapped_column(String(32), nullable=False)
    decision_reason_code: Mapped[str | None] = mapped_column(String(80), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class ReviewerAssignment(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Controlled assignment of completion reviewers to verification requests."""

    __tablename__ = "reviewer_assignments"
    __table_args__ = (
        Index("ix_reviewer_assignments_reviewer_active", "reviewer_user_id", "is_active"),
        Index("ix_reviewer_assignments_verif", "verification_id", "is_active"),
    )

    verification_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("completion_verification_requests.id", ondelete="CASCADE"),
        nullable=False,
    )
    reviewer_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    assigned_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class XPLedger(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Append-only XP transaction ledger with per-user idempotency and reversal references."""

    __tablename__ = "xp_ledger"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "idempotency_key",
            name="uq_xp_ledger_user_idempotency",
        ),
        CheckConstraint(
            "source_type IN ('ONBOARDING_COMPLETED', 'PROFILE_COMPLETED', "
            "'UNIQUE_EXPERIENCE_EXPLORED', 'EXPERIENCE_FIRST_SAVED', "
            "'EXPERIENCE_FIRST_PLANNED', 'ELIGIBLE_FEEDBACK_SUBMITTED', "
            "'UNIQUE_PASSPORT_STAMP_EARNED', 'FIRST_VERIFIED_CATEGORY', "
            "'VERIFIED_WILDCARD_COMPLETION', 'XP_REVERSAL', 'XP_REINSTATEMENT', "
            "'VISIT_VERIFIED', 'PASSPORT_STAMP', 'ACHIEVEMENT', 'FEEDBACK', 'ADMIN_ADJUSTMENT')",
            name="valid_xp_source_type",
        ),
        CheckConstraint("xp_delta != 0", name="xp_delta_nonzero"),
        Index("ix_xp_ledger_user_created", "user_id", "created_at"),
        Index("ix_xp_ledger_user_entitlement", "user_id", "entitlement_key"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    source_type: Mapped[str] = mapped_column(String(64), nullable=False)
    source_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    canonical_experience_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("experiences.id", ondelete="SET NULL"), nullable=True
    )
    entitlement_key: Mapped[str | None] = mapped_column(String(160), nullable=True)
    idempotency_key: Mapped[str] = mapped_column(String(160), nullable=False)
    xp_delta: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    reward_policy_version: Mapped[str] = mapped_column(
        String(24), nullable=False, default="xp-v1.0.0", server_default="xp-v1.0.0"
    )
    reason_code: Mapped[str | None] = mapped_column(String(80), nullable=True)
    original_ledger_entry_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("xp_ledger.id", ondelete="SET NULL"), nullable=True
    )
    effective_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class RewardEntitlement(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Unique per-user reward entitlement enforcing lifetime and daily XP invariants."""

    __tablename__ = "reward_entitlements"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "entitlement_key",
            name="uq_reward_entitlements_user_key",
        ),
        CheckConstraint("status IN ('ACTIVE', 'REVERSED')", name="valid_entitlement_status"),
        CheckConstraint("current_xp >= 0", name="entitlement_xp_nonnegative"),
        Index("ix_reward_entitlements_user_daily", "user_id", "source_type", "local_date"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    entitlement_key: Mapped[str] = mapped_column(String(160), nullable=False)
    source_type: Mapped[str] = mapped_column(String(64), nullable=False)
    canonical_experience_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("experiences.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="ACTIVE", server_default="ACTIVE"
    )
    current_xp: Mapped[int] = mapped_column(Integer, nullable=False)
    original_ledger_entry_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("xp_ledger.id", ondelete="SET NULL"), nullable=True
    )
    policy_version: Mapped[str] = mapped_column(
        String(24), nullable=False, default="xp-v1.0.0", server_default="xp-v1.0.0"
    )
    local_date: Mapped[str | None] = mapped_column(String(10), nullable=True)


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
    icon_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    achievement_category: Mapped[str] = mapped_column(
        String(48), nullable=False, default="MILESTONE", server_default="MILESTONE"
    )
    rule_version: Mapped[str] = mapped_column(
        String(24), nullable=False, default="ach-v1.0.0", server_default="ach-v1.0.0"
    )
    qualification_rule_json: Mapped[dict[str, object]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default="{}"
    )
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
        CheckConstraint("status IN ('ACTIVE', 'REVOKED')", name="valid_user_achievement_status"),
        Index("ix_user_achievements_user_earned", "user_id", "earned_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    achievement_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("achievements.id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="ACTIVE", server_default="ACTIVE"
    )
    qualification_source: Mapped[str | None] = mapped_column(String(80), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revocation_reason: Mapped[str | None] = mapped_column(String(300), nullable=True)
    reinstated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    earned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
