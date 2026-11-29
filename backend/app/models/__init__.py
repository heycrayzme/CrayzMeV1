"""Export all ORM models for metadata registration and Alembic autogenerate."""

from app.models.base import Base
from app.models.catalogue import (
    Category,
    Experience,
    ExperienceCategory,
    ExperienceMedia,
    ExperienceSource,
)
from app.models.discovery import DiscoveryRequest, Recommendation
from app.models.gamification import Achievement, PassportStamp, UserAchievement, XPLedger
from app.models.governance import AuditEvent, InformationReport
from app.models.journeys import ExperienceVisit, Feedback, Journey
from app.models.users import User, UserIdentity, UserPreference

__all__ = [
    "Achievement",
    "AuditEvent",
    "Base",
    "Category",
    "DiscoveryRequest",
    "Experience",
    "ExperienceCategory",
    "ExperienceMedia",
    "ExperienceSource",
    "ExperienceVisit",
    "Feedback",
    "InformationReport",
    "Journey",
    "PassportStamp",
    "Recommendation",
    "User",
    "UserAchievement",
    "UserIdentity",
    "UserPreference",
    "XPLedger",
]
