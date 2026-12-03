"""Live internet & AI web-search event lookup for comedy, sports matches, expos, and parades."""

from __future__ import annotations

import html
import json
import logging
import re
import ssl
from dataclasses import dataclass
from datetime import datetime, timedelta
from urllib.parse import parse_qs, unquote, urlparse

import httpx

from app.core.config import Settings

logger = logging.getLogger("crayzme.live_events")

_COMEDY_KEYWORDS = (
    "comedy",
    "standup",
    "stand-up",
    "stand up",
    "comedian",
    "open mic",
    "open-mic",
    "improv",
    "roast",
    "crowd work",
    "crowd-work",
    "laugh",
)

_SPORTS_KEYWORDS = (
    "cricket",
    "football",
    "kabaddi",
    "hockey",
    "tennis",
    "badminton",
    "ipl",
    "isl",
    "ranji",
    "bengaluru fc",
    "stadium",
    "live match",
    "match",
    "matches",
    "horse racing",
)

_EVENT_PARADE_KEYWORDS = (
    "parade",
    "exhibition",
    "expo",
    "biec",
    "festival",
    "live show",
    "concert",
)

_LANGUAGE_KEYWORDS: dict[str, str] = {
    "kannada": "Kannada",
    "hindi": "Hindi",
    "hinglish": "Hinglish",
    "tamil": "Tamil",
    "telugu": "Telugu",
    "malayalam": "Malayalam",
    "odia": "Odia",
    "english": "English",
}

_WEEKDAY_NAMES = (
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
)


@dataclass(frozen=True, slots=True)
class ComedyEventQuery:
    is_comedy_or_language: bool
    is_comedy: bool
    is_sports: bool = False
    is_parade_or_expo: bool = False
    language: str | None = None
    day_label: str | None = None
    target_date_str: str | None = None

    @property
    def needs_live_verification(self) -> bool:
        return self.is_comedy_or_language or self.is_sports or self.is_parade_or_expo


@dataclass(frozen=True, slots=True)
class LiveEventResult:
    title: str
    url: str
    snippet: str
    source: str
    venue_name: str | None = None
    language: str | None = None
    day_label: str | None = None

    def to_dict(self) -> dict[str, str]:
        data: dict[str, str] = {
            "title": self.title,
            "url": self.url,
            "snippet": self.snippet,
            "source": self.source,
        }
        if self.venue_name:
            data["venue_name"] = self.venue_name
        if self.language:
            data["language"] = self.language
        if self.day_label:
            data["day_label"] = self.day_label
        return data


def _extract_day_label(text_lower: str, now: datetime | None = None) -> tuple[str | None, str | None]:
    ref = now or datetime.now()
    if re.search(r"\b(today|tonight)\b", text_lower):
        return "today", ref.strftime("%d %b %Y")
    if re.search(r"\btomorrow\b", text_lower):
        dt = ref + timedelta(days=1)
        return "tomorrow", dt.strftime("%d %b %Y")
    if re.search(r"\bthis\s+weekend\b|\bweekend\b", text_lower):
        return "this weekend", None
    for idx, day_name in enumerate(_WEEKDAY_NAMES):
        if re.search(rf"\b{day_name}\b", text_lower):
            days_ahead = (idx - ref.weekday()) % 7
            dt = ref + timedelta(days=days_ahead)
            return day_name.title(), dt.strftime("%d %b %Y")
    m_date = re.search(
        r"\b(\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*)\b",
        text_lower,
    )
    if m_date:
        return m_date.group(1), m_date.group(1)
    return None, None


def extract_comedy_event_query(message: str, now: datetime | None = None) -> ComedyEventQuery:
    """Detect whether the user is asking about comedy, language events, live sports, or expos/parades."""
    text_lower = message.lower()
    is_comedy = any(re.search(rf"\b{re.escape(kw)}\b", text_lower) for kw in _COMEDY_KEYWORDS)
    is_sports = any(re.search(rf"\b{re.escape(kw)}\b", text_lower) for kw in _SPORTS_KEYWORDS)
    is_parade_or_expo = any(
        re.search(rf"\b{re.escape(kw)}\b", text_lower) for kw in _EVENT_PARADE_KEYWORDS
    )

    language: str | None = None
    for key, label in _LANGUAGE_KEYWORDS.items():
        if re.search(rf"\b{re.escape(key)}\b", text_lower):
            language = label
            break

    has_event_word = bool(
        re.search(r"\b(events?|shows?|happening|lineup|open\s*mics?|tickets?)\b", text_lower)
    )
    day_label, target_date_str = _extract_day_label(text_lower, now=now)
    is_comedy_or_language = is_comedy or (language is not None and has_event_word)

    return ComedyEventQuery(
        is_comedy_or_language=is_comedy_or_language,
        is_comedy=is_comedy,
        is_sports=is_sports,
        is_parade_or_expo=is_parade_or_expo,
        language=language,
        day_label=day_label,
        target_date_str=target_date_str,
    )


