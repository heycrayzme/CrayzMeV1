"""Domain enumerations persisted as constrained string columns."""

from enum import StrEnum


class UserStatus(StrEnum):
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    DELETED = "DELETED"


class UserRole(StrEnum):
    EXPLORER = "EXPLORER"
    REVIEWER = "REVIEWER"
    ADMIN = "ADMIN"


class OnboardingStatus(StrEnum):
    NOT_STARTED = "NOT_STARTED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"


class ExplorationPreference(StrEnum):
    FAMILIAR = "FAMILIAR"
    BALANCED = "BALANCED"
    ADVENTUROUS = "ADVENTUROUS"


class ExperienceType(StrEnum):
    DIY = "DIY"
    HOSTED = "HOSTED"
    BOTH = "BOTH"


class ExperienceDifficulty(StrEnum):
    EASY = "EASY"
    MODERATE = "MODERATE"
    CHALLENGING = "CHALLENGING"
    EXPERT = "EXPERT"


class VerificationStatus(StrEnum):
    PENDING = "PENDING"
    VERIFIED = "VERIFIED"
    REJECTED = "REJECTED"
    NEEDS_REVIEW = "NEEDS_REVIEW"


class PublicationStatus(StrEnum):
    DRAFT = "DRAFT"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"
    VERIFIED = "VERIFIED"
    PUBLISHED = "PUBLISHED"
    ARCHIVED = "ARCHIVED"


class MediaType(StrEnum):
    IMAGE = "IMAGE"
    ILLUSTRATION = "ILLUSTRATION"
    VIDEO = "VIDEO"


class SourceType(StrEnum):
    OFFICIAL_SITE = "OFFICIAL_SITE"
    FIELD_VERIFICATION = "FIELD_VERIFICATION"
    GOVERNMENT_NOTICE = "GOVERNMENT_NOTICE"
    EDITORIAL_RESEARCH = "EDITORIAL_RESEARCH"


class RecommendationBucket(StrEnum):
    SAFE_BET = "SAFE_BET"
    ADJACENT = "ADJACENT"
    WILDCARD = "WILDCARD"


class JourneyStatus(StrEnum):
    SELECTED = "SELECTED"
    GOING = "GOING"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class CompletionVerificationStatus(StrEnum):
    PENDING = "PENDING"
    VERIFIED = "VERIFIED"
    REJECTED = "REJECTED"


class XPSourceType(StrEnum):
    ONBOARDING_COMPLETED = "ONBOARDING_COMPLETED"
    VISIT_VERIFIED = "VISIT_VERIFIED"
    PASSPORT_STAMP = "PASSPORT_STAMP"
    ACHIEVEMENT = "ACHIEVEMENT"
    FEEDBACK = "FEEDBACK"
    ADMIN_ADJUSTMENT = "ADMIN_ADJUSTMENT"


class AuditActorType(StrEnum):
    SYSTEM = "SYSTEM"
    USER = "USER"
    ADMIN = "ADMIN"
    SEED = "SEED"


class InformationReportType(StrEnum):
    INACCURATE_HOURS = "INACCURATE_HOURS"
    SAFETY_CONCERN = "SAFETY_CONCERN"
    ACCESS_CLOSED = "ACCESS_CLOSED"
    COST_CHANGE = "COST_CHANGE"
    OTHER = "OTHER"


class InformationReportStatus(StrEnum):
    OPEN = "OPEN"
    TRIAGED = "TRIAGED"
    RESOLVED = "RESOLVED"
    DISMISSED = "DISMISSED"
