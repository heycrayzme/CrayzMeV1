"""Deterministic Ask CRAYZ lifecycle command parser, date resolver, and HMAC confirmation."""
# ruff: noqa: E501

from __future__ import annotations

import hashlib
import hmac
import json
import re
import secrets
import threading
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import bind_rls_context
from app.journeys.schemas import (
    CompleteJourneyRequest,
    PlanExperienceRequest,
    RecordBookingRequest,
    RetrospectiveVisitRequest,
    SaveJourneyRequest,
    StartExperienceRequest,
)
from app.journeys.service import (
    cancel_journey,
    complete_journey,
    create_retrospective_visit,
    get_journey_dashboard,
    plan_experience,
    record_user_booking,
    save_journey,
    start_experience,
)
from app.models.catalogue import Experience
from app.models.discovery import DiscoveryConversation
from app.models.enums import CompletionVerificationStatus, JourneyStatus
from app.models.gamification import PassportStamp
from app.models.journeys import ExperienceVisit, Journey
from app.models.users import User
from app.services.catalogue_service import _eligible_experience_filters

IST = ZoneInfo("Asia/Kolkata")
_USED_NONCE_LOCK = threading.Lock()
_USED_NONCES: set[str] = set()

_WEEKDAYS = {
    "monday": 0,
    "tuesday": 1,
    "wednesday": 2,
    "thursday": 3,
    "friday": 4,
    "saturday": 5,
    "sunday": 6,
}


class LifecycleConfirmationPayload(BaseModel):
    confirmation_token: str
    action: str
    experience_id: str
    experience_title: str
    resolved_date_iso: str | None = None
    resolved_date_label: str | None = None
    prompt: str


class ConfirmLifecycleRequest(BaseModel):
    confirmation_token: str = Field(min_length=16, max_length=2048)
    override_date: str | None = Field(default=None, max_length=32)


class ConfirmLifecycleResponse(BaseModel):
    status: str
    message: str
    action: str
    journey_id: UUID | None = None
    visit_id: UUID | None = None
    redirect_href: str = "/journey"


def _signing_secret() -> bytes:
    settings = get_settings()
    raw = (
        settings.secret_key
        if hasattr(settings, "secret_key") and settings.secret_key
        else "crayzme-dev-lifecycle-secret"
    )
    return str(raw).encode("utf-8")


def _sign_token(data: dict[str, Any]) -> str:
    payload_bytes = json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8")
    sig = hmac.new(_signing_secret(), payload_bytes, hashlib.sha256).hexdigest()
    import base64

    b64 = base64.urlsafe_b64encode(payload_bytes).decode("ascii")
    return f"{b64}.{sig}"


def _verify_token(token: str) -> dict[str, Any]:
    import base64

    try:
        b64, sig = token.split(".", 1)
        payload_bytes = base64.urlsafe_b64decode(b64.encode("ascii"))
        expected = hmac.new(_signing_secret(), payload_bytes, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            raise ValueError("Invalid signature")
        data = json.loads(payload_bytes.decode("utf-8"))
        if int(data.get("exp", 0)) < int(datetime.now(UTC).timestamp()):
            raise ValueError("Confirmation expired")
        return data
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired confirmation token. Please repeat your request.",
        ) from exc


def resolve_relative_date_ist(
    text: str, *, now_utc: datetime | None = None
) -> tuple[str | None, str | None]:
    """Resolve relative date phrases in Asia/Kolkata without LLM dependency."""
    lower = text.lower()
    now_ist = (now_utc or datetime.now(UTC)).astimezone(IST)
    today = now_ist.date()

    target = None
    if "today" in lower:
        target = today
    elif "tomorrow" in lower:
        target = today + timedelta(days=1)
    elif "yesterday" in lower:
        target = today - timedelta(days=1)
    elif "last month" in lower:
        first_this = today.replace(day=1)
        last_prev = first_this - timedelta(days=1)
        target = last_prev.replace(day=min(15, last_prev.day))
    elif "next weekend" in lower:
        days_ahead = (5 - today.weekday()) % 7
        if days_ahead == 0:
            days_ahead = 7
        target = today + timedelta(days=days_ahead + 7)
    elif "this weekend" in lower or "weekend" in lower:
        days_ahead = (5 - today.weekday()) % 7
        if days_ahead == 0:
            days_ahead = 7
        target = today + timedelta(days=days_ahead)
    else:
        for name, idx in _WEEKDAYS.items():
            if re.search(rf"\b{name}\b", lower):
                days_ahead = (idx - today.weekday()) % 7
                if days_ahead == 0:
                    days_ahead = 7
                target = today + timedelta(days=days_ahead)
                break

    if target is None:
        return None, None
    iso_str = f"{target.isoformat()}T09:00:00+05:30"
    label = f"{target.strftime('%A')}, {target.day} {target.strftime('%B')}"
    return iso_str, label


