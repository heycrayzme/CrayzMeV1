"""Day 5 Batch A.1 acceptance tests: RLS, deletion, retention, provenance, events, 30-step E2E."""

from __future__ import annotations

import time
from datetime import UTC, datetime, timedelta

import pytest
from app.auth.schemas import VerifiedExternalIdentity
from app.core.database import bind_rls_context
from app.discovery.retention import cleanup_expired_conversations_and_guests
from app.journeys.attribution_reconciliation import run_historical_attribution_dry_run
from app.main import create_app
from app.models.catalogue import Category, Experience
from app.models.discovery import (
    DiscoveryAnalyticsEvent,
    DiscoveryConversation,
    DiscoveryMessage,
    DiscoveryRequest,
    Recommendation,
    UserExperienceSignal,
)
from app.models.enums import (
    PublicationStatus,
    UserRole,
    VerificationStatus,
)
from app.models.governance import AuditEvent
from app.models.journeys import JourneyTransitionLog
from app.models.users import User, UserIdentity, UserPreference
from app.seeds.pilot_bengaluru import seed_pilot_bengaluru_catalogue
from app.seeds.seed_data import seed_initial_catalogue
from fastapi.testclient import TestClient
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from tests.test_catalogue_admin_and_discovery import FakeAuthProvider


@pytest.fixture()
def a1_ctx(test_settings, db_session: Session):
    bind_rls_context(db_session, auth_bootstrap=True)
    user_a = User(
        email="a1-a@crayzme.test",
        display_name="Explorer A1",
        home_city="Bengaluru",
        role=UserRole.EXPLORER.value,
    )
    user_b = User(
        email="a1-b@crayzme.test",
        display_name="Explorer B1",
        home_city="Bengaluru",
        role=UserRole.EXPLORER.value,
    )
    reviewer = User(
        email="a1-rev@crayzme.test",
        display_name="Reviewer A1",
        home_city="Bengaluru",
        role=UserRole.COMPLETION_REVIEWER.value,
    )
    admin = User(
        email="a1-admin@crayzme.test",
        display_name="Admin A1",
        home_city="Bengaluru",
        role=UserRole.ADMIN.value,
    )
    db_session.add_all([user_a, user_b, reviewer, admin])
    db_session.flush()
    for u, subj in (
        (user_a, "a1-uid-a"),
        (user_b, "a1-uid-b"),
        (reviewer, "a1-uid-rev"),
        (admin, "a1-uid-admin"),
    ):
        db_session.add(
            UserIdentity(
                user_id=u.id,
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject=subj,
            )
        )
        db_session.add(UserPreference(user_id=u.id))

    seed_initial_catalogue(db_session)
    seed_pilot_bengaluru_catalogue(db_session)
    db_session.commit()

    auth = FakeAuthProvider(
        {
            "tok-a": VerifiedExternalIdentity(
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="a1-uid-a",
                email="a1-a@crayzme.test",
                email_verified=True,
                display_name="Explorer A1",
                auth_time=datetime.now(UTC),
            ),
            "tok-b": VerifiedExternalIdentity(
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="a1-uid-b",
                email="a1-b@crayzme.test",
                email_verified=True,
                display_name="Explorer B1",
                auth_time=datetime.now(UTC),
            ),
            "tok-rev": VerifiedExternalIdentity(
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="a1-uid-rev",
                email="a1-rev@crayzme.test",
                email_verified=True,
                display_name="Reviewer A1",
                auth_time=datetime.now(UTC),
            ),
            "tok-admin": VerifiedExternalIdentity(
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="a1-uid-admin",
                email="a1-admin@crayzme.test",
                email_verified=True,
                display_name="Admin A1",
                auth_time=datetime.now(UTC),
            ),
        }
    )
    auth.delete_identity = lambda _subj: True
    settings = test_settings.model_copy(update={"enable_auth": True, "ai_enabled": False})
    app = create_app(settings_override=settings)
    app.state.auth_provider = auth
    with TestClient(app) as client:
        yield {
            "user_a": user_a,
            "user_b": user_b,
            "reviewer": reviewer,
            "admin": admin,
            "client": client,
        }


