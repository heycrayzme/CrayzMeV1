"""Configurable retention and idempotent cleanup for conversations and guest sessions."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import bind_rls_context, build_engine, build_session_factory
from app.models.discovery import (
    DiscoveryConversation,
    DiscoveryMessage,
    DiscoveryRequest,
)


@dataclass(slots=True)
class ConversationRetentionReport:
    dry_run: bool
    expired_messages_count: int
    expired_conversations_count: int
    expired_guest_requests_count: int


def compute_retention_expiry(
    *,
    is_authenticated: bool,
    settings: Settings | None = None,
    now: datetime | None = None,
) -> datetime:
    cfg = settings or get_settings()
    base = now or datetime.now(UTC)
    days = cfg.conversation_retention_days if is_authenticated else cfg.guest_session_retention_days
    return base + timedelta(days=days)


def cleanup_expired_conversations_and_guests(
    db: Session,
    *,
    dry_run: bool = False,
    now: datetime | None = None,
    settings: Settings | None = None,
) -> ConversationRetentionReport:
    """Idempotently expire/delete raw conversation messages and guest discovery sessions.

    Preserves structured UserExperienceSignal and UserInterestAffinity independently.
    """
    cfg = settings or get_settings()
    ref_now = now or datetime.now(UTC)
    guest_cutoff = ref_now - timedelta(days=cfg.guest_session_retention_days)

    bind_rls_context(db, auth_bootstrap=True)

    expired_msg_ids = list(
        db.scalars(
            select(DiscoveryMessage.id).where(
                or_(
                    DiscoveryMessage.retained_until <= ref_now,
                    (DiscoveryMessage.user_id.is_(None))
                    & (DiscoveryMessage.created_at <= guest_cutoff),
                )
            )
        ).all()
    )

    expired_conv_ids = list(
        db.scalars(
            select(DiscoveryConversation.id).where(
                or_(
                    DiscoveryConversation.retained_until <= ref_now,
                    (DiscoveryConversation.user_id.is_(None))
                    & (DiscoveryConversation.created_at <= guest_cutoff),
                )
            )
        ).all()
    )

    expired_guest_req_ids = list(
        db.scalars(
            select(DiscoveryRequest.id).where(
                DiscoveryRequest.user_id.is_(None),
                DiscoveryRequest.created_at <= guest_cutoff,
            )
        ).all()
    )

    if not dry_run:
        if expired_msg_ids:
            db.execute(delete(DiscoveryMessage).where(DiscoveryMessage.id.in_(expired_msg_ids)))
        if expired_conv_ids:
            db.execute(
                delete(DiscoveryConversation).where(DiscoveryConversation.id.in_(expired_conv_ids))
            )
        if expired_guest_req_ids:
            db.execute(
                delete(DiscoveryRequest).where(DiscoveryRequest.id.in_(expired_guest_req_ids))
            )
        db.commit()

    return ConversationRetentionReport(
        dry_run=dry_run,
        expired_messages_count=len(expired_msg_ids),
        expired_conversations_count=len(expired_conv_ids),
        expired_guest_requests_count=len(expired_guest_req_ids),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Clean up expired CRAYZME conversations.")
    parser.add_argument("--dry-run", action="store_true", help="Report counts without deleting.")
    args = parser.parse_args()

    settings = get_settings()
    engine = build_engine(settings)
    factory = build_session_factory(engine)
    try:
        with factory() as db:
            report = cleanup_expired_conversations_and_guests(
                db, dry_run=args.dry_run, settings=settings
            )
            print(
                f"dry_run={report.dry_run} expired_messages={report.expired_messages_count} "
                f"expired_conversations={report.expired_conversations_count} "
                f"expired_guest_requests={report.expired_guest_requests_count}"
            )
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