def _resolve_experience_from_text(
    db: Session,
    text: str,
    conversation: DiscoveryConversation | None,
) -> tuple[Experience | None, list[Experience]]:
    """Resolve an experience from conversation context or catalogue search."""
    lower = text.lower()
    if (
        any(
            p in lower
            for p in (
                "this place",
                "this experience",
                "this temple",
                "this activity",
                "this workshop",
                "this one",
            )
        )
        and conversation
        and isinstance(conversation.last_intent_json, dict)
    ):
        ctx_id = conversation.last_intent_json.get("last_experience_id")
        if ctx_id:
            try:
                exp = db.scalar(select(Experience).where(Experience.id == UUID(str(ctx_id))))
                if exp is not None:
                    return exp, [exp]
            except ValueError:
                pass

    cleaned = re.sub(
        r"\b(i'm|im|i am|i've|ive|i have|i|going to|want to|visit|save|plan|booked|book|at|now|start|completed|complete|visited|reschedule|cancel|my|for|on|this|next|last|tomorrow|today|yesterday|weekend|month|experience|place|the|a|an)\b",
        " ",
        lower,
    )
    for wd in _WEEKDAYS:
        cleaned = re.sub(rf"\b{wd}\b", " ", cleaned)
    query_terms = [t for t in re.split(r"\s+", cleaned.strip()) if len(t) >= 3]
    if not query_terms:
        return None, []

    term = " ".join(query_terms[:3])
    matches = list(
        db.scalars(
            select(Experience)
            .where(*_eligible_experience_filters(), Experience.title.ilike(f"%{term}%"))
            .limit(5)
        ).all()
    )
    if not matches and len(query_terms) > 1:
        matches = list(
            db.scalars(
                select(Experience)
                .where(
                    *_eligible_experience_filters(), Experience.title.ilike(f"%{query_terms[0]}%")
                )
                .limit(5)
            ).all()
        )
    if len(matches) == 1:
        return matches[0], matches
    if matches:
        return matches[0], matches
    return None, []


