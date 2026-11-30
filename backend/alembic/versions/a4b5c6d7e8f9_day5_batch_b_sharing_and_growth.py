"""Day 5 Batch B: Sharing, referral links, growth campaigns, and acquisition attribution.

Revision ID: a4b5c6d7e8f9
Revises: f3b4c5d6e7a8
Create Date: 2026-11-30 13:00:00.000000
"""

from __future__ import annotations

import uuid

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "a4b5c6d7e8f9"
down_revision = "f3b4c5d6e7a8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "public_shares",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("owner_user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("share_type", sa.String(length=40), nullable=False),
        sa.Column("source_entity_type", sa.String(length=48), nullable=False),
        sa.Column("source_entity_id", sa.String(length=128), nullable=False),
        sa.Column("token_digest", sa.String(length=128), nullable=False),
        sa.Column("public_payload", postgresql.JSONB(), nullable=False),
        sa.Column(
            "payload_schema_version",
            sa.String(length=24),
            nullable=False,
            server_default="share-v1.0.0",
        ),
        sa.Column(
            "card_template_version",
            sa.String(length=24),
            nullable=False,
            server_default="card-v1.0.0",
        ),
        sa.Column(
            "status",
            sa.String(length=24),
            nullable=False,
            server_default="ACTIVE",
        ),
        sa.Column(
            "consent_policy_version",
            sa.String(length=24),
            nullable=False,
            server_default="consent-v1.0.0",
        ),
        sa.Column("consented_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revocation_reason_code", sa.String(length=64), nullable=True),
        sa.Column("campaign_code", sa.String(length=64), nullable=True),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token_digest", name="uq_public_shares_token_digest"),
        sa.CheckConstraint(
            "share_type IN ('PERSONALITY_CARD', 'PASSPORT_STAMP', 'ACHIEVEMENT_CARD', "
            "'EXPERIENCE_RECOMMENDATION', 'FOUNDING_EXPLORER')",
            name="valid_public_share_type",
        ),
        sa.CheckConstraint(
            "status IN ('ACTIVE', 'REVOKED', 'EXPIRED')",
            name="valid_public_share_status",
        ),
    )
    op.create_index("ix_public_shares_owner_status", "public_shares", ["owner_user_id", "status"])
    op.create_index(
        "ix_public_shares_source",
        "public_shares",
        ["source_entity_type", "source_entity_id", "status"],
    )
    op.create_index("ix_public_shares_expires_at", "public_shares", ["expires_at"])

    op.create_table(
        "growth_campaigns",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("campaign_code", sa.String(length=64), nullable=False),
        sa.Column("campaign_slug", sa.String(length=96), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("campaign_type", sa.String(length=40), nullable=False),
        sa.Column("channel", sa.String(length=48), nullable=False),
        sa.Column("public_description", sa.Text(), nullable=False),
        sa.Column(
            "cta_label",
            sa.String(length=80),
            nullable=False,
            server_default="Discover my CRAYZ",
        ),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="INACTIVE"),
        sa.Column("capacity", sa.Integer(), nullable=True),
        sa.Column("issued_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("landing_config", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column(
            "attribution_policy_version",
            sa.String(length=24),
            nullable=False,
            server_default="attr-v1.0.0",
        ),
        sa.Column("created_by_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("campaign_code", name="uq_growth_campaigns_code"),
        sa.UniqueConstraint("campaign_slug", name="uq_growth_campaigns_slug"),
        sa.CheckConstraint(
            "campaign_type IN ('FOUNDING_EXPLORER', 'PERSONALITY_DISCOVERY', "
            "'APARTMENT_COMMUNITY', 'PROVIDER_PARTNER', 'AMBASSADOR', "
            "'CORPORATE', 'COLLEGE', 'ORGANIC_SOCIAL', 'DIRECT_REFERRAL')",
            name="valid_growth_campaign_type",
        ),
        sa.CheckConstraint(
            "status IN ('INACTIVE', 'ACTIVE', 'PAUSED', 'ENDED')",
            name="valid_growth_campaign_status",
        ),
        sa.CheckConstraint(
            "capacity IS NULL OR capacity >= 0", name="campaign_capacity_nonnegative"
        ),
        sa.CheckConstraint("issued_count >= 0", name="campaign_issued_count_nonnegative"),
    )

    op.create_table(
        "campaign_entitlements",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("campaign_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("entitlement_code", sa.String(length=64), nullable=False),
        sa.Column("sequence_number", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="ACTIVE"),
        sa.Column("awarded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revocation_reason", sa.String(length=200), nullable=True),
        sa.ForeignKeyConstraint(["campaign_id"], ["growth_campaigns.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "campaign_id", "user_id", name="uq_campaign_entitlements_campaign_user"
        ),
        sa.CheckConstraint(
            "status IN ('ACTIVE', 'REVOKED')", name="valid_campaign_entitlement_status"
        ),
    )
    op.create_index("ix_campaign_entitlements_user", "campaign_entitlements", ["user_id", "status"])

    op.create_table(
        "referral_links",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("owner_user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("code_digest", sa.String(length=128), nullable=False),
        sa.Column("code_hint", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="ACTIVE"),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("campaign_code", sa.String(length=64), nullable=True),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code_digest", name="uq_referral_links_code_digest"),
        sa.CheckConstraint(
            "status IN ('ACTIVE', 'REVOKED', 'EXPIRED')",
            name="valid_referral_link_status",
        ),
    )
    op.create_index("ix_referral_links_owner_status", "referral_links", ["owner_user_id", "status"])

    op.create_table(
        "acquisition_attributions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("session_key", sa.String(length=128), nullable=True),
        sa.Column("attribution_type", sa.String(length=32), nullable=False),
        sa.Column("referral_link_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("campaign_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("public_share_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "attribution_policy_version",
            sa.String(length=24),
            nullable=False,
            server_default="attr-v1.0.0",
        ),
        sa.Column("first_touch_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("attributed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("onboarding_completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("first_discovery_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("first_completed_experience_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False, server_default="false"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["referral_link_id"], ["referral_links.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["campaign_id"], ["growth_campaigns.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["public_share_id"], ["public_shares.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", name="uq_acquisition_attributions_user_id"),
        sa.CheckConstraint(
            "attribution_type IN ('REFERRAL', 'CAMPAIGN', 'PUBLIC_SHARE')",
            name="valid_attribution_type",
        ),
    )
    op.create_index(
        "ix_acquisition_attributions_session", "acquisition_attributions", ["session_key"]
    )

    # Update discovery_analytics_events check constraint with Batch B growth events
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
        "'GAMIFICATION_DISPLAY_DISABLED', "
        "'SHARE_PREVIEW_OPENED', 'PUBLIC_SHARE_CREATED', 'SHARE_IMAGE_DOWNLOADED', "
        "'SHARE_LINK_COPIED', 'SHARE_CHANNEL_OPENED', 'NATIVE_SHARE_COMPLETED', "
        "'PUBLIC_SHARE_VIEWED', 'PUBLIC_SHARE_REVOKED', 'PUBLIC_SHARE_EXPIRED', "
        "'REFERRAL_LINK_CREATED', 'REFERRAL_LINK_OPENED', 'REFERRAL_SIGNUP_ATTRIBUTED', "
        "'REFERRAL_ONBOARDING_COMPLETED', 'REFERRAL_FIRST_DISCOVERY', "
        "'REFERRAL_FIRST_EXPERIENCE_COMPLETED', 'CAMPAIGN_LANDING_VIEWED', "
        "'CAMPAIGN_SIGNUP_ATTRIBUTED', 'CAMPAIGN_ONBOARDING_COMPLETED', "
        "'FOUNDING_EXPLORER_AWARDED')",
    )

    # RLS on user-owned sharing & growth tables
    for tbl, col in (
        ("public_shares", "owner_user_id"),
        ("campaign_entitlements", "user_id"),
        ("referral_links", "owner_user_id"),
    ):
        op.execute(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {tbl} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY {tbl}_owner_isolation ON {tbl}
            USING (
                current_setting('app.rls_context', true) = 'auth_bootstrap'
                OR {col} = NULLIF(current_setting('app.current_user_id', true), '')::uuid
            )
            WITH CHECK (
                current_setting('app.rls_context', true) = 'auth_bootstrap'
                OR {col} = NULLIF(current_setting('app.current_user_id', true), '')::uuid
            )
            """
        )

    op.execute("ALTER TABLE acquisition_attributions ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE acquisition_attributions FORCE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY acquisition_attributions_owner_or_session ON acquisition_attributions
        USING (
            current_setting('app.rls_context', true) = 'auth_bootstrap'
            OR (user_id IS NOT NULL AND user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid)
            OR (session_key IS NOT NULL AND session_key = NULLIF(current_setting('app.current_session_key', true), ''))
        )
        WITH CHECK (
            current_setting('app.rls_context', true) = 'auth_bootstrap'
            OR (user_id IS NOT NULL AND user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid)
            OR (session_key IS NOT NULL AND session_key = NULLIF(current_setting('app.current_session_key', true), ''))
        )
        """
    )

    # Seed the 7 INACTIVE Bengaluru launch campaign templates (never active until launch approval)
    campaigns_table = sa.table(
        "growth_campaigns",
        sa.column("id", postgresql.UUID(as_uuid=True)),
        sa.column("campaign_code", sa.String),
        sa.column("campaign_slug", sa.String),
        sa.column("name", sa.String),
        sa.column("campaign_type", sa.String),
        sa.column("channel", sa.String),
        sa.column("public_description", sa.Text),
        sa.column("cta_label", sa.String),
        sa.column("status", sa.String),
        sa.column("capacity", sa.Integer),
        sa.column("issued_count", sa.Integer),
    )
    op.bulk_insert(
        campaigns_table,
        [
            {
                "id": uuid.uuid4(),
                "campaign_code": "FOUNDING_EXPLORER_1000",
                "campaign_slug": "founding-explorer-1000",
                "name": "Founding Explorer 1000",
                "campaign_type": "FOUNDING_EXPLORER",
                "channel": "ORGANIC",
                "public_description": "Join Bengaluru's first 1,000 CRAYZME explorers. Part of the beginning.",
                "cta_label": "Discover my CRAYZ",
                "status": "INACTIVE",
                "capacity": 1000,
                "issued_count": 0,
            },
            {
                "id": uuid.uuid4(),
                "campaign_code": "WHATS_YOUR_CRAYZ",
                "campaign_slug": "whats-your-crayz",
                "name": "What's Your CRAYZ?",
                "campaign_type": "PERSONALITY_DISCOVERY",
                "channel": "ORGANIC_SOCIAL",
                "public_description": "Discover your exploration personality in 5 quick steps.",
                "cta_label": "Discover my CRAYZ",
                "status": "INACTIVE",
                "capacity": None,
                "issued_count": 0,
            },
            {
                "id": uuid.uuid4(),
                "campaign_code": "BENGALURU_BEYOND_ROUTINE",
                "campaign_slug": "bengaluru-beyond-routine",
                "name": "Bengaluru Beyond Routine",
                "campaign_type": "ORGANIC_SOCIAL",
                "channel": "ORGANIC_SOCIAL",
                "public_description": "Verified Bengaluru experiences tailored to how you actually like to spend your weekend.",
                "cta_label": "Find my next experience",
                "status": "INACTIVE",
                "capacity": None,
                "issued_count": 0,
            },
            {
                "id": uuid.uuid4(),
                "campaign_code": "WEEKEND_UNDER_500",
                "campaign_slug": "weekend-under-500",
                "name": "Weekend Under ₹500",
                "campaign_type": "ORGANIC_SOCIAL",
                "channel": "ORGANIC_SOCIAL",
                "public_description": "Curated Bengaluru outings and walks under ₹500.",
                "cta_label": "Find my next experience",
                "status": "INACTIVE",
                "capacity": None,
                "issued_count": 0,
            },
            {
                "id": uuid.uuid4(),
                "campaign_code": "WHITEFIELD_EXPLORERS",
                "campaign_slug": "whitefield-explorers",
                "name": "Whitefield Explorers",
                "campaign_type": "APARTMENT_COMMUNITY",
                "channel": "COMMUNITY",
                "public_description": "Curated weekend discoveries starting from East Bengaluru and Whitefield.",
                "cta_label": "Find my next experience",
                "status": "INACTIVE",
                "capacity": None,
                "issued_count": 0,
            },
            {
                "id": uuid.uuid4(),
                "campaign_code": "APARTMENT_WEEKEND_EXPERIENCES",
                "campaign_slug": "apartment-weekend-experiences",
                "name": "Apartment Weekend Experiences",
                "campaign_type": "APARTMENT_COMMUNITY",
                "channel": "COMMUNITY",
                "public_description": "Less scrolling. More living. Discover nearby Bengaluru experiences with friends or solo.",
                "cta_label": "Find my next experience",
                "status": "INACTIVE",
                "capacity": None,
                "issued_count": 0,
            },
            {
                "id": uuid.uuid4(),
                "campaign_code": "DISCOVER_SOMETHING_DIFFERENT",
                "campaign_slug": "discover-something-different",
                "name": "Discover Something Different",
                "campaign_type": "PERSONALITY_DISCOVERY",
                "channel": "ORGANIC_SOCIAL",
                "public_description": "Three thoughtful picks—Safe Bet, Adjacent, and Wildcard—never an endless feed.",
                "cta_label": "Discover my CRAYZ",
                "status": "INACTIVE",
                "capacity": None,
                "issued_count": 0,
            },
        ],
    )


def downgrade() -> None:
    for tbl, pol in (
        ("acquisition_attributions", "acquisition_attributions_owner_or_session"),
        ("referral_links", "referral_links_owner_isolation"),
        ("campaign_entitlements", "campaign_entitlements_owner_isolation"),
        ("public_shares", "public_shares_owner_isolation"),
    ):
        op.execute(f"DROP POLICY IF EXISTS {pol} ON {tbl}")
        op.execute(f"ALTER TABLE {tbl} DISABLE ROW LEVEL SECURITY")
    op.drop_table("acquisition_attributions")
    op.drop_table("referral_links")
    op.drop_table("campaign_entitlements")
    op.drop_table("growth_campaigns")
    op.drop_table("public_shares")
