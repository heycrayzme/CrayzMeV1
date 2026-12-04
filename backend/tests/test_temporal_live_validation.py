"""Acceptance test suite for Temporal Eligibility & Live Context Validation (18 scenarios)."""

from __future__ import annotations

from datetime import UTC, date, datetime
from uuid import uuid4

import pytest
from app.core.config import get_settings
from app.core.database import bind_rls_context, build_engine, build_session_factory
from app.discovery.conversations import AskCrayzTurnRequest, process_ask_crayz_turn
from app.discovery.innovations import get_cooled_down_experience_ids, record_experience_cooldown
from app.discovery.live_validator import (
    clear_live_validation_caches,
    evaluate_candidate_live_context,
    fetch_live_web_evidence,
    set_mock_web_handler,
)
from app.discovery.schemas import DiscoveryRecommendationRequest, StructuredDiscoveryIntent
from app.discovery.service import generate_recommendations
from app.discovery.temporal import IST, evaluate_temporal_eligibility, resolve_intended_date
from app.models.catalogue import Experience
from app.models.enums import (
    CostBasis,
    CostType,
    ExperienceType,
    OfferingType,
    PublicationStatus,
    RiskLevel,
    VerificationStatus,
)
from app.models.temporal import ExperienceOccurrence
from app.models.users import User
from scripts.seed_kadalekai_parishe_2026 import seed_kadalekai_parishe_2026
from sqlalchemy import select


@pytest.fixture(scope="module")
def _engine():
    s = get_settings()
    eng = build_engine(s)
    yield eng
    eng.dispose()


@pytest.fixture()
def db_session(_engine):
    sf = build_session_factory(_engine)
    with sf() as db:
        bind_rls_context(db)
        seed_kadalekai_parishe_2026(db)
        yield db
        set_mock_web_handler(None)
        clear_live_validation_caches()


def _get_kadalekai(db) -> Experience:
    exp = db.scalar(
        select(Experience).where(Experience.slug == "kadalekai-parishe-basavanagudi-2026")
    )
    assert exp is not None
    return exp


def test_01_dec_4_2026_festival_excluded_same_day(db_session):
    exp = _get_kadalekai(db_session)
    res = evaluate_temporal_eligibility(db_session, exp, target_date=date(2026, 12, 4))
    assert not res.is_eligible
    assert res.reason_code == "OUTSIDE_CONFIRMED_OCCURRENCE"


def test_02_dec_5_to_8_2026_festival_eligible(db_session):
    exp = _get_kadalekai(db_session)
    for day in (5, 6, 7, 8):
        res = evaluate_temporal_eligibility(db_session, exp, target_date=date(2026, 12, day))
        assert res.is_eligible, f"Dec {day} should be eligible"
        assert res.applicable_dates_label is not None


def test_03_dec_9_2026_festival_excluded_traffic_advisory_active(db_session):
    exp = _get_kadalekai(db_session)
    t_res = evaluate_temporal_eligibility(db_session, exp, target_date=date(2026, 12, 9))
    assert not t_res.is_eligible

    # Nearby Basavanagudi venue still receives the Dec 5-9 traffic advisory
    bull_temple = db_session.scalar(
        select(Experience).where(Experience.locality == "Basavanagudi").limit(1)
    )
    assert bull_temple is not None
    lv = evaluate_candidate_live_context(db_session, bull_temple, target_date=date(2026, 12, 9))
    assert any(a["advisory_type"] == "TRAFFIC" for a in lv.advisories)


def test_04_dec_10_2026_festival_and_traffic_advisory_excluded(db_session):
    exp = _get_kadalekai(db_session)
    t_res = evaluate_temporal_eligibility(db_session, exp, target_date=date(2026, 12, 10))
    assert not t_res.is_eligible
    assert t_res.is_expired

    lv = evaluate_candidate_live_context(db_session, exp, target_date=date(2026, 12, 10))
    assert not any(a["advisory_type"] == "TRAFFIC" for a in lv.advisories)


def test_05_dec_2027_no_auto_recurrence(db_session):
    exp = _get_kadalekai(db_session)
    d_2027 = resolve_intended_date("Kadalekai Parishe in December 2027")
    assert d_2027.year == 2027
    t_res = evaluate_temporal_eligibility(db_session, exp, target_date=d_2027)
    assert not t_res.is_eligible
    assert t_res.is_expired


