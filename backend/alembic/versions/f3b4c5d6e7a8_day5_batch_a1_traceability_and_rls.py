"""Day 5 Batch A.1: P0 RLS on recommendations/analytics/audit, retention, and traceability.

Revision ID: f3b4c5d6e7a8
Revises: e2a3b4c5d6f7
Create Date: 2026-11-30 11:40:00.000000
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "f3b4c5d6e7a8"
down_revision = "e2a3b4c5d6f7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. discovery_requests traceability columns
    op.add_column(
        "discovery_requests",
        sa.Column("parent_discovery_request_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        "discovery_requests",
        sa.Column("correlation_id", sa.String(length=120), nullable=True),
    )
    op.add_column(
        "discovery_requests",
        sa.Column(
            "source_channel",
            sa.String(length=32),
            nullable=False,
            server_default="EXPLORE",
        ),
    )
    op.create_foreign_key(
        "fk_discovery_requests_parent_id",
        "discovery_requests",
        "discovery_requests",
        ["parent_discovery_request_id"],
        ["id"],
        ondelete="SET NULL",
    )

    # 2. recommendations display tracking & model version
    op.add_column(
        "recommendations",
        sa.Column("similarity_model_version", sa.String(length=32), nullable=True),
    )
    op.add_column(
        "recommendations",
        sa.Column("was_displayed", sa.Boolean(), nullable=False, server_default="false"),
    )
    op.add_column(
        "recommendations",
        sa.Column("displayed_at", sa.DateTime(timezone=True), nullable=True),
    )

    # 3. discovery_conversations & discovery_messages retention
    op.add_column(
        "discovery_conversations",
        sa.Column("retained_until", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "discovery_conversations",
        sa.Column("is_archived", sa.Boolean(), nullable=False, server_default="false"),
    )
    op.add_column(
        "discovery_messages",
        sa.Column("correlation_id", sa.String(length=120), nullable=True),
    )
    op.add_column(
        "discovery_messages",
        sa.Column("retained_until", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "discovery_messages",
        sa.Column("is_expired", sa.Boolean(), nullable=False, server_default="false"),
    )
    op.create_index(
        "ix_discovery_messages_retained_until",
        "discovery_messages",
        ["retained_until"],
    )
    # Backfill retained_until for existing messages/conversations (90 days auth, 7 days guest)
    op.execute(
        """
        UPDATE discovery_conversations
        SET retained_until = created_at + CASE
            WHEN user_id IS NOT NULL THEN INTERVAL '90 days'
            ELSE INTERVAL '7 days'
        END
        WHERE retained_until IS NULL
        """
    )
    op.execute(
        """
        UPDATE discovery_messages
        SET retained_until = created_at + CASE
            WHEN user_id IS NOT NULL THEN INTERVAL '90 days'
            ELSE INTERVAL '7 days'
        END
        WHERE retained_until IS NULL
        """
    )

    # 4. discovery_analytics_events traceability & updated check constraint
    op.add_column(
        "discovery_analytics_events",
        sa.Column("recommendation_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        "discovery_analytics_events",
        sa.Column(
            "schema_version",
            sa.String(length=24),
            nullable=False,
            server_default="evt-v1.0.0",
        ),
    )
    op.add_column(
        "discovery_analytics_events",
        sa.Column("correlation_id", sa.String(length=120), nullable=True),
    )
    op.add_column(
        "discovery_analytics_events",
        sa.Column("dedup_key", sa.String(length=180), nullable=True),
    )
    op.create_foreign_key(
        "fk_discovery_analytics_recommendation_id",
        "discovery_analytics_events",
        "recommendations",
        ["recommendation_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "ix_discovery_analytics_dedup",
        "discovery_analytics_events",
        ["event_type", "dedup_key"],
    )
    op.drop_constraint("valid_discovery_event_type", "discovery_analytics_events", type_="check")
    op.create_check_constraint(
        "valid_discovery_event_type",
        "discovery_analytics_events",
        "event_type IN ('DISCOVERY_REQUESTED', 'DISCOVERY_REFINED', "
        "'RECOMMENDATION_GENERATED', 'RECOMMENDATION_DISPLAYED', 'RECOMMENDATION_VIEWED', "
        "'EXPERIENCE_DETAIL_OPENED', 'EXTERNAL_PROVIDER_LINK_OPENED', "
        "'NO_MATCHING_EXPERIENCE', 'INSUFFICIENT_RECOMMENDATIONS', "
        "'CONSTRAINT_CLARIFICATION_REQUESTED', 'ALTERNATIVE_OFFERED', 'ALTERNATIVE_ACCEPTED', "
        "'RECOMMENDATION_SELECTED', 'RECOMMENDATION_DISMISSED', "
        "'EXPERIENCE_SAVED', 'EXPERIENCE_UNSAVED', 'EXPERIENCE_PLANNED', "
        "'EXPERIENCE_RESCHEDULED', 'EXPERIENCE_STARTED', 'EXPERIENCE_COMPLETED', "
        "'EXPERIENCE_CANCELLED', 'RETROSPECTIVE_VISIT_RECORDED', 'VISIT_CORRECTED', "
        "'FEEDBACK_SUBMITTED', 'FEEDBACK_UPDATED', 'NEXT_RECOMMENDATION_REQUESTED', "
        "'VERIFICATION_STARTED', 'VERIFICATION_SUBMITTED', 'VERIFICATION_APPROVED', "
        "'VERIFICATION_REJECTED', 'VERIFICATION_WITHDRAWN', 'VERIFICATION_REVOKED', "
        "'PASSPORT_STAMP_EARNED', 'PASSPORT_STAMP_REVOKED', 'PASSPORT_STAMP_REINSTATED', "
        "'REPEAT_VISIT_VERIFIED', 'PASSPORT_VIEWED', 'PREFERENCE_CHANGED', "
        "'INTEREST_CONFIRMED', 'INTEREST_EXCLUDED', 'PERSONALIZATION_DISABLED', "
        "'PERSONALIZATION_RESET', 'XP_REWARD_ISSUED', 'XP_REWARD_REVERSED', 'LEVEL_REACHED', "
        "'ACHIEVEMENT_EARNED', 'ACHIEVEMENT_REVOKED', 'PROGRESSION_VIEWED', "
        "'GAMIFICATION_DISPLAY_DISABLED')",
    )

    # 5. user_experience_signals recommendation_id & updated constraint
    op.add_column(
        "user_experience_signals",
        sa.Column("recommendation_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        "fk_user_exp_signals_recommendation_id",
        "user_experience_signals",
        "recommendations",
        ["recommendation_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.drop_constraint("valid_experience_signal_type", "user_experience_signals", type_="check")
    op.create_check_constraint(
        "valid_experience_signal_type",
        "user_experience_signals",
        "signal_type IN ('VIEWED', 'DISMISSED', 'SAVED_FOR_LATER', 'COMPLETED', "
        "'EXPERIENCE_VIEWED', 'EXPERIENCE_SAVED', 'EXPERIENCE_UNSAVED', "
        "'EXPERIENCE_PLANNED', 'EXPERIENCE_RESCHEDULED', 'EXPERIENCE_STARTED', "
        "'EXPERIENCE_COMPLETED', 'EXPERIENCE_COMPLETION_VERIFIED', 'EXPERIENCE_CANCELLED', "
        "'FEEDBACK_SUBMITTED', 'FEEDBACK_UPDATED', 'EXPERIENCE_REPEATED', 'VISIT_CORRECTED', "
        "'EXPLICIT_INTEREST_CONFIRMED', 'EXPLICIT_INTEREST_REMOVED', "
        "'PREFERENCE_CHANGED', 'PERSONALIZATION_DISABLED', 'PERSONALIZATION_RESET')",
    )

    # 6. journeys & experience_visits traceability + journey_transition_logs
    op.add_column(
        "journeys",
        sa.Column("source_context", sa.String(length=32), nullable=False, server_default="EXPLORE"),
    )
    op.add_column(
        "journeys",
        sa.Column("correlation_id", sa.String(length=120), nullable=True),
    )
    op.add_column(
        "journeys",
        sa.Column("is_archived", sa.Boolean(), nullable=False, server_default="false"),
    )
    op.add_column(
        "journeys",
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "experience_visits",
        sa.Column("correlation_id", sa.String(length=120), nullable=True),
    )

    op.create_table(
        "journey_transition_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("journey_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("from_status", sa.String(length=24), nullable=True),
        sa.Column("to_status", sa.String(length=24), nullable=False),
        sa.Column("planned_for_snapshot", sa.DateTime(timezone=True), nullable=True),
        sa.Column("planned_time_snapshot", sa.String(length=32), nullable=True),
        sa.Column("reason", sa.String(length=300), nullable=True),
        sa.Column("correlation_id", sa.String(length=120), nullable=True),
        sa.ForeignKeyConstraint(["journey_id"], ["journeys.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_journey_transition_logs_journey",
        "journey_transition_logs",
        ["journey_id", "created_at"],
    )
    op.create_index(
        "ix_journey_transition_logs_user",
        "journey_transition_logs",
        ["user_id", "created_at"],
    )

    # 7. P0 RLS remediation on recommendations, discovery_analytics_events, audit_events,
    # and journey_transition_logs
    op.execute("ALTER TABLE journey_transition_logs ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE journey_transition_logs FORCE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY journey_transition_logs_owner_isolation ON journey_transition_logs
        USING (
            current_setting('app.rls_context', true) = 'auth_bootstrap'
            OR user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid
        )
        WITH CHECK (
            current_setting('app.rls_context', true) = 'auth_bootstrap'
            OR user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid
        )
        """
    )

    op.execute("ALTER TABLE recommendations ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE recommendations FORCE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY recommendations_owner_or_session_isolation ON recommendations
        USING (
            current_setting('app.rls_context', true) = 'auth_bootstrap'
            OR EXISTS (
                SELECT 1 FROM discovery_requests dr
                WHERE dr.id = recommendations.discovery_request_id
                AND (
                    (dr.user_id IS NOT NULL AND dr.user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid)
                    OR (dr.session_key IS NOT NULL AND dr.session_key = NULLIF(current_setting('app.current_session_key', true), ''))
                )
            )
        )
        WITH CHECK (
            current_setting('app.rls_context', true) = 'auth_bootstrap'
            OR EXISTS (
                SELECT 1 FROM discovery_requests dr
                WHERE dr.id = recommendations.discovery_request_id
                AND (
                    (dr.user_id IS NOT NULL AND dr.user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid)
                    OR (dr.session_key IS NOT NULL AND dr.session_key = NULLIF(current_setting('app.current_session_key', true), ''))
                )
            )
        )
        """
    )

    op.execute("ALTER TABLE discovery_analytics_events ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE discovery_analytics_events FORCE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY analytics_select_owner_or_bootstrap ON discovery_analytics_events
        FOR SELECT USING (
            current_setting('app.rls_context', true) = 'auth_bootstrap'
            OR (user_id IS NOT NULL AND user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid)
            OR (session_key IS NOT NULL AND session_key = NULLIF(current_setting('app.current_session_key', true), ''))
        )
        """
    )
    op.execute(
        """
        CREATE POLICY analytics_insert_controlled ON discovery_analytics_events
        FOR INSERT WITH CHECK (
            current_setting('app.rls_context', true) = 'auth_bootstrap'
            OR (user_id IS NOT NULL AND user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid)
            OR (session_key IS NOT NULL AND session_key = NULLIF(current_setting('app.current_session_key', true), ''))
            OR (user_id IS NULL AND COALESCE(current_setting('app.current_user_id', true), '') = '')
        )
        """
    )
    op.execute(
        """
        CREATE POLICY analytics_update_bootstrap_only ON discovery_analytics_events
        FOR UPDATE USING (current_setting('app.rls_context', true) = 'auth_bootstrap')
        WITH CHECK (current_setting('app.rls_context', true) = 'auth_bootstrap')
        """
    )
    op.execute(
        """
        CREATE POLICY analytics_delete_bootstrap_only ON discovery_analytics_events
        FOR DELETE USING (current_setting('app.rls_context', true) = 'auth_bootstrap')
        """
    )

    op.execute("ALTER TABLE audit_events ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE audit_events FORCE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY audit_select_bootstrap_only ON audit_events
        FOR SELECT USING (current_setting('app.rls_context', true) = 'auth_bootstrap')
        """
    )
    op.execute(
        """
        CREATE POLICY audit_insert_controlled ON audit_events
        FOR INSERT WITH CHECK (
            current_setting('app.rls_context', true) = 'auth_bootstrap'
            OR actor_user_id IS NULL
            OR actor_user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid
        )
        """
    )
    op.execute(
        """
        CREATE POLICY audit_update_denied ON audit_events
        FOR UPDATE USING (false) WITH CHECK (false)
        """
    )
    op.execute(
        """
        CREATE POLICY audit_delete_denied ON audit_events
        FOR DELETE USING (false)
        """
    )


def downgrade() -> None:
    for tbl, pol in (
        ("audit_events", "audit_delete_denied"),
        ("audit_events", "audit_update_denied"),
        ("audit_events", "audit_insert_controlled"),
        ("audit_events", "audit_select_bootstrap_only"),
        ("discovery_analytics_events", "analytics_delete_bootstrap_only"),
        ("discovery_analytics_events", "analytics_update_bootstrap_only"),
        ("discovery_analytics_events", "analytics_insert_controlled"),
        ("discovery_analytics_events", "analytics_select_owner_or_bootstrap"),
        ("recommendations", "recommendations_owner_or_session_isolation"),
        ("journey_transition_logs", "journey_transition_logs_owner_isolation"),
    ):
        op.execute(f"DROP POLICY IF EXISTS {pol} ON {tbl}")
    op.execute("ALTER TABLE audit_events DISABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE discovery_analytics_events DISABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE recommendations DISABLE ROW LEVEL SECURITY")
    op.drop_table("journey_transition_logs")
    op.drop_column("experience_visits", "correlation_id")
    op.drop_column("journeys", "archived_at")
    op.drop_column("journeys", "is_archived")
    op.drop_column("journeys", "correlation_id")
    op.drop_column("journeys", "source_context")
    op.drop_constraint(
        "fk_user_exp_signals_recommendation_id", "user_experience_signals", type_="foreignkey"
    )
    op.drop_column("user_experience_signals", "recommendation_id")
    op.drop_index("ix_discovery_analytics_dedup", table_name="discovery_analytics_events")
    op.drop_constraint(
        "fk_discovery_analytics_recommendation_id", "discovery_analytics_events", type_="foreignkey"
    )
    op.drop_column("discovery_analytics_events", "dedup_key")
    op.drop_column("discovery_analytics_events", "correlation_id")
    op.drop_column("discovery_analytics_events", "schema_version")
    op.drop_column("discovery_analytics_events", "recommendation_id")
    op.drop_index("ix_discovery_messages_retained_until", table_name="discovery_messages")
    op.drop_column("discovery_messages", "is_expired")
    op.drop_column("discovery_messages", "retained_until")
    op.drop_column("discovery_messages", "correlation_id")
    op.drop_column("discovery_conversations", "is_archived")
    op.drop_column("discovery_conversations", "retained_until")
    op.drop_column("recommendations", "displayed_at")
    op.drop_column("recommendations", "was_displayed")
    op.drop_column("recommendations", "similarity_model_version")
    op.drop_constraint("fk_discovery_requests_parent_id", "discovery_requests", type_="foreignkey")
    op.drop_column("discovery_requests", "source_channel")
    op.drop_column("discovery_requests", "correlation_id")
    op.drop_column("discovery_requests", "parent_discovery_request_id")
