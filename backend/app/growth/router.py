"""Authenticated referral, public campaign/attribution, and admin growth endpoints."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header

from app.api.deps import DbSessionDep
from app.auth.dependencies import CurrentUserDep
from app.discovery.router import enforce_discovery_rate_limit
from app.growth.analytics import get_growth_summary_admin
from app.growth.attribution import claim_guest_attribution_on_auth
from app.growth.campaign_service import (
    _assert_admin,
    create_campaign_admin,
    get_public_campaign_by_slug,
    list_campaigns_admin,
    update_campaign_admin,
)
from app.growth.referral_service import (
    create_referral_link,
    list_my_referrals,
    resolve_referral_code,
    revoke_my_referral,
)
from app.growth.schemas import (
    AttributionClaimRequest,
    AttributionClaimResponse,
    CampaignCreateRequest,
    CampaignRead,
    CampaignUpdateRequest,
    PublicCampaignResponse,
    PublicReferralResolutionResponse,
    ReferralCreatedResponse,
    ReferralCreateRequest,
    ReferralLinkRead,
)

me_referrals_router = APIRouter(prefix="/me/referrals", tags=["referrals"])
public_growth_router = APIRouter(prefix="/public", tags=["public-growth"])
admin_growth_router = APIRouter(prefix="/admin", tags=["admin-growth"])


@me_referrals_router.post(
    "",
    response_model=ReferralCreatedResponse,
    status_code=201,
    dependencies=[Depends(enforce_discovery_rate_limit)],
)
def post_create_referral(
    payload: ReferralCreateRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
) -> ReferralCreatedResponse:
    return create_referral_link(db, user=user, payload=payload)


@me_referrals_router.get("", response_model=list[ReferralLinkRead])
def get_my_referrals(db: DbSessionDep, user: CurrentUserDep) -> list[ReferralLinkRead]:
    return list_my_referrals(db, user=user)


@me_referrals_router.post("/{referral_id}/revoke", response_model=ReferralLinkRead)
def post_revoke_referral(
    referral_id: UUID, db: DbSessionDep, user: CurrentUserDep
) -> ReferralLinkRead:
    return revoke_my_referral(db, user=user, referral_id=referral_id)


@public_growth_router.get(
    "/campaigns/{slug}",
    response_model=PublicCampaignResponse,
    dependencies=[Depends(enforce_discovery_rate_limit)],
)
def get_public_campaign(
    slug: str,
    db: DbSessionDep,
    x_discovery_session: Annotated[str | None, Header(max_length=128)] = None,
) -> PublicCampaignResponse:
    return get_public_campaign_by_slug(db, slug=slug, session_key=x_discovery_session)


@public_growth_router.get(
    "/referrals/{code}",
    response_model=PublicReferralResolutionResponse,
    dependencies=[Depends(enforce_discovery_rate_limit)],
)
def get_public_referral(
    code: str,
    db: DbSessionDep,
    x_discovery_session: Annotated[str | None, Header(max_length=128)] = None,
) -> PublicReferralResolutionResponse:
    return resolve_referral_code(db, code=code, session_key=x_discovery_session)


@public_growth_router.post(
    "/attribution/claim",
    response_model=AttributionClaimResponse,
)
def post_claim_attribution(
    payload: AttributionClaimRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
) -> AttributionClaimResponse:
    return claim_guest_attribution_on_auth(db, user=user, payload=payload)


@admin_growth_router.get("/campaigns", response_model=list[CampaignRead])
def get_admin_campaigns(db: DbSessionDep, user: CurrentUserDep) -> list[CampaignRead]:
    return list_campaigns_admin(db, actor=user)


@admin_growth_router.post("/campaigns", response_model=CampaignRead, status_code=201)
def post_admin_campaign(
    payload: CampaignCreateRequest, db: DbSessionDep, user: CurrentUserDep
) -> CampaignRead:
    return create_campaign_admin(db, actor=user, payload=payload)


@admin_growth_router.patch("/campaigns/{campaign_id}", response_model=CampaignRead)
def patch_admin_campaign(
    campaign_id: UUID,
    payload: CampaignUpdateRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
) -> CampaignRead:
    return update_campaign_admin(db, actor=user, campaign_id=campaign_id, payload=payload)


@admin_growth_router.get("/growth/summary")
def get_admin_growth_summary(db: DbSessionDep, user: CurrentUserDep) -> dict[str, object]:
    _assert_admin(user)
    return get_growth_summary_admin(db)
