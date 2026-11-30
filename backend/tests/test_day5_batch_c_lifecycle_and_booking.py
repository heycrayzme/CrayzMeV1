"""Day 5 Batch C tests: experience commitment, booking handoff, lifecycle, Ask CRAYZ, security."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from app.models.catalogue import Experience
from app.models.enums import PublicationStatus, VerificationStatus
from sqlalchemy import select
from sqlalchemy.orm import Session

from tests.test_day5_batch_b_sharing_and_growth import _setup_batch_b_actors


def test_c_full_lifecycle_booking_handoff_repeat_and_security(test_settings, db_session: Session):
    client, user_a, user_b, _ = _setup_batch_b_actors(test_settings, db_session)
    exp = db_session.scalar(
        select(Experience).where(
            Experience.publication_status == PublicationStatus.PUBLISHED.value,
            Experience.verification_status == VerificationStatus.VERIFIED.value,
            Experience.is_suspended.is_(False),
        )
    )
    assert exp is not None
    ha = {"Authorization": "Bearer tok-a"}
    hb = {"Authorization": "Bearer tok-b"}

    # 1. Initial lifecycle state -> IM_GOING
    lc0 = client.get(f"/api/v1/me/experiences/{exp.id}/lifecycle", headers=ha)
    assert lc0.status_code == 200
    assert lc0.json()["recommended_primary_action"] == "IM_GOING"

    # 2. Plan experience with idempotency_key
    plan_payload = {
        "experience_id": str(exp.id),
        "planned_for": (datetime.now(UTC) + timedelta(days=3)).isoformat(),
        "planned_time": "Morning",
        "companion_mode": "friends",
        "transport_preference": "public_transport",
        "notes": "Meet at West Gate",
        "idempotency_key": "batch-c-plan-1",
    }
    p1 = client.post("/api/v1/me/journey/plan-experience", json=plan_payload, headers=ha)
    assert p1.status_code == 200, p1.text
    p2 = client.post("/api/v1/me/journey/plan-experience", json=plan_payload, headers=ha)
    assert p2.status_code == 200
    assert p1.json()["id"] == p2.json()["id"]
    assert p1.json()["status"] == "PLANNED"
    assert p1.json()["transport_preference"] == "public_transport"

    # 3. Booking handoff & user-confirmed booking
    opened = client.post(
        f"/api/v1/me/experiences/{exp.id}/booking-link-opened",
        json={"source_context": "EXPERIENCE_DETAIL"},
        headers=ha,
    )
    assert opened.status_code == 200
    assert opened.json()["booking_status"] == "BOOKING_LINK_OPENED"

    booked = client.post(
        "/api/v1/me/journey/record-booking",
        json={
            "experience_id": str(exp.id),
            "journey_id": p1.json()["id"],
            "provider_name": "Bengaluru Trails",
            "participant_count": 2,
            "amount_minor": 120000,
            "booking_reference": "PRIV-REF-999",
            "idempotency_key": "batch-c-book-1",
        },
        headers=ha,
    )
    assert booked.status_code == 200
    assert booked.json()["booking_status"] == "USER_CONFIRMED"
    assert booked.json()["booking_reference"] == "PRIV-REF-999"

    # Cross-user isolation: User B cannot view or cancel User A's journey/booking
    assert client.get(f"/api/v1/me/journey/{p1.json()['id']}", headers=hb).status_code == 404
    assert (
        client.post(f"/api/v1/me/journey/{p1.json()['id']}/cancel-booking", headers=hb).status_code
        == 404
    )

    # 4. Start experience ("I'm here now") idempotently -> GOING
    s1 = client.post(
        "/api/v1/me/journey/start-experience",
        json={"experience_id": str(exp.id)},
        headers=ha,
    )
    assert s1.status_code == 200
    assert s1.json()["status"] == "GOING"
    s2 = client.post(
        "/api/v1/me/journey/start-experience",
        json={"experience_id": str(exp.id)},
        headers=ha,
    )
    assert s2.status_code == 200
    assert s2.json()["id"] == s1.json()["id"]

    # 5. Complete experience -> EARN_PASSPORT_STAMP (no premature stamp)
    comp = client.post(
        f"/api/v1/me/journey/{s1.json()['id']}/complete",
        json={"companion_mode": "friends", "idempotency_key": "batch-c-comp-1"},
        headers=ha,
    )
    assert comp.status_code == 200
    lc1 = client.get(f"/api/v1/me/experiences/{exp.id}/lifecycle", headers=ha)
    assert lc1.status_code == 200
    assert lc1.json()["recommended_primary_action"] == "EARN_PASSPORT_STAMP"
    assert lc1.json()["passport_stamp_id"] is None

    # 6. Repeat experience
    rep = client.post(
        "/api/v1/me/journey/repeat",
        json={"experience_id": str(exp.id), "planned_time": "Evening", "idempotency_key": "rep-1"},
        headers=ha,
    )
    assert rep.status_code == 200
    assert rep.json()["status"] == "PLANNED"
    assert rep.json()["id"] != s1.json()["id"]


def test_c_ask_crayz_lifecycle_commands_and_confirmation_security(
    test_settings, db_session: Session
):
    client, user_a, user_b, _ = _setup_batch_b_actors(test_settings, db_session)
    exp = db_session.scalar(
        select(Experience).where(
            Experience.publication_status == PublicationStatus.PUBLISHED.value,
            Experience.verification_status == VerificationStatus.VERIFIED.value,
            Experience.is_suspended.is_(False),
        )
    )
    assert exp is not None
    ha = {"Authorization": "Bearer tok-a"}
    hb = {"Authorization": "Bearer tok-b"}

    # 1. Ask CRAYZ plan command -> returns confirmation prompt, does NOT mutate DB yet
    ask = client.post(
        "/api/v1/discovery/ask",
        json={"message": f"I'm going to {exp.title} on Sunday"},
        headers=ha,
    )
    assert ask.status_code == 200, ask.text
    body = ask.json()
    assert body["used_llm"] is False
    lc_conf = body["lifecycle_confirmation"]
    assert lc_conf is not None
    assert lc_conf["action"] == "PLAN"
    assert lc_conf["resolved_date_label"] is not None
    conv_id = body["conversation"]["conversation_id"]

    # Confirming before mutation: journey should not exist yet
    dash_before = client.get("/api/v1/me/journey", headers=ha).json()
    assert len(dash_before["planned"]) == 0

    # Cross-user confirmation rejected (403)
    bad_user = client.post(
        f"/api/v1/discovery/conversations/{conv_id}/confirm-lifecycle",
        json={"confirmation_token": lc_conf["confirmation_token"]},
        headers=hb,
    )
    assert bad_user.status_code == 403

    # Valid confirmation executes plan
    ok = client.post(
        f"/api/v1/discovery/conversations/{conv_id}/confirm-lifecycle",
        json={"confirmation_token": lc_conf["confirmation_token"]},
        headers=ha,
    )
    assert ok.status_code == 200
    assert ok.json()["status"] == "CONFIRMED"

    # Replay rejected (409)
    replay = client.post(
        f"/api/v1/discovery/conversations/{conv_id}/confirm-lifecycle",
        json={"confirmation_token": lc_conf["confirmation_token"]},
        headers=ha,
    )
    assert replay.status_code == 409

    # Read-only queries
    q1 = client.post(
        "/api/v1/discovery/ask",
        json={"message": "Show my upcoming experiences"},
        headers=ha,
    )
    assert q1.status_code == 200
    assert exp.title in q1.json()["assistant_message"]

    q2 = client.post(
        "/api/v1/discovery/ask",
        json={"message": "How do I earn my stamp?"},
        headers=ha,
    )
    assert q2.status_code == 200
    assert "Passport" in q2.json()["assistant_message"]
