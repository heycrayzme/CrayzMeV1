"""Controlled public share token resolver with source revalidation (no private leakage)."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import bind_rls_context
from app.models.catalogue import Experience
from app.models.enums import (
    DiscoveryEventType,
    PassportStampStatus,
    PublicationStatus,
    ShareStatus,
    ShareType,
    VerificationStatus,
)
from app.models.gamification import Achievement, PassportStamp, UserAchievement
from app.models.growth import CampaignEntitlement, PublicShare
from app.sharing.card_renderer import CardFormat, render_share_card_png
from app.sharing.events import log_share_event
from app.sharing.policies import hash_share_token
from app.sharing.schemas import PublicShareResolutionResponse


def _is_source_still_valid(db: Session, share: PublicShare) -> bool:
    """Revalidate that the underlying Passport stamp, achievement, or experience is still valid."""
    if share.share_type == ShareType.PASSPORT_STAMP.value:
        try:
            stamp_id = UUID(share.source_entity_id)
        except ValueError:
            return False
        stamp = db.scalar(select(PassportStamp).where(PassportStamp.id == stamp_id))
        if stamp is None or stamp.status != PassportStampStatus.ACTIVE.value:
            return False
        exp = db.scalar(select(Experience).where(Experience.id == stamp.canonical_experience_id))
        return bool(
            exp
            and exp.publication_status == PublicationStatus.PUBLISHED.value
            and not exp.is_suspended
        )

    if share.share_type == ShareType.ACHIEVEMENT_CARD.value:
        ua = db.scalar(
            select(UserAchievement)
            .join(Achievement, Achievement.id == UserAchievement.achievement_id)
            .where(
                UserAchievement.user_id == share.owner_user_id,
                Achievement.code == share.source_entity_id,
            )
        )
        return bool(ua and ua.status == "ACTIVE")

    if share.share_type == ShareType.EXPERIENCE_RECOMMENDATION.value:
        try:
            exp_id = UUID(share.source_entity_id)
        except ValueError:
            return False
        exp = db.scalar(select(Experience).where(Experience.id == exp_id))
        return bool(
            exp
            and exp.publication_status == PublicationStatus.PUBLISHED.value
            and exp.verification_status == VerificationStatus.VERIFIED.value
            and not exp.is_suspended
        )

    if share.share_type == ShareType.FOUNDING_EXPLORER.value:
        try:
            ent_id = UUID(share.source_entity_id)
        except ValueError:
            return False
        ent = db.scalar(select(CampaignEntitlement).where(CampaignEntitlement.id == ent_id))
        return bool(ent and ent.status == "ACTIVE")

    return share.share_type == ShareType.PERSONALITY_CARD.value


def _resolve_active_share(db: Session, *, token: str) -> PublicShare | None:
    bind_rls_context(db, auth_bootstrap=True)
    digest = hash_share_token(token)
    share = db.scalar(select(PublicShare).where(PublicShare.token_digest == digest))
    if share is None:
        return None
    now = datetime.now(UTC)
    if share.status == ShareStatus.ACTIVE.value and share.expires_at <= now:
        share.status = ShareStatus.EXPIRED.value
        log_share_event(
            db,
            event_type=DiscoveryEventType.PUBLIC_SHARE_EXPIRED,
            share_type=share.share_type,
            dedup_key=f"share_exp:{share.id}",
        )
        db.commit()
        return None
    if share.status != ShareStatus.ACTIVE.value:
        return None
    if not _is_source_still_valid(db, share):
        share.status = ShareStatus.REVOKED.value
        share.revoked_at = now
        share.revocation_reason_code = "SOURCE_INVALIDATED"
        share.public_payload = {}
        db.commit()
        return None
    return share


def resolve_public_share(db: Session, *, token: str) -> PublicShareResolutionResponse:
    """Resolve an opaque public share token into an allowlisted public projection."""
    try:
        share = _resolve_active_share(db, token=token)
        if share is None:
            return PublicShareResolutionResponse(
                available=False,
                status="UNAVAILABLE",
                cta_label="Explore Bengaluru with CRAYZME",
                cta_href="/onboarding",
                message="This shared card is no longer available.",
            )

        log_share_event(
            db,
            event_type=DiscoveryEventType.PUBLIC_SHARE_VIEWED,
            share_type=share.share_type,
            campaign_code=share.campaign_code,
        )
        db.commit()

        exp_slug = share.public_payload.get("experience_slug")
        cta_href = (
            f"/experiences/{exp_slug}" if isinstance(exp_slug, str) and exp_slug else "/onboarding"
        )
        return PublicShareResolutionResponse(
            available=True,
            share_type=ShareType(share.share_type),
            status="ACTIVE",
            public_payload=share.public_payload,
            cta_label=str(share.public_payload.get("cta_text") or "Discover your CRAYZ"),
            cta_href=cta_href,
        )
    finally:
        bind_rls_context(db)


def render_public_share_image(
    db: Session, *, token: str, card_format: CardFormat = "square"
) -> bytes:
    """Render deterministic PNG bytes for an active, revalidated public share."""
    try:
        share = _resolve_active_share(db, token=token)
        if share is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="This shared card is no longer available.",
            )
        return render_share_card_png(
            share_type=share.share_type,
            public_payload=share.public_payload,
            card_format=card_format,
        )
    finally:
        bind_rls_context(db)
