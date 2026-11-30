"""Add development-only catalogue approval fields and update publication constraint."""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "c2d3e4f5a6b7"
down_revision: str | None = "b1c2d3e4f5a6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "experiences",
        sa.Column(
            "is_dev_approved",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )
    op.add_column(
        "experiences",
        sa.Column("dev_approved_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "experiences",
        sa.Column("dev_approval_reason", sa.String(length=240), nullable=True),
    )

    op.drop_constraint("published_requires_verification", "experiences", type_="check")
    op.create_check_constraint(
        "published_requires_verification",
        "experiences",
        "publication_status != 'PUBLISHED' OR "
        "(((verification_status = 'VERIFIED' AND last_verified_at IS NOT NULL) "
        "OR (is_dev_approved IS TRUE AND dev_approved_at IS NOT NULL)) "
        "AND estimated_duration_minutes IS NOT NULL AND estimated_duration_minutes > 0 "
        "AND risk_level != 'RESTRICTED' AND is_suspended IS FALSE)",
    )


def downgrade() -> None:
    op.drop_constraint("published_requires_verification", "experiences", type_="check")
    op.create_check_constraint(
        "published_requires_verification",
        "experiences",
        "publication_status != 'PUBLISHED' OR "
        "(verification_status = 'VERIFIED' AND last_verified_at IS NOT NULL "
        "AND estimated_duration_minutes IS NOT NULL AND estimated_duration_minutes > 0 "
        "AND risk_level != 'RESTRICTED' AND is_suspended IS FALSE)",
    )
    op.drop_column("experiences", "dev_approval_reason")
    op.drop_column("experiences", "dev_approved_at")
    op.drop_column("experiences", "is_dev_approved")
