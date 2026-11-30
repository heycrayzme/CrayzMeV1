"""Authenticated sharing preview, explicit-consent creation, management, and card rendering."""

from __future__ import annotations

import threading
from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import bind_rls_context
from app.models.enums import DiscoveryEventType, ShareStatus, ShareType
from app.models.growth import CampaignEntitlement, PublicShare
from app.models.users import User
from app.sharing.card_renderer import CardFormat, render_share_card_png
from app.sharing.events import log_share_event
from app.sharing.policies import (
    CARD_TEMPLATE_VERSION,
    CONSENT_POLICY_VERSION,
    PAYLOAD_SCHEMA_VERSION,
    build_allowlisted_projection,
    generate_opaque_token,
    hash_share_token,
)
from app.sharing.schemas import (
    ShareCreatedResponse,
    ShareCreateRequest,
    ShareEligibilityResponse,
    SharePreviewRequest,
    SharePreviewResponse,
    ShareSummaryRead,
)

_IDEMPOTENCY_LOCK = threading.Lock()
_IDEMPOTENCY_CACHE: dict[tuple[str, str], tuple[ShareCreatedResponse, datetime]] = {}
_IDEMPOTENCY_TTL = timedelta(minutes=15)


def get_share_eligibility(db: Session, *, user: User) -> ShareEligibilityResponse:
    bind_rls_context(db, user_id=user.id)
    has_personality = bool(user.preferred_display_personality or user.crayz_personality_type)
    ent = db.scalar(
        select(CampaignEntitlement).where(
            CampaignEntitlement.user_id == user.id,
            CampaignEntitlement.entitlement_code == "FOUNDING_EXPLORER",
            CampaignEntitlement.status == "ACTIVE",
        )
    )
    return ShareEligibilityResponse(
        has_personality=has_personality,
        has_founding_explorer=ent is not None,
    )


def _to_summary(share: PublicShare) -> ShareSummaryRead:
    return ShareSummaryRead(
        id=share.id,
        share_type=ShareType(share.share_type),
        status=ShareStatus(share.status),
        source_entity_type=share.source_entity_type,
        source_entity_id=share.source_entity_id,
        public_payload=share.public_payload,
        consented_at=share.consented_at,
        expires_at=share.expires_at,
        revoked_at=share.revoked_at,
        created_at=share.created_at,
        suggested_filename=f"crayzme-{share.share_type.lower().replace('_', '-')}.png",
    )


def preview_share(db: Session, *, user: User, payload: SharePreviewRequest) -> SharePreviewResponse:
    """Build an allowlisted share preview without publishing a public share."""
    source_type, source_id, public_payload, fname = build_allowlisted_projection(
        db,
        user=user,
        share_type=payload.share_type,
        source_id=payload.source_id,
        optional_fields=payload.optional_fields,
        allow_dev_preview=True,
    )
    log_share_event(
        db,
        event_type=DiscoveryEventType.SHARE_PREVIEW_OPENED,
        share_type=payload.share_type.value,
        user_id=user.id,
        campaign_code=payload.campaign_code,
    )
    db.commit()
    is_dev = bool(public_payload.get("is_development_content"))
    return SharePreviewResponse(
        share_type=payload.share_type,
        source_entity_type=source_type,
        source_entity_id=source_id,
        payload_schema_version=PAYLOAD_SCHEMA_VERSION,
        card_template_version=CARD_TEMPLATE_VERSION,
        public_payload=public_payload,
        suggested_filename=fname,
        is_development_content=is_dev,
        public_link_allowed=not is_dev,
        public_link_restriction_reason=(
            "Public link sharing is restricted to independently verified experiences. "
            "You can still preview and download this development card locally."
            if is_dev
            else None
        ),
    )