def try_handle_lifecycle_command(
    db: Session,
    *,
    message: str,
    user: User | None,
    conversation: DiscoveryConversation | None,
) -> dict[str, Any] | None:
    """Detect and handle Ask CRAYZ lifecycle queries & confirmed mutations (AI_ENABLED=false safe)."""
    lower = message.strip().lower()

    # 1. Read-only lifecycle queries
    if any(
        p in lower
        for p in (
            "upcoming experience",
            "what am i doing this weekend",
            "show my journey",
            "my upcoming",
        )
    ):
        if user is None:
            return {
                "reply": "Sign in to view your upcoming experiences and My Journey.",
                "recommendations": [],
                "suggested_replies": ["Log in", "Explore Bengaluru"],
            }
        dash = get_journey_dashboard(db, user=user)
        if not dash.planned and not dash.going:
            return {
                "reply": "You have no upcoming or active experiences planned yet. Tell me what you'd like to do!",
                "recommendations": [],
                "suggested_replies": ["Plan Nandi Hills for Sunday", "Explore Bengaluru"],
            }
        items = [
            f"- {j.experience.title if j.experience else 'Experience'} ({j.status})"
            for j in (dash.going + dash.planned)[:5]
        ]
        return {
            "reply": "Here are your upcoming & active experiences:\n" + "\n".join(items),
            "recommendations": [],
            "suggested_replies": [
                "Show my Passport",
                "Which experiences are waiting for verification?",
            ],
        }

    if any(
        p in lower for p in ("how do i earn my stamp", "earn my passport stamp", "show my passport")
    ):
        if user is None:
            return {
                "reply": "To earn a CRAYZ Passport stamp: 1) Complete an experience, 2) Submit verification (photo, receipt, or organizer attestation), and 3) Once verified, your lifetime stamp is issued! Sign in to view your Passport.",
                "recommendations": [],
                "suggested_replies": ["Log in", "Explore experiences"],
            }
        bind_rls_context(db, user_id=user.id)
        stamps = list(
            db.scalars(
                select(PassportStamp).where(
                    PassportStamp.user_id == user.id, PassportStamp.status == "ACTIVE"
                )
            ).all()
        )
        return {
            "reply": f"You currently have {len(stamps)} verified Passport stamp(s). Complete an experience and submit photo/receipt evidence on My Passport or My Journey to earn your next stamp!",
            "recommendations": [],
            "suggested_replies": [
                "Which experiences are waiting for verification?",
                "Show my upcoming experiences",
            ],
        }

    if "waiting for verification" in lower or "pending verification" in lower:
        if user is None:
            return {
                "reply": "Sign in to check experiences waiting for verification.",
                "recommendations": [],
                "suggested_replies": ["Log in"],
            }
        bind_rls_context(db, user_id=user.id)
        pending = list(
            db.scalars(
                select(ExperienceVisit).where(
                    ExperienceVisit.user_id == user.id,
                    ExperienceVisit.completion_verification_status.in_(
                        [
                            CompletionVerificationStatus.NOT_SUBMITTED.value,
                            CompletionVerificationStatus.PENDING.value,
                            CompletionVerificationStatus.NEEDS_INFORMATION.value,
                        ]
                    ),
                )
            ).all()
        )
        return {
            "reply": (
                f"You have {len(pending)} completed visit(s) ready or pending verification in My Passport."
                if pending
                else "You have no completed visits waiting for verification right now."
            ),
            "recommendations": [],
            "suggested_replies": ["Show my Passport", "Show my upcoming experiences"],
        }

    # 2. Mutating lifecycle intents (ALWAYS require explicit confirmation)
    action: str | None = None
    if any(
        p in lower for p in ("i'm going to", "im going to", "want to visit", "plan ", "reschedule")
    ):
        action = "RESCHEDULE" if "reschedule" in lower else "PLAN"
    elif "save " in lower and ("later" in lower or "this" in lower):
        action = "SAVE"
    elif "booked" in lower:
        action = "BOOK"
    elif any(p in lower for p in ("i'm at ", "im at ", "start this experience")):
        action = "START"
    elif any(p in lower for p in ("i've completed", "ive completed", "completed this experience")):
        action = "COMPLETE"
    elif any(p in lower for p in ("i visited ", "visited this")):
        action = "RETROSPECTIVE"
    elif "cancel my" in lower:
        action = "CANCEL"

    if action is None:
        return None

    if user is None:
        return {
            "reply": "Please sign in first so I can save or update plans in your private My Journey.",
            "recommendations": [],
            "suggested_replies": ["Log in"],
        }

    exp, candidates = _resolve_experience_from_text(db, message, conversation)
    if exp is None:
        return {
            "reply": "Which experience did you mean? Please share the experience name (for example, Nandi Hills or pottery workshop).",
            "recommendations": [],
            "suggested_replies": ["Plan Nandi Hills for Sunday", "Show my upcoming experiences"],
        }
    if len(candidates) > 1 and exp.title.lower() not in lower:
        opts = ", ".join(c.title for c in candidates[:3])
        return {
            "reply": f"I found a few matching experiences: {opts}. Which one would you like to update?",
            "recommendations": [],
            "suggested_replies": [f"Plan {c.title}" for c in candidates[:3]],
        }

    iso_date, date_label = resolve_relative_date_ist(message)
    token_data = {
        "uid": str(user.id),
        "action": action,
        "exp_id": str(exp.id),
        "date_iso": iso_date,
        "nonce": secrets.token_hex(8),
        "exp": int((datetime.now(UTC) + timedelta(minutes=15)).timestamp()),
    }
    conf_token = _sign_token(token_data)
    date_suffix = f" for {date_label}" if date_label else ""
    action_prompts = {
        "PLAN": f"Shall I add {exp.title} to My Journey{date_suffix}?",
        "RESCHEDULE": f"Shall I reschedule {exp.title} in My Journey{date_suffix}?",
        "SAVE": f"Shall I save {exp.title} to My Journey for later?",
        "BOOK": f"Shall I record your external booking for {exp.title}{date_suffix}?",
        "START": f"Shall I mark {exp.title} as started now ('Going')?",
        "COMPLETE": f"Shall I mark {exp.title} as completed in My Journey?",
        "RETROSPECTIVE": f"Shall I record your past visit to {exp.title}{date_suffix}?",
        "CANCEL": f"Shall I cancel your planned {exp.title} in My Journey?",
    }
    prompt = action_prompts[action]
    return {
        "reply": prompt,
        "recommendations": [],
        "suggested_replies": ["Confirm plan", "Change date", "Cancel"],
        "lifecycle_confirmation": LifecycleConfirmationPayload(
            confirmation_token=conf_token,
            action=action,
            experience_id=str(exp.id),
            experience_title=exp.title,
            resolved_date_iso=iso_date,
            resolved_date_label=date_label,
            prompt=prompt,
        ).model_dump(),
    }


