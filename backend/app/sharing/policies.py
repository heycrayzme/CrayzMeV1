"""Allowlisted public share projections, token hashing, and branding metadata."""

from __future__ import annotations

import hashlib
import secrets
from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.database import bind_rls_context
from app.discovery.eligibility import is_dev_approval_runtime_allowed
from app.models.catalogue import Experience, ExperienceCategory
from app.models.enums import (
    PassportStampStatus,
    PublicationStatus,
    ShareType,
    VerificationStatus,
)
from app.models.gamification import Achievement, PassportStamp, UserAchievement
from app.models.growth import CampaignEntitlement
from app.models.users import User, UserPreference
from app.onboarding.personality_rules import PERSONALITY_DEFINITIONS
from app.sharing.schemas import ShareOptionalFields

CONSENT_POLICY_VERSION = "consent-v1.0.0"
PAYLOAD_SCHEMA_VERSION = "share-v1.0.0"
CARD_TEMPLATE_VERSION = "card-v1.0.0"

PERSONALITY_BRANDING: dict[str, dict[str, str]] = {
    "NATURE_EXPLORER": {
        "tagline": "Forests, hills & living landscapes",
        "accent": "#2E7D32",
        "bg": "#153D2C",
        "motif": "forest",
    },
    "ADRENALINE_SEEKER": {
        "tagline": "Mountains, trails & bold movement",
        "accent": "#C7EA46",
        "bg": "#132E23",
        "motif": "mountain",
    },
    "CULTURE_HUNTER": {
        "tagline": "Heritage, architecture & living stories",
        "accent": "#E8B931",
        "bg": "#23362B",
        "motif": "heritage",
    },
    "CREATIVE_SOUL": {
        "tagline": "Artistic shapes, craft & colour",
        "accent": "#F4845F",
        "bg": "#1E3A2F",
        "motif": "creative",
    },
    "FOOD_WANDERER": {
        "tagline": "Local flavours & neighbourhood gems",
        "accent": "#F6AA1C",
        "bg": "#1C352A",
        "motif": "food",
    },
    "SOCIAL_EXPLORER": {
        "tagline": "Connection, gatherings & shared energy",
        "accent": "#A3E635",
        "bg": "#163B2D",
        "motif": "social",
    },
    "MINDFUL_WANDERER": {
        "tagline": "Calm, balance & restorative spaces",
        "accent": "#86EFAC",
        "bg": "#14372B",
        "motif": "mindful",
    },
    "CURIOUS_NOMAD": {
        "tagline": "Exploration, direction & new corners",
        "accent": "#7DD3FC",
        "bg": "#123429",
        "motif": "compass",
    },
    "WILDCARD_EXPLORER": {
        "tagline": "Curiosity & unexpected discoveries",
        "accent": "#C7EA46",
        "bg": "#183C2E",
        "motif": "spark",
    },
}


def generate_opaque_token(nbytes: int = 24) -> str:
    """Generate a cryptographically random opaque capability token (>= 192 bits)."""
    return secrets.token_urlsafe(nbytes)


