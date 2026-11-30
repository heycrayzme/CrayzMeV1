"""Discovery requests and Safe Bet / Adjacent / Wildcard recommendation records."""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin


class DiscoveryRequest(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Captured constraint-aware discovery request for guests or signed-in users."""

    __tablename__ = "discovery_requests"
    __table_args__ = (
        CheckConstraint(
            "budget_max_minor IS NULL OR budget_max_minor >= 0",
            name="budget_max_nonnegative",
        ),
        CheckConstraint(
            "available_minutes IS NULL OR available_minutes > 0",
            name="available_minutes_positive",
        ),
        Index("ix_discovery_requests_user_id", "user_id"),
    )

    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    session_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    city: Mapped[str] = mapped_column(String(120), nullable=False, default="Bengaluru")
    starting_locality: Mapped[str | None] = mapped_column(String(160), nullable=True)
    destination_locality: Mapped[str | None] = mapped_column(String(160), nullable=True)
    budget_max_minor: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    available_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    companion_mode: Mapped[str | None] = mapped_column(String(32), nullable=True)
    transport_preference: Mapped[str | None] = mapped_column(String(32), nullable=True)
    experience_format: Mapped[str | None] = mapped_column(String(16), nullable=True)
    strategy_version: Mapped[str] = mapped_column(String(32), nullable=False, default="v1")
    parent_discovery_request_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("discovery_requests.id", ondelete="SET NULL"),
        nullable=True,
    )
    correlation_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    source_channel: Mapped[str] = mapped_column(
        String(32), nullable=False, default="EXPLORE", server_default="EXPLORE"
    )
    recommendation_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unfulfilled_reason_codes: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    normalized_intent: Mapped[dict[str, object]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    mood_tags: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    request_context: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False, default=dict)


class Recommendation(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Individual experience recommendation generated for a discovery request."""

    __tablename__ = "recommendations"
    __table_args__ = (
        UniqueConstraint(
            "discovery_request_id",
            "experience_id",
            name="uq_recommendations_request_experience",
        ),
        CheckConstraint(
            "bucket IN ('SAFE_BET', 'ADJACENT', 'WILDCARD')",
            name="valid_bucket",
        ),
        CheckConstraint("rank_order >= 1", name="rank_order_positive"),
        Index("ix_recommendations_request_bucket", "discovery_request_id", "bucket"),
    )

    discovery_request_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("discovery_requests.id", ondelete="CASCADE"),
        nullable=False,
    )
    experience_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("experiences.id", ondelete="CASCADE"),
        nullable=False,
    )
    bucket: Mapped[str] = mapped_column(String(24), nullable=False)
    rank_order: Mapped[int] = mapped_column(Integer, nullable=False)
    score: Mapped[Decimal | None] = mapped_column(Numeric(6, 4), nullable=True)
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    reason_codes: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    component_scores: Mapped[dict[str, float]] = mapped_column(JSONB, nullable=False, default=dict)
    limitations: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    similarity_model_version: Mapped[str | None] = mapped_column(String(32), nullable=True)
    was_displayed: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    displayed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class DiscoveryAnalyticsEvent(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Pseudonymous/aggregated discovery & demand analytics events."""

    __tablename__ = "discovery_analytics_events"
    __table_args__ = (
        CheckConstraint(
            "event_type IN ('DISCOVERY_REQUESTED', 'DISCOVERY_REFINED', "
            "'RECOMMENDATION_GENERATED', 'RECOMMENDATION_DISPLAYED', 'RECOMMENDATION_VIEWED', "
            "'EXPERIENCE_DETAIL_OPENED', 'EXTERNAL_PROVIDER_LINK_OPENED', "
            "'NO_MATCHING_EXPERIENCE', 'INSUFFICIENT_RECOMMENDATIONS', "
            "'CONSTRAINT_CLARIFICATION_REQUESTED', 'ALTERNATIVE_OFFERED', 'ALTERNATIVE_ACCEPTED', "
            "'RECOMMENDATION_SELECTED', 'RECOMMENDATION_DISMISSED', "
            "'EXPERIENCE_SAVED', 'EXPERIENCE_UNSAVED', 'EXPERIENCE_PLANNED', "
            "'EXPERIENCE_RESCHEDULED', 'EXPERIENCE_STARTED', 'EXPERIENCE_COMPLETED', "
            "'EXPERIENCE_CANCELLED', 'RETROSPECTIVE_VISIT_RECORDED', 'VISIT_CORRECTED', "
            "'FEEDBACK_SUBMITTED', 'FEEDBACK_UPDATED', "
            "'NEXT_RECOMMENDATION_REQUESTED', "
            "'VERIFICATION_STARTED', 'VERIFICATION_SUBMITTED', 'VERIFICATION_APPROVED', "
            "'VERIFICATION_REJECTED', 'VERIFICATION_WITHDRAWN', 'VERIFICATION_REVOKED', "
            "'PASSPORT_STAMP_EARNED', 'PASSPORT_STAMP_REVOKED', 'PASSPORT_STAMP_REINSTATED', "
            "'REPEAT_VISIT_VERIFIED', 'PASSPORT_VIEWED', "
            "'PREFERENCE_CHANGED', 'INTEREST_CONFIRMED', 'INTEREST_EXCLUDED', "
            "'PERSONALIZATION_DISABLED', 'PERSONALIZATION_RESET', "
            "'XP_REWARD_ISSUED', 'XP_REWARD_REVERSED', 'LEVEL_REACHED', 'ACHIEVEMENT_EARNED', "
            "'ACHIEVEMENT_REVOKED', 'PROGRESSION_VIEWED', 'GAMIFICATION_DISPLAY_DISABLED')",
            name="valid_discovery_event_type",
        ),
        Index("ix_discovery_analytics_event_type", "event_type", "created_at"),
        Index("ix_discovery_analytics_dedup", "event_type", "dedup_key"),
    )

    discovery_request_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("discovery_requests.id", ondelete="SET NULL"),
        nullable=True,
    )
    recommendation_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("recommendations.id", ondelete="SET NULL"),
        nullable=True,
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    session_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    experience_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("experiences.id", ondelete="SET NULL"), nullable=True
    )
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    schema_version: Mapped[str] = mapped_column(
        String(24), nullable=False, default="evt-v1.0.0", server_default="evt-v1.0.0"
    )
    correlation_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    dedup_key: Mapped[str | None] = mapped_column(String(180), nullable=True)
    metadata_json: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False, default=dict)


class DiscoveryConversation(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Private Ask CRAYZ conversation & temporary preference context."""

    __tablename__ = "discovery_conversations"
    __table_args__ = (
        Index("ix_discovery_conversations_user", "user_id", "created_at"),
        Index("ix_discovery_conversations_session", "session_key", "created_at"),
    )

    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    session_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False, default="Ask CRAYZ Session")
    temporary_overrides: Mapped[dict[str, object]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    last_intent_json: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False, default=dict)
    retained_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_archived: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )


