"""Top-level API router registration."""

from fastapi import APIRouter

from app.admin.router import router as admin_router
from app.api.v1 import categories, experiences, health, platform
from app.auth.router import auth_router, me_router
from app.discovery.commerce_router import commerce_router
from app.discovery.pulse import pulse_router
from app.discovery.router import router as discovery_router
from app.gamification.router import gamification_router
from app.growth.router import admin_growth_router, me_referrals_router, public_growth_router
from app.journeys.router import router as journeys_router
from app.onboarding.router import onboarding_me_router, onboarding_public_router
from app.partner.router import partner_router
from app.passport.innovations import passport_innovations_router
from app.passport.router import passport_admin_router, passport_me_router, reviewer_router
from app.sharing.router import me_shares_router, public_shares_router

root_router = APIRouter()
root_router.include_router(health.router)

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(admin_router)
api_v1_router.include_router(auth_router)
api_v1_router.include_router(me_router)
api_v1_router.include_router(discovery_router)
api_v1_router.include_router(commerce_router)
api_v1_router.include_router(pulse_router)
api_v1_router.include_router(onboarding_public_router)
api_v1_router.include_router(onboarding_me_router)
api_v1_router.include_router(gamification_router)
api_v1_router.include_router(journeys_router)
api_v1_router.include_router(passport_me_router)
api_v1_router.include_router(passport_innovations_router)
api_v1_router.include_router(partner_router)
api_v1_router.include_router(reviewer_router)
api_v1_router.include_router(passport_admin_router)
api_v1_router.include_router(me_shares_router)
api_v1_router.include_router(public_shares_router)
api_v1_router.include_router(me_referrals_router)
api_v1_router.include_router(public_growth_router)
api_v1_router.include_router(admin_growth_router)
api_v1_router.include_router(categories.router)
api_v1_router.include_router(experiences.router)
api_v1_router.include_router(platform.router)

root_router.include_router(api_v1_router)
