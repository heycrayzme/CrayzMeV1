"""Discovery innovations: Bengaluru weather context, 21-day cooldown, ticketing, and clubbing."""

from __future__ import annotations

import logging
import re
import ssl
import time
from datetime import UTC, date, datetime, timedelta
from typing import Any
from uuid import UUID

import httpx
from sqlalchemy import text
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

# In-memory cache for Bengaluru weather forecast (30-minute TTL)
_WEATHER_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}
_WEATHER_TTL_SECONDS = 1800

_COOLDOWN_DDL = """
CREATE TABLE IF NOT EXISTS discovery_experience_cooldowns (
    id SERIAL PRIMARY KEY,
    actor_key TEXT NOT NULL,
    experience_id UUID NOT NULL,
    rejected_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    cooldown_until TIMESTAMPTZ NOT NULL,
    reason TEXT,
    UNIQUE (actor_key, experience_id)
);
CREATE INDEX IF NOT EXISTS ix_disc_cooldown_actor_until
    ON discovery_experience_cooldowns (actor_key, cooldown_until);
"""


def _ensure_cooldown_table(db: Session) -> None:
    exists = db.execute(
        text("SELECT to_regclass('public.discovery_experience_cooldowns')")
    ).scalar()
    if exists is None:
        db.execute(text(_COOLDOWN_DDL))


def _actor_key(user_id: UUID | None, session_key: str | None) -> str | None:
    if user_id is not None:
        return f"user:{user_id}"
    if session_key and session_key.strip():
        return f"session:{session_key.strip()}"
    return None


def record_experience_cooldown(
    db: Session,
    *,
    user_id: UUID | None,
    session_key: str | None,
    experience_ids: list[UUID],
    days: int = 21,
    reason: str = "USER_REJECTED",
) -> int:
    """Persist a multi-week (default 21-day) no-repeat cooldown for rejected experiences."""
    actor = _actor_key(user_id, session_key)
    if not actor or not experience_ids:
        return 0
    try:
        _ensure_cooldown_table(db)
        until = datetime.now(UTC) + timedelta(days=days)
        inserted = 0
        for exp_id in experience_ids:
            db.execute(
                text(
                    """
                    INSERT INTO discovery_experience_cooldowns (
                        actor_key, experience_id, rejected_at, cooldown_until, reason
                    )
                    VALUES (:actor, :exp_id, NOW(), :until, :reason)
                    ON CONFLICT (actor_key, experience_id) DO UPDATE SET
                        rejected_at = NOW(),
                        cooldown_until = EXCLUDED.cooldown_until,
                        reason = EXCLUDED.reason
                    """
                ),
                {"actor": actor, "exp_id": exp_id, "until": until, "reason": reason},
            )
            inserted += 1
        return inserted
    except Exception as exc:
        logger.debug("Cooldown write skipped: %s", exc)
        return 0


def get_cooled_down_experience_ids(
    db: Session,
    *,
    user_id: UUID | None,
    session_key: str | None,
) -> set[UUID]:
    """Return experience IDs currently in their 21-day no-repeat cooldown for this user/session."""
    actor = _actor_key(user_id, session_key)
    if not actor:
        return set()
    try:
        _ensure_cooldown_table(db)
        rows = db.execute(
            text(
                """
                SELECT experience_id FROM discovery_experience_cooldowns
                WHERE actor_key = :actor AND cooldown_until > NOW()
                """
            ),
            {"actor": actor},
        ).all()
        return {UUID(str(r[0])) for r in rows}
    except Exception as exc:
        logger.debug("Cooldown read skipped: %s", exc)
        return set()


