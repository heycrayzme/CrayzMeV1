"""Idempotent learning signal persistence with deduplication."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.discovery import UserExperienceSignal
from app.personal_intelligence.learning_rules import LEARNING_RULE_VERSION


def record_learning_signal(
    db: Session,
    *,
    user_id: UUID,
    experience_id: UUID,
    signal_type: str,
    dedup_key: str,
    visit_id: UUID | None = None,
    recommendation_id: UUID | None = None,
    signal_source: str = "USER_ACTION",
    metadata: dict[str, object] | None = None,
) -> UserExperienceSignal:
    """Idempotently record a user learning signal keyed by (user_id, dedup_key)."""
    existing = db.scalar(
        select(UserExperienceSignal).where(
            UserExperienceSignal.user_id == user_id,
            UserExperienceSignal.dedup_key == dedup_key,
        )
    )
    if existing is not None:
        if metadata is not None:
            existing.metadata_json = metadata
        return existing

    sig = UserExperienceSignal(
        user_id=user_id,
        experience_id=experience_id,
        visit_id=visit_id,
        recommendation_id=recommendation_id,
        signal_type=signal_type,
        signal_source=signal_source,
        dedup_key=dedup_key,
        rule_version=LEARNING_RULE_VERSION,
        is_active_for_learning=True,
        metadata_json=metadata or {},
    )
    db.add(sig)
    db.flush()
    return sig