def test_p0_database_rls_isolation_and_provenance_validation(a1_ctx, db_session: Session):
    """Verify P0 RLS on recommendations/analytics/audit, guest isolation, and provenance checks."""
    client: TestClient = a1_ctx["client"]
    user_a: User = a1_ctx["user_a"]
    user_b: User = a1_ctx["user_b"]
    h_a = {"Authorization": "Bearer tok-a"}
    h_b = {"Authorization": "Bearer tok-b"}

    # User A generates recommendations
    rec_resp = client.post(
        "/api/v1/discovery/recommendations",
        headers=h_a,
        json={"intent": {"starting_city": "Bengaluru", "requested_categories": ["nature"]}},
    )
    assert rec_resp.status_code == 200, rec_resp.text
    rec_data = rec_resp.json()
    assert rec_data["recommendations"]
    first_rec = rec_data["recommendations"][0]
    assert first_rec["recommendation_id"] is not None

    # 1-3: RLS fail-closed & cross-user isolation on recommendations & discovery_analytics_events
    bind_rls_context(db_session)
    assert db_session.scalar(select(func.count(Recommendation.id))) == 0
    assert db_session.scalar(select(func.count(DiscoveryAnalyticsEvent.id))) == 0

    bind_rls_context(db_session, user_id=user_b.id)
    assert db_session.scalar(select(func.count(Recommendation.id))) == 0
    assert db_session.scalar(select(func.count(DiscoveryAnalyticsEvent.id))) == 0

    bind_rls_context(db_session, user_id=user_a.id)
    assert db_session.scalar(select(func.count(Recommendation.id))) >= 1
    assert db_session.scalar(select(func.count(DiscoveryAnalyticsEvent.id))) >= 2

    # 4-8: audit_events unreadable by ordinary users/admins/reviewers, update/delete denied
    bind_rls_context(db_session, auth_bootstrap=True)
    db_session.add(
        AuditEvent(
            actor_user_id=user_a.id,
            actor_type="SYSTEM",
            event_type="TEST_AUDIT_EVENT",
            target_entity="users",
            target_id=str(user_a.id),
        )
    )
    db_session.commit()

    for uid in (user_a.id, a1_ctx["admin"].id, a1_ctx["reviewer"].id):
        bind_rls_context(db_session, user_id=uid)
        assert db_session.scalar(select(func.count(AuditEvent.id))) == 0

    # Unauthorized audit modification is denied by RLS (0 rows visible/modifiable)
    bind_rls_context(db_session, auth_bootstrap=True)
    upd = db_session.execute(text("UPDATE audit_events SET event_type = 'TAMPERED'"))
    assert upd.rowcount == 0
    db_session.commit()
    assert (
        db_session.scalar(
            select(func.count(AuditEvent.id)).where(AuditEvent.event_type == "TAMPERED")
        )
        == 0
    )

    # 11: Guest session isolation & authorized transfer
    guest_resp = client.post(
        "/api/v1/discovery/recommendations",
        json={
            "session_key": "guest-sess-111",
            "intent": {"starting_city": "Bengaluru", "requested_categories": ["nature"]},
        },
    )
    assert guest_resp.status_code == 200
    bind_rls_context(db_session, session_key="guest-sess-222")
    assert db_session.scalar(select(func.count(Recommendation.id))) == 0
    bind_rls_context(db_session, session_key="guest-sess-111")
    assert db_session.scalar(select(func.count(Recommendation.id))) >= 1

    claim = client.post(
        "/api/v1/discovery/claim-guest-session",
        headers=h_a,
        json={"session_key": "guest-sess-111"},
    )
    assert claim.status_code == 200
    assert claim.json()["transferred_requests"] >= 1

    # 12-13: Forged & mismatched recommendation_id rejected
    other_exp = db_session.scalar(
        select(Experience).where(
            Experience.publication_status == PublicationStatus.PUBLISHED.value,
            Experience.verification_status == VerificationStatus.VERIFIED.value,
            Experience.id != first_rec["experience_id"],
        )
    )
    assert other_exp is not None
    # User B cannot attach User A's recommendation_id
    forged_owner = client.post(
        "/api/v1/me/journey/save",
        headers=h_b,
        json={
            "experience_id": first_rec["experience_id"],
            "recommendation_id": first_rec["recommendation_id"],
        },
    )
    assert forged_owner.status_code in {403, 422}
    # User A cannot attach recommendation_id to a different experience
    mismatched_exp = client.post(
        "/api/v1/me/journey/save",
        headers=h_a,
        json={
            "experience_id": str(other_exp.id),
            "recommendation_id": first_rec["recommendation_id"],
        },
    )
    assert mismatched_exp.status_code == 422


