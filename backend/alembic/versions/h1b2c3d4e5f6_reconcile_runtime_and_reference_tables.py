"""Reconcile runtime-DDL and reference directory tables into Alembic migration history."""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "h1b2c3d4e5f6"
down_revision: str | Sequence[str] | None = "g2b3c4d5e6f7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _ensure_columns(inspector: sa.Inspector, table_name: str, required_cols: set[str]) -> None:
    existing = {c["name"] for c in inspector.get_columns(table_name)}
    missing = required_cols - existing
    if missing:
        raise RuntimeError(
            f"Incompatible existing table '{table_name}': missing required columns {sorted(missing)}"
        )


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)

    # 1. partner_accounts
    if not inspector.has_table("partner_accounts"):
        op.create_table(
            "partner_accounts",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("owner_user_id", postgresql.UUID(as_uuid=True), nullable=True),
            sa.Column("business_name", sa.Text(), nullable=False),
            sa.Column("contact_name", sa.Text(), nullable=False),
            sa.Column("contact_email", sa.Text(), nullable=False),
            sa.Column("contact_phone", sa.Text(), nullable=True),
            sa.Column("locality", sa.Text(), nullable=False),
            sa.Column("category_focus", sa.Text(), nullable=False),
            sa.Column("website_url", sa.Text(), nullable=True),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column(
                "status",
                sa.Text(),
                nullable=False,
                server_default=sa.text("'PENDING_REVIEW'::text"),
            ),
            sa.Column(
                "partner_type",
                sa.Text(),
                nullable=False,
                server_default=sa.text("'EXPERIENCE'::text"),
            ),
            sa.Column("reviewed_by", postgresql.UUID(as_uuid=True), nullable=True),
            sa.Column("review_notes", sa.Text(), nullable=True),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.text("now()"),
            ),
            sa.Column(
                "updated_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.text("now()"),
            ),
        )
    else:
        _ensure_columns(
            inspector,
            "partner_accounts",
            {"id", "business_name", "contact_email", "status"},
        )
        existing_cols = {c["name"] for c in inspector.get_columns("partner_accounts")}
        if "partner_type" not in existing_cols:
            op.add_column(
                "partner_accounts",
                sa.Column(
                    "partner_type",
                    sa.Text(),
                    nullable=False,
                    server_default=sa.text("'EXPERIENCE'::text"),
                ),
            )

    # 2. partner_event_submissions
    if not inspector.has_table("partner_event_submissions"):
        op.create_table(
            "partner_event_submissions",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column(
                "partner_id",
                postgresql.UUID(as_uuid=True),
                sa.ForeignKey("partner_accounts.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("title", sa.Text(), nullable=False),
            sa.Column("short_description", sa.Text(), nullable=False),
            sa.Column("detailed_description", sa.Text(), nullable=False),
            sa.Column("category_slug", sa.Text(), nullable=False),
            sa.Column("locality", sa.Text(), nullable=False),
            sa.Column("location_name", sa.Text(), nullable=False),
            sa.Column("address_or_meeting_point", sa.Text(), nullable=True),
            sa.Column("event_start_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("event_end_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("estimated_cost_min_minor", sa.Integer(), nullable=True),
            sa.Column(
                "estimated_duration_minutes",
                sa.Integer(),
                nullable=True,
                server_default=sa.text("120"),
            ),
            sa.Column("ticketing_url", sa.Text(), nullable=True),
            sa.Column(
                "suitable_companions",
                postgresql.ARRAY(sa.Text()),
                nullable=False,
                server_default=sa.text("'{SOLO,FRIENDS}'::text[]"),
            ),
            sa.Column(
                "tags",
                postgresql.ARRAY(sa.Text()),
                nullable=False,
                server_default=sa.text("'{}'::text[]"),
            ),
            sa.Column(
                "status",
                sa.Text(),
                nullable=False,
                server_default=sa.text("'PENDING_VERIFICATION'::text"),
            ),
            sa.Column(
                "dedup_risk",
                sa.Text(),
                nullable=False,
                server_default=sa.text("'LOW'::text"),
            ),
            sa.Column(
                "dedup_matches",
                postgresql.JSONB(),
                nullable=False,
                server_default=sa.text("'[]'::jsonb"),
            ),
            sa.Column("ai_verification_summary", sa.Text(), nullable=True),
            sa.Column("published_experience_id", postgresql.UUID(as_uuid=True), nullable=True),
            sa.Column("published_slug", sa.Text(), nullable=True),
            sa.Column("reviewed_by", postgresql.UUID(as_uuid=True), nullable=True),
            sa.Column("review_notes", sa.Text(), nullable=True),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.text("now()"),
            ),
            sa.Column(
                "updated_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.text("now()"),
            ),
        )
    else:
        _ensure_columns(inspector, "partner_event_submissions", {"id", "partner_id", "title", "status"})

    # 3. discovery_experience_cooldowns
    if not inspector.has_table("discovery_experience_cooldowns"):
        op.create_table(
            "discovery_experience_cooldowns",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("actor_key", sa.Text(), nullable=False),
            sa.Column("experience_id", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column(
                "rejected_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.text("now()"),
            ),
            sa.Column("cooldown_until", sa.DateTime(timezone=True), nullable=False),
            sa.Column("reason", sa.Text(), nullable=True),
            sa.UniqueConstraint(
                "actor_key",
                "experience_id",
                name="discovery_experience_cooldowns_actor_key_experience_id_key",
            ),
        )
        op.create_index(
            "ix_disc_cooldown_actor_until",
            "discovery_experience_cooldowns",
            ["actor_key", "cooldown_until"],
        )
    else:
        _ensure_columns(
            inspector,
            "discovery_experience_cooldowns",
            {"id", "actor_key", "experience_id", "cooldown_until"},
        )

    # 4. user_whatsapp_subscriptions
    if not inspector.has_table("user_whatsapp_subscriptions"):
        op.create_table(
            "user_whatsapp_subscriptions",
            sa.Column("user_id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("email", sa.Text(), nullable=True),
            sa.Column("whatsapp_number", sa.Text(), nullable=False),
            sa.Column("opt_in", sa.Boolean(), nullable=False, server_default=sa.text("true")),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.text("now()"),
            ),
            sa.Column(
                "updated_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.text("now()"),
            ),
        )
    else:
        _ensure_columns(inspector, "user_whatsapp_subscriptions", {"user_id", "whatsapp_number", "opt_in"})

    # 5. passport_micro_quests
    if not inspector.has_table("passport_micro_quests"):
        op.create_table(
            "passport_micro_quests",
            sa.Column("quest_slug", sa.Text(), primary_key=True),
            sa.Column("title", sa.Text(), nullable=False),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column("neighborhood_or_theme", sa.Text(), nullable=False),
            sa.Column("required_count", sa.Integer(), nullable=False, server_default=sa.text("3")),
            sa.Column("window_days", sa.Integer(), nullable=False, server_default=sa.text("30")),
            sa.Column(
                "matching_localities",
                postgresql.ARRAY(sa.Text()),
                nullable=False,
                server_default=sa.text("'{}'::text[]"),
            ),
            sa.Column(
                "matching_categories",
                postgresql.ARRAY(sa.Text()),
                nullable=False,
                server_default=sa.text("'{}'::text[]"),
            ),
            sa.Column("secret_reward_title", sa.Text(), nullable=False),
            sa.Column("secret_reward_description", sa.Text(), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        )
    else:
        _ensure_columns(inspector, "passport_micro_quests", {"quest_slug", "title", "is_active"})

    # 6. passport_verified_seals
    if not inspector.has_table("passport_verified_seals"):
        op.create_table(
            "passport_verified_seals",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("experience_id", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("experience_title", sa.Text(), nullable=False),
            sa.Column("locality", sa.Text(), nullable=True),
            sa.Column("category_slug", sa.Text(), nullable=True),
            sa.Column("session_date", sa.Date(), nullable=False),
            sa.Column("verification_method", sa.Text(), nullable=False),
            sa.Column("geofence_distance_km", sa.Float(), nullable=True),
            sa.Column("live_photo_ref", sa.Text(), nullable=True),
            sa.Column("cryptographic_signature", sa.Text(), nullable=False),
            sa.Column(
                "minted_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.text("now()"),
            ),
            sa.UniqueConstraint("user_id", "experience_id", "session_date"),
        )
    else:
        _ensure_columns(inspector, "passport_verified_seals", {"id", "user_id", "experience_id", "session_date"})

    # 7. passport_squad_rooms
    if not inspector.has_table("passport_squad_rooms"):
        op.create_table(
            "passport_squad_rooms",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("experience_id", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("experience_title", sa.Text(), nullable=False),
            sa.Column("session_date", sa.Date(), nullable=False),
            sa.Column(
                "member_user_ids",
                postgresql.ARRAY(postgresql.UUID(as_uuid=True)),
                nullable=False,
                server_default=sa.text("'{}'::uuid[]"),
            ),
            sa.Column("cosign_count", sa.Integer(), nullable=False, server_default=sa.text("1")),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.text("now()"),
            ),
            sa.UniqueConstraint("experience_id", "session_date"),
        )
    else:
        _ensure_columns(inspector, "passport_squad_rooms", {"id", "experience_id", "session_date"})

    # 8. passport_squad_messages
    if not inspector.has_table("passport_squad_messages"):
        op.create_table(
            "passport_squad_messages",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column(
                "room_id",
                postgresql.UUID(as_uuid=True),
                sa.ForeignKey("passport_squad_rooms.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("author_name", sa.Text(), nullable=False),
            sa.Column("message_text", sa.Text(), nullable=False),
            sa.Column("photo_url", sa.Text(), nullable=True),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.text("now()"),
            ),
        )
    else:
        _ensure_columns(inspector, "passport_squad_messages", {"id", "room_id", "user_id", "message_text"})

    # 9. Reference & directory tables (adopt if existing, create if fresh DB)
    if not inspector.has_table("experiences_unverified"):
        op.create_table(
            "experiences_unverified",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("slug", sa.Text(), nullable=False, unique=True),
            sa.Column("title", sa.Text(), nullable=False),
            sa.Column("cluster", sa.Text(), nullable=False),
            sa.Column("category", sa.Text(), nullable=False),
            sa.Column("locality", sa.Text(), nullable=True),
            sa.Column("address_or_location", sa.Text(), nullable=True),
            sa.Column("contact", sa.Text(), nullable=True),
            sa.Column("reason_unverified", sa.Text(), nullable=False),
            sa.Column("verification_checklist", sa.Text(), nullable=False),
            sa.Column("source_url", sa.Text(), nullable=True),
            sa.Column(
                "promotion_status",
                sa.Text(),
                nullable=False,
                server_default=sa.text("'PENDING_VERIFICATION'::text"),
            ),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.text("now()"),
            ),
            sa.Column(
                "updated_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.text("now()"),
            ),
        )

    if not inspector.has_table("bengaluru_religious_directory"):
        op.create_table(
            "bengaluru_religious_directory",
            sa.Column("place_no", sa.Integer(), primary_key=True),
            sa.Column("name", sa.Text(), nullable=False),
            sa.Column("religion_or_tradition", sa.Text(), nullable=False),
            sa.Column("subregion", sa.Text(), nullable=False),
            sa.Column("locality", sa.Text(), nullable=False),
            sa.Column("address", sa.Text(), nullable=True),
            sa.Column("primary_speciality", sa.Text(), nullable=False),
            sa.Column(
                "experience_categories",
                postgresql.ARRAY(sa.Text()),
                nullable=False,
                server_default=sa.text("'{}'::text[]"),
            ),
            sa.Column(
                "visitor_eligibility",
                sa.Text(),
                nullable=False,
                server_default=sa.text("'Public'::text"),
            ),
            sa.Column("unique_priority", sa.Boolean(), nullable=False, server_default=sa.text("false")),
            sa.Column("is_extended_day_trip", sa.Boolean(), nullable=False, server_default=sa.text("false")),
            sa.Column("is_research_lead", sa.Boolean(), nullable=False, server_default=sa.text("false")),
            sa.Column("validation_status", sa.Text(), nullable=False),
            sa.Column("linked_experience_slug", sa.Text(), nullable=True),
            sa.Column("data_quality_note", sa.Text(), nullable=True),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.text("now()"),
            ),
            sa.Column(
                "updated_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.text("now()"),
            ),
        )

    if not inspector.has_table("bengaluru_religious_experience_categories"):
        op.create_table(
            "bengaluru_religious_experience_categories",
            sa.Column("category_name", sa.Text(), primary_key=True),
            sa.Column("example_description", sa.Text(), nullable=False),
        )

    if not inspector.has_table("bengaluru_religious_festivals"):
        op.create_table(
            "bengaluru_religious_festivals",
            sa.Column("festival_no", sa.Integer(), primary_key=True),
            sa.Column("festival_name", sa.Text(), nullable=False),
            sa.Column("location", sa.Text(), nullable=False),
            sa.Column("usual_period", sa.Text(), nullable=False),
            sa.Column("speciality", sa.Text(), nullable=False),
        )

    if not inspector.has_table("bengaluru_religious_trails"):
        op.create_table(
            "bengaluru_religious_trails",
            sa.Column("trail_name", sa.Text(), primary_key=True),
            sa.Column("destinations", sa.Text(), nullable=False),
            sa.Column("duration_text", sa.Text(), nullable=False),
        )

    if not inspector.has_table("south_india_trekking_catalogue"):
        op.create_table(
            "south_india_trekking_catalogue",
            sa.Column("trek_code", sa.Text(), primary_key=True),
            sa.Column("state", sa.Text(), nullable=False),
            sa.Column("subregion", sa.Text(), nullable=False),
            sa.Column("title", sa.Text(), nullable=False),
            sa.Column("location_or_district", sa.Text(), nullable=False),
            sa.Column("from_hub_km", sa.Text(), nullable=True),
            sa.Column("trek_distance_km", sa.Text(), nullable=True),
            sa.Column("duration_text", sa.Text(), nullable=True),
            sa.Column("difficulty", sa.Text(), nullable=False),
            sa.Column("official_fee_inr", sa.Integer(), nullable=True),
            sa.Column("highlights", sa.Text(), nullable=False),
            sa.Column("terrain", sa.Text(), nullable=True),
            sa.Column("route_type", sa.Text(), nullable=True),
            sa.Column(
                "tags",
                postgresql.ARRAY(sa.Text()),
                nullable=False,
                server_default=sa.text("'{}'::text[]"),
            ),
            sa.Column(
                "portal_ids",
                postgresql.ARRAY(sa.Text()),
                nullable=False,
                server_default=sa.text("'{}'::text[]"),
            ),
            sa.Column(
                "portal_urls",
                postgresql.JSONB(),
                nullable=False,
                server_default=sa.text("'{}'::jsonb"),
            ),
            sa.Column("access_considerations", sa.Text(), nullable=False),
            sa.Column("data_quality_note", sa.Text(), nullable=True),
            sa.Column("catalogue_status", sa.Text(), nullable=False),
            sa.Column("linked_experience_slug", sa.Text(), nullable=True),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.text("now()"),
            ),
            sa.Column(
                "updated_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.text("now()"),
            ),
        )

    if not inspector.has_table("south_india_trekking_portals"):
        op.create_table(
            "south_india_trekking_portals",
            sa.Column("portal_id", sa.Text(), primary_key=True),
            sa.Column("state", sa.Text(), nullable=False),
            sa.Column("portal_name", sa.Text(), nullable=False),
            sa.Column("website_url", sa.Text(), nullable=False),
        )


def downgrade() -> None:
    """Forward-only reconciliation migration; preserves adopted tables."""
    pass
