"""Top-level API router registration."""

from fastapi import APIRouter

from app.api.v1 import categories, experiences, health, platform
from app.auth.router import auth_router, me_router

root_router = APIRouter()
root_router.include_router(health.router)

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(auth_router)
api_v1_router.include_router(me_router)
api_v1_router.include_router(categories.router)
api_v1_router.include_router(experiences.router)
api_v1_router.include_router(platform.router)

root_router.include_router(api_v1_router)