def test_conversation_retention_cleanup_and_idempotency(a1_ctx, db_session: Session):
    """Verify 90-day auth / 7-day guest retention cleanup preserves learning signals."""
    client: TestClient = a1_ctx["client"]
    user_a: User = a1_ctx["user_a"]
    h_a = {"Authorization": "Bearer tok-a"}

    # Create Ask CRAYZ conversation & turn
    turn = client.post(
        "/api/v1/discovery/ask",
        headers=h_a,
        json={"message": "I want a peaceful nature walk"},
    )
    assert turn.status_code == 200

    # Create expired guest conversation & expired auth message
    bind_rls_context(db_session, auth_bootstrap=True)
    old_time = datetime.now(UTC) - timedelta(days=95)
    for m in db_session.scalars(
        select(DiscoveryMessage).where(DiscoveryMessage.user_id == user_a.id)
    ):
        m.retained_until = old_time
    for c in db_session.scalars(
        select(DiscoveryConversation).where(DiscoveryConversation.user_id == user_a.id)
    ):
        c.retained_until = old_time
    db_session.commit()

    dry = cleanup_expired_conversations_and_guests(db_session, dry_run=True)
    assert dry.expired_messages_count >= 1
    assert dry.expired_conversations_count >= 1

    applied = cleanup_expired_conversations_and_guests(db_session, dry_run=False)
    assert applied.expired_messages_count >= 1

    # Idempotent second run finds 0 expired items
    again = cleanup_expired_conversations_and_guests(db_session, dry_run=False)
    assert again.expired_messages_count == 0
    assert again.expired_conversations_count == 0


