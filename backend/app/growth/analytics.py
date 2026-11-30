"""Restricted aggregate organic growth analytics (zero private user data)."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import bind_rls_context
from app.growth.campaign_service import FOUNDING_CAMPAIGN_CODE
from app.models.discovery import DiscoveryAnalyticsEvent
from app.models.enums import DiscoveryEventType, ShareStatus
from app.models.growth import (
    AcquisitionAttribution,
    CampaignEntitlement,
    GrowthCampaign,
    PublicShare,
)
from app.models.users import User


def get_growth_summary_admin(db: Session) -> dict[str, object]:
    """Return aggregate sharing, referral, and Founding Explorer metrics (excluding synthetic)."""
    try:
        bind_rls_context(db, auth_bootstrap=True)
        total_active_shares = int(
            db.scalar(
                select(func.count(PublicShare.id)).where(
                    PublicShare.status == ShareStatus.ACTIVE.value
                )
            )
            or 0
        )

        def _count_ev(ev: DiscoveryEventType) -> int:
            return int(
                db.scalar(
                    select(func.count(DiscoveryAnalyticsEvent.id)).where(
                        DiscoveryAnalyticsEvent.event_type == ev.value
                    )
                )
                or 0
            )

        attributions = db.scalars(
            select(AcquisitionAttribution).where(
                AcquisitionAttribution.user_id.is_not(None),
                AcquisitionAttribution.is_synthetic.is_(False),
            )
        ).all()
        eligible_users = int(
            db.scalar(select(func.count(User.id)).where(User.status == "ACTIVE")) or 0
        )
        founding_camp = db.scalar(
            select(GrowthCampaign).where(GrowthCampaign.campaign_code == FOUNDING_CAMPAIGN_CODE)
        )
        founding_active = int(
            db.scalar(
                select(func.count(CampaignEntitlement.id)).where(
                    CampaignEntitlement.entitlement_code == "FOUNDING_EXPLORER",
                    CampaignEntitlement.status == "ACTIVE",
                )
            )
            or 0
        )

        return {
            "eligible_users": eligible_users,
            "active_public_shares": total_active_shares,
            "share_previews": _count_ev(DiscoveryEventType.SHARE_PREVIEW_OPENED),
            "shares_created": _count_ev(DiscoveryEventType.PUBLIC_SHARE_CREATED),
            "images_downloaded": _count_ev(DiscoveryEventType.SHARE_IMAGE_DOWNLOADED),
            "public_share_views": _count_ev(DiscoveryEventType.PUBLIC_SHARE_VIEWED),
            "referral_link_opens": _count_ev(DiscoveryEventType.REFERRAL_LINK_OPENED),
            "attributed_registrations": len(attributions),
            "attributed_onboarding_completed": sum(
                1 for a in attributions if a.onboarding_completed_at is not None
            ),
            "attributed_first_discovery": sum(
                1 for a in attributions if a.first_discovery_at is not None
            ),
            "attributed_first_completed_experience": sum(
                1 for a in attributions if a.first_completed_experience_at is not None
            ),
            "founding_explorer": {
                "status": founding_camp.status if founding_camp else "INACTIVE",
                "capacity": founding_camp.capacity if founding_camp else 1000,
                "issued_count": founding_active,
            },
        }
    finally:
        bind_rls_context(db)
