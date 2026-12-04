"""Timezone-aware (Asia/Kolkata) temporal eligibility and natural-language date resolution."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.catalogue import Experience
from app.models.temporal import ExperienceOccurrence

IST = ZoneInfo("Asia/Kolkata")

_MONTHS = {
    "january": 1,
    "jan": 1,
    "february": 2,
    "feb": 2,
    "march": 3,
    "mar": 3,
    "april": 4,
    "apr": 4,
    "may": 5,
    "june": 6,
    "jun": 6,
    "july": 7,
    "jul": 7,
    "august": 8,
    "aug": 8,
    "september": 9,
    "sep": 9,
    "sept": 9,
    "october": 10,
    "oct": 10,
    "november": 11,
    "nov": 11,
    "december": 12,
    "dec": 12,
}

_WEEKDAYS = {
    "monday": 0,
    "tuesday": 1,
    "wednesday": 2,
    "thursday": 3,
    "friday": 4,
    "saturday": 5,
    "sunday": 6,
}


@dataclass(frozen=True, slots=True)
class TemporalEligibilityResult:
    is_eligible: bool
    is_expired: bool
    # ACTIVE | UPCOMING_CONFIRMED | EXPIRED | CANCELLED | POSTPONED | OUTSIDE_DATES | UNCONFIRMED
    status_label: str
    reason_code: str | None
    applicable_dates_label: str | None
    active_occurrence: ExperienceOccurrence | None
    last_verified_at: datetime | None
    source_urls: tuple[dict[str, str], ...]
    verification_metadata: dict[str, object]


def resolve_intended_date(
    text: str | None,
    *,
    preferred_date: date | None = None,
    now_ist: datetime | None = None,
) -> date:
    """Resolve user's intended visit date in Asia/Kolkata from explicit date or natural language."""
    if preferred_date is not None:
        return preferred_date

    ref = now_ist or datetime.now(IST)
    today = ref.date()
    if not text:
        return today
    low = text.lower()

    # 1. Explicit ISO date: YYYY-MM-DD
    iso_m = re.search(r"\b(20\d{2})-(\d{2})-(\d{2})\b", low)
    if iso_m:
        try:
            return date(int(iso_m.group(1)), int(iso_m.group(2)), int(iso_m.group(3)))
        except ValueError:
            pass

    # 2. Month + Day (+ optional Year): e.g., "December 6, 2026" or "Dec 7" or "6 Dec 2026"
    m1 = re.search(
        r"\b(january|jan|february|feb|march|mar|april|apr|may|june|jun|july|jul|august|aug|september|sept|sep|october|oct|november|nov|december|dec)\s+(\d{1,2})(?:st|nd|rd|th)?(?:,?\s*(20\d{2}))?\b",
        low,
    )
    if m1:
        mo = _MONTHS[m1.group(1)]
        dy = int(m1.group(2))
        yr = int(m1.group(3)) if m1.group(3) else today.year
        try:
            cand = date(yr, mo, dy)
            if not m1.group(3) and cand < today:
                cand = date(yr + 1, mo, dy)
            return cand
        except ValueError:
            pass

    m2 = re.search(
        r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(january|jan|february|feb|march|mar|april|apr|may|june|jun|july|jul|august|aug|september|sept|sep|october|oct|november|nov|december|dec)(?:,?\s*(20\d{2}))?\b",
        low,
    )
    if m2:
        dy = int(m2.group(1))
        mo = _MONTHS[m2.group(2)]
        yr = int(m2.group(3)) if m2.group(3) else today.year
        try:
            cand = date(yr, mo, dy)
            if not m2.group(3) and cand < today:
                cand = date(yr + 1, mo, dy)
            return cand
        except ValueError:
            pass

    # 3. Month + Year only (e.g. "December 2027")
    m3 = re.search(
        r"\b(january|jan|february|feb|march|mar|april|apr|may|june|jun|july|jul|august|aug|september|sept|sep|october|oct|november|nov|december|dec)\s+(20\d{2})\b",
        low,
    )
    if m3:
        return date(int(m3.group(2)), _MONTHS[m3.group(1)], 6)

    # 4. Relative phrases
    if re.search(r"\btomorrow\b", low):
        return today + timedelta(days=1)
    if re.search(r"\btoday\b|\btonight\b|\bthis evening\b", low):
        return today
    if re.search(r"\bthis weekend\b", low):
        if today.weekday() in {5, 6}:
            return today
        return today + timedelta(days=(5 - today.weekday()))

    wd_m = re.search(
        r"\b(next|this)?\s*(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b", low
    )
    if wd_m:
        target_wd = _WEEKDAYS[wd_m.group(2)]
        delta = (target_wd - today.weekday()) % 7
        if wd_m.group(1) == "next" and delta == 0:
            delta = 7
        elif wd_m.group(1) == "next" and delta < 7:
            delta = delta
        return today + timedelta(days=delta)

    return today


