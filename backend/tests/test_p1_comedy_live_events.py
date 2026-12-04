"""Tests for comedy & regional-language live event detection and web search parsing."""

from __future__ import annotations

from datetime import datetime

from app.discovery.live_events import (
    _parse_ddg_html,
    build_live_search_query,
    extract_comedy_event_query,
    format_live_events_summary,
)


def test_extract_comedy_and_language_with_day() -> None:
    ref = datetime(2026, 12, 2, 18, 0)  # Wednesday
    q = extract_comedy_event_query("kannada standup comedy this saturday", now=ref)
    assert q.is_comedy_or_language is True
    assert q.is_comedy is True
    assert q.language == "Kannada"
    assert q.day_label == "Saturday"
    assert q.target_date_str == "05 Dec 2026"


def test_extract_language_events_without_comedy_keyword() -> None:
    ref = datetime(2026, 12, 2, 18, 0)
    q = extract_comedy_event_query("tamil shows tonight", now=ref)
    assert q.is_comedy_or_language is True
    assert q.language == "Tamil"
    assert q.day_label == "today"
    assert q.target_date_str == "02 Dec 2026"


def test_build_live_search_query_includes_venues_and_language() -> None:
    ref = datetime(2026, 12, 2, 18, 0)
    q = extract_comedy_event_query("hindi comedy tomorrow", now=ref)
    search_str = build_live_search_query(
        ["Ministry Of Comedy", "The Laugh Junction"],
        query=q,
    )
    assert "Bengaluru" in search_str
    assert "Hindi" in search_str
    assert "03 Dec 2026" in search_str
    assert '"Ministry Of Comedy"' in search_str


def test_parse_ddg_html_extracts_results_and_unwraps_url() -> None:
    sample_html = (
        '<div class="result">'
        '<a class="result__a" href="//duckduckgo.com/l/?uddg='
        'https%3A%2F%2Fin.bookmyshow.com%2Fevents%2Fkannada-comedy">'
        "Kannada Stand-up Live at Underground Comedy Club</a>"
        '<a class="result__snippet">Saturday 8 PM show with local comics.</a>'
        "</div>"
    )
    items = _parse_ddg_html(sample_html, language="Kannada", day_label="Saturday")
    assert len(items) == 1
    assert items[0].title == "Kannada Stand-up Live at Underground Comedy Club"
    assert items[0].url == "https://in.bookmyshow.com/events/kannada-comedy"
    assert items[0].source == "in.bookmyshow.com"
    assert items[0].language == "Kannada"


def test_format_live_events_summary_graceful_fallback() -> None:
    q = extract_comedy_event_query("malayalam comedy this weekend")
    msg = format_live_events_summary([], query=q, venue_titles=["The Laugh Junction"])
    assert "Malayalam comedy venues" in msg
    assert "The Laugh Junction" in msg
    assert "BookMyShow" in msg