class DiscoveryMessage(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Individual turn inside a private Ask CRAYZ discovery conversation."""

    __tablename__ = "discovery_messages"
    __table_args__ = (
        CheckConstraint("role IN ('USER', 'ASSISTANT', 'SYSTEM')", name="valid_message_role"),
        Index("ix_discovery_messages_conv_created", "conversation_id", "created_at"),
        Index("ix_discovery_messages_retained_until", "retained_until"),
    )

    conversation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("discovery_conversations.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    session_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    extracted_intent_json: Mapped[dict[str, object]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    discovery_request_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("discovery_requests.id", ondelete="SET NULL"),
        nullable=True,
    )
    correlation_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    retained_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_expired: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )


class UserInterestAffinity(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Derived personal interest profile with bounded scores and user controls."""

    __tablename__ = "user_interest_affinities"
    __table_args__ = (
        UniqueConstraint("user_id", "category_slug", name="uq_user_interest_affinities_user_cat"),
        CheckConstraint(
            "source IN ('ONBOARDING', 'COMPLETION', 'EXPLICIT', 'BEHAVIOURAL', 'FEEDBACK')",
            name="valid_affinity_source",
        ),
        CheckConstraint(
            "affinity_score >= 0 AND affinity_score <= 1",
            name="valid_affinity_score",
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    category_slug: Mapped[str] = mapped_column(String(80), nullable=False)
    affinity_score: Mapped[Decimal] = mapped_column(
        Numeric(5, 4), nullable=False, default=Decimal("0.5000")
    )
    source: Mapped[str] = mapped_column(String(24), nullable=False, default="ONBOARDING")
    sample_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    excluded_by_user: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    last_signal_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class UserExperienceSignal(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Private user learning signal with deduplication and reset boundary."""

    __tablename__ = "user_experience_signals"
    __table_args__ = (
        CheckConstraint(
            "signal_type IN ('VIEWED', 'DISMISSED', 'SAVED_FOR_LATER', 'COMPLETED', "
            "'EXPERIENCE_VIEWED', 'EXPERIENCE_SAVED', 'EXPERIENCE_UNSAVED', "
            "'EXPERIENCE_PLANNED', 'EXPERIENCE_RESCHEDULED', 'EXPERIENCE_STARTED', "
            "'EXPERIENCE_COMPLETED', 'EXPERIENCE_COMPLETION_VERIFIED', 'EXPERIENCE_CANCELLED', "
            "'FEEDBACK_SUBMITTED', 'FEEDBACK_UPDATED', 'EXPERIENCE_REPEATED', 'VISIT_CORRECTED', "
            "'EXPLICIT_INTEREST_CONFIRMED', 'EXPLICIT_INTEREST_REMOVED', "
            "'PREFERENCE_CHANGED', 'PERSONALIZATION_DISABLED', 'PERSONALIZATION_RESET')",
            name="valid_experience_signal_type",
        ),
        UniqueConstraint("user_id", "dedup_key", name="uq_user_exp_signals_user_dedup"),
        Index("ix_user_exp_signals_user_created", "user_id", "created_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    experience_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("experiences.id", ondelete="CASCADE"), nullable=False
    )
    visit_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("experience_visits.id", ondelete="SET NULL"),
        nullable=True,
    )
    recommendation_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("recommendations.id", ondelete="SET NULL"),
        nullable=True,
    )
    signal_type: Mapped[str] = mapped_column(String(36), nullable=False)
    signal_source: Mapped[str] = mapped_column(
        String(32), nullable=False, default="USER_ACTION", server_default="USER_ACTION"
    )
    dedup_key: Mapped[str | None] = mapped_column(String(160), nullable=True)
    rule_version: Mapped[str] = mapped_column(
        String(24), nullable=False, default="pi-v1.0.0", server_default="pi-v1.0.0"
    )
    is_active_for_learning: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    metadata_json: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False, default=dict)
