"""Growth campaign management, public landing resolution, and Founding Explorer issuance."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analytics.events import emit_analytics_event
from app.core.database import bind_rls_context
from app.growth.schemas import (
    CampaignCreateRequest,
    CampaignRead,
    CampaignUpdateRequest,
    PublicCampaignResponse,
)
from app.models.enums import (
    CampaignStatus,
    CampaignType,
    DiscoveryEventType,
    OnboardingStatus,
    UserRole,
)
from app.models.gamification import Achievement, UserAchievement
from app.models.growth import AcquisitionAttribution, CampaignEntitlement, GrowthCampaign
from app.models.users import User

FOUNDING_CAMPAIGN_CODE = "FOUNDING_EXPLORER_1000"


def seed_default_growth_campaigns(db: Session) -> None:
    """Idempotently seed the 7 INACTIVE Bengaluru launch campaign templates."""
    templates = [
        (
            "FOUNDING_EXPLORER_1000",
            "founding-explorer-1000",
            "Founding Explorer 1,000",
            CampaignType.FOUNDING_EXPLORER.value,
            "ORGANIC",
            "Exclusive early-adopter recognition for the first 1,000 Bengaluru explorers.",
            1000,
        ),
        (
            "BLR_WEEKEND_QR_PILOT",
            "blr-weekend-qr-pilot",
            "Bengaluru Weekend QR Pilot",
            CampaignType.ORGANIC_SOCIAL.value,
            "QR_POSTER",
            "Scan-to-discover curated weekend experiences across Bengaluru.",
            None,
        ),
        (
            "BLR_CAFES_AND_PARKS",
            "blr-cafes-and-parks",
            "Cafes & Parks Trail",
            CampaignType.PROVIDER_PARTNER.value,
            "LOCAL_PARTNERSHIP",
            "Thoughtful heritage walks, green retreats, and filter coffee stops.",
            None,
        ),
        (
            "BLR_CREATIVE_COMMUNITIES",
            "blr-creative-communities",
            "Creative Communities",
            CampaignType.APARTMENT_COMMUNITY.value,
            "COMMUNITY",
            "Weekend workshops, pottery, and sketching circles in Bengaluru.",
            None,
        ),
        (
            "BLR_PHOTOGRAPHY_WALKS",
            "blr-photography-walks",
            "Bengaluru Photography Walks",
            CampaignType.PERSONALITY_DISCOVERY.value,
            "COMMUNITY",
            "Golden-hour photo walks through Basavanagudi, Malleswaram, and Cubbon Park.",
            None,
        ),
        (
            "BLR_CAMPUS_EXPLORERS",
            "blr-campus-explorers",
            "Campus Explorers",
            CampaignType.COLLEGE.value,
            "CAMPUS",
            "Discover Bengaluru beyond routine with student-friendly DIY trails.",
            None,
        ),
        (
            "BLR_EARLY_REFERRAL",
            "blr-early-referral",
            "Early Explorer Invite",
            CampaignType.DIRECT_REFERRAL.value,
            "REFERRAL",
            "Invite friends to discover meaningful real-world experiences in Bengaluru.",
            None,
        ),
    ]
    for code, slug, name, ctype, channel, desc, cap in templates:
        existing = db.scalar(select(GrowthCampaign).where(GrowthCampaign.campaign_code == code))
        if existing is None:
            db.add(
                GrowthCampaign(
                    campaign_code=code,
                    campaign_slug=slug,
                    name=name,
                    campaign_type=ctype,
                    channel=channel,
                    public_description=desc,
                    cta_label="Discover my CRAYZ",
                    status=CampaignStatus.INACTIVE.value,
                    capacity=cap,
                )
            )
    db.flush()


def _assert_admin(user: User) -> None:
    if user.role != UserRole.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator privileges required for campaign operations.",
        )


def _to_read(c: GrowthCampaign) -> CampaignRead:
    return CampaignRead(
        id=c.id,
        campaign_code=c.campaign_code,
        campaign_slug=c.campaign_slug,
        name=c.name,
        campaign_type=CampaignType(c.campaign_type),
        channel=c.channel,
        public_description=c.public_description,
        cta_label=c.cta_label,
        status=CampaignStatus(c.status),
        capacity=c.capacity,
        issued_count=c.issued_count,
        starts_at=c.starts_at,
        ends_at=c.ends_at,
        attribution_policy_version=c.attribution_policy_version,
        created_at=c.created_at,
    )


def list_campaigns_admin(db: Session, *, actor: User) -> list[CampaignRead]:
    _assert_admin(actor)
    rows = db.scalars(select(GrowthCampaign).order_by(GrowthCampaign.created_at.asc())).all()
    return [_to_read(c) for c in rows]


def create_campaign_admin(
    db: Session, *, actor: User, payload: CampaignCreateRequest
) -> CampaignRead:
    _assert_admin(actor)
    existing = db.scalar(
        select(GrowthCampaign).where(
            (GrowthCampaign.campaign_code == payload.campaign_code)
            | (GrowthCampaign.campaign_slug == payload.campaign_slug)
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Campaign code or slug already exists.",
        )
    camp = GrowthCampaign(
        campaign_code=payload.campaign_code,
        campaign_slug=payload.campaign_slug,
        name=payload.name,
        campaign_type=payload.campaign_type.value,
        channel=payload.channel,
        public_description=payload.public_description,
        cta_label=payload.cta_label,
        status=payload.status.value,
        capacity=payload.capacity,
        starts_at=payload.starts_at,
        ends_at=payload.ends_at,
        created_by_user_id=actor.id,
    )
    db.add(camp)
    db.commit()
    db.refresh(camp)
    return _to_read(camp)


def update_campaign_admin(
    db: Session, *, actor: User, campaign_id: UUID, payload: CampaignUpdateRequest
) -> CampaignRead:
    _assert_admin(actor)
    camp = db.scalar(select(GrowthCampaign).where(GrowthCampaign.id == campaign_id))
    if camp is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found.")
    for field in ("name", "public_description", "cta_label", "capacity", "starts_at", "ends_at"):
        val = getattr(payload, field)
        if val is not None:
            setattr(camp, field, val)
    if payload.status is not None:
        camp.status = payload.status.value
    db.commit()
    db.refresh(camp)
    return _to_read(camp)


def get_public_campaign_by_slug(
    db: Session, *, slug: str, session_key: str | None = None
) -> PublicCampaignResponse:
    """Resolve a public campaign landing page and record guest first-touch if active."""
    try:
        bind_rls_context(db, auth_bootstrap=True)
        camp = db.scalar(select(GrowthCampaign).where(GrowthCampaign.campaign_slug == slug))
        if camp is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found.")
        now = datetime.now(UTC)
        is_active = (
            camp.status == CampaignStatus.ACTIVE.value
            and (camp.starts_at is None or camp.starts_at <= now)
            and (camp.ends_at is None or camp.ends_at >= now)
        )
        remaining = max(0, camp.capacity - camp.issued_count) if camp.capacity is not None else None
        cta_href = (
            "/onboarding"
            if camp.campaign_type
            in {CampaignType.FOUNDING_EXPLORER.value, CampaignType.PERSONALITY_DISCOVERY.value}
            else "/explore"
        )
        if is_active:
            emit_analytics_event(
                db,
                event_type=DiscoveryEventType.CAMPAIGN_LANDING_VIEWED,
                session_key=session_key,
                metadata={"campaign_code": camp.campaign_code, "channel": camp.channel},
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
                            attribution_type="CAMPAIGN",
                            campaign_id=camp.id,
                            first_touch_at=now,
                        )
                    )
            db.commit()

        return PublicCampaignResponse(
            active=is_active,
            campaign_code=camp.campaign_code,
            campaign_slug=camp.campaign_slug,
            name=camp.name,
            campaign_type=CampaignType(camp.campaign_type),
            public_description=camp.public_description,
            cta_label=camp.cta_label,
            cta_href=cta_href,
            remaining_spots=remaining if is_active else None,
            capacity=camp.capacity,
        )
    finally:
        bind_rls_context(db)


def try_award_founding_explorer(
    db: Session, *, user: User, is_synthetic: bool = False
) -> CampaignEntitlement | None:
    """Concurrency-safe Founding Explorer 1000 entitlement issuance under FOR UPDATE lock."""
    if is_synthetic or user.onboarding_status != OnboardingStatus.COMPLETED.value:
        return None
    if user.email and user.email.endswith("@example.invalid"):
        return None

    bind_rls_context(db, auth_bootstrap=True)
    camp = db.scalar(
        select(GrowthCampaign)
        .where(GrowthCampaign.campaign_code == FOUNDING_CAMPAIGN_CODE)
        .with_for_update()
    )
    if camp is None or camp.status != CampaignStatus.ACTIVE.value:
        return None
    now = datetime.now(UTC)
    if camp.starts_at and camp.starts_at > now:
        return None
    if camp.ends_at and camp.ends_at < now:
        return None

    existing = db.scalar(
        select(CampaignEntitlement).where(
            CampaignEntitlement.campaign_id == camp.id,
            CampaignEntitlement.user_id == user.id,
        )
    )
    if existing is not None:
        return existing

    if camp.capacity is not None and camp.issued_count >= camp.capacity:
        return None

    camp.issued_count += 1
    ent = CampaignEntitlement(
        campaign_id=camp.id,
        user_id=user.id,
        entitlement_code="FOUNDING_EXPLORER",
        sequence_number=camp.issued_count,
        status="ACTIVE",
        awarded_at=now,
    )
    db.add(ent)
    db.flush()

    ach = db.scalar(select(Achievement).where(Achievement.code == "FOUNDING_EXPLORER"))
    if ach is None:
        ach = Achievement(
            code="FOUNDING_EXPLORER",
            title="Founding Explorer",
            description="Part of the beginning — among Bengaluru's first 1,000 CRAYZME explorers.",
            criteria_summary="Qualify for the Founding Explorer 1000 launch campaign.",
            icon_key="founding-explorer",
            achievement_category="CAMPAIGN",
            rule_version="ach-v1.0.0",
        )
        db.add(ach)
        db.flush()

    ua = db.scalar(
        select(UserAchievement).where(
            UserAchievement.user_id == user.id,
            UserAchievement.achievement_id == ach.id,
        )
    )
    if ua is None:
        db.add(
            UserAchievement(
                user_id=user.id,
                achievement_id=ach.id,
                earned_at=now,
                status="ACTIVE",
                qualification_source="CAMPAIGN",
            )
        )
    elif ua.status != "ACTIVE":
        ua.status = "ACTIVE"
        ua.revoked_at = None

    emit_analytics_event(
        db,
        event_type=DiscoveryEventType.FOUNDING_EXPLORER_AWARDED,
        user_id=user.id,
        dedup_key=f"founding:{user.id}",
        metadata={"campaign_code": FOUNDING_CAMPAIGN_CODE},
    )
    return ent
