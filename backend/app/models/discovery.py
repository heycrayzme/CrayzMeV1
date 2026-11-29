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
    budget_max_minor: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    available_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    companion_mode: Mapped[str | None] = mapped_column(String(32), nullable=True)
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