def test_06_future_valid_date_eligible_before_event_starts(db_session):
    now_ist = datetime(2026, 12, 4, 10, 0, tzinfo=IST)
    target = resolve_intended_date("traditional festival on December 6, 2026", now_ist=now_ist)
    assert target == date(2026, 12, 6)
    resp = generate_recommendations(
        db_session,
        request=DiscoveryRecommendationRequest(
            intent=StructuredDiscoveryIntent(
                raw_query="kadalekai parishe",
                starting_locality="Basavanagudi",
                preferred_date=target,
                requested_categories=["culture"],
            ),
            session_key="test-s06",
        ),
        user=None,
    )
    slugs = [c.slug for c in resp.recommendations]
    assert "kadalekai-parishe-basavanagudi-2026" in slugs


def test_07_user_dislikes_crowds_festival_replaced(db_session):
    exp = _get_kadalekai(db_session)
    lv = evaluate_candidate_live_context(
        db_session,
        exp,
        target_date=date(2026, 12, 6),
        raw_query="cultural outing in Basavanagudi, please avoid crowds and keep it quiet",
    )
    assert lv.outcome == "REPLACE"

    resp = generate_recommendations(
        db_session,
        request=DiscoveryRecommendationRequest(
            intent=StructuredDiscoveryIntent(
                raw_query="kadalekai parishe on December 6, 2026 but avoid crowds",
                starting_locality="Basavanagudi",
                preferred_date=date(2026, 12, 6),
                requested_categories=["culture"],
            ),
            session_key="test-s07",
        ),
        user=None,
    )
    slugs = [c.slug for c in resp.recommendations]
    assert "kadalekai-parishe-basavanagudi-2026" not in slugs


def test_08_user_enjoys_festivals_retained_with_crowd_and_transport_advisories(db_session):
    resp = generate_recommendations(
        db_session,
        request=DiscoveryRecommendationRequest(
            intent=StructuredDiscoveryIntent(
                raw_query="kadalekai parishe",
                starting_locality="Basavanagudi",
                preferred_date=date(2026, 12, 6),
                requested_categories=["culture"],
            ),
            session_key="test-s08",
        ),
        user=None,
    )
    match = next(
        (c for c in resp.recommendations if c.slug == "kadalekai-parishe-basavanagudi-2026"), None
    )
    assert match is not None
    assert match.applicable_dates is not None
    assert match.recommended_transport and "Metro" in match.recommended_transport
    assert any(a["advisory_type"] in {"TRAFFIC", "CROWD"} for a in match.live_advisories)


def test_09_nearby_park_receives_geographic_crowd_advisory(db_session):
    park = db_session.scalar(
        select(Experience).where(Experience.slug == "bugle-rock-park-basavanagudi")
    )
    assert park is not None
    lv = evaluate_candidate_live_context(db_session, park, target_date=date(2026, 12, 6))
    assert any(a["advisory_type"] == "CROWD" for a in lv.advisories)
    assert any(a["advisory_type"] == "TRAFFIC" for a in lv.advisories)


def test_10_selective_replacement_preserves_other_two(db_session):
    # Mock web handler flags only one specific title as closed
    def mock_web(q: str, d: date):
        if "Kadalekai Parishe" in q:
            return {
                "status": "LIVE_VERIFIED",
                "advisories": [
                    {
                        "advisory_type": "CLOSURE",
                        "severity": "CRITICAL",
                        "headline": "Mocked temporary closure",
                        "outcome_hint": "REPLACE",
                    }
                ],
                "sources": [{"label": "Mock Official", "url": "https://karnatakatourism.org/"}],
            }
        return {"status": "LIVE_VERIFIED", "advisories": [], "sources": []}

    set_mock_web_handler(mock_web)
    resp = generate_recommendations(
        db_session,
        request=DiscoveryRecommendationRequest(
            intent=StructuredDiscoveryIntent(
                raw_query="kadalekai parishe",
                starting_locality="Basavanagudi",
                preferred_date=date(2026, 12, 6),
                requested_categories=["culture"],
            ),
            session_key="test-s10",
        ),
        user=None,
    )
    assert "kadalekai-parishe-basavanagudi-2026" not in [c.slug for c in resp.recommendations]
    assert len(resp.recommendations) >= 2
    assert any("Kadalekai Parishe" in n for n in resp.replacement_notices)


