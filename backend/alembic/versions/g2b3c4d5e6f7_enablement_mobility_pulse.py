"""Add mobility_partner_services and pulse_engagement_events tables.

Revision ID: g2b3c4d5e6f7
Revises: f1a2b3c4d5e6
Create Date: 2026-12-04 01:46:00.000000
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "g2b3c4d5e6f7"
down_revision = "f1a2b3c4d5e6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "mobility_partner_services",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("partner_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("provider_name", sa.String(length=180), nullable=False),
        sa.Column("mode", sa.String(length=32), nullable=False),
        sa.Column("vehicle_type", sa.String(length=120), nullable=True),
        sa.Column("service_areas", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("passenger_capacity_min", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("passenger_capacity_max", sa.Integer(), nullable=False, server_default="4"),
        sa.Column("pricing_model", sa.String(length=24), nullable=False, server_default="ESTIMATED"),
        sa.Column("base_fare_minor", sa.BigInteger(), nullable=True),
        sa.Column("per_km_minor", sa.BigInteger(), nullable=True),
        sa.Column("operating_hours", sa.String(length=160), nullable=True),
        sa.Column("booking_url", sa.String(length=500), nullable=True),
        sa.Column("rental_conditions", sa.Text(), nullable=True),
        sa.Column("accessibility_supported", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="PENDING_REVIEW"),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_mob_svc_status", "mobility_partner_services", ["status"])
    op.create_index("ix_mob_svc_mode", "mobility_partner_services", ["mode"])

    op.create_table(
        "pulse_engagement_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("experience_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("experiences.id", ondelete="CASCADE"), nullable=False),
        sa.Column("event_type", sa.String(length=32), nullable=False),
        sa.Column("actor_hash", sa.String(length=64), nullable=False),
        sa.Column("dedup_key", sa.String(length=180), nullable=False),
        sa.Column("activity_date_ist", sa.Date(), nullable=False),
        sa.Column("transaction_date_ist", sa.Date(), nullable=False),
        sa.Column("satisfaction_score", sa.Integer(), nullable=True),
        sa.Column("is_bot_filtered", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("dedup_key", name="uq_pulse_dedup_key"),
    )
    op.create_index("ix_pulse_exp_type_date", "pulse_engagement_events", ["experience_id", "event_type", "activity_date_ist"])
    op.create_index("ix_pulse_tx_date", "pulse_engagement_events", ["experience_id", "event_type", "transaction_date_ist"])


def downgrade() -> None:
    op.drop_index("ix_pulse_tx_date", table_name="pulse_engagement_events")
    op.drop_index("ix_pulse_exp_type_date", table_name="pulse_engagement_events")
    op.drop_table("pulse_engagement_events")
    op.drop_index("ix_mob_svc_mode", table_name="mobility_partner_services")
    op.drop_index("ix_mob_svc_status", table_name="mobility_partner_services")
    op.drop_table("mobility_partner_services")
