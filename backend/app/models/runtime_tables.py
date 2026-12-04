"""SQLAlchemy metadata definitions for runtime-managed and reference directory tables."""

from __future__ import annotations

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Table,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID

from app.models.base import Base

partner_accounts_table = Table(
    "partner_accounts",
    Base.metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("owner_user_id", UUID(as_uuid=True), nullable=True),
    Column("business_name", Text, nullable=False),
    Column("contact_name", Text, nullable=False),
    Column("contact_email", Text, nullable=False),
    Column("contact_phone", Text, nullable=True),
    Column("locality", Text, nullable=False),
    Column("category_focus", Text, nullable=False),
    Column("website_url", Text, nullable=True),
    Column("description", Text, nullable=False),
    Column("status", Text, nullable=False, server_default=text("'PENDING_REVIEW'::text")),
    Column("partner_type", Text, nullable=False, server_default=text("'EXPERIENCE'::text")),
    Column("reviewed_by", UUID(as_uuid=True), nullable=True),
    Column("review_notes", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=text("now()")),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=text("now()")),
)

partner_event_submissions_table = Table(
    "partner_event_submissions",
    Base.metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column(
        "partner_id",
        UUID(as_uuid=True),
        ForeignKey("partner_accounts.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("title", Text, nullable=False),
    Column("short_description", Text, nullable=False),
    Column("detailed_description", Text, nullable=False),
    Column("category_slug", Text, nullable=False),
    Column("locality", Text, nullable=False),
    Column("location_name", Text, nullable=False),
    Column("address_or_meeting_point", Text, nullable=True),
    Column("event_start_at", DateTime(timezone=True), nullable=True),
    Column("event_end_at", DateTime(timezone=True), nullable=True),
    Column("estimated_cost_min_minor", Integer, nullable=True),
    Column("estimated_duration_minutes", Integer, nullable=True, server_default=text("120")),
    Column("ticketing_url", Text, nullable=True),
    Column(
        "suitable_companions",
        ARRAY(Text),
        nullable=False,
        server_default=text("'{SOLO,FRIENDS}'::text[]"),
    ),
    Column("tags", ARRAY(Text), nullable=False, server_default=text("'{}'::text[]")),
    Column("status", Text, nullable=False, server_default=text("'PENDING_VERIFICATION'::text")),
    Column("dedup_risk", Text, nullable=False, server_default=text("'LOW'::text")),
    Column("dedup_matches", JSONB, nullable=False, server_default=text("'[]'::jsonb")),
    Column("ai_verification_summary", Text, nullable=True),
    Column("published_experience_id", UUID(as_uuid=True), nullable=True),
    Column("published_slug", Text, nullable=True),
    Column("reviewed_by", UUID(as_uuid=True), nullable=True),
    Column("review_notes", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=text("now()")),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=text("now()")),
)

discovery_experience_cooldowns_table = Table(
    "discovery_experience_cooldowns",
    Base.metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("actor_key", Text, nullable=False),
    Column("experience_id", UUID(as_uuid=True), nullable=False),
    Column("rejected_at", DateTime(timezone=True), nullable=False, server_default=text("now()")),
    Column("cooldown_until", DateTime(timezone=True), nullable=False),
    Column("reason", Text, nullable=True),
    UniqueConstraint(
        "actor_key",
        "experience_id",
        name="discovery_experience_cooldowns_actor_key_experience_id_key",
    ),
    Index("ix_disc_cooldown_actor_until", "actor_key", "cooldown_until"),
)

user_whatsapp_subscriptions_table = Table(
    "user_whatsapp_subscriptions",
    Base.metadata,
    Column("user_id", UUID(as_uuid=True), primary_key=True),
    Column("email", Text, nullable=True),
    Column("whatsapp_number", Text, nullable=False),
    Column("opt_in", Boolean, nullable=False, server_default=text("true")),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=text("now()")),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=text("now()")),
)

passport_micro_quests_table = Table(
    "passport_micro_quests",
    Base.metadata,
    Column("quest_slug", Text, primary_key=True),
    Column("title", Text, nullable=False),
    Column("description", Text, nullable=False),
    Column("neighborhood_or_theme", Text, nullable=False),
    Column("required_count", Integer, nullable=False, server_default=text("3")),
    Column("window_days", Integer, nullable=False, server_default=text("30")),
    Column(
        "matching_localities",
        ARRAY(Text),
        nullable=False,
        server_default=text("'{}'::text[]"),
    ),
    Column(
        "matching_categories",
        ARRAY(Text),
        nullable=False,
        server_default=text("'{}'::text[]"),
    ),
    Column("secret_reward_title", Text, nullable=False),
    Column("secret_reward_description", Text, nullable=False),
    Column("expires_at", DateTime(timezone=True), nullable=True),
    Column("is_active", Boolean, nullable=False, server_default=text("true")),
)

passport_verified_seals_table = Table(
    "passport_verified_seals",
    Base.metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("user_id", UUID(as_uuid=True), nullable=False),
    Column("experience_id", UUID(as_uuid=True), nullable=False),
    Column("experience_title", Text, nullable=False),
    Column("locality", Text, nullable=True),
    Column("category_slug", Text, nullable=True),
    Column("session_date", Date, nullable=False),
    Column("verification_method", Text, nullable=False),
    Column("geofence_distance_km", Float, nullable=True),
    Column("live_photo_ref", Text, nullable=True),
    Column("cryptographic_signature", Text, nullable=False),
    Column("minted_at", DateTime(timezone=True), nullable=False, server_default=text("now()")),
    UniqueConstraint("user_id", "experience_id", "session_date"),
)

