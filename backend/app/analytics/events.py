"""Centralized typed behavioural event definitions and privacy-preserving emitter."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.logging import correlation_id_ctx
from app.models.discovery import DiscoveryAnalyticsEvent
from app.models.enums import DiscoveryEventType

EVENT_SCHEMA_VERSION = "evt-v1.0.0"

# Strict allowlist of metadata keys permitted in aggregate/pseudonymous analytics.
ALLOWED_ANALYTICS_METADATA_KEYS: frozenset[str] = frozenset(
    {
        "recommendation_count",
        "requested_categories",
        "requested_activities",
        "activity_gap",
        "motivations",
        "broad_locality",
        "budget_band",
        "time_band",
        "exact_match_available",
        "closest_match_available",
        "match_summary_type",
        "conflict_detected",
        "unfulfilled_reason_codes",
        "strategy_version",
        "bucket",
        "rank_order",
        "source_channel",
        "source_context",
        "referral_source",
        "provider_id",
        "reason_code",
        "dismissal_reason",
        "journey_id",
        "visit_id",
        "feedback_id",
        "verification_id",
        "passport_stamp_id",
        "verified_visit_count",
        "is_retrospective",
        "action",
        "category_slug",
        "xp_delta",
        "level",
        "achievement_code",
        "from_status",
        "to_status",
        "rescheduled",
        "preference_key",
        "share_type",
        "campaign_code",
        "campaign_id",
        "channel",
        "attribution_policy_version",
        "conversion_stage",
        "card_format",
    }
)


def sanitize_analytics_metadata(raw: dict[str, Any] | None) -> dict[str, object]:
    """Strip any non-allowlisted or potentially sensitive fields from analytics metadata."""
    if not raw:
        return {}
    cleaned: dict[str, object] = {}
    for key, val in raw.items():
        if key not in ALLOWED_ANALYTICS_METADATA_KEYS:
            continue
        if isinstance(val, str) and len(val) > 120:
            cleaned[key] = val[:120]
        elif isinstance(val, str | int | float | bool) or val is None:
            cleaned[key] = val
        elif isinstance(val, list):
            cleaned[key] = [
                (item[:80] if isinstance(item, str) else item)
                for item in val[:20]
                if isinstance(item, str | int | float | bool)
            ]
    return cleaned


def emit_analytics_event(
    db: Session,
    *,
    event_type: DiscoveryEventType | str,
    user_id: UUID | None = None,
    session_key: str | None = None,
    discovery_request_id: UUID | None = None,
    recommendation_id: UUID | None = None,
    experience_id: UUID | None = None,
    dedup_key: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> DiscoveryAnalyticsEvent:
    """Emit a schema-versioned, deduplicated, privacy-sanitized analytics event."""
    ev_type_val = event_type.value if isinstance(event_type, DiscoveryEventType) else event_type
    if dedup_key:
        existing = db.scalar(
            select(DiscoveryAnalyticsEvent).where(
                DiscoveryAnalyticsEvent.event_type == ev_type_val,
                DiscoveryAnalyticsEvent.dedup_key == dedup_key,
            )
        )
        if existing is not None:
            return existing

    corr_id = correlation_id_ctx.get()
    event = DiscoveryAnalyticsEvent(
        discovery_request_id=discovery_request_id,
        recommendation_id=recommendation_id,
        user_id=user_id,
        session_key=session_key,
        experience_id=experience_id,
        event_type=ev_type_val,
        schema_version=EVENT_SCHEMA_VERSION,
        correlation_id=corr_id if corr_id and corr_id != "-" else None,
        dedup_key=dedup_key,
        metadata_json=sanitize_analytics_metadata(metadata),
    )
    db.add(event)
    return event
