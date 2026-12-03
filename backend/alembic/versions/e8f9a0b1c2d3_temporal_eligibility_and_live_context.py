"""Add experience_occurrences and live_context_advisories tables.

Revision ID: e8f9a0b1c2d3
Revises: d2e3f4a5b6c7
Create Date: 2026-12-04 01:12:00.000000
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "e8f9a0b1c2d3"
down_revision = "d2e3f4a5b6c7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "experience_occurrences",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "experience_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("experiences.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("title", sa.String(length=240), nullable=False),
        sa.Column("occurrence_status", sa.String(length=24), nullable=False, server_default="CONFIRMED"),
        sa.Column("start_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ritual_highlight_start", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ritual_highlight_end", sa.DateTime(timezone=True), nullable=True),
        sa.Column("operating_hours_ist", sa.String(length=120), nullable=True),
        sa.Column("auto_recurrence_enabled", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("source_urls", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("verification_metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index(
        "ix_exp_occ_exp_status_dates",
        "experience_occurrences",
        ["experience_id", "occurrence_status", "start_at", "end_at"],
    )

    op.create_table(
        "live_context_advisories",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("scope_type", sa.String(length=24), nullable=False, server_default="LOCALITY"),
        sa.Column(
            "experience_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("experiences.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("locality", sa.String(length=160), nullable=True),
        sa.Column("latitude", sa.Numeric(precision=9, scale=6), nullable=True),
        sa.Column("longitude", sa.Numeric(precision=9, scale=6), nullable=True),
        sa.Column("radius_km", sa.Float(), nullable=True),
        sa.Column("advisory_type", sa.String(length=32), nullable=False),
        sa.Column("severity", sa.String(length=16), nullable=False, server_default="MEDIUM"),
        sa.Column("outcome_hint", sa.String(length=32), nullable=False, server_default="ACCEPT_WITH_ADVISORY"),
        sa.Column("headline", sa.String(length=240), nullable=False),
        sa.Column("details", sa.Text(), nullable=False),
        sa.Column("recommended_transport", sa.String(length=120), nullable=True),
        sa.Column("affected_roads", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("effective_start_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("effective_end_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source_url", sa.String(length=500), nullable=True),
        sa.Column("source_title", sa.String(length=200), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="0.9"),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("raw_metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index(
        "ix_live_adv_scope_active_dates",
        "live_context_advisories",
        ["scope_type", "is_active", "effective_start_at", "effective_end_at"],
    )
    op.create_index("ix_live_adv_locality", "live_context_advisories", ["locality"])
    op.create_index("ix_live_adv_exp", "live_context_advisories", ["experience_id"])


def downgrade() -> None:
    op.drop_index("ix_live_adv_exp", table_name="live_context_advisories")
    op.drop_index("ix_live_adv_locality", table_name="live_context_advisories")
    op.drop_index("ix_live_adv_scope_active_dates", table_name="live_context_advisories")
    op.drop_table("live_context_advisories")
    op.drop_index("ix_exp_occ_exp_status_dates", table_name="experience_occurrences")
    op.drop_table("experience_occurrences")
