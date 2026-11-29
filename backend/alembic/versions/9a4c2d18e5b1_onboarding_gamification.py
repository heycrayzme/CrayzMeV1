"""onboarding_gamification

Revision ID: 9a4c2d18e5b1
Revises: 3f846726cb68
Create Date: 2026-11-30 01:33:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "9a4c2d18e5b1"
down_revision: str | Sequence[str] | None = "3f846726cb68"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users", sa.Column("secondary_personality_type", sa.String(length=64), nullable=True)
    )
    op.add_column(
        "users", sa.Column("preferred_display_personality", sa.String(length=64), nullable=True)
    )
    op.add_column(
        "users", sa.Column("personality_rule_version", sa.String(length=16), nullable=True)
    )
    op.add_column(
        "users",
        sa.Column(
            "personality_result_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="{}",
        ),
    )
    op.add_column(
        "users",
        sa.Column("onboarding_last_step", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "users",
        sa.Column("onboarding_started_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "users",
        sa.Column(
            "onboarding_skipped_sections",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="[]",
        ),
    )
    op.add_column(
        "users",
        sa.Column("onboarding_state_version", sa.Integer(), nullable=False, server_default="1"),
    )

    op.add_column("user_preferences", sa.Column("travel_radius_km", sa.Integer(), nullable=True))
    op.add_column(
        "user_preferences", sa.Column("budget_scope", sa.String(length=32), nullable=True)
    )
    op.add_column(
        "user_preferences",
        sa.Column("open_to_anything", sa.Boolean(), nullable=False, server_default="false"),
    )
    op.add_column(
        "user_preferences",
        sa.Column(
            "social_preferences",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="[]",
        ),
    )
    op.add_column(
        "user_preferences",
        sa.Column(
            "adaptive_answers",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="{}",
        ),
    )
    op.create_check_constraint(
        "travel_radius_positive",
        "user_preferences",
        "travel_radius_km IS NULL OR travel_radius_km > 0",
    )

    op.execute("ALTER TABLE xp_ledger DROP CONSTRAINT IF EXISTS ck_xp_ledger_valid_xp_source_type")
    op.create_check_constraint(
        "valid_xp_source_type",
        "xp_ledger",
        "source_type IN ('ONBOARDING_COMPLETED', 'VISIT_VERIFIED', 'PASSPORT_STAMP', "
        "'ACHIEVEMENT', 'FEEDBACK', 'ADMIN_ADJUSTMENT')",
    )


def downgrade() -> None:
    op.execute("ALTER TABLE xp_ledger DROP CONSTRAINT IF EXISTS ck_xp_ledger_valid_xp_source_type")
    op.create_check_constraint(
        "valid_xp_source_type",
        "xp_ledger",
        "source_type IN ('VISIT_VERIFIED', 'PASSPORT_STAMP', "
        "'ACHIEVEMENT', 'FEEDBACK', 'ADMIN_ADJUSTMENT')",
    )
    op.execute(
        "ALTER TABLE user_preferences "
        "DROP CONSTRAINT IF EXISTS ck_user_preferences_travel_radius_positive"
    )
    op.drop_column("user_preferences", "adaptive_answers")
    op.drop_column("user_preferences", "social_preferences")
    op.drop_column("user_preferences", "open_to_anything")
    op.drop_column("user_preferences", "budget_scope")
    op.drop_column("user_preferences", "travel_radius_km")
    op.drop_column("users", "onboarding_state_version")
    op.drop_column("users", "onboarding_skipped_sections")
    op.drop_column("users", "onboarding_started_at")
    op.drop_column("users", "onboarding_last_step")
    op.drop_column("users", "personality_result_json")
    op.drop_column("users", "personality_rule_version")
    op.drop_column("users", "preferred_display_personality")
    op.drop_column("users", "secondary_personality_type")