def get_bengaluru_weather_context(target_date: date | None = None) -> dict[str, Any]:
    """Fetch live Bengaluru weather context from Open-Meteo with 30-min cache and fallback."""
    day = target_date or datetime.now(UTC).date()
    cache_key = day.isoformat()
    now_ts = time.time()
    cached = _WEATHER_CACHE.get(cache_key)
    if cached and (now_ts - cached[0]) < _WEATHER_TTL_SECONDS:
        return cached[1]

    default_ctx = {
        "date": cache_key,
        "city": "Bengaluru",
        "is_rainy": False,
        "rain_probability_pct": None,
        "weather_summary": "Live weather check unavailable; assuming normal Bengaluru conditions.",
        "source": "fallback",
    }
    try:
        ctx = ssl.create_default_context()
        with httpx.Client(timeout=2.5, verify=ctx) as client:
            resp = client.get(
                "https://api.open-meteo.com/v1/forecast",
                params={
                    "latitude": 12.9716,
                    "longitude": 77.5946,
                    "daily": "precipitation_probability_max,weathercode",
                    "timezone": "Asia/Kolkata",
                    "forecast_days": 7,
                },
            )
            if resp.status_code != 200:
                return default_ctx
            data = resp.json().get("daily") or {}
            dates = data.get("time") or []
            probs = data.get("precipitation_probability_max") or []
            codes = data.get("weathercode") or []
            if cache_key in dates:
                idx = dates.index(cache_key)
                prob = int(probs[idx]) if idx < len(probs) and probs[idx] is not None else 0
                code = int(codes[idx]) if idx < len(codes) and codes[idx] is not None else 0
                is_rainy = prob >= 55 or code in {53, 55, 63, 65, 80, 81, 82, 95, 96, 99}
                summary = (
                    f"Rain/monsoon risk in Bengaluru ({prob}% chance) — "
                    "prioritizing covered or indoor-friendly options."
                    if is_rainy
                    else f"Clear/favorable Bengaluru weather ({prob}% rain chance)."
                )
                result = {
                    "date": cache_key,
                    "city": "Bengaluru",
                    "is_rainy": is_rainy,
                    "rain_probability_pct": prob,
                    "weather_summary": summary,
                    "source": "open-meteo",
                }
                _WEATHER_CACHE[cache_key] = (now_ts, result)
                return result
    except Exception:
        logger.debug("Weather fetch failed", exc_info=True)
    _WEATHER_CACHE[cache_key] = (now_ts, default_ctx)
    return default_ctx


def extract_ticketing_info(exp: Any) -> tuple[str | None, str | None, list[dict[str, str]]]:
    """Return (primary_ticketing_url, primary_ticketing_label, external_booking_links)."""
    raw_links = list(getattr(exp, "external_booking_links", None) or [])
    cleaned: list[dict[str, str]] = []
    for item in raw_links:
        if isinstance(item, dict) and item.get("url"):
            cleaned.append(
                {
                    "label": str(item.get("label") or item.get("title") or "Book / Tickets"),
                    "url": str(item["url"]),
                }
            )
    if cleaned:
        return cleaned[0]["url"], cleaned[0]["label"], cleaned
    return None, None, []


_COMBO_TRIGGERS = re.compile(
    r"\b(and\s+then|followed\s+by|club|combine|combo|after\s+that|plus\s+(?:a|some|good)|with\s+(?:lunch|dinner|breakfast|food|cafe|coffee))\b",
    re.IGNORECASE,
)


def is_combo_request(message: str | None) -> bool:
    """Detect whether the user is asking to club 2–3 activities (e.g. adventure + veg lunch)."""
    if not message:
        return False
    return bool(_COMBO_TRIGGERS.search(message))


def split_combo_segments(message: str) -> list[str]:
    """Split a multi-activity outing prompt into 2–3 sub-intents."""
    parts = re.split(
        r"\b(?:and\s+then|followed\s+by|after\s+that|and\s+also|then\s+go\s+to|then\s+for|plus)\b",
        message,
        flags=re.IGNORECASE,
    )
    cleaned = [p.strip(" ,.") for p in parts if len(p.strip(" ,.")) >= 4]
    if len(cleaned) >= 2:
        return cleaned[:3]
    # Also handle "X with veg lunch / dinner / coffee"
    m = re.search(
        r"^(.*?)\bwith\s+((?:good\s+)?(?:veg|vegan|south indian|lunch|dinner|breakfast|"
        r"brunch|coffee|cafe|food).*)$",
        message,
        re.IGNORECASE,
    )
    if m:
        return [m.group(1).strip(" ,."), m.group(2).strip(" ,.")]
    return []
