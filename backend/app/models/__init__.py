"""Export all ORM models for metadata registration and Alembic autogenerate."""

from app.models.base import Base
from app.models.catalogue import (
    Category,
    Experience,
    ExperienceCategory,
    ExperienceMedia,
    ExperienceReview,
    ExperienceSource,
    Provider,
)
from app.models.discovery import (
    DiscoveryAnalyticsEvent,
    DiscoveryConversation,
    DiscoveryMessage,
    DiscoveryRequest,
    Recommendation,
    UserExperienceSignal,
    UserInterestAffinity,
)
from app.models.gamification import Achievement, PassportStamp, UserAchievement, XPLedger
from app.models.governance import AuditEvent, InformationReport
from app.models.journeys import ExperienceVisit, Feedback, Journey
from app.models.users import User, UserIdentity, UserPreference

__all__ = [
    "Achievement",
    "AuditEvent",
    "Base",
    "Category",
    "DiscoveryAnalyticsEvent",
    "DiscoveryConversation",
    "DiscoveryMessage",
    "DiscoveryRequest",
    "Experience",
    "ExperienceCategory",
    "ExperienceMedia",
    "ExperienceReview",
    "ExperienceSource",
    "ExperienceVisit",
    "Feedback",
    "InformationReport",
    "Journey",
    "PassportStamp",
    "Provider",
    "Recommendation",
    "User",
    "UserAchievement",
    "UserExperienceSignal",
    "UserIdentity",
    "UserInterestAffinity",
    "UserPreference",
    "XPLedger",
]