def strip_temporal_phrases(text: str | None) -> str:
    """Remove date/temporal phrases from a query without stripping standalone entity numbers."""
    if not text:
        return ""
    cleaned = text
    # Strip ISO dates like "on 2026-12-06" or "2026-12-06"
    cleaned = re.sub(
        r"\b(?:on|for|around|this)?\s*20\d{2}-\d{2}-\d{2}\b", " ", cleaned, flags=re.IGNORECASE
    )
    # Strip Month Day(, Year) phrases like "on December 6, 2026" or "Dec 5"
    cleaned = re.sub(
        r"\b(?:on|for|in|around)?\s*(?:january|jan|february|feb|march|mar|april|apr|may|june|jun|july|jul|august|aug|september|sept|sep|october|oct|november|nov|december|dec)\s+\d{1,2}(?:st|nd|rd|th)?(?:,?\s*20\d{2})?\b",
        " ",
        cleaned,
        flags=re.IGNORECASE,
    )
    # Strip Day Month(, Year) phrases like "6 December 2026"
    cleaned = re.sub(
        r"\b(?:on|for|in|around)?\s*\d{1,2}(?:st|nd|rd|th)?\s+(?:january|jan|february|feb|march|mar|april|apr|may|june|jun|july|jul|august|aug|september|sept|sep|october|oct|november|nov|december|dec)(?:,?\s*20\d{2})?\b",
        " ",
        cleaned,
        flags=re.IGNORECASE,
    )
    # Strip Month Year phrases like "in December 2027"
    cleaned = re.sub(
        r"\b(?:in|for|on)?\s*(?:january|jan|february|feb|march|mar|april|apr|may|june|jun|july|jul|august|aug|september|sept|sep|october|oct|november|nov|december|dec)\s+20\d{2}\b",
        " ",
        cleaned,
        flags=re.IGNORECASE,
    )
    # Strip relative phrases
    cleaned = re.sub(
        r"\b(?:today|tomorrow|tonight|this\s+evening|this\s+weekend|(?:next|this)\s+(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday))\b",
        " ",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" ,.-")
    return cleaned or text.strip()


def _format_date_range_ist(start_at: datetime, end_at: datetime) -> str:
    s_d = start_at.astimezone(IST).date()
    e_d = end_at.astimezone(IST).date()
    if s_d == e_d:
        return s_d.strftime("%b %d, %Y")
    if s_d.year == e_d.year and s_d.month == e_d.month:
        return f"{s_d.strftime('%b %d')}–{e_d.strftime('%d, %Y')}"
    return f"{s_d.strftime('%b %d, %Y')} – {e_d.strftime('%b %d, %Y')}"


