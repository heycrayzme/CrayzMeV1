"""Share revocation cascade and retention cleanup."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from app.core.database import bind_rls_context
from app.models.enums import ShareStatus
from app.models.growth import PublicShare


@dataclass(slots=True)
class ShareRetentionReport:
    dry_run: bool
    expired_count: int
    purged_count: int


def revoke_shares_for_source(
    db: Session,
    *,
    owner_user_id: UUID,
    source_entity_type: str,
    source_entity_id: str,
    reason_code: str,
) -> int:
    """Invalidate active public shares when their underlying stamp or achievement is revoked."""
    bind_rls_context(db, auth_bootstrap=True)
    shares = db.scalars(
        select(PublicShare).where(
            PublicShare.owner_user_id == owner_user_id,
            PublicShare.source_entity_type == source_entity_type,
            PublicShare.source_entity_id == source_entity_id,
            PublicShare.status == ShareStatus.ACTIVE.value,
        )
    ).all()
    now = datetime.now(UTC)
    for sh in shares:
        sh.status = ShareStatus.REVOKED.value
        sh.revoked_at = now
        sh.revocation_reason_code = reason_code
    return len(shares)


def revoke_all_user_shares(
    db: Session, *, user_id: UUID, reason_code: str = "ACCOUNT_DELETED"
) -> int:
    """Immediately revoke and scrub public projections for a deleted account."""
    bind_rls_context(db, auth_bootstrap=True)
    shares = db.scalars(select(PublicShare).where(PublicShare.owner_user_id == user_id)).all()
    now = datetime.now(UTC)
    for sh in shares:
        if sh.status == ShareStatus.ACTIVE.value:
            sh.status = ShareStatus.REVOKED.value
            sh.revoked_at = now
            sh.revocation_reason_code = reason_code
        sh.public_payload = {}
    return len(shares)


def cleanup_expired_and_revoked_shares(
    db: Session,
    *,
    dry_run: bool = False,
    now: datetime | None = None,
    grace_days: int = 7,
) -> ShareRetentionReport:
    """Mark expired shares and purge stale revoked/expired projections idempotently."""
    ref_now = now or datetime.now(UTC)
    purge_cutoff = ref_now - timedelta(days=grace_days)
    bind_rls_context(db, auth_bootstrap=True)

    newly_expired = db.scalars(
        select(PublicShare).where(
            PublicShare.status == ShareStatus.ACTIVE.value,
            PublicShare.expires_at <= ref_now,
        )
    ).all()
    if not dry_run:
        for sh in newly_expired:
            sh.status = ShareStatus.EXPIRED.value
            sh.public_payload = {}

    purge_ids = list(
        db.scalars(
            select(PublicShare.id).where(
                or_(
                    (PublicShare.status == ShareStatus.REVOKED.value)
                    & (PublicShare.revoked_at <= purge_cutoff),
                    (PublicShare.status == ShareStatus.EXPIRED.value)
                    & (PublicShare.expires_at <= purge_cutoff),
                )
            )
        ).all()
    )
    if not dry_run and purge_ids:
        db.execute(delete(PublicShare).where(PublicShare.id.in_(purge_ids)))
    if not dry_run:
        db.commit()

    return ShareRetentionReport(
        dry_run=dry_run,
        expired_count=len(newly_expired),
        purged_count=len(purge_ids),
    )