def confirm_lifecycle_action(
    db: Session,
    *,
    user: User,
    payload: ConfirmLifecycleRequest,
) -> ConfirmLifecycleResponse:
    """Verify signed confirmation token, enforce single-use replay protection, and execute action."""
    data = _verify_token(payload.confirmation_token)
    if data.get("uid") != str(user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Confirmation token does not belong to this user.",
        )
    nonce = str(data.get("nonce") or "")
    with _USED_NONCE_LOCK:
        if nonce in _USED_NONCES:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This confirmation has already been used.",
            )
        _USED_NONCES.add(nonce)

    action = str(data["action"])
    exp_id = UUID(str(data["exp_id"]))
    date_iso = (
        f"{payload.override_date}T09:00:00+05:30" if payload.override_date else data.get("date_iso")
    )
    parsed_dt = datetime.fromisoformat(date_iso) if date_iso else None

    if action in {"PLAN", "RESCHEDULE"}:
        j = plan_experience(
            db,
            user=user,
            payload=PlanExperienceRequest(
                experience_id=exp_id,
                planned_for=parsed_dt,
                source_context="ASK_CRAYZ",
                idempotency_key=f"ask-{nonce}",
            ),
        )
        return ConfirmLifecycleResponse(
            status="CONFIRMED",
            message="Your CRAYZ is planned! Find it in My Journey.",
            action=action,
            journey_id=j.id,
        )

    if action == "SAVE":
        j = save_journey(
            db,
            user=user,
            payload=SaveJourneyRequest(experience_id=exp_id, source_context="ASK_CRAYZ"),
        )
        return ConfirmLifecycleResponse(
            status="CONFIRMED",
            message="Saved to My Journey!",
            action=action,
            journey_id=j.id,
        )

    if action == "BOOK":
        j = record_user_booking(
            db,
            user=user,
            payload=RecordBookingRequest(
                experience_id=exp_id,
                planned_for=parsed_dt,
                source_context="ASK_CRAYZ",
                idempotency_key=f"ask-book-{nonce}",
            ),
        )
        return ConfirmLifecycleResponse(
            status="CONFIRMED",
            message="Booking recorded by you in My Journey.",
            action=action,
            journey_id=j.id,
        )

    if action == "START":
        j = start_experience(
            db,
            user=user,
            payload=StartExperienceRequest(experience_id=exp_id, source_context="ASK_CRAYZ"),
        )
        return ConfirmLifecycleResponse(
            status="CONFIRMED",
            message="Experience started! Mark it completed when you finish.",
            action=action,
            journey_id=j.id,
        )

    if action == "COMPLETE":
        bind_rls_context(db, user_id=user.id)
        active = db.scalar(
            select(Journey).where(
                Journey.user_id == user.id,
                Journey.experience_id == exp_id,
                Journey.status.in_({JourneyStatus.GOING.value, JourneyStatus.PLANNED.value}),
            )
        )
        if active is None:
            active_j = start_experience(
                db,
                user=user,
                payload=StartExperienceRequest(experience_id=exp_id, source_context="ASK_CRAYZ"),
            )
            j_id = active_j.id
        else:
            j_id = active.id
        v = complete_journey(
            db,
            user=user,
            journey_id=j_id,
            payload=CompleteJourneyRequest(idempotency_key=f"ask-comp-{nonce}"),
        )
        return ConfirmLifecycleResponse(
            status="CONFIRMED",
            message="Another CRAYZ completed! Verify your visit to earn your Passport stamp.",
            action=action,
            journey_id=j_id,
            visit_id=v.id,
            redirect_href="/passport",
        )

    if action == "RETROSPECTIVE":
        v = create_retrospective_visit(
            db,
            user=user,
            payload=RetrospectiveVisitRequest(
                experience_id=exp_id,
                visited_at=parsed_dt or (datetime.now(UTC) - timedelta(days=1)),
                idempotency_key=f"ask-retro-{nonce}",
            ),
        )
        return ConfirmLifecycleResponse(
            status="CONFIRMED",
            message="Retrospective visit recorded! Verify your visit in My Passport.",
            action=action,
            visit_id=v.id,
            redirect_href="/passport",
        )

    if action == "CANCEL":
        bind_rls_context(db, user_id=user.id)
        active = db.scalar(
            select(Journey).where(
                Journey.user_id == user.id,
                Journey.experience_id == exp_id,
                Journey.status.in_({JourneyStatus.PLANNED.value, JourneyStatus.SAVED.value}),
            )
        )
        if active is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No active planned journey found to cancel for this experience.",
            )
        j = cancel_journey(db, user=user, journey_id=active.id, payload=None)
        return ConfirmLifecycleResponse(
            status="CONFIRMED",
            message="Plan cancelled in My Journey.",
            action=action,
            journey_id=j.id,
        )

    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported action.")
