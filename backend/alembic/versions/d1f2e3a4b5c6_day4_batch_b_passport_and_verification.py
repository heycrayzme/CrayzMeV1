"""Add CRAYZ Passport stamps, completion verification, private evidence, and reviewer RLS.

Revision ID: d1f2e3a4b5c6
Revises: c9d1e3a4b5f2
Create Date: 2026-11-30 10:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "d1f2e3a4b5c6"
down_revision: str | None = "c9d1e3a4b5f2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _rls_user_uuid_expr() -> str:
    return "NULLIF(current_setting('app.current_user_id', true), '')::uuid"


def upgrade() -> None:
    """Extend PassportStamp, add verification/evidence/reviewer tables, and enforce RLS."""
    # 1. Update check constraints on existing tables
    op.execute("ALTER TABLE users DROP CONSTRAINT IF EXISTS ck_users_ck_users_valid_user_role")
    op.execute("ALTER TABLE users DROP CONSTRAINT IF EXISTS ck_users_valid_user_role")
    op.execute("ALTER TABLE users DROP CONSTRAINT IF EXISTS valid_user_role")
    op.create_check_constraint(
        "valid_user_role",
        "users",
        "role IN ('EXPLORER', 'REVIEWER', 'COMPLETION_REVIEWER', 'ADMIN')",
    )

    op.drop_constraint("valid_completion_verification_status", "experience_visits", type_="check")
    op.create_check_constraint(
        "valid_completion_verification_status",
        "experience_visits",
        "completion_verification_status IN ('NOT_SUBMITTED', 'PENDING', 'NEEDS_INFORMATION', "
        "'VERIFIED', 'REJECTED', 'WITHDRAWN', 'REVOKED')",
    )

    op.execute(
        "ALTER TABLE audit_events DROP CONSTRAINT IF EXISTS "
        "ck_audit_events_ck_audit_events_valid_actor_type"
    )
    op.execute(
        "ALTER TABLE audit_events DROP CONSTRAINT IF EXISTS ck_audit_events_valid_actor_type"
    )
    op.execute("ALTER TABLE audit_events DROP CONSTRAINT IF EXISTS valid_actor_type")
    op.create_check_constraint(
        "valid_actor_type",
        "audit_events",
        "actor_type IN ('SYSTEM', 'USER', 'COMPLETION_REVIEWER', 'ADMIN', 'SEED')",
    )

    op.drop_constraint("valid_discovery_event_type", "discovery_analytics_events", type_="check")
    op.create_check_constraint(
        "valid_discovery_event_type",
        "discovery_analytics_events",
        "event_type IN ('DISCOVERY_REQUESTED', 'RECOMMENDATION_GENERATED', "
        "'RECOMMENDATION_VIEWED', 'EXPERIENCE_DETAIL_OPENED', "
        "'EXTERNAL_PROVIDER_LINK_OPENED', 'NO_MATCHING_EXPERIENCE', "
        "'INSUFFICIENT_RECOMMENDATIONS', 'CONSTRAINT_CLARIFICATION_REQUESTED', "
        "'RECOMMENDATION_SELECTED', 'EXPERIENCE_SAVED', 'EXPERIENCE_PLANNED', "
        "'EXPERIENCE_COMPLETED', 'FEEDBACK_SUBMITTED', "
        "'NEXT_RECOMMENDATION_REQUESTED', 'ALTERNATIVE_ACCEPTED', "
        "'VERIFICATION_STARTED', 'VERIFICATION_SUBMITTED', 'VERIFICATION_APPROVED', "
        "'VERIFICATION_REJECTED', 'VERIFICATION_WITHDRAWN', 'PASSPORT_STAMP_EARNED', "
        "'REPEAT_VISIT_VERIFIED', 'PASSPORT_VIEWED')",
    )

    op.drop_constraint("valid_experience_signal_type", "user_experience_signals", type_="check")
    op.create_check_constraint(
        "valid_experience_signal_type",
        "user_experience_signals",
        "signal_type IN ('VIEWED', 'DISMISSED', 'SAVED_FOR_LATER', 'COMPLETED', "
        "'EXPERIENCE_VIEWED', 'EXPERIENCE_SAVED', 'EXPERIENCE_UNSAVED', "
        "'EXPERIENCE_PLANNED', 'EXPERIENCE_STARTED', 'EXPERIENCE_COMPLETED', "
        "'EXPERIENCE_COMPLETION_VERIFIED', 'EXPERIENCE_CANCELLED', "
        "'FEEDBACK_SUBMITTED', 'FEEDBACK_UPDATED', 'EXPERIENCE_REPEATED', "
        "'EXPLICIT_INTEREST_CONFIRMED', 'EXPLICIT_INTEREST_REMOVED')",
    )

    # 2. Extend passport_stamps
    op.add_column(
        "passport_stamps",
        sa.Column(
            "canonical_experience_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("experiences.id", ondelete="RESTRICT"),
            nullable=True,
        ),
    )
    op.execute("UPDATE passport_stamps SET canonical_experience_id = experience_id")
    op.alter_column("passport_stamps", "canonical_experience_id", nullable=False)
    op.create_unique_constraint(
        "uq_passport_stamps_user_canonical_exp",
        "passport_stamps",
        ["user_id", "canonical_experience_id"],
    )
    op.add_column(
        "passport_stamps", sa.Column("category_snapshot", sa.String(length=80), nullable=True)
    )
    op.add_column(
        "passport_stamps",
        sa.Column("experience_title_snapshot", sa.String(length=255), nullable=True),
    )
    op.add_column(
        "passport_stamps",
        sa.Column(
            "stamp_design_version",
            sa.String(length=24),
            nullable=False,
            server_default="stamp-v1",
        ),
    )
    op.add_column(
        "passport_stamps", sa.Column("verification_method", sa.String(length=48), nullable=True)
    )
    op.add_column(
        "passport_stamps",
        sa.Column("status", sa.String(length=24), nullable=False, server_default="ACTIVE"),
    )
    op.add_column(
        "passport_stamps",
        sa.Column("verified_visit_count", sa.Integer(), nullable=False, server_default="1"),
    )
    op.add_column(
        "passport_stamps",
        sa.Column("first_verified_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "passport_stamps", sa.Column("revocation_reason", sa.String(length=300), nullable=True)
    )
    op.add_column(
        "passport_stamps", sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column(
        "passport_stamps", sa.Column("reinstated_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.create_check_constraint(
        "valid_passport_stamp_status",
        "passport_stamps",
        "status IN ('ACTIVE', 'REVOKED')",
    )
    op.create_check_constraint(
        "verified_visit_count_nonnegative",
        "passport_stamps",
        "verified_visit_count >= 0",
    )

    # 3. completion_verification_requests
    op.create_table(
        "completion_verification_requests",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "visit_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("experience_visits.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "experience_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("experiences.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("verification_method", sa.String(length=48), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="PENDING"),
        sa.Column("claimed_visit_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("user_notes", sa.Text(), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "assigned_reviewer_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("decision_reason_code", sa.String(length=80), nullable=True),
        sa.Column("reviewer_notes", sa.Text(), nullable=True),
        sa.Column("evidence_consent_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "evidence_policy_version",
            sa.String(length=32),
            nullable=False,
            server_default="ev-policy-v1",
        ),
        sa.Column(
            "verification_rule_version",
            sa.String(length=32),
            nullable=False,
            server_default="ver-v1",
        ),
        sa.Column(
            "assurance_level", sa.String(length=24), nullable=False, server_default="STANDARD"
        ),
        sa.Column("suspicious_reason_code", sa.String(length=80), nullable=True),
        sa.Column("idempotency_key", sa.String(length=128), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "verification_method IN ('REVIEWER_ATTESTATION', 'PHOTO_EVIDENCE', "
            "'PARTICIPATION_RECEIPT', 'PROVIDER_ATTESTATION')",
            name="valid_verification_method",
        ),
        sa.CheckConstraint(
            "status IN ('PENDING', 'NEEDS_INFORMATION', 'VERIFIED', "
            "'REJECTED', 'WITHDRAWN', 'REVOKED')",
            name="valid_verification_request_status",
        ),
        sa.CheckConstraint(
            "assurance_level IN ('STANDARD', 'HIGH')",
            name="valid_assurance_level",
        ),
        sa.UniqueConstraint(
            "user_id",
            "idempotency_key",
            name="uq_verification_requests_user_idempotency",
        ),
    )
    op.create_index(
        "uq_active_verification_per_visit",
        "completion_verification_requests",
        ["visit_id"],
        unique=True,
        postgresql_where=sa.text("status IN ('PENDING', 'NEEDS_INFORMATION')"),
    )
    op.create_index(
        "ix_verif_req_user_status",
        "completion_verification_requests",
        ["user_id", "status"],
    )
    op.create_index(
        "ix_verif_req_reviewer_status",
        "completion_verification_requests",
        ["assigned_reviewer_id", "status"],
    )
    op.create_index(
        "ix_verif_req_submitted_at",
        "completion_verification_requests",
        ["submitted_at"],
    )

    # 4. verification_evidence
    op.create_table(
        "verification_evidence",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "verification_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("completion_verification_requests.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("storage_key", sa.String(length=128), nullable=False),
        sa.Column("mime_type", sa.String(length=64), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("width", sa.Integer(), nullable=False),
        sa.Column("height", sa.Integer(), nullable=False),
        sa.Column("sha256_checksum", sa.String(length=64), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("retained_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("storage_key", name="uq_verification_evidence_storage_key"),
        sa.CheckConstraint("file_size_bytes > 0", name="evidence_file_size_positive"),
    )
    op.create_index("ix_verification_evidence_verif", "verification_evidence", ["verification_id"])
    op.create_index(
        "ix_verification_evidence_checksum", "verification_evidence", ["sha256_checksum"]
    )

    # 5. verification_decision_logs
    op.create_table(
        "verification_decision_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "verification_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("completion_verification_requests.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "actor_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("actor_role", sa.String(length=32), nullable=False),
        sa.Column("from_status", sa.String(length=32), nullable=False),
        sa.Column("to_status", sa.String(length=32), nullable=False),
        sa.Column("decision_reason_code", sa.String(length=80), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_verif_decision_log_verif",
        "verification_decision_logs",
        ["verification_id", "created_at"],
    )

    # 6. reviewer_assignments
    op.create_table(
        "reviewer_assignments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "verification_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("completion_verification_requests.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "reviewer_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "assigned_by_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_reviewer_assignments_reviewer_active",
        "reviewer_assignments",
        ["reviewer_user_id", "is_active"],
    )
    op.create_index(
        "ix_reviewer_assignments_verif",
        "reviewer_assignments",
        ["verification_id", "is_active"],
    )

    # 7. PostgreSQL Row-Level Security (fail-closed, non-bypass)
    uid = _rls_user_uuid_expr()
    for tbl in (
        "completion_verification_requests",
        "verification_evidence",
        "verification_decision_logs",
        "reviewer_assignments",
    ):
        op.execute(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {tbl} FORCE ROW LEVEL SECURITY")

    # completion_verification_requests policies
    op.execute(
        f"""
        CREATE POLICY verif_req_select_policy ON completion_verification_requests
        FOR SELECT USING (
            current_setting('app.rls_context', true) = 'auth_bootstrap'
            OR user_id = {uid}
            OR (assigned_reviewer_id = {uid} AND user_id != {uid})
        )
        """
    )
    op.execute(
        f"""
        CREATE POLICY verif_req_insert_policy ON completion_verification_requests
        FOR INSERT WITH CHECK (
            current_setting('app.rls_context', true) = 'auth_bootstrap'
            OR user_id = {uid}
        )
        """
    )
    op.execute(
        f"""
        CREATE POLICY verif_req_update_policy ON completion_verification_requests
        FOR UPDATE USING (
            current_setting('app.rls_context', true) = 'auth_bootstrap'
            OR user_id = {uid}
            OR (assigned_reviewer_id = {uid} AND user_id != {uid})
        ) WITH CHECK (
            current_setting('app.rls_context', true) = 'auth_bootstrap'
            OR user_id = {uid}
            OR (assigned_reviewer_id = {uid} AND user_id != {uid})
        )
        """
    )
    op.execute(
        f"""
        CREATE POLICY verif_req_delete_policy ON completion_verification_requests
        FOR DELETE USING (
            current_setting('app.rls_context', true) = 'auth_bootstrap'
            OR user_id = {uid}
        )
        """
    )

    # verification_evidence policies (strictly owner or assigned non-self reviewer; NO admin browse)
    op.execute(
        """
        CREATE POLICY verif_evidence_select_policy ON verification_evidence
        FOR SELECT USING (
            current_setting('app.rls_context', true) = 'auth_bootstrap'
            OR user_id = __UID__
            OR EXISTS (
                SELECT 1 FROM completion_verification_requests r
                WHERE r.id = verification_id
                  AND r.assigned_reviewer_id = __UID__
                  AND r.user_id != __UID__
            )
        )
        """.replace("__UID__", uid)
    )
    op.execute(
        f"""
        CREATE POLICY verif_evidence_insert_policy ON verification_evidence
        FOR INSERT WITH CHECK (
            current_setting('app.rls_context', true) = 'auth_bootstrap'
            OR user_id = {uid}
        )
        """
    )
    op.execute(
        f"""
        CREATE POLICY verif_evidence_update_policy ON verification_evidence
        FOR UPDATE USING (
            current_setting('app.rls_context', true) = 'auth_bootstrap'
            OR user_id = {uid}
        )
        """
    )
    op.execute(
        f"""
        CREATE POLICY verif_evidence_delete_policy ON verification_evidence
        FOR DELETE USING (
            current_setting('app.rls_context', true) = 'auth_bootstrap'
            OR user_id = {uid}
        )
        """
    )

    # verification_decision_logs policies
    op.execute(
        """
        CREATE POLICY verif_log_select_policy ON verification_decision_logs
        FOR SELECT USING (
            current_setting('app.rls_context', true) = 'auth_bootstrap'
            OR EXISTS (
                SELECT 1 FROM completion_verification_requests r
                WHERE r.id = verification_id
                  AND (r.user_id = __UID__ OR (r.assigned_reviewer_id = __UID__ AND r.user_id != __UID__))
            )
        )
        """.replace("__UID__", uid)
    )
    op.execute(
        f"""
        CREATE POLICY verif_log_insert_policy ON verification_decision_logs
        FOR INSERT WITH CHECK (
            current_setting('app.rls_context', true) = 'auth_bootstrap'
            OR actor_user_id = {uid}
        )
        """
    )

    # reviewer_assignments policies
    op.execute(
        f"""
        CREATE POLICY reviewer_assign_select_policy ON reviewer_assignments
        FOR SELECT USING (
            current_setting('app.rls_context', true) = 'auth_bootstrap'
            OR reviewer_user_id = {uid}
        )
        """
    )
    op.execute(
        """
        CREATE POLICY reviewer_assign_write_policy ON reviewer_assignments
        FOR ALL USING (current_setting('app.rls_context', true) = 'auth_bootstrap')
        WITH CHECK (current_setting('app.rls_context', true) = 'auth_bootstrap')
        """
    )


def downgrade() -> None:
    """Revert Day 4 Batch B schema changes."""
    for tbl in (
        "reviewer_assignments",
        "verification_decision_logs",
        "verification_evidence",
        "completion_verification_requests",
    ):
        op.drop_table(tbl)

    op.drop_constraint("verified_visit_count_nonnegative", "passport_stamps", type_="check")
    op.drop_constraint("valid_passport_stamp_status", "passport_stamps", type_="check")
    op.drop_constraint("uq_passport_stamps_user_canonical_exp", "passport_stamps", type_="unique")
    for col in (
        "reinstated_at",
        "revoked_at",
        "revocation_reason",
        "first_verified_at",
        "verified_visit_count",
        "status",
        "verification_method",
        "stamp_design_version",
        "experience_title_snapshot",
        "category_snapshot",
        "canonical_experience_id",
    ):
        op.drop_column("passport_stamps", col)
