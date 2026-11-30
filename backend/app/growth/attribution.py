"""First-touch 30-day acquisition attribution policy and lifecycle conversion hooks."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analytics.events import emit_analytics_event
from app.core.config import get_settings
from app.core.database import bind_rls_context
from app.growth.schemas import AttributionClaimRequest, AttributionClaimResponse
from app.models.enums import DiscoveryEventType
from app.models.growth import AcquisitionAttribution, GrowthCampaign, ReferralLink
from app.models.users import User
from app.sharing.policies import hash_share_token

ATTRIBUTION_POLICY_VERSION = "attr-v1.0.0"


def claim_guest_attribution_on_auth(
    db: Session,
    *,
    user: User,
    payload: AttributionClaimRequest,
    is_synthetic: bool = False,
) -> AttributionClaimResponse:
    """Attach a single primary acquisition attribution for a newly registered account."""
    bind_rls_context(db, auth_bootstrap=True)
    existing = db.scalar(
        select(AcquisitionAttribution).where(AcquisitionAttribution.user_id == user.id)
    )
    if existing is not None:
        return AttributionClaimResponse(
            attributed=True,
            attribution_type=existing.attribution_type,
            attribution_policy_version=existing.attribution_policy_version,
        )

    now = datetime.now(UTC)
    window_cutoff = now - timedelta(days=get_settings().attribution_window_days)

    # 1. Check matching guest session touch (cannot claim another session's touch)
    guest_touch: AcquisitionAttribution | None = None
    if payload.session_key:
        guest_touch = db.scalar(
            select(AcquisitionAttribution).where(
                AcquisitionAttribution.session_key == payload.session_key,
                AcquisitionAttribution.user_id.is_(None),
            )
        )
        if guest_touch is not None:
            if guest_touch.first_touch_at < window_cutoff:
                guest_touch = None
            elif guest_touch.referral_link_id is not None:
                ref = db.scalar(
                    select(ReferralLink).where(ReferralLink.id == guest_touch.referral_link_id)
                )
                if (
                    ref is None
                    or ref.owner_user_id == user.id
                    or ref.status != "ACTIVE"
                    or ref.expires_at <= now
                ):
                    guest_touch = None

    if guest_touch is not None:
        guest_touch.user_id = user.id
        guest_touch.attributed_at = now
        guest_touch.is_synthetic = is_synthetic
        ev = (
            DiscoveryEventType.REFERRAL_SIGNUP_ATTRIBUTED
            if guest_touch.attribution_type == "REFERRAL"
            else DiscoveryEventType.CAMPAIGN_SIGNUP_ATTRIBUTED
        )
        emit_analytics_event(
            db,
            event_type=ev,
            user_id=user.id,
            dedup_key=f"attr_signup:{user.id}",
            metadata={"attribution_policy_version": ATTRIBUTION_POLICY_VERSION},
        )
        db.commit()
        return AttributionClaimResponse(
            attributed=True,
            attribution_type=guest_touch.attribution_type,
            attribution_policy_version=ATTRIBUTION_POLICY_VERSION,
        )

    # 2. Direct referral_code on signup (if valid, active, non-self)
    if payload.referral_code:
        digest = hash_share_token(payload.referral_code)
        ref = db.scalar(select(ReferralLink).where(ReferralLink.code_digest == digest))
        if (
            ref is not None
            and ref.owner_user_id != user.id
            and ref.status == "ACTIVE"
            and ref.expires_at > now
        ):
            attr = AcquisitionAttribution(
                user_id=user.id,
                session_key=payload.session_key,
                attribution_type="REFERRAL",
                referral_link_id=ref.id,
                first_touch_at=now,
                attributed_at=now,
                is_synthetic=is_synthetic,
            )
            db.add(attr)
            emit_analytics_event(
                db,
                event_type=DiscoveryEventType.REFERRAL_SIGNUP_ATTRIBUTED,
                user_id=user.id,
                dedup_key=f"attr_signup:{user.id}",
                metadata={"attribution_policy_version": ATTRIBUTION_POLICY_VERSION},
            )
            db.commit()
            return AttributionClaimResponse(
                attributed=True,
                attribution_type="REFERRAL",
                attribution_policy_version=ATTRIBUTION_POLICY_VERSION,
            )

    # 3. Direct campaign_slug on signup (only if campaign is ACTIVE)
    if payload.campaign_slug:
        camp = db.scalar(
            select(GrowthCampaign).where(GrowthCampaign.campaign_slug == payload.campaign_slug)
        )
        if camp is not None and camp.status == "ACTIVE":
            attr = AcquisitionAttribution(
                user_id=user.id,
                session_key=payload.session_key,
                attribution_type="CAMPAIGN",
                campaign_id=camp.id,
                first_touch_at=now,
                attributed_at=now,
                is_synthetic=is_synthetic,
            )
            db.add(attr)
            emit_analytics_event(
                db,
                event_type=DiscoveryEventType.CAMPAIGN_SIGNUP_ATTRIBUTED,
                user_id=user.id,
                dedup_key=f"attr_signup:{user.id}",
                metadata={
                    "campaign_code": camp.campaign_code,
                    "attribution_policy_version": ATTRIBUTION_POLICY_VERSION,
                },
            )
            db.commit()
            return AttributionClaimResponse(
                attributed=True,
                attribution_type="CAMPAIGN",
                attribution_policy_version=ATTRIBUTION_POLICY_VERSION,
            )

    return AttributionClaimResponse(attributed=False)


def mark_attribution_stage(db: Session, *, user_id: UUID, stage: str) -> None:
    """Record onboarding, first discovery, or first completed experience on attribution."""
    bind_rls_context(db, auth_bootstrap=True)
    attr = db.scalar(
        select(AcquisitionAttribution).where(AcquisitionAttribution.user_id == user_id)
    )
    if attr is None:
        return
    now = datetime.now(UTC)
    if stage == "ONBOARDING_COMPLETED" and attr.onboarding_completed_at is None:
        attr.onboarding_completed_at = now
        ev = (
            DiscoveryEventType.REFERRAL_ONBOARDING_COMPLETED
            if attr.attribution_type == "REFERRAL"
            else DiscoveryEventType.CAMPAIGN_ONBOARDING_COMPLETED
        )
        emit_analytics_event(db, event_type=ev, user_id=user_id, dedup_key=f"attr_onb:{user_id}")
    elif stage == "FIRST_DISCOVERY" and attr.first_discovery_at is None:
        attr.first_discovery_at = now
        emit_analytics_event(
            db,
            event_type=DiscoveryEventType.REFERRAL_FIRST_DISCOVERY,
            user_id=user_id,
            dedup_key=f"attr_disc:{user_id}",
        )
    elif stage == "FIRST_EXPERIENCE_COMPLETED" and attr.first_completed_experience_at is None:
        attr.first_completed_experience_at = now
        emit_analytics_event(
            db,
            event_type=DiscoveryEventType.REFERRAL_FIRST_EXPERIENCE_COMPLETED,
            user_id=user_id,
            dedup_key=f"attr_comp:{user_id}",
        )