passport_squad_rooms_table = Table(
    "passport_squad_rooms",
    Base.metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("experience_id", UUID(as_uuid=True), nullable=False),
    Column("experience_title", Text, nullable=False),
    Column("session_date", Date, nullable=False),
    Column(
        "member_user_ids",
        ARRAY(UUID(as_uuid=True)),
        nullable=False,
        server_default=text("'{}'::uuid[]"),
    ),
    Column("cosign_count", Integer, nullable=False, server_default=text("1")),
    Column("expires_at", DateTime(timezone=True), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=text("now()")),
    UniqueConstraint("experience_id", "session_date"),
)

passport_squad_messages_table = Table(
    "passport_squad_messages",
    Base.metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column(
        "room_id",
        UUID(as_uuid=True),
        ForeignKey("passport_squad_rooms.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("user_id", UUID(as_uuid=True), nullable=False),
    Column("author_name", Text, nullable=False),
    Column("message_text", Text, nullable=False),
    Column("photo_url", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=text("now()")),
)

experiences_unverified_table = Table(
    "experiences_unverified",
    Base.metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("slug", Text, nullable=False, unique=True),
    Column("title", Text, nullable=False),
    Column("cluster", Text, nullable=False),
    Column("category", Text, nullable=False),
    Column("locality", Text, nullable=True),
    Column("address_or_location", Text, nullable=True),
    Column("contact", Text, nullable=True),
    Column("reason_unverified", Text, nullable=False),
    Column("verification_checklist", Text, nullable=False),
    Column("source_url", Text, nullable=True),
    Column(
        "promotion_status",
        Text,
        nullable=False,
        server_default=text("'PENDING_VERIFICATION'::text"),
    ),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=text("now()")),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=text("now()")),
)

bengaluru_religious_directory_table = Table(
    "bengaluru_religious_directory",
    Base.metadata,
    Column("place_no", Integer, primary_key=True),
    Column("name", Text, nullable=False),
    Column("religion_or_tradition", Text, nullable=False),
    Column("subregion", Text, nullable=False),
    Column("locality", Text, nullable=False),
    Column("address", Text, nullable=True),
    Column("primary_speciality", Text, nullable=False),
    Column(
        "experience_categories", ARRAY(Text), nullable=False, server_default=text("'{}'::text[]")
    ),
    Column("visitor_eligibility", Text, nullable=False, server_default=text("'Public'::text")),
    Column("unique_priority", Boolean, nullable=False, server_default=text("false")),
    Column("is_extended_day_trip", Boolean, nullable=False, server_default=text("false")),
    Column("is_research_lead", Boolean, nullable=False, server_default=text("false")),
    Column("validation_status", Text, nullable=False),
    Column("linked_experience_slug", Text, nullable=True),
    Column("data_quality_note", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=text("now()")),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=text("now()")),
)

bengaluru_religious_experience_categories_table = Table(
    "bengaluru_religious_experience_categories",
    Base.metadata,
    Column("category_name", Text, primary_key=True),
    Column("example_description", Text, nullable=False),
)

bengaluru_religious_festivals_table = Table(
    "bengaluru_religious_festivals",
    Base.metadata,
    Column("festival_no", Integer, primary_key=True),
    Column("festival_name", Text, nullable=False),
    Column("location", Text, nullable=False),
    Column("usual_period", Text, nullable=False),
    Column("speciality", Text, nullable=False),
)

bengaluru_religious_trails_table = Table(
    "bengaluru_religious_trails",
    Base.metadata,
    Column("trail_name", Text, primary_key=True),
    Column("destinations", Text, nullable=False),
    Column("duration_text", Text, nullable=False),
)

south_india_trekking_catalogue_table = Table(
    "south_india_trekking_catalogue",
    Base.metadata,
    Column("trek_code", Text, primary_key=True),
    Column("state", Text, nullable=False),
    Column("subregion", Text, nullable=False),
    Column("title", Text, nullable=False),
    Column("location_or_district", Text, nullable=False),
    Column("from_hub_km", Text, nullable=True),
    Column("trek_distance_km", Text, nullable=True),
    Column("duration_text", Text, nullable=True),
    Column("difficulty", Text, nullable=False),
    Column("official_fee_inr", Integer, nullable=True),
    Column("highlights", Text, nullable=False),
    Column("terrain", Text, nullable=True),
    Column("route_type", Text, nullable=True),
    Column("tags", ARRAY(Text), nullable=False, server_default=text("'{}'::text[]")),
    Column("portal_ids", ARRAY(Text), nullable=False, server_default=text("'{}'::text[]")),
    Column("portal_urls", JSONB, nullable=False, server_default=text("'{}'::jsonb")),
    Column("access_considerations", Text, nullable=False),
    Column("data_quality_note", Text, nullable=True),
    Column("catalogue_status", Text, nullable=False),
    Column("linked_experience_slug", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=text("now()")),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=text("now()")),
)

south_india_trekking_portals_table = Table(
    "south_india_trekking_portals",
    Base.metadata,
    Column("portal_id", Text, primary_key=True),
    Column("state", Text, nullable=False),
    Column("portal_name", Text, nullable=False),
    Column("website_url", Text, nullable=False),
)
