"""Persistent Ask CRAYZ conversation service with deterministic intent extraction (zero LLM)."""

import re
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import bind_rls_context
from app.core.exceptions import AppError, ResourceNotFoundError
from app.discovery.schemas import (
    DiscoveryRecommendationRequest,
    DiscoveryRecommendationResponse,
    GuestSessionPreferences,
    StructuredDiscoveryIntent,
)
from app.discovery.service import generate_recommendations
from app.models.discovery import (
    DiscoveryConversation,
    DiscoveryMessage,
    UserInterestAffinity,
)
from app.models.users import User, UserPreference
from app.schemas.common import StrictSchema

_CATEGORY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "nature": ("nature", "park", "garden", "trees", "lake", "peaceful", "green", "walk"),
    "wildlife": ("wildlife", "bird", "birding", "wetland"),
    "heritage": ("heritage", "history", "palace", "temple", "fort", "monument"),
    "culture": ("culture", "cultural", "stories", "storytelling"),
    "photography": ("photo", "photography", "camera", "sunrise", "sunset"),
    "food": ("food", "coffee", "breakfast", "kaapi", "eat", "cafe"),
    "creative-experiences": ("pottery", "clay", "paint", "painting", "art", "craft", "creative"),
    "science-learning": ("science", "museum", "planetarium", "space", "astronomy"),
    "wellness": ("wellness", "calm", "quiet", "relax", "mindful"),
    "local-exploration": ("local", "neighbourhood", "neighborhood", "street"),
    "adventure": ("trek", "trekking", "hike", "climb", "adventure"),
}

_LOCALITY_KEYWORDS: dict[str, str] = {
    "indiranagar": "Indiranagar",
    "koramangala": "Koramangala",
    "cubbon park": "Cubbon Park",
    "lalbagh": "Lalbagh",
    "jayanagar": "Jayanagar",
    "basavanagudi": "Basavanagudi",
    "malleswaram": "Malleswaram",
    "sadashivanagar": "Sadashivanagar",
    "whitefield": "Whitefield",
    "jakkur": "Jakkur",
}


class DiscoveryMessagePublic(StrictSchema):
    id: UUID
    role: str
    content: str
    extracted_intent_json: dict[str, object]
    discovery_request_id: UUID | None
    created_at: datetime


class DiscoveryConversationStateResponse(StrictSchema):
    conversation_id: UUID
    title: str
    temporary_overrides: dict[str, object]
    messages: list[DiscoveryMessagePublic]


class AskCrayzTurnRequest(StrictSchema):
    message: str = Field(min_length=1, max_length=500)
    conversation_id: UUID | None = None
    session_key: str | None = Field(default=None, max_length=128)
    quick_replies: list[str] = Field(default_factory=list, max_length=8)
    session_preferences: GuestSessionPreferences | None = None


class AskCrayzTurnResponse(StrictSchema):
    conversation: DiscoveryConversationStateResponse
    discovery_response: DiscoveryRecommendationResponse
    pending_permanent_update: dict[str, object] | None = None


class ConfirmPreferencesRequest(StrictSchema):
    overrides: dict[str, object] = Field(default_factory=dict)


def extract_deterministic_intent(
    message: str, quick_replies: list[str]
) -> tuple[dict[str, object], bool]:
    """Deterministically parse constraints from natural-language text (zero LLM)."""
    text_lower = message.lower()
    extracted: dict[str, object] = {}

    cats: list[str] = []
    for slug, keywords in _CATEGORY_KEYWORDS.items():
        if any(re.search(rf"\b{re.escape(kw)}\b", text_lower) for kw in keywords):
            cats.append(slug)
    if cats:
        extracted["requested_categories"] = cats

    for kw, loc in _LOCALITY_KEYWORDS.items():
        if kw in text_lower:
            extracted["starting_locality"] = loc
            break

    if re.search(r"\bfree\b|\bno cost\b|₹\s*0\b", text_lower):
        extracted["budget_max_minor"] = 0
    else:
        m_budget = re.search(r"(?:under|below|max|within|rs\.?|₹)\s*(\d{2,5})", text_lower)
        if m_budget:
            extracted["budget_max_minor"] = int(m_budget.group(1)) * 100

    m_hours = re.search(r"(\d+(?:\.\d+)?)\s*(?:hr|hrs|hour|hours)\b", text_lower)
    m_mins = re.search(r"(\d{2,3})\s*(?:min|mins|minutes)\b", text_lower)
    if m_hours:
        extracted["available_minutes"] = int(float(m_hours.group(1)) * 60)
    elif m_mins:
        extracted["available_minutes"] = int(m_mins.group(1))

    if any(w in text_lower for w in ("solo", "alone", "myself")):
        extracted["companion_mode"] = "SOLO"
    elif any(w in text_lower for w in ("family", "kids", "children")):
        extracted["companion_mode"] = "FAMILY"
    elif any(w in text_lower for w in ("friends", "group")):
        extracted["companion_mode"] = "FRIENDS"
    elif any(w in text_lower for w in ("partner", "couple", "date")):
        extracted["companion_mode"] = "PARTNER"

    if re.search(r"\bdiy\b|self-guided", text_lower):
        extracted["experience_format"] = "DIY"
    elif re.search(r"\bhosted\b|guided|workshop", text_lower):
        extracted["experience_format"] = "HOSTED"

    # Quick replies override/augment
    if "UNDER_500" in quick_replies and "budget_max_minor" not in extracted:
        extracted["budget_max_minor"] = 50000
    if "FAMILY_OUTING" in quick_replies and "companion_mode" not in extracted:
        extracted["companion_mode"] = "FAMILY"
    if "SOLO_ADVENTURE" in quick_replies and "companion_mode" not in extracted:
        extracted["companion_mode"] = "SOLO"
    if "SOMETHING_NEARBY" in quick_replies and "available_minutes" not in extracted:
        extracted["available_minutes"] = 120
    if "WEEKEND_ESCAPE" in quick_replies and "available_minutes" not in extracted:
        extracted["available_minutes"] = 480

    suggests_permanent = any(
        kw in text_lower
        for kw in ("always", "permanently", "save my", "remember my", "from now on")
    )
    return extracted, suggests_permanent