def test_11_cancelled_or_postponed_event_excluded(db_session):
    slug = f"test-cancelled-{uuid4().hex[:6]}"
    exp = Experience(
        slug=slug,
        title="Cancelled Mock Concert",
        short_description="Short desc for cancelled event",
        detailed_description="Detailed desc for cancelled event",
        city="Bengaluru",
        state="Karnataka",
        country="India",
        locality="Indiranagar",
        location_name="Indiranagar Club",
        experience_type=ExperienceType.HOSTED.value,
        offering_type=OfferingType.ONE_TIME.value,
        estimated_duration_minutes=120,
        cost_basis=CostBasis.PER_PERSON.value,
        cost_type=CostType.UNKNOWN.value,
        risk_level=RiskLevel.LOW.value,
        verification_status=VerificationStatus.VERIFIED.value,
        publication_status=PublicationStatus.PUBLISHED.value,
        last_verified_at=datetime.now(UTC),
    )
    db_session.add(exp)
    db_session.flush()
    occ = ExperienceOccurrence(
        experience_id=exp.id,
        title="Cancelled Edition",
        occurrence_status="CANCELLED",
        start_at=datetime(2026, 12, 6, 18, 0, tzinfo=IST).astimezone(UTC),
        end_at=datetime(2026, 12, 6, 21, 0, tzinfo=IST).astimezone(UTC),
    )
    db_session.add(occ)
    db_session.flush()
    t_res = evaluate_temporal_eligibility(db_session, exp, target_date=date(2026, 12, 6))
    assert not t_res.is_eligible
    assert t_res.reason_code == "EVENT_CANCELLED"
    db_session.rollback()


def test_12_web_provider_unavailable_returns_unverified(db_session, monkeypatch):
    monkeypatch.setenv("WEB_SEARCH_PROVIDER", "disabled")
    get_settings.cache_clear()
    clear_live_validation_caches()
    res = fetch_live_web_evidence(
        "test-unavail", search_query="Lalbagh Flower Show", target_date=date(2026, 12, 6)
    )
    assert res["status"] == "UNVERIFIED"
    get_settings.cache_clear()


def test_13_combined_outing_temporal_recalculation(db_session):
    s = get_settings()
    res = process_ask_crayz_turn(
        db_session,
        payload=AskCrayzTurnRequest(
            message=(
                "adventurous near Koramangala and then good veg food nearby on December 6, 2026"
            ),
            session_key="test-s13",
        ),
        user=None,
        settings=s,
    )
    assert res.discovery_response is not None
    assert res.discovery_response.resolved_visit_date == date(2026, 12, 6)
    assert res.discovery_response.combo_bundle is not None
    assert res.discovery_response.combo_bundle["stop_count"] >= 2


def test_14_passport_history_accessible_after_event_expiry(db_session):
    exp = _get_kadalekai(db_session)
    # Even when Dec 10 is expired for discovery, the master record & occurrence remain readable
    t_res = evaluate_temporal_eligibility(db_session, exp, target_date=date(2026, 12, 10))
    assert t_res.is_expired
    assert t_res.active_occurrence is not None
    assert exp.title == "Kadalekai Parishe 2026"


def test_15_partner_published_events_follow_temporal_rules(db_session):
    slug = f"partner-dated-{uuid4().hex[:6]}"
    exp = Experience(
        slug=slug,
        title="Partner Weekend Workshop",
        short_description="Short partner workshop",
        detailed_description="Detailed partner workshop",
        city="Bengaluru",
        state="Karnataka",
        country="India",
        locality="Indiranagar",
        location_name="Indiranagar Studio",
        experience_type=ExperienceType.HOSTED.value,
        offering_type=OfferingType.ONE_TIME.value,
        event_start_at=datetime(2026, 12, 6, 10, 0, tzinfo=IST).astimezone(UTC),
        event_end_at=datetime(2026, 12, 6, 13, 0, tzinfo=IST).astimezone(UTC),
        estimated_duration_minutes=180,
        cost_basis=CostBasis.PER_PERSON.value,
        cost_type=CostType.UNKNOWN.value,
        risk_level=RiskLevel.LOW.value,
        verification_status=VerificationStatus.VERIFIED.value,
        publication_status=PublicationStatus.PUBLISHED.value,
        last_verified_at=datetime.now(UTC),
    )
    db_session.add(exp)
    db_session.flush()
    assert evaluate_temporal_eligibility(db_session, exp, target_date=date(2026, 12, 6)).is_eligible
    assert not evaluate_temporal_eligibility(
        db_session, exp, target_date=date(2026, 12, 7)
    ).is_eligible
    db_session.rollback()


