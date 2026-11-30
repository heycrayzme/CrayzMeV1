"""Share event instrumentation without exposing raw tokens or private payloads."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from app.analytics.events import emit_analytics_event
from app.models.enums import DiscoveryEventType


def log_share_event(
    db: Session,
    *,
    event_type: DiscoveryEventType,
    share_type: str,
    user_id: UUID | None = None,
    session_key: str | None = None,
    experience_id: UUID | None = None,
    campaign_code: str | None = None,
    channel: str | None = None,
    card_format: str | None = None,
    dedup_key: str | None = None,
) -> None:
    emit_analytics_event(
        db,
        event_type=event_type,
        user_id=user_id,
        session_key=session_key,
        experience_id=experience_id,
        dedup_key=dedup_key,
        metadata={
            "share_type": share_type,
            **({"campaign_code": campaign_code} if campaign_code else {}),
            **({"channel": channel} if channel else {}),
            **({"card_format": card_format} if card_format else {}),
        },
    )