def _bind_scope(db: Session, *, user: User | None, session_key: str | None) -> str | None:
    if user is not None:
        bind_rls_context(db, user_id=user.id)
        return None
    clean_key = (session_key or "guest-default").strip()[:128]
    bind_rls_context(db, session_key=clean_key)
    return clean_key


def _get_or_create_conversation(
    db: Session,
    *,
    user: User | None,
    session_key: str | None,
    conversation_id: UUID | None = None,
) -> DiscoveryConversation:
    clean_key = _bind_scope(db, user=user, session_key=session_key)
    if conversation_id is not None:
        conv = db.get(DiscoveryConversation, conversation_id)
        if conv is None:
            raise ResourceNotFoundError("Conversation not found.")
        if user is not None and conv.user_id != user.id:
            raise AppError(
                message="Forbidden conversation access.", code="forbidden", status_code=403
            )
        if user is None and conv.session_key != clean_key:
            raise AppError(
                message="Forbidden conversation access.", code="forbidden", status_code=403
            )
        return conv

    stmt = select(DiscoveryConversation).order_by(DiscoveryConversation.created_at.desc())
    if user is not None:
        stmt = stmt.where(DiscoveryConversation.user_id == user.id)
    else:
        stmt = stmt.where(
            DiscoveryConversation.user_id.is_(None),
            DiscoveryConversation.session_key == clean_key,
        )
    conv = db.scalar(stmt)
    if conv is None:
        conv = DiscoveryConversation(
            user_id=user.id if user else None,
            session_key=None if user else clean_key,
            title="Ask CRAYZ",
            temporary_overrides={},
            last_intent_json={},
        )
        db.add(conv)
        db.flush()
    return conv


def _build_conv_state(
    db: Session, conv: DiscoveryConversation
) -> DiscoveryConversationStateResponse:
    msgs = db.scalars(
        select(DiscoveryMessage)
        .where(DiscoveryMessage.conversation_id == conv.id)
        .order_by(DiscoveryMessage.created_at.asc())
    ).all()
    return DiscoveryConversationStateResponse(
        conversation_id=conv.id,
        title=conv.title,
        temporary_overrides=dict(conv.temporary_overrides or {}),
        messages=[
            DiscoveryMessagePublic(
                id=m.id,
                role=m.role,
                content=m.content,
                extracted_intent_json=dict(m.extracted_intent_json or {}),
                discovery_request_id=m.discovery_request_id,
                created_at=m.created_at,
            )
            for m in msgs
        ],
    )


def get_active_conversation_state(
    db: Session, *, user: User | None, session_key: str | None
) -> DiscoveryConversationStateResponse:
    conv = _get_or_create_conversation(db, user=user, session_key=session_key)
    db.commit()
    return _build_conv_state(db, conv)