def create_public_share(
    db: Session, *, user: User, payload: ShareCreateRequest
) -> ShareCreatedResponse:
    """Persist an explicitly consented public share with a >=192-bit opaque token."""
    if not payload.consent_confirmed:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Explicit publication consent is required to create a public share link.",
        )

    now = datetime.now(UTC)
    if payload.idempotency_key:
        cache_key = (str(user.id), payload.idempotency_key)
        with _IDEMPOTENCY_LOCK:
            expired_keys = [
                k for k, (_, ts) in _IDEMPOTENCY_CACHE.items() if now - ts > _IDEMPOTENCY_TTL
            ]
            for k in expired_keys:
                _IDEMPOTENCY_CACHE.pop(k, None)
            cached = _IDEMPOTENCY_CACHE.get(cache_key)
            if cached is not None:
                return cached[0]

    source_type, source_id, public_payload, fname = build_allowlisted_projection(
        db,
        user=user,
        share_type=payload.share_type,
        source_id=payload.source_id,
        optional_fields=payload.optional_fields,
        allow_dev_preview=False,
    )
    opaque_token = generate_opaque_token()
    digest = hash_share_token(opaque_token)
    expires_at = now + timedelta(days=payload.expires_in_days)

    share = PublicShare(
        owner_user_id=user.id,
        share_type=payload.share_type.value,
        source_entity_type=source_type,
        source_entity_id=source_id,
        token_digest=digest,
        public_payload=public_payload,
        payload_schema_version=PAYLOAD_SCHEMA_VERSION,
        card_template_version=CARD_TEMPLATE_VERSION,
        status=ShareStatus.ACTIVE.value,
        consent_policy_version=CONSENT_POLICY_VERSION,
        consented_at=now,
        expires_at=expires_at,
        campaign_code=payload.campaign_code,
    )
    db.add(share)
    db.flush()
    log_share_event(
        db,
        event_type=DiscoveryEventType.PUBLIC_SHARE_CREATED,
        share_type=payload.share_type.value,
        user_id=user.id,
        campaign_code=payload.campaign_code,
        dedup_key=f"share_created:{share.id}",
    )
    db.commit()
    db.refresh(share)

    base_url = get_settings().public_base_url.rstrip("/")
    response = ShareCreatedResponse(
        **_to_summary(share).model_dump(),
        opaque_token=opaque_token,
        public_url=f"{base_url}/s/{opaque_token}",
    )
    if payload.idempotency_key:
        with _IDEMPOTENCY_LOCK:
            _IDEMPOTENCY_CACHE[(str(user.id), payload.idempotency_key)] = (response, now)
    return response


def list_my_shares(db: Session, *, user: User) -> list[ShareSummaryRead]:
    bind_rls_context(db, user_id=user.id)
    shares = db.scalars(
        select(PublicShare)
        .where(PublicShare.owner_user_id == user.id)
        .order_by(PublicShare.created_at.desc())
    ).all()
    return [_to_summary(sh) for sh in shares]


def get_my_share(db: Session, *, user: User, share_id: UUID) -> ShareSummaryRead:
    bind_rls_context(db, user_id=user.id)
    share = db.scalar(
        select(PublicShare).where(PublicShare.id == share_id, PublicShare.owner_user_id == user.id)
    )
    if share is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Share not found.")
    return _to_summary(share)


def revoke_my_share(db: Session, *, user: User, share_id: UUID) -> ShareSummaryRead:
    bind_rls_context(db, user_id=user.id)
    share = db.scalar(
        select(PublicShare).where(PublicShare.id == share_id, PublicShare.owner_user_id == user.id)
    )
    if share is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Share not found.")
    if share.status == ShareStatus.ACTIVE.value:
        share.status = ShareStatus.REVOKED.value
        share.revoked_at = datetime.now(UTC)
        share.revocation_reason_code = "USER_REVOKED"
        log_share_event(
            db,
            event_type=DiscoveryEventType.PUBLIC_SHARE_REVOKED,
            share_type=share.share_type,
            user_id=user.id,
            dedup_key=f"share_revoked:{share.id}",
        )
        db.commit()
        db.refresh(share)
    return _to_summary(share)


def render_my_share_image(
    db: Session, *, user: User, share_id: UUID, card_format: CardFormat = "square"
) -> tuple[bytes, str]:
    bind_rls_context(db, user_id=user.id)
    share = db.scalar(
        select(PublicShare).where(PublicShare.id == share_id, PublicShare.owner_user_id == user.id)
    )
    if share is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Share not found.")
    if share.status != ShareStatus.ACTIVE.value:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Only active shares can be rendered."
        )
    png = render_share_card_png(
        share_type=share.share_type,
        public_payload=share.public_payload,
        card_format=card_format,
    )
    log_share_event(
        db,
        event_type=DiscoveryEventType.SHARE_IMAGE_DOWNLOADED,
        share_type=share.share_type,
        user_id=user.id,
        card_format=card_format,
    )
    db.commit()
    return png, f"crayzme-{share.share_type.lower().replace('_', '-')}-{card_format}.png"


def render_preview_image(
    db: Session, *, user: User, payload: SharePreviewRequest, card_format: CardFormat = "square"
) -> tuple[bytes, str]:
    """Render a local downloadable card PNG directly from preview without creating a public link."""
    _, _, public_payload, fname = build_allowlisted_projection(
        db,
        user=user,
        share_type=payload.share_type,
        source_id=payload.source_id,
        optional_fields=payload.optional_fields,
        allow_dev_preview=True,
    )
    png = render_share_card_png(
        share_type=payload.share_type.value,
        public_payload=public_payload,
        card_format=card_format,
    )
    log_share_event(
        db,
        event_type=DiscoveryEventType.SHARE_IMAGE_DOWNLOADED,
        share_type=payload.share_type.value,
        user_id=user.id,
        card_format=card_format,
    )
    db.commit()
    return png, fname
