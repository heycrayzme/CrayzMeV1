"""Extend XP ledger, achievements, user preferences, and add reward_entitlements with RLS.

Revision ID: e2a3b4c5d6f7
Revises: d1f2e3a4b5c6
Create Date: 2026-11-30 10:30:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "e2a3b4c5d6f7"
down_revision: str | None = "d1f2e3a4b5c6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _rls_user_uuid_expr() -> str:
    return "NULLIF(current_setting('app.current_user_id', true), '')::uuid"


def upgrade() -> None:
    """Extend Day 5 Batch A gamification schema while preserving existing rewards and RLS."""
    # 1. Update discovery_analytics_events check constraint
    op.execute(
        "ALTER TABLE discovery_analytics_events "
        "DROP CONSTRAINT IF EXISTS ck_discovery_analytics_events_valid_discovery_event_type"
    )
    op.execute(
        "ALTER TABLE discovery_analytics_events DROP CONSTRAINT IF EXISTS valid_discovery_event_type"
    )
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
        "'REPEAT_VISIT_VERIFIED', 'PASSPORT_VIEWED', 'XP_REWARD_ISSUED', "
        "'XP_REWARD_REVERSED', 'LEVEL_REACHED', 'ACHIEVEMENT_EARNED', "
        "'ACHIEVEMENT_REVOKED', 'PROGRESSION_VIEWED', 'GAMIFICATION_DISPLAY_DISABLED')",
    )

    # 2. Extend xp_ledger
    op.execute("SELECT set_config('app.rls_context', 'auth_bootstrap', true)")
    op.execute(
        "ALTER TABLE xp_ledger DROP CONSTRAINT IF EXISTS ck_xp_ledger_ck_xp_ledger_valid_xp_source_type"
    )
    op.execute("ALTER TABLE xp_ledger DROP CONSTRAINT IF EXISTS ck_xp_ledger_valid_xp_source_type")
    op.execute("ALTER TABLE xp_ledger DROP CONSTRAINT IF EXISTS valid_xp_source_type")
    op.create_check_constraint(
        "valid_xp_source_type",
        "xp_ledger",
        "source_type IN ('ONBOARDING_COMPLETED', 'PROFILE_COMPLETED', "
        "'UNIQUE_EXPERIENCE_EXPLORED', 'EXPERIENCE_FIRST_SAVED', "
        "'EXPERIENCE_FIRST_PLANNED', 'ELIGIBLE_FEEDBACK_SUBMITTED', "
        "'UNIQUE_PASSPORT_STAMP_EARNED', 'FIRST_VERIFIED_CATEGORY', "
        "'VERIFIED_WILDCARD_COMPLETION', 'XP_REVERSAL', 'XP_REINSTATEMENT', "
        "'VISIT_VERIFIED', 'PASSPORT_STAMP', 'ACHIEVEMENT', 'FEEDBACK', 'ADMIN_ADJUSTMENT')",
    )
    op.add_column(
        "xp_ledger",
        sa.Column(
            "canonical_experience_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("experiences.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.add_column("xp_ledger", sa.Column("entitlement_key", sa.String(length=160), nullable=True))
    op.add_column(
        "xp_ledger",
        sa.Column(
            "reward_policy_version",
            sa.String(length=24),
            nullable=False,
            server_default="xp-v1.0.0",
        ),
    )
    op.add_column("xp_ledger", sa.Column("reason_code", sa.String(length=80), nullable=True))
    op.add_column(
        "xp_ledger",
        sa.Column(
            "original_ledger_entry_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("xp_ledger.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.add_column(
        "xp_ledger",
        sa.Column(
            "effective_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.execute("UPDATE xp_ledger SET effective_at = created_at")
    op.create_index("ix_xp_ledger_user_entitlement", "xp_ledger", ["user_id", "entitlement_key"])

    # 3. Create reward_entitlements
    op.create_table(
        "reward_entitlements",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("entitlement_key", sa.String(length=160), nullable=False),
        sa.Column("source_type", sa.String(length=64), nullable=False),
        sa.Column(
            "canonical_experience_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("experiences.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="ACTIVE"),
        sa.Column("current_xp", sa.Integer(), nullable=False),
        sa.Column(
            "original_ledger_entry_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("xp_ledger.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "policy_version",
            sa.String(length=24),
            nullable=False,
            server_default="xp-v1.0.0",
        ),
        sa.Column("local_date", sa.String(length=10), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "entitlement_key", name="uq_reward_entitlements_user_key"),
        sa.CheckConstraint("status IN ('ACTIVE', 'REVERSED')", name="valid_entitlement_status"),
        sa.CheckConstraint("current_xp >= 0", name="entitlement_xp_nonnegative"),
    )
    op.create_index(
        "ix_reward_entitlements_user_daily",
        "reward_entitlements",
        ["user_id", "source_type", "local_date"],
    )

    uid = _rls_user_uuid_expr()
    op.execute("ALTER TABLE reward_entitlements ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE reward_entitlements FORCE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY reward_entitlements_policy ON reward_entitlements
        FOR ALL USING (
            current_setting('app.rls_context', true) = 'auth_bootstrap'
            OR user_id = __UID__
        ) WITH CHECK (
            current_setting('app.rls_context', true) = 'auth_bootstrap'
            OR user_id = __UID__
        )
        """.replace("__UID__", uid)
    )

    # Backfill existing onboarding XP entitlements cleanly
    op.execute(
        """
        UPDATE xp_ledger SET entitlement_key = idempotency_key
        WHERE entitlement_key IS NULL AND idempotency_key = 'onboarding:first_completion'
        """
    )
    op.execute(
        """
        INSERT INTO reward_entitlements (
            id, user_id, entitlement_key, source_type, status, current_xp,
            original_ledger_entry_id, policy_version, created_at, updated_at
        )
        SELECT
            id, user_id, idempotency_key, source_type, 'ACTIVE', xp_delta,
            id, 'xp-v1.0.0', created_at, created_at
        FROM xp_ledger
        WHERE idempotency_key = 'onboarding:first_completion'
        ON CONFLICT (user_id, entitlement_key) DO NOTHING
        """
    )

    # 4. Extend achievements & user_achievements
    op.add_column("achievements", sa.Column("icon_key", sa.String(length=64), nullable=True))
    op.add_column(
        "achievements",
        sa.Column(
            "achievement_category",
            sa.String(length=48),
            nullable=False,
            server_default="MILESTONE",
        ),
    )
    op.add_column(
        "achievements",
        sa.Column(
            "rule_version",
            sa.String(length=24),
            nullable=False,
            server_default="ach-v1.0.0",
        ),
    )
    op.add_column(
        "achievements",
        sa.Column(
            "qualification_rule_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="{}",
        ),
    )

    op.add_column(
        "user_achievements",
        sa.Column("status", sa.String(length=24), nullable=False, server_default="ACTIVE"),
    )
    op.add_column(
        "user_achievements",
        sa.Column("qualification_source", sa.String(length=80), nullable=True),
    )
    op.add_column(
        "user_achievements",
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "user_achievements",
        sa.Column("revocation_reason", sa.String(length=300), nullable=True),
    )
    op.add_column(
        "user_achievements",
        sa.Column("reinstated_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_check_constraint(
        "valid_user_achievement_status",
        "user_achievements",
        "status IN ('ACTIVE', 'REVOKED')",
    )

    # 5. Extend user_preferences for healthy gamification controls
    op.add_column(
        "user_preferences",
        sa.Column("hide_xp_display", sa.Boolean(), nullable=False, server_default="false"),
    )
    op.add_column(
        "user_preferences",
        sa.Column(
            "hide_achievement_progress", sa.Boolean(), nullable=False, server_default="false"
        ),
    )
    op.add_column(
        "user_preferences",
        sa.Column(
            "disable_celebratory_animations",
            sa.Boolean(),
            nullable=False,
            server_default="false",
        ),
    )
    op.add_column(
        "user_preferences",
        sa.Column(
            "disable_achievement_notifications",
            sa.Boolean(),
            nullable=False,
            server_default="false",
        ),
    )


def downgrade() -> None:
    """Revert Day 5 Batch A schema changes."""
    for col in (
        "disable_achievement_notifications",
        "disable_celebratory_animations",
        "hide_achievement_progress",
        "hide_xp_display",
    ):
        op.drop_column("user_preferences", col)

    op.drop_constraint("valid_user_achievement_status", "user_achievements", type_="check")
    for col in (
        "reinstated_at",
        "revocation_reason",
        "revoked_at",
        "qualification_source",
        "status",
    ):
        op.drop_column("user_achievements", col)

    for col in ("qualification_rule_json", "rule_version", "achievement_category", "icon_key"):
        op.drop_column("achievements", col)

    op.drop_table("reward_entitlements")
    op.drop_index("ix_xp_ledger_user_entitlement", table_name="xp_ledger")
    for col in (
        "effective_at",
        "original_ledger_entry_id",
        "reason_code",
        "reward_policy_version",
        "entitlement_key",
        "canonical_experience_id",
    ):
        op.drop_column("xp_ledger", col)