def process_ask_crayz_turn(
    db: Session,
    *,
    payload: AskCrayzTurnRequest,
    user: User | None,
) -> AskCrayzTurnResponse:
    conv = _get_or_create_conversation(
        db, user=user, session_key=payload.session_key, conversation_id=payload.conversation_id
    )
    extracted, suggests_permanent = extract_deterministic_intent(
        payload.message, payload.quick_replies
    )
    merged_overrides = dict(conv.temporary_overrides or {})
    merged_overrides.update(extracted)
    conv.temporary_overrides = merged_overrides
    conv.last_intent_json = merged_overrides

    db.add(
        DiscoveryMessage(
            conversation_id=conv.id,
            user_id=user.id if user else None,
            session_key=conv.session_key,
            role="USER",
            content=payload.message.strip(),
            extracted_intent_json=extracted,
        )
    )
    db.flush()

    intent = StructuredDiscoveryIntent(
        raw_query=payload.message.strip()[:300],
        starting_city="Bengaluru",
        starting_locality=(
            str(merged_overrides["starting_locality"])
            if merged_overrides.get("starting_locality")
            else None
        ),
        requested_categories=list(merged_overrides.get("requested_categories", [])),
        interests=list(merged_overrides.get("requested_categories", [])),
        available_minutes=(
            int(merged_overrides["available_minutes"])
            if merged_overrides.get("available_minutes") is not None
            else None
        ),
        budget_max_minor=(
            int(merged_overrides["budget_max_minor"])
            if merged_overrides.get("budget_max_minor") is not None
            else None
        ),
        companion_mode=(
            str(merged_overrides["companion_mode"])
            if merged_overrides.get("companion_mode")
            else None
        ),
        experience_format=(
            str(merged_overrides["experience_format"])
            if merged_overrides.get("experience_format")
            else None
        ),
        quick_replies=payload.quick_replies,
    )

    disc_response = generate_recommendations(
        db,
        request=DiscoveryRecommendationRequest(
            intent=intent,
            session_preferences=payload.session_preferences,
            session_key=conv.session_key,
        ),
        user=user,
    )

    # Re-bind scope (generate_recommendations committed) and append assistant turn
    _bind_scope(db, user=user, session_key=conv.session_key)
    db.add(
        DiscoveryMessage(
            conversation_id=conv.id,
            user_id=user.id if user else None,
            session_key=conv.session_key,
            role="ASSISTANT",
            content=disc_response.status_message,
            extracted_intent_json=extracted,
            discovery_request_id=disc_response.discovery_request_id,
        )
    )
    db.commit()

    pending = (
        merged_overrides if (suggests_permanent and user is not None and merged_overrides) else None
    )
    return AskCrayzTurnResponse(
        conversation=_build_conv_state(db, conv),
        discovery_response=disc_response,
        pending_permanent_update=pending,
    )


def confirm_permanent_preferences(
    db: Session,
    *,
    conversation_id: UUID,
    payload: ConfirmPreferencesRequest,
    user: User,
) -> DiscoveryConversationStateResponse:
    bind_rls_context(db, user_id=user.id)
    conv = db.get(DiscoveryConversation, conversation_id)
    if conv is None or conv.user_id != user.id:
        raise ResourceNotFoundError("Conversation not found.")

    to_apply = payload.overrides or dict(conv.temporary_overrides or {})
    pref = db.scalar(select(UserPreference).where(UserPreference.user_id == user.id))
    if pref is None:
        pref = UserPreference(user_id=user.id)
        db.add(pref)

    if to_apply.get("requested_categories"):
        cats = [str(c) for c in list(to_apply["requested_categories"])]
        pref.preferred_categories = cats
        for slug in cats:
            aff = db.scalar(
                select(UserInterestAffinity).where(
                    UserInterestAffinity.user_id == user.id,
                    UserInterestAffinity.category_slug == slug,
                )
            )
            if aff is None:
                db.add(
                    UserInterestAffinity(
                        user_id=user.id,
                        category_slug=slug,
                        affinity_score=Decimal("0.8000"),
                        source="EXPLICIT",
                        sample_count=1,
                    )
                )
            else:
                aff.affinity_score = Decimal("0.8500")
                aff.source = "EXPLICIT"
                aff.sample_count += 1

    if to_apply.get("budget_max_minor") is not None:
        pref.budget_max_minor = int(to_apply["budget_max_minor"])
    if to_apply.get("available_minutes") is not None:
        pref.preferred_duration_minutes = int(to_apply["available_minutes"])
    if to_apply.get("companion_mode"):
        pref.preferred_companion_modes = [str(to_apply["companion_mode"])]
    if to_apply.get("experience_format"):
        pref.preferred_experience_format = str(to_apply["experience_format"])
    if to_apply.get("starting_locality"):
        pref.preferred_locality = str(to_apply["starting_locality"])

    db.add(
        DiscoveryMessage(
            conversation_id=conv.id,
            user_id=user.id,
            role="SYSTEM",
            content="Confirmed and saved these preferences to your profile.",
            extracted_intent_json=to_apply,
        )
    )
    db.commit()
    return _build_conv_state(db, conv)


def reset_conversation_context(
    db: Session, *, conversation_id: UUID, user: User | None, session_key: str | None
) -> DiscoveryConversationStateResponse:
    conv = _get_or_create_conversation(
        db, user=user, session_key=session_key, conversation_id=conversation_id
    )
    conv.temporary_overrides = {}
    conv.last_intent_json = {}
    db.add(
        DiscoveryMessage(
            conversation_id=conv.id,
            user_id=user.id if user else None,
            session_key=conv.session_key,
            role="SYSTEM",
            content="Cleared temporary session preferences. Back to your saved defaults.",
            extracted_intent_json={},
        )
    )
    db.commit()
    return _build_conv_state(db, conv)