def _clean_html_text(raw: str) -> str:
    no_tags = re.sub(r"<[^>]+>", " ", raw)
    return re.sub(r"\s+", " ", html.unescape(no_tags)).strip()


def _unwrap_ddg_url(href: str) -> str:
    if "duckduckgo.com/l/?" in href:
        qs = parse_qs(urlparse(href).query)
        if "uddg" in qs and qs["uddg"]:
            return unquote(qs["uddg"][0])
    if href.startswith("//"):
        return f"https:{href}"
    return href


def _parse_ddg_html(
    body: str,
    *,
    language: str | None,
    day_label: str | None,
    limit: int = 5,
) -> list[LiveEventResult]:
    results: list[LiveEventResult] = []
    link_matches = re.findall(
        r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>',
        body,
        flags=re.IGNORECASE | re.DOTALL,
    )
    snippet_matches = re.findall(
        r'<a[^>]+class="result__snippet"[^>]*>(.*?)</a>',
        body,
        flags=re.IGNORECASE | re.DOTALL,
    )
    for idx, (raw_href, raw_title) in enumerate(link_matches[:limit]):
        url = _unwrap_ddg_url(html.unescape(raw_href))
        title = _clean_html_text(raw_title)
        snippet = _clean_html_text(snippet_matches[idx]) if idx < len(snippet_matches) else ""
        if not title or not url.startswith("http"):
            continue
        host = urlparse(url).netloc.replace("www.", "") or "web"
        results.append(
            LiveEventResult(
                title=title[:140],
                url=url,
                snippet=snippet[:240],
                source=host,
                language=language,
                day_label=day_label,
            )
        )
    return results


def build_live_search_query(
    venue_titles: list[str],
    *,
    query: ComedyEventQuery,
) -> str:
    parts: list[str] = ["Bengaluru"]
    if query.language:
        parts.append(query.language)
    if query.is_sports:
        parts.append("live sports match schedule")
    elif query.is_parade_or_expo:
        parts.append("events exhibition parade schedule")
    elif query.is_comedy:
        parts.append("stand up comedy shows")
    else:
        parts.append("comedy events")
    if query.target_date_str:
        parts.append(query.target_date_str)
    elif query.day_label:
        parts.append(query.day_label)
    if venue_titles:
        top_venues = " OR ".join(f'"{v}"' for v in venue_titles[:3])
        parts.append(f"({top_venues})")
    return " ".join(parts)


def _search_via_openai_web(
    venue_titles: list[str],
    *,
    query: ComedyEventQuery,
    settings: Settings,
    timeout_seconds: float = 12.0,
) -> list[LiveEventResult] | None:
    """Use OpenAI Responses API web_search_preview when AI is enabled to verify real-time events."""
    if not settings.ai_enabled or not settings.llm_api_key:
        return None
    if settings.llm_api_key.startswith("sk-..."):
        return None

    date_ctx = query.target_date_str or query.day_label or datetime.now().strftime("%d %b %Y")
    topic = (
        "live sports matches"
        if query.is_sports
        else "exhibitions, parades, or live events"
        if query.is_parade_or_expo
        else f"{query.language + ' ' if query.language else ''}stand-up comedy shows"
    )
    venues_list = ", ".join(venue_titles[:6]) if venue_titles else "Bengaluru venues"
    prompt = (
        f"Search the web for confirmed {topic} in Bengaluru happening on or around {date_ctx}, "
        f"checking these venues if applicable: {venues_list}. "
        "ONLY include events that are genuinely scheduled/confirmed on the web for that timeframe. "
        "If nothing is confirmed, return {\"events\": []}. "
        "Return ONLY valid JSON: {\"events\": [{\"venue_name\": \"...\", \"title\": \"...\", "
        "\"snippet\": \"date, time, details\", \"url\": \"https://...\", \"source\": \"domain\"}]}"
    )

    try:
        ctx = ssl.create_default_context()
        with httpx.Client(verify=ctx, timeout=timeout_seconds) as client:
            resp = client.post(
                "https://api.openai.com/v1/responses",
                headers={
                    "Authorization": f"Bearer {settings.llm_api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": settings.llm_model,
                    "tools": [{"type": "web_search_preview"}],
                    "input": prompt,
                },
            )
        if resp.status_code >= 400:
            return None
        data = resp.json()
        text_out = ""
        for item in data.get("output", []):
            if item.get("type") == "message":
                for c in item.get("content", []):
                    if c.get("type") == "output_text":
                        text_out += c.get("text", "")
        m_json = re.search(r"\{.*\}", text_out, flags=re.DOTALL)
        if not m_json:
            return []
        parsed = json.loads(m_json.group(0))
        results: list[LiveEventResult] = []
        for ev in parsed.get("events", [])[:5]:
            title = str(ev.get("title") or "").strip()
            url = str(ev.get("url") or "https://in.bookmyshow.com/").strip()
            if not title:
                continue
            results.append(
                LiveEventResult(
                    title=title[:140],
                    url=url if url.startswith("http") else "https://in.bookmyshow.com/",
                    snippet=str(ev.get("snippet") or "")[:240],
                    source=str(ev.get("source") or "web"),
                    venue_name=str(ev.get("venue_name") or "").strip() or None,
                    language=query.language,
                    day_label=query.day_label,
                )
            )
        return results
    except Exception as exc:
        logger.debug("OpenAI web_search_preview failed: %s", exc)
        return None


