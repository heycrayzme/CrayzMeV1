"""Discovery requests and Safe Bet / Adjacent / Wildcard recommendation records."""

import uuid
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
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


class DiscoveryAnalyticsEvent(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Pseudonymous/aggregated discovery & demand analytics events."""

    __tablename__ = "discovery_analytics_events"
    __table_args__ = (
        CheckConstraint(
            "event_type IN ('DISCOVERY_REQUESTED', 'RECOMMENDATION_GENERATED', "
            "'RECOMMENDATION_VIEWED', 'EXPERIENCE_DETAIL_OPENED', "
            "'EXTERNAL_PROVIDER_LINK_OPENED', 'NO_MATCHING_EXPERIENCE', "
            "'INSUFFICIENT_RECOMMENDATIONS', 'CONSTRAINT_CLARIFICATION_REQUESTED')",
            name="valid_discovery_event_type",
        ),
        Index("ix_discovery_analytics_event_type", "event_type", "created_at"),
    )

    discovery_request_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("discovery_requests.id", ondelete="SET NULL"),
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


class DiscoveryMessage(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Individual turn inside a private Ask CRAYZ discovery conversation."""

    __tablename__ = "discovery_messages"
    __table_args__ = (
        CheckConstraint("role IN ('USER', 'ASSISTANT', 'SYSTEM')", name="valid_message_role"),
        Index("ix_discovery_messages_conv_created", "conversation_id", "created_at"),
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


class UserInterestAffinity(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Minimal data foundation for completion-driven Personal Experience Intelligence."""

    __tablename__ = "user_interest_affinities"
    __table_args__ = (
        UniqueConstraint("user_id", "category_slug", name="uq_user_interest_affinities_user_cat"),
        CheckConstraint(
            "source IN ('ONBOARDING', 'COMPLETION', 'EXPLICIT')",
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


class UserExperienceSignal(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Private user interaction signal foundation for future progression & learning."""

    __tablename__ = "user_experience_signals"
    __table_args__ = (
        CheckConstraint(
            "signal_type IN ('VIEWED', 'DISMISSED', 'SAVED_FOR_LATER', 'COMPLETED')",
            name="valid_experience_signal_type",
        ),
        Index("ix_user_exp_signals_user_created", "user_id", "created_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    experience_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("experiences.id", ondelete="CASCADE"), nullable=False
    )
    signal_type: Mapped[str] = mapped_column(String(24), nullable=False)
    metadata_json: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False, default=dict)
