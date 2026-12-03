"""Add DIY/STEM fields on experiences and commerce/materials/product/home-completion tables.

Revision ID: f1a2b3c4d5e6
Revises: e8f9a0b1c2d3
Create Date: 2026-12-04 01:36:00.000000
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "f1a2b3c4d5e6"
down_revision = "e8f9a0b1c2d3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("experiences", sa.Column("execution_mode", sa.String(length=24), nullable=False, server_default="IN_PERSON"))
    op.add_column("experiences", sa.Column("grade_min", sa.Integer(), nullable=True))
    op.add_column("experiences", sa.Column("grade_max", sa.Integer(), nullable=True))
    op.add_column("experiences", sa.Column("supervision_required", sa.Boolean(), nullable=False, server_default=sa.text("false")))
    op.add_column("experiences", sa.Column("learning_outcomes", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"))
    op.add_column("experiences", sa.Column("completion_criteria", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"))

    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'partner_accounts') THEN
                IF NOT EXISTS (
                    SELECT 1 FROM information_schema.columns
                    WHERE table_name = 'partner_accounts' AND column_name = 'partner_type'
                ) THEN
                    ALTER TABLE partner_accounts ADD COLUMN partner_type TEXT NOT NULL DEFAULT 'EXPERIENCE';
                END IF;
            END IF;
        END $$;
        """
    )

    op.create_table(
        "experience_materials",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("experience_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("experiences.id", ondelete="CASCADE"), nullable=False),
        sa.Column("material_name", sa.String(length=180), nullable=False),
        sa.Column("requirement_type", sa.String(length=32), nullable=False, server_default="ESSENTIAL"),
        sa.Column("household_alternative", sa.String(length=240), nullable=True),
        sa.Column("estimated_cost_minor", sa.BigInteger(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_exp_materials_exp_id", "experience_materials", ["experience_id"])

    op.create_table(
        "partner_products",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("partner_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("slug", sa.String(length=180), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("image_url", sa.String(length=500), nullable=True),
        sa.Column("price_minor", sa.BigInteger(), nullable=True),
        sa.Column("currency", sa.String(length=3), nullable=False, server_default="INR"),
        sa.Column("stock_status", sa.String(length=24), nullable=False, server_default="UNKNOWN"),
        sa.Column("delivery_days_min", sa.Integer(), nullable=True),
        sa.Column("delivery_days_max", sa.Integer(), nullable=True),
        sa.Column("purchase_url", sa.String(length=500), nullable=True),
        sa.Column("rental_url", sa.String(length=500), nullable=True),
        sa.Column("is_rental", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_sponsored", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_affiliate", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("disclosure_label", sa.String(length=240), nullable=True),
        sa.Column("commission_rate_bps", sa.Integer(), nullable=True),
        sa.Column("category_slugs", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("age_min", sa.Integer(), nullable=True),
        sa.Column("age_max", sa.Integer(), nullable=True),
        sa.Column("safety_notes", sa.Text(), nullable=True),
        sa.Column("offer_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="PENDING_REVIEW"),
        sa.Column("dedup_risk", sa.String(length=16), nullable=False, server_default="LOW"),
        sa.Column("dedup_matches", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("safety_review_notes", sa.Text(), nullable=True),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("slug", name="uq_partner_products_slug"),
    )
    op.create_index("ix_partner_products_status", "partner_products", ["status"])
    op.create_index("ix_partner_products_partner", "partner_products", ["partner_id"])

    op.create_table(
        "experience_product_mappings",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("experience_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("experiences.id", ondelete="CASCADE"), nullable=False),
        sa.Column("material_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("experience_materials.id", ondelete="SET NULL"), nullable=True),
        sa.Column("product_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("partner_products.id", ondelete="CASCADE"), nullable=False),
        sa.Column("mapping_role", sa.String(length=32), nullable=False, server_default="ESSENTIAL"),
        sa.Column("suitability_score", sa.Float(), nullable=False, server_default="1.0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("experience_id", "product_id", name="uq_exp_prod_mapping"),
    )
    op.create_index("ix_exp_prod_exp_id", "experience_product_mappings", ["experience_id"])

    op.create_table(
        "commerce_referral_clicks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("product_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("partner_products.id", ondelete="CASCADE"), nullable=False),
        sa.Column("experience_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("experiences.id", ondelete="SET NULL"), nullable=True),
        sa.Column("actor_hash", sa.String(length=64), nullable=True),
        sa.Column("link_type", sa.String(length=24), nullable=False, server_default="PURCHASE"),
        sa.Column("clicked_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("conversion_confirmed", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("conversion_ref", sa.String(length=120), nullable=True),
    )
    op.create_index("ix_comm_ref_prod_id", "commerce_referral_clicks", ["product_id"])

    op.create_table(
        "home_project_completions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("experience_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("experiences.id", ondelete="CASCADE"), nullable=False),
        sa.Column("checklist_completed", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("parental_attestation", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("photo_ref", sa.String(length=400), nullable=True),
        sa.Column("is_private", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("badge_type", sa.String(length=32), nullable=False, server_default="HOME_PROJECT_BADGE"),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_home_comp_user_id", "home_project_completions", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_home_comp_user_id", table_name="home_project_completions")
    op.drop_table("home_project_completions")
    op.drop_index("ix_comm_ref_prod_id", table_name="commerce_referral_clicks")
    op.drop_table("commerce_referral_clicks")
    op.drop_index("ix_exp_prod_exp_id", table_name="experience_product_mappings")
    op.drop_table("experience_product_mappings")
    op.drop_index("ix_partner_products_partner", table_name="partner_products")
    op.drop_index("ix_partner_products_status", table_name="partner_products")
    op.drop_table("partner_products")
    op.drop_index("ix_exp_materials_exp_id", table_name="experience_materials")
    op.drop_table("experience_materials")
    op.drop_column("experiences", "completion_criteria")
    op.drop_column("experiences", "learning_outcomes")
    op.drop_column("experiences", "supervision_required")
    op.drop_column("experiences", "grade_max")
    op.drop_column("experiences", "grade_min")
    op.drop_column("experiences", "execution_mode")
