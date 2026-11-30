"""Extend journeys, visits, feedback, signals, affinities, and preferences for Day 4 Batch A.

Revision ID: c9d1e3a4b5f2
Revises: b8e4f912c301
Create Date: 2026-11-30 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "c9d1e3a4b5f2"
down_revision: str | None = "b8e4f912c301"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Extend Day 4 Batch A personal journey and learning columns while preserving RLS."""
    # 1. journeys
    op.drop_constraint("valid_journey_status", "journeys", type_="check")
    op.create_check_constraint(
        "valid_journey_status",
        "journeys",
        "status IN ('SAVED', 'SELECTED', 'PLANNED', 'GOING', 'COMPLETED', 'CANCELLED')",
    )
    op.add_column(
        "journeys",
        sa.Column(
            "recommendation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("recommendations.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.add_column(
        "journeys", sa.Column("recommendation_bucket", sa.String(length=24), nullable=True)
    )
    op.add_column("journeys", sa.Column("planned_time", sa.String(length=32), nullable=True))
    op.add_column("journeys", sa.Column("companion_mode", sa.String(length=32), nullable=True))
    op.add_column("journeys", sa.Column("participant_count", sa.Integer(), nullable=True))
    op.add_column(
        "journeys", sa.Column("reminder_preference", sa.String(length=32), nullable=True)
    )
    op.add_column(
        "journeys", sa.Column("experience_title_snapshot", sa.String(length=255), nullable=True)
    )
    op.add_column(
        "journeys", sa.Column("started_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.create_index("ix_journeys_planned_for", "journeys", ["user_id", "planned_for"])

    # 2. experience_visits
    op.drop_constraint("valid_completion_verification_status", "experience_visits", type_="check")
    op.create_check_constraint(
        "valid_completion_verification_status",
        "experience_visits",
        "completion_verification_status IN ('NOT_SUBMITTED', 'PENDING', 'VERIFIED', 'REJECTED')",
    )
    op.add_column(
        "experience_visits",
        sa.Column(
            "recommendation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("recommendations.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.add_column(
        "experience_visits",
        sa.Column(
            "completion_source",
            sa.String(length=32),
            nullable=False,
            server_default="USER_CONFIRMED",
        ),
    )
    op.add_column(
        "experience_visits",
        sa.Column("is_retrospective", sa.Boolean(), nullable=False, server_default="false"),
    )
    op.add_column(
        "experience_visits", sa.Column("actual_duration_minutes", sa.Integer(), nullable=True)
    )
    op.add_column(
        "experience_visits", sa.Column("actual_cost_minor", sa.Integer(), nullable=True)
    )
    op.add_column(
        "experience_visits", sa.Column("companion_mode", sa.String(length=32), nullable=True)
    )
    op.add_column(
        "experience_visits", sa.Column("idempotency_key", sa.String(length=128), nullable=True)
    )
    op.add_column(
        "experience_visits",
        sa.Column("is_corrected", sa.Boolean(), nullable=False, server_default="false"),
    )
    op.add_column(
        "experience_visits", sa.Column("correction_reason", sa.String(length=300), nullable=True)
    )
    op.create_unique_constraint(
        "uq_experience_visits_user_idempotency",
        "experience_visits",
        ["user_id", "idempotency_key"],
    )
    op.create_index(
        "ix_experience_visits_visited_at", "experience_visits", ["user_id", "visited_at"]
    )

    # 3. feedback
    op.add_column(
        "feedback", sa.Column("would_repeat_choice", sa.String(length=16), nullable=True)
    )
    op.add_column(
        "feedback",
        sa.Column(
            "positive_characteristics",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="[]",
        ),
    )
    op.add_column(
        "feedback",
        sa.Column(
            "negative_characteristics",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="[]",
        ),
    )
    op.add_column(
        "feedback", sa.Column("dissatisfaction_reason", sa.String(length=64), nullable=True)
    )
    op.add_column(
        "feedback", sa.Column("skipped", sa.Boolean(), nullable=False, server_default="false")
    )
    op.create_unique_constraint("uq_feedback_user_visit", "feedback", ["user_id", "visit_id"])

    # 4. discovery_analytics_events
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
        "'NEXT_RECOMMENDATION_REQUESTED', 'ALTERNATIVE_ACCEPTED')",
    )

    # 5. user_interest_affinities & user_experience_signals
    op.drop_constraint("valid_affinity_source", "user_interest_affinities", type_="check")
    op.create_check_constraint(
        "valid_affinity_source",
        "user_interest_affinities",
        "source IN ('ONBOARDING', 'COMPLETION', 'EXPLICIT', 'BEHAVIOURAL', 'FEEDBACK')",
    )
    op.add_column(
        "user_interest_affinities",
        sa.Column("excluded_by_user", sa.Boolean(), nullable=False, server_default="false"),
    )
    op.add_column(
        "user_interest_affinities",
        sa.Column("last_signal_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.drop_constraint("valid_experience_signal_type", "user_experience_signals", type_="check")
    op.alter_column(
        "user_experience_signals",
        "signal_type",
        existing_type=sa.String(length=24),
        type_=sa.String(length=36),
        existing_nullable=False,
    )
    op.create_check_constraint(
        "valid_experience_signal_type",
        "user_experience_signals",
        "signal_type IN ('VIEWED', 'DISMISSED', 'SAVED_FOR_LATER', 'COMPLETED', "
        "'EXPERIENCE_VIEWED', 'EXPERIENCE_SAVED', 'EXPERIENCE_UNSAVED', "
        "'EXPERIENCE_PLANNED', 'EXPERIENCE_STARTED', 'EXPERIENCE_COMPLETED', "
        "'EXPERIENCE_CANCELLED', 'FEEDBACK_SUBMITTED', 'FEEDBACK_UPDATED', "
        "'EXPERIENCE_REPEATED', 'EXPLICIT_INTEREST_CONFIRMED', "
        "'EXPLICIT_INTEREST_REMOVED')",
    )
    op.add_column(
        "user_experience_signals",
        sa.Column(
            "visit_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("experience_visits.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.add_column(
        "user_experience_signals",
        sa.Column(
            "signal_source",
            sa.String(length=32),
            nullable=False,
            server_default="USER_ACTION",
        ),
    )
    op.add_column(
        "user_experience_signals",
        sa.Column("dedup_key", sa.String(length=160), nullable=True),
    )
    op.add_column(
        "user_experience_signals",
        sa.Column(
            "rule_version",
            sa.String(length=24),
            nullable=False,
            server_default="pi-v1.0.0",
        ),
    )
    op.add_column(
        "user_experience_signals",
        sa.Column("is_active_for_learning", sa.Boolean(), nullable=False, server_default="true"),
    )
    op.create_unique_constraint(
        "uq_user_exp_signals_user_dedup", "user_experience_signals", ["user_id", "dedup_key"]
    )

    # 6. user_preferences
    op.add_column(
        "user_preferences",
        sa.Column(
            "behavior_personalization_enabled",
            sa.Boolean(),
            nullable=False,
            server_default="true",
        ),
    )
    op.add_column(
        "user_preferences",
        sa.Column("personalization_reset_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "user_preferences",
        sa.Column(
            "excluded_activities",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="[]",
        ),
    )


def downgrade() -> None:
    """Revert Day 4 Batch A schema extensions."""
    op.drop_column("user_preferences", "excluded_activities")
    op.drop_column("user_preferences", "personalization_reset_at")
    op.drop_column("user_preferences", "behavior_personalization_enabled")
    op.drop_constraint("uq_user_exp_signals_user_dedup", "user_experience_signals", type_="unique")
    op.drop_column("user_experience_signals", "is_active_for_learning")
    op.drop_column("user_experience_signals", "rule_version")
    op.drop_column("user_experience_signals", "dedup_key")
    op.drop_column("user_experience_signals", "signal_source")
    op.drop_column("user_experience_signals", "visit_id")
    op.drop_column("user_interest_affinities", "last_signal_at")
    op.drop_column("user_interest_affinities", "excluded_by_user")
    op.drop_constraint("uq_feedback_user_visit", "feedback", type_="unique")
    op.drop_column("feedback", "skipped")
    op.drop_column("feedback", "dissatisfaction_reason")
    op.drop_column("feedback", "negative_characteristics")
    op.drop_column("feedback", "positive_characteristics")
    op.drop_column("feedback", "would_repeat_choice")
    op.drop_index("ix_experience_visits_visited_at", table_name="experience_visits")
    op.drop_constraint("uq_experience_visits_user_idempotency", "experience_visits", type_="unique")
    op.drop_column("experience_visits", "correction_reason")
    op.drop_column("experience_visits", "is_corrected")
    op.drop_column("experience_visits", "idempotency_key")
    op.drop_column("experience_visits", "companion_mode")
    op.drop_column("experience_visits", "actual_cost_minor")
    op.drop_column("experience_visits", "actual_duration_minutes")
    op.drop_column("experience_visits", "is_retrospective")
    op.drop_column("experience_visits", "completion_source")
    op.drop_column("experience_visits", "recommendation_id")
    op.drop_index("ix_journeys_planned_for", table_name="journeys")
    op.drop_column("journeys", "started_at")
    op.drop_column("journeys", "experience_title_snapshot")
    op.drop_column("journeys", "reminder_preference")
    op.drop_column("journeys", "participant_count")
    op.drop_column("journeys", "companion_mode")
    op.drop_column("journeys", "planned_time")
    op.drop_column("journeys", "recommendation_bucket")
    op.drop_column("journeys", "recommendation_id")
