"""Cryptographically opaque, revocable personal referral link service."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analytics.events import emit_analytics_event
from app.core.config import get_settings
from app.core.database import bind_rls_context
from app.growth.schemas import (
    PublicReferralResolutionResponse,
    ReferralCreatedResponse,
    ReferralCreateRequest,
    ReferralLinkRead,
)
from app.models.enums import DiscoveryEventType
from app.models.growth import AcquisitionAttribution, ReferralLink
from app.models.users import User
from app.sharing.policies import generate_opaque_token, hash_share_token


def _to_read(link: ReferralLink) -> ReferralLinkRead:
    return ReferralLinkRead(
        id=link.id,
        code_hint=link.code_hint,
        status=link.status,
        expires_at=link.expires_at,
        revoked_at=link.revoked_at,
        campaign_code=link.campaign_code,
        created_at=link.created_at,
    )


def create_referral_link(
    db: Session, *, user: User, payload: ReferralCreateRequest
) -> ReferralCreatedResponse:
    bind_rls_context(db, user_id=user.id)
    cfg = get_settings()
    opaque_code = generate_opaque_token(24)
    digest = hash_share_token(opaque_code)
    now = datetime.now(UTC)

    link = ReferralLink(
        owner_user_id=user.id,
        code_digest=digest,
        code_hint=f"{opaque_code[:4]}...",
        status="ACTIVE",
        expires_at=now + timedelta(days=cfg.referral_default_expiry_days),
        campaign_code=payload.campaign_code,
    )
    db.add(link)
    db.flush()
    emit_analytics_event(
        db,
        event_type=DiscoveryEventType.REFERRAL_LINK_CREATED,
        user_id=user.id,
        dedup_key=f"ref_created:{link.id}",
        metadata={"campaign_code": payload.campaign_code} if payload.campaign_code else {},
    )
    db.commit()
    db.refresh(link)
    base_url = cfg.public_base_url.rstrip("/")
    return ReferralCreatedResponse(
        **_to_read(link).model_dump(),
        opaque_code=opaque_code,
        referral_url=f"{base_url}/r/{opaque_code}",
    )


def list_my_referrals(db: Session, *, user: User) -> list[ReferralLinkRead]:
    bind_rls_context(db, user_id=user.id)
    links = db.scalars(
        select(ReferralLink)
        .where(ReferralLink.owner_user_id == user.id)
        .order_by(ReferralLink.created_at.desc())
    ).all()
    return [_to_read(lnk) for lnk in links]


def revoke_my_referral(db: Session, *, user: User, referral_id: UUID) -> ReferralLinkRead:
    bind_rls_context(db, user_id=user.id)
    link = db.scalar(
        select(ReferralLink).where(
            ReferralLink.id == referral_id, ReferralLink.owner_user_id == user.id
        )
    )
    if link is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Referral link not found."
        )
    if link.status == "ACTIVE":
        link.status = "REVOKED"
        link.revoked_at = datetime.now(UTC)
        db.commit()
        db.refresh(link)
    return _to_read(link)


def resolve_referral_code(
    db: Session, *, code: str, session_key: str | None = None
) -> PublicReferralResolutionResponse:
    """Validate referral code without exposing inviter identity and record guest touch."""
    try:
        bind_rls_context(db, auth_bootstrap=True)
        digest = hash_share_token(code)
        link = db.scalar(select(ReferralLink).where(ReferralLink.code_digest == digest))
        now = datetime.now(UTC)
        if link is None or link.status != "ACTIVE" or link.expires_at <= now:
            if link is not None and link.status == "ACTIVE" and link.expires_at <= now:
                link.status = "EXPIRED"
                db.commit()
            return PublicReferralResolutionResponse(
                valid=False,
                status="UNAVAILABLE",
                message="This invitation link is no longer active.",
            )

        emit_analytics_event(
            db,
            event_type=DiscoveryEventType.REFERRAL_LINK_OPENED,
            session_key=session_key,
            metadata={"channel": "REFERRAL"},
        )
        if session_key:
            existing = db.scalar(
                select(AcquisitionAttribution).where(
                    AcquisitionAttribution.session_key == session_key
                )
            )
            if existing is None:
                db.add(
                    AcquisitionAttribution(
                        session_key=session_key,
                        attribution_type="REFERRAL",
                        referral_link_id=link.id,
                        first_touch_at=now,
                    )
                )
        db.commit()
        return PublicReferralResolutionResponse(
            valid=True,
            status="ACTIVE",
            cta_label="Discover your CRAYZ",
            cta_href="/onboarding",
            message="You've been invited to discover Bengaluru experiences beyond routine.",
        )
    finally:
        bind_rls_context(db)