def fetch_live_comedy_happenings(
    venue_titles: list[str],
    *,
    query: ComedyEventQuery,
    settings: Settings,
    timeout_seconds: float = 5.0,
    limit: int = 5,
) -> list[LiveEventResult]:
    """Search the web (OpenAI web search or DuckDuckGo) for live happenings at matched DB venues."""
    if not query.needs_live_verification:
        return []

    openai_res = _search_via_openai_web(
        venue_titles,
        query=query,
        settings=settings,
    )
    if openai_res is not None:
        return openai_res[:limit]

    search_q = build_live_search_query(venue_titles, query=query)
    try:
        ctx = ssl.create_default_context()
        with httpx.Client(
            verify=ctx,
            timeout=timeout_seconds,
            follow_redirects=True,
            headers={"User-Agent": "CRAYZME-Discovery/1.0 (+https://crayzme.in)"},
        ) as client:
            resp = client.get("https://html.duckduckgo.com/html/", params={"q": search_q})
            if resp.status_code != 200:
                return []
            return _parse_ddg_html(
                resp.text,
                language=query.language,
                day_label=query.day_label,
                limit=limit,
            )
    except Exception as exc:
        logger.debug("Live event search skipped/failed: %s", exc)
        return []


def format_live_events_summary(
    events: list[LiveEventResult],
    *,
    query: ComedyEventQuery,
    venue_titles: list[str],
) -> str:
    """Format a grounded, concise live-schedule summary from web results or fallback note."""
    lang_prefix = f"{query.language} " if query.language else ""
    kind = (
        "live sports matches"
        if query.is_sports
        else "events / exhibitions / parades"
        if query.is_parade_or_expo
        else f"{lang_prefix}comedy listings"
    )
    when_suffix = f" for {query.day_label}" if query.day_label else ""
    if query.target_date_str and query.target_date_str != query.day_label:
        when_suffix = f" for {query.day_label} ({query.target_date_str})"

    if not events:
        if query.is_sports or query.is_parade_or_expo:
            return (
                f"\n\nLive schedule check: I searched the web for {kind}{when_suffix} in "
                "Bengaluru and did not find any confirmed matches or scheduled events at "
                "those venues right now."
            )
        venues_note = ", ".join(venue_titles[:3]) if venue_titles else "Bengaluru comedy clubs"
        return (
            f"\n\nLive schedule check: I pulled verified {lang_prefix}comedy venues from "
            f"CRAYZME ({venues_note}). Live web listings were unavailable right now—check "
            f"BookMyShow or District for exact showtimes{when_suffix}."
        )

    lines = [f"\n\nConfirmed {kind}{when_suffix} (via live web search):"]
    for ev in events[:4]:
        venue_tag = f" @ {ev.venue_name}" if ev.venue_name else ""
        snippet = f" — {ev.snippet}" if ev.snippet else ""
        lines.append(f"- {ev.title}{venue_tag} ({ev.source}){snippet} [{ev.url}]")
    return "\n".join(lines)