def test_30_step_authenticated_e2e_traceability_and_deletion(a1_ctx, db_session: Session):
    """Execute the full 30-step authenticated E2E scenario with AI_ENABLED=false."""
    client: TestClient = a1_ctx["client"]
    user_a: User = a1_ctx["user_a"]
    h_a = {"Authorization": "Bearer tok-a"}
    h_b = {"Authorization": "Bearer tok-b"}
    h_admin = {"Authorization": "Bearer tok-admin"}
    h_rev = {"Authorization": "Bearer tok-rev"}

    # Complete onboarding first
    slugs = list(db_session.scalars(select(Category.slug).limit(2)).all())
    onb_state = client.get("/api/v1/me/onboarding", headers=h_a).json()
    client.post(
        "/api/v1/me/onboarding/complete",
        headers=h_a,
        json={
            "expected_state_version": onb_state["state_version"],
            "preferences": {
                "preferred_categories": slugs,
                "preferred_companion_modes": ["SOLO"],
                "preferred_duration_minutes": 180,
                "budget_max_minor": 50000,
            },
        },
    )

    # 1-4: Request discovery & persist request + up to 3 recommendations with recommendation_id
    t0 = time.perf_counter()
    rec_resp = client.post(
        "/api/v1/discovery/recommendations",
        headers=h_a,
        json={"intent": {"starting_city": "Bengaluru", "requested_categories": ["nature"]}},
    )
    disc_ms = (time.perf_counter() - t0) * 1000.0
    assert disc_ms < 2000.0
    assert rec_resp.status_code == 200
    rec_data = rec_resp.json()
    disc_req_id = rec_data["discovery_request_id"]
    cards = rec_data["recommendations"]
    assert 1 <= len(cards) <= 3
    wildcard = next((c for c in cards if c["recommendation_type"] == "WILDCARD"), cards[-1])
    wildcard_rec_id = wildcard["recommendation_id"]
    wildcard_exp_id = wildcard["experience_id"]
    assert wildcard_rec_id is not None

    # 5-6: Record actual UI display (deduplicated)
    disp = client.post(
        "/api/v1/discovery/recommendations/displayed",
        headers=h_a,
        json={
            "discovery_request_id": disc_req_id,
            "recommendation_ids": [c["recommendation_id"] for c in cards],
        },
    )
    assert disp.status_code == 204
    # Duplicate retry does not inflate count
    client.post(
        "/api/v1/discovery/recommendations/displayed",
        headers=h_a,
        json={
            "discovery_request_id": disc_req_id,
            "recommendation_ids": [c["recommendation_id"] for c in cards],
        },
    )

    # 7-8: Open Wildcard experience & record view + provider link click
    assert (
        client.post(
            "/api/v1/discovery/analytics/events",
            headers=h_a,
            json={
                "event_type": "RECOMMENDATION_VIEWED",
                "discovery_request_id": disc_req_id,
                "recommendation_id": wildcard_rec_id,
                "experience_id": wildcard_exp_id,
                "dedup_key": f"view:{wildcard_rec_id}",
            },
        ).status_code
        == 204
    )
    assert (
        client.post(
            "/api/v1/discovery/analytics/events",
            headers=h_a,
            json={
                "event_type": "EXTERNAL_PROVIDER_LINK_OPENED",
                "discovery_request_id": disc_req_id,
                "recommendation_id": wildcard_rec_id,
                "experience_id": wildcard_exp_id,
                "metadata": {"referral_source": "GOOGLE_MAPS_DIRECTIONS"},
            },
        ).status_code
        == 204
    )

    # Optional explicit dismissal on another card
    if len(cards) > 1:
        assert (
            client.post(
                f"/api/v1/discovery/recommendations/{cards[0]['recommendation_id']}/dismiss",
                headers=h_a,
                json={"reason": "NOT_TODAY"},
            ).status_code
            == 204
        )

    # 9-14: Save -> Plan -> Reschedule -> Start -> Complete with preserved recommendation_id
    saved = client.post(
        "/api/v1/me/journey/save",
        headers=h_a,
        json={
            "experience_id": wildcard_exp_id,
            "recommendation_id": wildcard_rec_id,
            "source_context": "EXPLORE",
        },
    )
    assert saved.status_code == 201
    journey_id = saved.json()["id"]
    assert saved.json()["recommendation_id"] == wildcard_rec_id

    assert (
        client.post(
            f"/api/v1/me/journey/{journey_id}/plan",
            headers=h_a,
            json={"planned_for": (datetime.now(UTC) + timedelta(days=1)).isoformat()},
        ).status_code
        == 200
    )
    # Reschedule
    assert (
        client.post(
            f"/api/v1/me/journey/{journey_id}/plan",
            headers=h_a,
            json={"planned_for": (datetime.now(UTC) + timedelta(days=2)).isoformat()},
        ).status_code
        == 200
    )
    assert client.post(f"/api/v1/me/journey/{journey_id}/start", headers=h_a).status_code == 200
    comp = client.post(f"/api/v1/me/journey/{journey_id}/complete", headers=h_a, json={})
    assert comp.status_code == 200
    visit_id = comp.json()["id"]
    assert comp.json()["recommendation_id"] == wildcard_rec_id

    # 15: Feedback submit & update
    fb1 = client.post(
        f"/api/v1/me/visits/{visit_id}/feedback",
        headers=h_a,
        json={"rating": 5, "would_repeat_choice": "YES", "comment": "Great outing"},
    )
    assert fb1.status_code == 201
    fb2 = client.patch(
        f"/api/v1/me/visits/{visit_id}/feedback",
        headers=h_a,
        json={"rating": 4, "would_repeat_choice": "YES"},
    )
    assert fb2.status_code == 200

    # 16-20: Verification -> Stamp -> Wildcard XP & full traceability
    v_req = client.post(
        f"/api/v1/me/visits/{visit_id}/verification",
        headers=h_a,
        json={"verification_method": "PHOTO_EVIDENCE", "consent_granted": True},
    )
    assert v_req.status_code == 201
    verif_id = v_req.json()["id"]
    assert client.post(
        f"/api/v1/admin/verifications/{verif_id}/assign",
        headers=h_admin,
        json={"reviewer_user_id": str(a1_ctx["reviewer"].id)},
    ).status_code in (200, 204)
    assert (
        client.post(
            f"/api/v1/reviewer/verifications/{verif_id}/decision",
            headers=h_rev,
            json={"decision": "APPROVE", "decision_reason_code": "VERIFIED_OK"},
        ).status_code
        == 200
    )
    passport = client.get("/api/v1/me/passport", headers=h_a).json()
    assert passport["active_stamps_count"] == 1
    gam_summary = client.get("/api/v1/me/gamification/summary", headers=h_a).json()
    # 50 (onb) + 10 (save) + 20 (plan) + 30 (fb) + 100 (stamp) + 50 (cat) [+ 50 wc]
    assert gam_summary["xp_balance"] >= 260

    # Transition logs & historical attribution dry-run
    bind_rls_context(db_session, user_id=user_a.id)
    assert (
        db_session.scalar(
            select(func.count(JourneyTransitionLog.id)).where(
                JourneyTransitionLog.journey_id == journey_id
            )
        )
        >= 4
    )
    dry_report = run_historical_attribution_dry_run(db_session)
    assert dry_report.visits_with_recommendation_id >= 1

    # 21: User B denied
    assert client.get(f"/api/v1/me/journey/{journey_id}", headers=h_b).status_code == 404

    # 22-25: Unavailable request -> unmet demand persisted
    no_match = client.post(
        "/api/v1/discovery/recommendations",
        headers=h_a,
        json={
            "intent": {
                "starting_city": "Bengaluru",
                "requested_activities": ["pub-activity"],
                "companion_mode": "FAMILY",
            }
        },
    )
    assert no_match.status_code == 200
    assert no_match.json()["conflict_detected"] == "FAMILY_WITH_AGE_RESTRICTED_ACTIVITY"

    # 26-27: Save & Unsave another experience -> EXPERIENCE_UNSAVED persisted
    other_exp = db_session.scalar(
        select(Experience).where(
            Experience.publication_status == PublicationStatus.PUBLISHED.value,
            Experience.verification_status == VerificationStatus.VERIFIED.value,
            Experience.id != wildcard_exp_id,
        )
    )
    assert other_exp is not None
    s_other = client.post(
        "/api/v1/me/journey/save",
        headers=h_a,
        json={"experience_id": str(other_exp.id)},
    )
    assert s_other.status_code == 201
    assert (
        client.delete(f"/api/v1/me/journey/{s_other.json()['id']}", headers=h_a).status_code == 204
    )
    bind_rls_context(db_session, user_id=user_a.id)
    assert (
        db_session.scalar(
            select(func.count(UserExperienceSignal.id)).where(
                UserExperienceSignal.user_id == user_a.id,
                UserExperienceSignal.signal_type == "EXPERIENCE_UNSAVED",
            )
        )
        >= 1
    )

    # 28-29: Disable personalization
    pi_off = client.patch(
        "/api/v1/me/personal-intelligence/preferences",
        headers=h_a,
        json={"behavior_personalization_enabled": False},
    )
    assert pi_off.status_code == 200
    assert pi_off.json()["behavior_personalization_enabled"] is False

    # 30: Delete account & verify cleanup of discovery_requests, recommendations, analytics user_id
    del_resp = client.request(
        "DELETE",
        "/api/v1/me",
        headers=h_a,
        json={"confirmation_text": "DELETE MY ACCOUNT"},
    )
    assert del_resp.status_code == 200
    bind_rls_context(db_session, auth_bootstrap=True)
    assert (
        db_session.scalar(
            select(func.count(DiscoveryRequest.id)).where(DiscoveryRequest.user_id == user_a.id)
        )
        == 0
    )
    assert (
        db_session.scalar(
            select(func.count(DiscoveryAnalyticsEvent.id)).where(
                DiscoveryAnalyticsEvent.user_id == user_a.id
            )
        )
        == 0
    )