def test_16_re_running_event_import_no_duplicates(db_session):
    seed_kadalekai_parishe_2026(db_session)
    res2 = seed_kadalekai_parishe_2026(db_session)
    assert res2["experience"] == "updated"
    assert res2["occurrence"] == "updated"
    count = db_session.scalars(
        select(Experience).where(Experience.slug == "kadalekai-parishe-basavanagudi-2026")
    ).all()
    assert len(count) == 1


def test_17_21_day_cooldown_intact(db_session):
    exp = _get_kadalekai(db_session)
    sess = f"cool-{uuid4().hex[:8]}"
    record_experience_cooldown(
        db_session, user_id=None, session_key=sess, experience_ids=[exp.id], days=21
    )
    db_session.flush()
    cooled = get_cooled_down_experience_ids(db_session, user_id=None, session_key=sess)
    assert exp.id in cooled
    db_session.rollback()


def test_18_guest_and_authenticated_identical_temporal_rules(db_session):
    guest_resp = generate_recommendations(
        db_session,
        request=DiscoveryRecommendationRequest(
            intent=StructuredDiscoveryIntent(
                raw_query="kadalekai parishe on December 4, 2026",
                starting_locality="Basavanagudi",
                preferred_date=date(2026, 12, 4),
                requested_categories=["culture"],
            ),
            session_key="guest-s18",
        ),
        user=None,
    )
    user = db_session.scalar(select(User).limit(1))
    auth_resp = generate_recommendations(
        db_session,
        request=DiscoveryRecommendationRequest(
            intent=StructuredDiscoveryIntent(
                raw_query="kadalekai parishe on December 4, 2026",
                starting_locality="Basavanagudi",
                preferred_date=date(2026, 12, 4),
                requested_categories=["culture"],
            ),
        ),
        user=user,
    )
    assert "kadalekai-parishe-basavanagudi-2026" not in [c.slug for c in guest_resp.recommendations]
    assert "kadalekai-parishe-basavanagudi-2026" not in [c.slug for c in auth_resp.recommendations]


def test_19_exact_event_search_with_explicit_date_in_raw_query(db_session):
    resp = generate_recommendations(
        db_session,
        request=DiscoveryRecommendationRequest(
            intent=StructuredDiscoveryIntent(
                raw_query="Kadalekai Parishe on December 6, 2026",
                starting_locality="Basavanagudi",
            ),
            session_key="test-s19",
        ),
        user=None,
    )
    assert resp.resolved_visit_date == date(2026, 12, 6)
    assert "kadalekai-parishe-basavanagudi-2026" in [c.slug for c in resp.recommendations]


def test_20_upcoming_event_before_start_date_shows_upcoming_confirmed(db_session):
    exp = _get_kadalekai(db_session)
    t_res = evaluate_temporal_eligibility(db_session, exp, target_date=date(2026, 12, 4))
    assert not t_res.is_eligible
    assert not t_res.is_expired
    assert t_res.status_label == "UPCOMING_CONFIRMED"
    assert t_res.applicable_dates_label == "Dec 05–08, 2026"


def test_21_all_dated_events_have_occurrence_records(db_session):
    dated = db_session.scalars(
        select(Experience).where(
            (Experience.offering_type == "ONE_TIME") | (Experience.event_start_at.is_not(None))
        )
    ).all()
    assert len(dated) >= 1
    for exp in dated:
        occ = db_session.scalar(
            select(ExperienceOccurrence.id)
            .where(ExperienceOccurrence.experience_id == exp.id)
            .limit(1)
        )
        assert occ is not None, f"Dated experience {exp.slug} missing ExperienceOccurrence"


def test_22_conflicting_sources_and_cache_reuse(db_session):
    exp = _get_kadalekai(db_session)
    occ = db_session.scalar(
        select(ExperienceOccurrence).where(ExperienceOccurrence.experience_id == exp.id).limit(1)
    )
    assert occ is not None
    assert "conflicting_published_dates_note" in (occ.verification_metadata or {})

    calls = 0

    def counting_mock(q: str, d: date):
        nonlocal calls
        calls += 1
        return {"status": "LIVE_VERIFIED", "advisories": [], "sources": []}

    set_mock_web_handler(counting_mock)
    fetch_live_web_evidence(
        "cache-key-22", search_query="Basavanagudi", target_date=date(2026, 12, 6)
    )
    fetch_live_web_evidence(
        "cache-key-22", search_query="Basavanagudi", target_date=date(2026, 12, 6)
    )
    assert calls == 1
