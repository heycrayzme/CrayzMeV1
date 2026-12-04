"""CRAYZ Pulse: date-specific, anonymized, deduplicated, bot-filtered engagement metrics."""

from __future__ import annotations

import hashlib
from datetime import UTC, date, datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import DbSessionDep
from app.auth.dependencies import OptionalUserDep
from app.discovery.temporal import IST
from app.models.catalogue import Experience
from app.models.enablement import PulseEngagementEvent

pulse_router = APIRouter(prefix="/pulse", tags=["pulse"])

_BOT_TOKENS = (
    "bot",
    "crawler",
    "spider",
    "headless",
    "curl/",
    "wget/",
    "scrapy",
    "python-requests",
)
_MIN_K_ANONYMITY = 3


def is_bot_user_agent(user_agent: str | None) -> bool:
    if not user_agent:
        return False
    low = user_agent.lower()
    return any(tok in low for tok in _BOT_TOKENS)


def record_pulse_event(
    db: Session,
    *,
    experience_id: UUID,
    event_type: str,
    actor_key: str,
    dedup_key: str,
    activity_date_ist: date | None = None,
    satisfaction_score: int | None = None,
    user_agent: str | None = None,
    now_utc: datetime | None = None,
) -> dict[str, Any]:
    """Idempotently record a Pulse event distinguishing transaction vs activity IST date."""
    existing = db.scalar(
        select(PulseEngagementEvent).where(PulseEngagementEvent.dedup_key == dedup_key)
    )
    if existing is not None:
        return {
            "event_id": str(existing.id),
            "deduplicated": True,
            "is_bot_filtered": existing.is_bot_filtered,
        }

    now = now_utc or datetime.now(UTC)
    tx_date = now.astimezone(IST).date()
    act_date = activity_date_ist or tx_date
    actor_hash = hashlib.sha256(actor_key.encode("utf-8")).hexdigest()[:32]
    bot_flag = is_bot_user_agent(user_agent)

    ev = PulseEngagementEvent(
        experience_id=experience_id,
        event_type=event_type,
        actor_hash=actor_hash,
        dedup_key=dedup_key,
        activity_date_ist=act_date,
        transaction_date_ist=tx_date,
        satisfaction_score=satisfaction_score,
        is_bot_filtered=bot_flag,
        created_at=now,
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return {
        "event_id": str(ev.id),
        "deduplicated": False,
        "is_bot_filtered": bot_flag,
    }


def get_pulse_summary(
    db: Session,
    *,
    experience_id: UUID,
    target_date_ist: date | None = None,
    now_utc: datetime | None = None,
) -> dict[str, Any]:
    """Return genuine CRAYZ Pulse counts with k-anonymity suppression (<3 unique actors)."""
    now = now_utc or datetime.now(UTC)
    today_ist = now.astimezone(IST).date()
    act_date = target_date_ist or today_ist

    rows = db.execute(
        select(
            PulseEngagementEvent.event_type,
            PulseEngagementEvent.actor_hash,
            PulseEngagementEvent.activity_date_ist,
            PulseEngagementEvent.transaction_date_ist,
            PulseEngagementEvent.satisfaction_score,
        ).where(
            PulseEngagementEvent.experience_id == experience_id,
            PulseEngagementEvent.is_bot_filtered.is_(False),
        )
    ).all()

    by_type_actors: dict[str, set[str]] = {}
    intended_for_date_actors: set[str] = set()
    bookings_made_today_actors: set[str] = set()
    bookings_for_date_actors: set[str] = set()
    sat_scores: list[int] = []

    for etype, ahash, a_date, tx_date, sat in rows:
        by_type_actors.setdefault(etype, set()).add(ahash)
        if etype in {"INTENDED_VISIT", "CONFIRMED_PLAN"} and a_date == act_date:
            intended_for_date_actors.add(ahash)
        if etype == "CONFIRMED_BOOKING":
            if tx_date == today_ist:
                bookings_made_today_actors.add(ahash)
            if a_date == act_date:
                bookings_for_date_actors.add(ahash)
        if etype == "SATISFACTION" and sat is not None:
            sat_scores.append(int(sat))

    def _safe_count(actors: set[str]) -> int | None:
        return len(actors) if len(actors) >= _MIN_K_ANONYMITY else None

    unique_views = _safe_count(by_type_actors.get("VIEW", set()))
    explicit_interest = _safe_count(by_type_actors.get("INTEREST", set()))
    saved_count = _safe_count(by_type_actors.get("SAVE", set()))
    booking_clicks = _safe_count(by_type_actors.get("BOOKING_CLICK", set()))
    verified_checkins = _safe_count(by_type_actors.get("VERIFIED_CHECKIN", set()))
    completed_count = _safe_count(by_type_actors.get("COMPLETED", set()))
    passport_completions = _safe_count(by_type_actors.get("PASSPORT_COMPLETED", set()))
    bookings_made_today = _safe_count(bookings_made_today_actors)
    bookings_scheduled_for_date = _safe_count(bookings_for_date_actors)
    intended_visits_for_date = _safe_count(intended_for_date_actors)

    total_unique_actors = len({a for s in by_type_actors.values() for a in s})
    suppressed = total_unique_actors < _MIN_K_ANONYMITY

    return {
        "experience_id": str(experience_id),
        "activity_date_ist": act_date.isoformat(),
        "transaction_date_ist": today_ist.isoformat(),
        "suppressed_low_volume": suppressed,
        "unique_views": unique_views,
        "explicit_interest": explicit_interest,
        "saved_count": saved_count,
        "intended_visits_for_date": intended_visits_for_date,
        "outbound_booking_clicks": booking_clicks,
        "bookings_made_today": bookings_made_today,
        "bookings_scheduled_for_date": bookings_scheduled_for_date,
        "verified_checkins": verified_checkins,
        "completed_count": completed_count,
        "passport_completions": passport_completions,
        "avg_satisfaction": round(sum(sat_scores) / len(sat_scores), 2)
        if len(sat_scores) >= _MIN_K_ANONYMITY
        else None,
        "is_venue_crowd_measurement": False,
        "note": (
            "Platform participation metrics only "
            "(not venue crowd measurements; counts <3 suppressed for privacy)."
        ),
    }


class PulseEventCreateRequest(BaseModel):
    experience_id: UUID
    event_type: str = Field(
        pattern="^(VIEW|INTEREST|SAVE|INTENDED_VISIT|CONFIRMED_PLAN|BOOKING_CLICK|CONFIRMED_BOOKING|VERIFIED_CHECKIN|COMPLETED|PASSPORT_COMPLETED|SATISFACTION)$"
    )
    dedup_key: str = Field(min_length=4, max_length=180)
    session_key: str | None = Field(default=None, max_length=128)
    activity_date_ist: date | None = None
    satisfaction_score: int | None = Field(default=None, ge=1, le=5)


@pulse_router.post("/events", status_code=status.HTTP_201_CREATED)
def post_pulse_event(
    payload: PulseEventCreateRequest,
    db: DbSessionDep,
    user: OptionalUserDep,
    user_agent: str | None = Header(default=None, alias="User-Agent"),
) -> dict[str, Any]:
    exp = db.scalar(select(Experience).where(Experience.id == payload.experience_id))
    if exp is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Experience not found.")
    actor = str(user.id) if user else (payload.session_key or "guest")
    return record_pulse_event(
        db,
        experience_id=exp.id,
        event_type=payload.event_type,
        actor_key=actor,
        dedup_key=payload.dedup_key,
        activity_date_ist=payload.activity_date_ist,
        satisfaction_score=payload.satisfaction_score,
        user_agent=user_agent,
    )


@pulse_router.get("/{experience_id}")
def get_experience_pulse(
    experience_id: UUID,
    db: DbSessionDep,
    activity_date: Annotated[date | None, Query()] = None,
) -> dict[str, Any]:
    return get_pulse_summary(db, experience_id=experience_id, target_date_ist=activity_date)
