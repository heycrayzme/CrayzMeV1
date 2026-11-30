"""Add journey booking handoff, transport preference, and idempotency fields."""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "d2e3f4a5b6c7"
down_revision: str | None = "c2d3e4f5a6b7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "journeys", sa.Column("transport_preference", sa.String(length=32), nullable=True)
    )
    op.add_column("journeys", sa.Column("idempotency_key", sa.String(length=128), nullable=True))
    op.add_column(
        "journeys",
        sa.Column(
            "booking_status",
            sa.String(length=32),
            nullable=False,
            server_default="NOT_BOOKED",
        ),
    )
    op.add_column(
        "journeys", sa.Column("booking_link_opened_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column(
        "journeys", sa.Column("booking_confirmed_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column(
        "journeys", sa.Column("booking_provider_name", sa.String(length=200), nullable=True)
    )
    op.add_column("journeys", sa.Column("booking_reference", sa.String(length=120), nullable=True))
    op.add_column("journeys", sa.Column("booking_amount_minor", sa.Integer(), nullable=True))
    op.add_column("journeys", sa.Column("booking_participant_count", sa.Integer(), nullable=True))
    op.add_column("journeys", sa.Column("booking_notes", sa.Text(), nullable=True))
    op.add_column(
        "journeys", sa.Column("booking_cancelled_at", sa.DateTime(timezone=True), nullable=True)
    )

    op.create_check_constraint(
        "valid_journey_booking_status",
        "journeys",
        "booking_status IN ('NOT_APPLICABLE', 'NOT_BOOKED', 'BOOKING_LINK_OPENED', "
        "'USER_CONFIRMED', 'PROVIDER_CONFIRMED', 'CANCELLED')",
    )
    op.create_unique_constraint(
        "uq_journeys_user_idempotency",
        "journeys",
        ["user_id", "idempotency_key"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_journeys_user_idempotency", "journeys", type_="unique")
    op.drop_constraint("valid_journey_booking_status", "journeys", type_="check")
    for col in (
        "booking_cancelled_at",
        "booking_notes",
        "booking_participant_count",
        "booking_amount_minor",
        "booking_reference",
        "booking_provider_name",
        "booking_confirmed_at",
        "booking_link_opened_at",
        "booking_status",
        "idempotency_key",
        "transport_preference",
    ):
        op.drop_column("journeys", col)
