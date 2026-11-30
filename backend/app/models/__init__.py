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
from app.models.gamification import (
    Achievement,
    CompletionVerificationRequest,
    PassportStamp,
    ReviewerAssignment,
    RewardEntitlement,
    UserAchievement,
    VerificationDecisionLog,
    VerificationEvidence,
    XPLedger,
)
from app.models.governance import AuditEvent, InformationReport
from app.models.growth import (
    AcquisitionAttribution,
    CampaignEntitlement,
    GrowthCampaign,
    PublicShare,
    ReferralLink,
)
from app.models.journeys import ExperienceVisit, Feedback, Journey, JourneyTransitionLog
from app.models.users import User, UserIdentity, UserPreference

__all__ = [
    "Achievement",
    "AcquisitionAttribution",
    "AuditEvent",
    "Base",
    "CampaignEntitlement",
    "Category",
    "CompletionVerificationRequest",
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
    "GrowthCampaign",
    "InformationReport",
    "Journey",
    "JourneyTransitionLog",
    "PassportStamp",
    "Provider",
    "PublicShare",
    "Recommendation",
    "ReferralLink",
    "ReviewerAssignment",
    "RewardEntitlement",
    "User",
    "UserAchievement",
    "UserExperienceSignal",
    "UserIdentity",
    "UserInterestAffinity",
    "UserPreference",
    "VerificationDecisionLog",
    "VerificationEvidence",
    "XPLedger",
]