def evaluate_temporal_eligibility(
    db: Session,
    exp: Experience,
    *,
    target_date: date,
    now_utc: datetime | None = None,
) -> TemporalEligibilityResult:
    """Evaluate an experience's temporal eligibility for target_date in Asia/Kolkata."""
    now = now_utc or datetime.now(UTC)
    occurrences = list(
        db.scalars(
            select(ExperienceOccurrence)
            .where(ExperienceOccurrence.experience_id == exp.id)
            .order_by(ExperienceOccurrence.start_at.desc())
        ).all()
    )

    if occurrences:
        # Check if target_date hits a cancelled or postponed occurrence first
        for occ in occurrences:
            s_d = occ.start_at.astimezone(IST).date()
            e_d = occ.end_at.astimezone(IST).date()
            if s_d <= target_date <= e_d:
                if occ.occurrence_status == "CANCELLED":
                    return TemporalEligibilityResult(
                        is_eligible=False,
                        is_expired=False,
                        status_label="CANCELLED",
                        reason_code="EVENT_CANCELLED",
                        applicable_dates_label=_format_date_range_ist(occ.start_at, occ.end_at),
                        active_occurrence=occ,
                        last_verified_at=occ.last_verified_at or exp.last_verified_at,
                        source_urls=tuple(occ.source_urls or []),
                        verification_metadata=dict(occ.verification_metadata or {}),
                    )
                if occ.occurrence_status == "POSTPONED":
                    return TemporalEligibilityResult(
                        is_eligible=False,
                        is_expired=False,
                        status_label="POSTPONED",
                        reason_code="EVENT_POSTPONED",
                        applicable_dates_label=_format_date_range_ist(occ.start_at, occ.end_at),
                        active_occurrence=occ,
                        last_verified_at=occ.last_verified_at or exp.last_verified_at,
                        source_urls=tuple(occ.source_urls or []),
                        verification_metadata=dict(occ.verification_metadata or {}),
                    )
                if occ.occurrence_status == "UNCONFIRMED":
                    return TemporalEligibilityResult(
                        is_eligible=False,
                        is_expired=False,
                        status_label="UNCONFIRMED",
                        reason_code="OCCURRENCE_UNCONFIRMED",
                        applicable_dates_label=_format_date_range_ist(occ.start_at, occ.end_at),
                        active_occurrence=occ,
                        last_verified_at=occ.last_verified_at or exp.last_verified_at,
                        source_urls=tuple(occ.source_urls or []),
                        verification_metadata=dict(occ.verification_metadata or {}),
                    )
                if occ.occurrence_status == "CONFIRMED":
                    today_ist = now.astimezone(IST).date()
                    status_lbl = "ACTIVE" if s_d <= today_ist <= e_d else "UPCOMING_CONFIRMED"
                    return TemporalEligibilityResult(
                        is_eligible=True,
                        is_expired=False,
                        status_label=status_lbl,
                        reason_code=None,
                        applicable_dates_label=_format_date_range_ist(occ.start_at, occ.end_at),
                        active_occurrence=occ,
                        last_verified_at=occ.last_verified_at or exp.last_verified_at,
                        source_urls=tuple(occ.source_urls or []),
                        verification_metadata=dict(occ.verification_metadata or {}),
                    )

        # Target date does not fall inside any confirmed occurrence.
        # Never automatically extrapolate annual festivals across years.
        latest = occurrences[0]
        latest_end_ist = latest.end_at.astimezone(IST).date()
        confirmed_future = [
            o
            for o in occurrences
            if o.occurrence_status == "CONFIRMED"
            and o.start_at.astimezone(IST).date() > target_date
        ]
        is_exp = target_date > latest_end_ist
        if confirmed_future:
            upcoming = min(confirmed_future, key=lambda o: o.start_at)
            return TemporalEligibilityResult(
                is_eligible=False,
                is_expired=False,
                status_label="UPCOMING_CONFIRMED",
                reason_code="OUTSIDE_CONFIRMED_OCCURRENCE",
                applicable_dates_label=_format_date_range_ist(upcoming.start_at, upcoming.end_at),
                active_occurrence=upcoming,
                last_verified_at=upcoming.last_verified_at or exp.last_verified_at,
                source_urls=tuple(upcoming.source_urls or []),
                verification_metadata=dict(upcoming.verification_metadata or {}),
            )
        return TemporalEligibilityResult(
            is_eligible=False,
            is_expired=is_exp,
            status_label="EXPIRED" if is_exp else "OUTSIDE_DATES",
            reason_code="EXPIRED_EVENT" if is_exp else "OUTSIDE_CONFIRMED_OCCURRENCE",
            applicable_dates_label=_format_date_range_ist(latest.start_at, latest.end_at),
            active_occurrence=latest,
            last_verified_at=latest.last_verified_at or exp.last_verified_at,
            source_urls=tuple(latest.source_urls or []),
            verification_metadata=dict(latest.verification_metadata or {}),
        )

    # Fallback to Experience-level temporal fields (Asia/Kolkata)
    if exp.offering_type in {"EVENT", "ONE_TIME"}:
        if exp.event_start_at is None or exp.event_end_at is None:
            return TemporalEligibilityResult(
                is_eligible=False,
                is_expired=False,
                status_label="UNCONFIRMED",
                reason_code="OCCURRENCE_UNCONFIRMED",
                applicable_dates_label=None,
                active_occurrence=None,
                last_verified_at=exp.last_verified_at,
                source_urls=(),
                verification_metadata={},
            )
        s_d = exp.event_start_at.astimezone(IST).date()
        e_d = exp.event_end_at.astimezone(IST).date()
        if not (s_d <= target_date <= e_d):
            is_exp = target_date > e_d
            return TemporalEligibilityResult(
                is_eligible=False,
                is_expired=is_exp,
                status_label="EXPIRED" if is_exp else "OUTSIDE_DATES",
                reason_code="EXPIRED_EVENT" if is_exp else "OUTSIDE_CONFIRMED_OCCURRENCE",
                applicable_dates_label=_format_date_range_ist(exp.event_start_at, exp.event_end_at),
                active_occurrence=None,
                last_verified_at=exp.last_verified_at,
                source_urls=(),
                verification_metadata={},
            )
        return TemporalEligibilityResult(
            is_eligible=True,
            is_expired=False,
            status_label="ACTIVE",
            reason_code=None,
            applicable_dates_label=_format_date_range_ist(exp.event_start_at, exp.event_end_at),
            active_occurrence=None,
            last_verified_at=exp.last_verified_at,
            source_urls=(),
            verification_metadata={},
        )

    # Permanent / seasonal / appointment experiences
    if exp.validity_start_at and target_date < exp.validity_start_at.astimezone(IST).date():
        return TemporalEligibilityResult(
            is_eligible=False,
            is_expired=False,
            status_label="OUTSIDE_DATES",
            reason_code="OUTSIDE_VALIDITY_WINDOW",
            applicable_dates_label=None,
            active_occurrence=None,
            last_verified_at=exp.last_verified_at,
            source_urls=(),
            verification_metadata={},
        )
    if exp.validity_end_at and target_date > exp.validity_end_at.astimezone(IST).date():
        return TemporalEligibilityResult(
            is_eligible=False,
            is_expired=True,
            status_label="EXPIRED",
            reason_code="EXPIRED_OFFERING",
            applicable_dates_label=None,
            active_occurrence=None,
            last_verified_at=exp.last_verified_at,
            source_urls=(),
            verification_metadata={},
        )

    if exp.operating_days:
        day_abbr = target_date.strftime("%a").upper()[:3]
        norm_days = {str(d).strip().upper()[:3] for d in exp.operating_days if str(d).strip()}
        if norm_days and day_abbr not in norm_days:
            return TemporalEligibilityResult(
                is_eligible=False,
                is_expired=False,
                status_label="OUTSIDE_DATES",
                reason_code="CLOSED_ON_DAY",
                applicable_dates_label=f"Open {', '.join(exp.operating_days)}",
                active_occurrence=None,
                last_verified_at=exp.last_verified_at,
                source_urls=(),
                verification_metadata={},
            )

    return TemporalEligibilityResult(
        is_eligible=True,
        is_expired=False,
        status_label="ACTIVE",
        reason_code=None,
        applicable_dates_label=exp.seasonality,
        active_occurrence=None,
        last_verified_at=exp.last_verified_at,
        source_urls=(),
        verification_metadata={},
    )
