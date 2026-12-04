"""Acceptance test suite for Enablement, CRAYZ Mobility, Commerce, and Pulse (14 scenarios)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from app.core.config import get_settings
from app.core.database import bind_rls_context, build_engine, build_session_factory
from app.discovery.enablement import build_cost_and_readiness, rank_mobility_options
from app.discovery.pulse import get_pulse_summary, record_pulse_event
from app.discovery.schemas import DiscoveryRecommendationRequest, StructuredDiscoveryIntent
from app.discovery.service import generate_recommendations
from app.models.catalogue import Experience
from app.models.enablement import MobilityPartnerService
from app.partner.router import MobilityServiceCreateRequest, update_mobility_service
from fastapi import HTTPException
from scripts.seed_kadalekai_parishe_2026 import seed_kadalekai_parishe_2026
from sqlalchemy import select, text


@pytest.fixture(scope="module")
def _engine():
    s = get_settings()
    eng = build_engine(s)
    yield eng
    eng.dispose()


@pytest.fixture()
def db(_engine):
    sf = build_session_factory(_engine)
    with sf() as session:
        bind_rls_context(session)
        seed_kadalekai_parishe_2026(session)
        yield session


def test_01_athome_science_no_unnecessary_transport(db):
    exp = db.scalar(select(Experience).where(Experience.slug == "diy-baking-soda-volcano"))
    assert exp is not None
    opts = rank_mobility_options(db, exp, distance_km=10.0, group_size=2)
    assert opts == []


def test_02_family_outing_receives_group_transport(db):
    exp = db.scalar(select(Experience).where(Experience.slug == "lalbagh-botanical-garden-walk"))
    if exp is None:
        exp = db.scalar(select(Experience).where(Experience.execution_mode == "IN_PERSON").limit(1))
    assert exp is not None
    opts = rank_mobility_options(db, exp, distance_km=8.0, group_size=4)
    modes = [o["mode"] for o in opts]
    assert any(m in {"GROUP_TRANSPORT", "CAB", "METRO"} for m in modes)


def test_03_budget_conscious_user_gets_public_transport(db):
    exp = db.scalar(select(Experience).where(Experience.execution_mode == "IN_PERSON").limit(1))
    assert exp is not None
    opts = rank_mobility_options(db, exp, distance_km=1.8, group_size=1, budget_max_minor=0)
    assert len(opts) >= 2
    assert opts[0]["mode"] in {"WALKING", "METRO", "BUS"}


def test_04_crowded_festival_receives_metro_transport_advisory(db):
    resp = generate_recommendations(
        db,
        request=DiscoveryRecommendationRequest(
            intent=StructuredDiscoveryIntent(
                raw_query="Kadalekai Parishe",
                starting_locality="Indiranagar",
                preferred_date=date(2026, 12, 6),
            ),
            session_key="mob-s04",
        ),
        user=None,
    )
    kp = next(
        (c for c in resp.recommendations if c.slug == "kadalekai-parishe-basavanagudi-2026"), None
    )
    assert kp is not None
    assert len(kp.mobility_options) >= 1
    assert kp.mobility_options[0]["mode"] == "METRO"


def test_05_user_dislikes_crowds_gets_alternative(db):
    resp = generate_recommendations(
        db,
        request=DiscoveryRecommendationRequest(
            intent=StructuredDiscoveryIntent(
                raw_query="Kadalekai Parishe on December 6, 2026 but avoid crowds",
                starting_locality="Basavanagudi",
                preferred_date=date(2026, 12, 6),
                requested_categories=["culture"],
            ),
            session_key="mob-s05",
        ),
        user=None,
    )
    assert "kadalekai-parishe-basavanagudi-2026" not in [c.slug for c in resp.recommendations]


def test_06_products_and_transport_respect_intended_date(db):
    resp = generate_recommendations(
        db,
        request=DiscoveryRecommendationRequest(
            intent=StructuredDiscoveryIntent(
                raw_query="Kadalekai Parishe on December 6, 2026",
                starting_locality="Basavanagudi",
            ),
            session_key="mob-s06",
        ),
        user=None,
    )
    assert resp.resolved_visit_date == date(2026, 12, 6)


def test_07_duplicate_and_bot_events_do_not_inflate_pulse(db):
    exp = db.scalar(select(Experience).where(Experience.slug == "diy-baking-soda-volcano"))
    assert exp is not None
    prefix = f"dup-{uuid4().hex[:6]}"
    # 3 distinct human users + 1 duplicate + 1 bot
    for i in range(3):
        record_pulse_event(
            db,
            experience_id=exp.id,
            event_type="INTEREST",
            actor_key=f"user-{prefix}-{i}",
            dedup_key=f"{prefix}-u-{i}",
            user_agent="Mozilla/5.0",
        )
    dup_res = record_pulse_event(
        db,
        experience_id=exp.id,
        event_type="INTEREST",
        actor_key=f"user-{prefix}-0",
        dedup_key=f"{prefix}-u-0",
        user_agent="Mozilla/5.0",
    )
    assert dup_res["deduplicated"] is True
    bot_res = record_pulse_event(
        db,
        experience_id=exp.id,
        event_type="INTEREST",
        actor_key=f"bot-{prefix}",
        dedup_key=f"{prefix}-bot",
        user_agent="Googlebot/2.1",
    )
    assert bot_res["is_bot_filtered"] is True
    summary = get_pulse_summary(db, experience_id=exp.id)
    assert summary["explicit_interest"] is not None
    assert summary["is_venue_crowd_measurement"] is False
    db.execute(
        text("DELETE FROM pulse_engagement_events WHERE dedup_key LIKE :p"), {"p": f"{prefix}%"}
    )
    db.commit()


def test_08_and_09_booking_clicks_vs_confirmed_bookings_and_dates(db):
    exp = db.scalar(
        select(Experience).where(Experience.slug == "kadalekai-parishe-basavanagudi-2026")
    )
    assert exp is not None
    prefix = f"bk-{uuid4().hex[:6]}"
    today_ist = datetime.now(UTC).date()
    future_visit = today_ist + timedelta(days=5)

    for i in range(3):
        record_pulse_event(
            db,
            experience_id=exp.id,
            event_type="BOOKING_CLICK",
            actor_key=f"click-{prefix}-{i}",
            dedup_key=f"{prefix}-clk-{i}",
            activity_date_ist=future_visit,
        )
        record_pulse_event(
            db,
            experience_id=exp.id,
            event_type="CONFIRMED_BOOKING",
            actor_key=f"book-{prefix}-{i}",
            dedup_key=f"{prefix}-bk-{i}",
            activity_date_ist=future_visit,
        )

    s_today = get_pulse_summary(db, experience_id=exp.id, target_date_ist=today_ist)
    s_future = get_pulse_summary(db, experience_id=exp.id, target_date_ist=future_visit)
    assert s_today["bookings_made_today"] >= 3
    assert s_today["bookings_scheduled_for_date"] is None  # <3 scheduled for today
    assert s_future["bookings_scheduled_for_date"] >= 3
    db.execute(
        text("DELETE FROM pulse_engagement_events WHERE dedup_key LIKE :p"), {"p": f"{prefix}%"}
    )
    db.commit()


def test_10_unavailable_partner_service_does_not_invalidate_experience(db):
    exp = db.scalar(select(Experience).where(Experience.execution_mode == "IN_PERSON").limit(1))
    assert exp is not None
    svc = MobilityPartnerService(
        partner_id=uuid4(),
        provider_name="Unapproved Cab Partner",
        mode="CAB",
        status="PENDING_REVIEW",
    )
    db.add(svc)
    db.flush()
    opts = rank_mobility_options(db, exp, distance_km=5.0, group_size=2)
    assert "Unapproved Cab Partner" not in [o["provider_name"] for o in opts]
    assert len(opts) >= 1
    db.rollback()


def test_11_total_cost_respects_group_size_and_mandatory_expenses(db):
    exp = db.scalar(
        select(Experience).where(Experience.slug == "kadalekai-parishe-basavanagudi-2026")
    )
    assert exp is not None
    cost_1, chk_1 = build_cost_and_readiness(
        exp, materials=[], products=[], mobility_options=[], group_size=1
    )
    cost_4, _ = build_cost_and_readiness(
        exp, materials=[], products=[], mobility_options=[], group_size=4
    )
    assert cost_4["group_size"] == 4
    assert cost_4["total_estimated_max_minor"] > cost_1["total_estimated_max_minor"]
    assert "does not guarantee" in chk_1["disclaimer"]


def test_12_partner_cannot_modify_another_partners_mobility_service(db):
    owner1 = uuid4()
    owner2 = uuid4()
    p1_id = uuid4()
    db.execute(
        text(
            """
            INSERT INTO partner_accounts (
                id, owner_user_id, business_name, contact_name, contact_email,
                locality, category_focus, description, status, partner_type
            )
            VALUES (
                :pid, :uid, 'Mob Partner 1', 'Mob Owner', 'mob@example.com',
                'Indiranagar', 'adventure', 'Mobility provider', 'APPROVED', 'MOBILITY_PROVIDER'
            )
            """
        ),
        {"pid": p1_id, "uid": owner1},
    )
    svc = MobilityPartnerService(
        partner_id=p1_id,
        provider_name="Legit Shuttle",
        mode="GROUP_TRANSPORT",
        status="APPROVED",
    )
    db.add(svc)
    db.flush()

    fake_other = SimpleNamespace(id=owner2, email="attacker@example.com")
    with pytest.raises(HTTPException) as exc:
        update_mobility_service(
            svc.id,
            MobilityServiceCreateRequest(provider_name="Hijacked Shuttle", mode="CAB"),
            db,
            fake_other,
        )
    assert exc.value.status_code == 403
    db.rollback()


def test_13_pulse_privacy_suppression_low_volume(db):
    exp = db.scalar(select(Experience).where(Experience.slug == "diy-density-rainbow-tower"))
    assert exp is not None
    prefix = f"priv-{uuid4().hex[:6]}"
    # Only 2 users (<3 k-anonymity threshold) -> must be suppressed
    for i in range(2):
        record_pulse_event(
            db,
            experience_id=exp.id,
            event_type="VIEW",
            actor_key=f"u-{prefix}-{i}",
            dedup_key=f"{prefix}-v-{i}",
        )
    summary = get_pulse_summary(db, experience_id=exp.id)
    assert summary["suppressed_low_volume"] is True
    assert summary["unique_views"] is None
    db.execute(
        text("DELETE FROM pulse_engagement_events WHERE dedup_key LIKE :p"), {"p": f"{prefix}%"}
    )
    db.commit()