def hash_share_token(token: str) -> str:
    """Compute SHA-256 hex digest for storage without retaining raw tokens."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _slugify_filename(text: str) -> str:
    cleaned = "".join(ch.lower() if ch.isalnum() else "-" for ch in text).strip("-")
    while "--" in cleaned:
        cleaned = cleaned.replace("--", "-")
    return cleaned[:48] or "card"


def _format_month_year(dt: datetime | None = None) -> str:
    return (dt or datetime.now(UTC)).strftime("%B %Y")


def build_allowlisted_projection(
    db: Session,
    *,
    user: User,
    share_type: ShareType,
    source_id: str | None,
    optional_fields: ShareOptionalFields,
    allow_dev_preview: bool = False,
) -> tuple[str, str, dict[str, object], str]:
    """Validate source ownership/eligibility and return an allowlisted public projection.

    Returns (source_entity_type, source_entity_id, public_payload, suggested_filename).
    """
    bind_rls_context(db, user_id=user.id)

    if share_type == ShareType.PERSONALITY_CARD:
        p_id = user.preferred_display_personality or user.crayz_personality_type
        if not p_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Complete onboarding to discover your CRAYZ personality before sharing.",
            )
        defn = next((d for d in PERSONALITY_DEFINITIONS if d.id == p_id), None)
        if defn is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Personality definition not found."
            )
        brand = PERSONALITY_BRANDING.get(defn.id, PERSONALITY_BRANDING["WILDCARD_EXPLORER"])
        payload: dict[str, object] = {
            "brand": "CRAYZME",
            "personality_id": defn.id,
            "personality_name": defn.display_name,
            "short_description": defn.short_description,
            "tagline": brand["tagline"],
            "visual_theme": brand["motif"],
            "accent_color": brand["accent"],
            "bg_color": brand["bg"],
            "cta_text": "Discover your CRAYZ",
            "caption_suggestions": [
                "Less scrolling. More living.",
                "What's your CRAYZ?",
                "Experiences beyond routine.",
            ],
        }
        if optional_fields.include_display_name and user.display_name:
            payload["display_name"] = user.display_name[:60]
        if optional_fields.include_month_year:
            payload["month_year"] = _format_month_year(
                user.onboarding_completed_at or user.created_at
            )
        fname = f"crayzme-{_slugify_filename(defn.display_name)}.png"
        return "user_personality", defn.id, payload, fname

    if share_type == ShareType.PASSPORT_STAMP:
        if not source_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Passport stamp ID is required.",
            )
        try:
            stamp_uuid = UUID(source_id)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Invalid Passport stamp ID.",
            ) from exc
        stamp = db.scalar(
            select(PassportStamp).where(
                PassportStamp.id == stamp_uuid,
                PassportStamp.user_id == user.id,
            )
        )
        if stamp is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Passport stamp not found."
            )
        if stamp.status != PassportStampStatus.ACTIVE.value:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Only active verified Passport stamps can be shared.",
            )
        exp = db.scalar(select(Experience).where(Experience.id == stamp.canonical_experience_id))
        if exp is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Associated experience was not found.",
            )
        if exp.is_suspended:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This experience is currently suspended and cannot be shared.",
            )
        if exp.publication_status == PublicationStatus.ARCHIVED.value:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This experience is archived and cannot be shared.",
            )
        if exp.publication_status != PublicationStatus.PUBLISHED.value:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This experience is currently unavailable for public sharing.",
            )
        payload = {
            "brand": "CRAYZME",
            "title": stamp.experience_title_snapshot or exp.title,
            "category_slug": stamp.category_snapshot or "local-exploration",
            "verified_label": "Verified by CRAYZME",
            "general_location": exp.locality or exp.city,
            "experience_slug": exp.slug,
            "cta_text": "Explore this experience",
        }
        if optional_fields.include_display_name and user.display_name:
            payload["display_name"] = user.display_name[:60]
        if optional_fields.include_month_year:
            my = _format_month_year(stamp.first_verified_at)
            payload["participated_month_year"] = my
            payload["month_year"] = my
        fname = f"crayzme-{_slugify_filename(exp.title)}.png"
        return "passport_stamp", str(stamp.id), payload, fname

    if share_type == ShareType.ACHIEVEMENT_CARD:
        if not source_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Achievement code is required.",
            )
        ua = db.scalar(
            select(UserAchievement)
            .join(Achievement, Achievement.id == UserAchievement.achievement_id)
            .where(
                UserAchievement.user_id == user.id,
                Achievement.code == source_id,
            )
        )
        if ua is None or ua.status != "ACTIVE":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Only currently earned active achievements can be shared.",
            )
        ach = db.scalar(select(Achievement).where(Achievement.id == ua.achievement_id))
        assert ach is not None
        pref = db.scalar(select(UserPreference).where(UserPreference.user_id == user.id))
        payload = {
            "brand": "CRAYZME",
            "achievement_code": ach.code,
            "achievement_title": ach.title,
            "description": ach.description,
            "milestone_label": ach.achievement_category.title(),
            "icon_key": ach.icon_key or "award",
            "cta_text": "Discover your CRAYZ",
            "respect_reduced_motion": bool(pref.disable_celebratory_animations) if pref else False,
        }
        if optional_fields.include_display_name and user.display_name:
            payload["display_name"] = user.display_name[:60]
        if optional_fields.include_month_year:
            payload["month_year"] = _format_month_year(ua.earned_at)
        fname = f"crayzme-{_slugify_filename(ach.title)}.png"
        return "user_achievement", ach.code, payload, fname

    if share_type == ShareType.EXPERIENCE_RECOMMENDATION:
        if not source_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Experience ID is required.",
            )
        try:
            exp_uuid = UUID(source_id)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Invalid experience ID.",
            ) from exc
        exp = db.scalar(
            select(Experience)
            .options(
                selectinload(Experience.category_links).selectinload(ExperienceCategory.category)
            )
            .where(Experience.id == exp_uuid)
        )
        if exp is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Experience not found.",
            )
        if exp.is_suspended:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This experience is currently suspended and cannot be shared.",
            )
        if exp.publication_status == PublicationStatus.ARCHIVED.value:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This experience is archived and cannot be shared.",
            )

        is_verified_published = (
            exp.publication_status == PublicationStatus.PUBLISHED.value
            and exp.verification_status == VerificationStatus.VERIFIED.value
            and exp.last_verified_at is not None
        )
        is_dev_approved_allowed = (
            is_dev_approval_runtime_allowed()
            and exp.is_dev_approved
            and exp.dev_approved_at is not None
            and exp.publication_status
            in {
                PublicationStatus.PUBLISHED.value,
                PublicationStatus.DRAFT.value,
                PublicationStatus.REVIEW_REQUIRED.value,
            }
        )

        if not is_verified_published:
            if is_dev_approved_allowed and allow_dev_preview:
                pass
            elif is_dev_approved_allowed:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "Public link sharing is restricted to independently verified "
                        "experiences. You can still preview and download this development "
                        "card locally."
                    ),
                )
            elif exp.publication_status != PublicationStatus.PUBLISHED.value:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="This experience is not published and cannot be shared.",
                )
            else:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "This experience is awaiting independent verification "
                        "before it can be shared."
                    ),
                )

        primary_cat = next(
            (lk.category.name for lk in exp.category_links if lk.is_primary),
            exp.category_links[0].category.name if exp.category_links else "Experience",
        )
        payload = {
            "brand": "CRAYZME",
            "experience_slug": exp.slug,
            "title": exp.title,
            "short_description": exp.short_description,
            "category_name": primary_cat,
            "general_location": exp.locality or exp.city,
            "duration_minutes": exp.estimated_duration_minutes,
            "cost_type": exp.cost_type,
            "estimated_cost_min_minor": exp.estimated_cost_min_minor,
            "estimated_cost_max_minor": exp.estimated_cost_max_minor,
            "safety_notice": exp.safety_information,
            "cta_text": "Find your own CRAYZ",
        }
        if not is_verified_published:
            payload["is_development_content"] = True
            payload["development_notice"] = (
                "Development preview — not independently verified for public sharing."
            )
        if optional_fields.include_display_name and user.display_name:
            payload["display_name"] = user.display_name[:60]
        if optional_fields.include_month_year:
            payload["month_year"] = _format_month_year()
        fname = f"crayzme-{_slugify_filename(exp.title)}.png"
        return "experience", str(exp.id), payload, fname

    if share_type == ShareType.FOUNDING_EXPLORER:
        ent = db.scalar(
            select(CampaignEntitlement).where(
                CampaignEntitlement.user_id == user.id,
                CampaignEntitlement.entitlement_code == "FOUNDING_EXPLORER",
                CampaignEntitlement.status == "ACTIVE",
            )
        )
        if ent is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Founding Explorer badge is not active for this account.",
            )
        payload = {
            "brand": "CRAYZME",
            "badge_title": "Founding Explorer",
            "headline": "Part of the beginning.",
            "subtitle": "Among Bengaluru's first 1,000 CRAYZME explorers.",
            "cta_text": "Discover your CRAYZ",
        }
        if optional_fields.include_display_name and user.display_name:
            payload["display_name"] = user.display_name[:60]
        if optional_fields.include_month_year:
            payload["month_year"] = _format_month_year(ent.created_at)
        return "campaign_entitlement", str(ent.id), payload, "crayzme-founding-explorer.png"

    raise HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Unsupported share type."
    )
