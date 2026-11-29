"""Extend experience_media with attribution, dimensions, status, and storage metadata.

Revision ID: b8e4f912c301
Revises: fa3c4281afc5
Create Date: 2026-11-30 03:50:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b8e4f912c301"
down_revision: str | None = "fa3c4281afc5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add extended media metadata columns while preserving existing records."""
    op.add_column("experience_media", sa.Column("caption", sa.String(length=300), nullable=True))
    op.add_column(
        "experience_media", sa.Column("creator_name", sa.String(length=200), nullable=True)
    )
    op.add_column("experience_media", sa.Column("source_url", sa.String(length=500), nullable=True))
    op.add_column("experience_media", sa.Column("width", sa.Integer(), nullable=True))
    op.add_column("experience_media", sa.Column("height", sa.Integer(), nullable=True))
    op.add_column(
        "experience_media",
        sa.Column(
            "publication_status",
            sa.String(length=32),
            nullable=False,
            server_default="PUBLISHED",
        ),
    )
    op.add_column(
        "experience_media",
        sa.Column(
            "verification_status",
            sa.String(length=32),
            nullable=False,
            server_default="VERIFIED",
        ),
    )
    op.add_column(
        "experience_media",
        sa.Column(
            "storage_backend",
            sa.String(length=32),
            nullable=False,
            server_default="LOCAL_STATIC",
        ),
    )
    op.add_column(
        "experience_media",
        sa.Column(
            "visibility",
            sa.String(length=32),
            nullable=False,
            server_default="PUBLIC_CATALOGUE",
        ),
    )
    op.execute(
        """
        UPDATE experience_media
        SET width = COALESCE(width, 800),
            height = COALESCE(height, 450),
            creator_name = COALESCE(creator_name, 'CRAYZME Design Studio'),
            attribution_text = COALESCE(
                attribution_text, 'CRAYZME Original Branded Category Illustration'
            ),
            license_name = COALESCE(license_name, 'CRAYZME Proprietary Branded Asset')
        WHERE media_type = 'ILLUSTRATION'
        """
    )


def downgrade() -> None:
    """Remove extended media metadata columns."""
    op.drop_column("experience_media", "visibility")
    op.drop_column("experience_media", "storage_backend")
    op.drop_column("experience_media", "verification_status")
    op.drop_column("experience_media", "publication_status")
    op.drop_column("experience_media", "height")
    op.drop_column("experience_media", "width")
    op.drop_column("experience_media", "source_url")
    op.drop_column("experience_media", "creator_name")
    op.drop_column("experience_media", "caption")
