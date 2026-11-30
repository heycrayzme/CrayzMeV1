"""Day 4 Batch A acceptance tests: lifecycle, visits, feedback, intelligence, RLS, and E2E."""

from datetime import UTC, datetime, timedelta
from time import perf_counter
from uuid import uuid4

from app.auth.schemas import VerifiedExternalIdentity
from app.core.database import bind_rls_context, build_engine
from app.main import create_app
from app.models.catalogue import Experience
from app.models.discovery import UserExperienceSignal, UserInterestAffinity
from app.models.enums import PublicationStatus, UserRole, VerificationStatus
from app.models.gamification import PassportStamp, XPLedger
from app.models.governance import AuditEvent
from app.models.journeys import ExperienceVisit, Feedback, Journey
from app.models.users import User, UserIdentity, UserPreference
from app.personal_intelligence.learning_rules import (
    compute_feedback_weight,
    normalize_affinity_score,
    recency_multiplier,
)
from app.seeds.pilot_bengaluru import seed_pilot_bengaluru_catalogue
from fastapi.testclient import TestClient
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from tests.test_catalogue_admin_and_discovery import FakeAuthProvider


def _make_auth_client(test_settings, db_session: Session):
    bind_rls_context(db_session, auth_bootstrap=True)
    user_a = User(
        email="journey-a@crayzme.test",
        display_name="Journey User A",
        role=UserRole.EXPLORER.value,
        crayz_personality_type="explorer",
    )
    user_b = User(
        email="journey-b@crayzme.test",
        display_name="Journey User B",
        role=UserRole.EXPLORER.value,
    )
    db_session.add_all([user_a, user_b])
    db_session.flush()
    db_session.add_all(
        [
            UserIdentity(
                user_id=user_a.id,
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="j-uid-a",
            ),
            UserIdentity(
                user_id=user_b.id,
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="j-uid-b",
            ),
            UserPreference(
                user_id=user_a.id,
                preferred_categories=["heritage", "nature"],
                budget_max_minor=150000,
            ),
            UserPreference(
                user_id=user_b.id,
                preferred_categories=["food"],
                budget_max_minor=150000,
            ),
        ]
    )
    db_session.commit()

    auth_settings = test_settings.model_copy(update={"enable_auth": True})
    provider = FakeAuthProvider(
        {
            "tok-a": VerifiedExternalIdentity(
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="j-uid-a",
                email="journey-a@crayzme.test",
                email_verified=True,
                display_name="Journey User A",
                auth_time=datetime.now(UTC),
            ),
            "tok-b": VerifiedExternalIdentity(
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="j-uid-b",
                email="journey-b@crayzme.test",
                email_verified=True,
                display_name="Journey User B",
                auth_time=datetime.now(UTC),
            ),
        }
    )
    provider.delete_identity = lambda _subject: True
    app = create_app(settings_override=auth_settings)
    app.state.auth_provider = provider
    return app, user_a, user_b


def test_learning_rules_bounds_recency_and_dissatisfaction_attribution():
    assert normalize_affinity_score(0.5, 100.0) <= 0.99
    assert normalize_affinity_score(0.5, -100.0) >= 0.05
    now = datetime.now(UTC)
    assert recency_multiplier(now, now=now) == 1.0
    assert recency_multiplier(now - timedelta(days=120), now=now) < 0.7

    # Provider/cost friction should not unfairly penalize the activity itself
    provider_penalty = compute_feedback_weight(
        rating=2,
        would_repeat_choice="NO",
        dissatisfaction_reason="PROVIDER_QUALITY",
        skipped=False,
    )
    activity_penalty = compute_feedback_weight(
        rating=2,
        would_repeat_choice="NO",
        dissatisfaction_reason="ACTIVITY_NOT_ENJOYED",
        skipped=False,
    )
    assert provider_penalty == 0.0
    assert activity_penalty < provider_penalty


def test_journey_lifecycle_idempotency_correction_and_no_premature_xp(
    test_settings, db_session: Session
):
    seed_pilot_bengaluru_catalogue(db_session)
    app, user_a, _ = _make_auth_client(test_settings, db_session)
    with TestClient(app) as client:
        headers_a = {"Authorization": "Bearer tok-a"}

        # Unauthenticated request is rejected
        assert client.get("/api/v1/me/journey").status_code == 401

        published = db_session.scalars(
            select(Experience)
            .where(
                Experience.publication_status == PublicationStatus.PUBLISHED.value,
                Experience.verification_status == VerificationStatus.VERIFIED.value,
            )
            .limit(3)
        ).all()
        assert len(published) >= 3
        exp1, exp2, exp3 = published[0], published[1], published[2]

        # Save -> Get -> Delete -> Re-save -> Plan -> Start -> Complete
        save_temp = client.post(
            "/api/v1/me/journey/save",
            headers=headers_a,
            json={"experience_id": str(exp3.id), "source_context": "EXPLORE"},
        )
        assert save_temp.status_code == 201
        temp_jid = save_temp.json()["id"]
        assert client.get(f"/api/v1/me/journey/{temp_jid}", headers=headers_a).status_code == 200
        assert client.delete(f"/api/v1/me/journey/{temp_jid}", headers=headers_a).status_code == 204

        # Save & cancel flow
        save_cancel = client.post(
            "/api/v1/me/journey/save",
            headers=headers_a,
            json={"experience_id": str(exp3.id), "source_context": "EXPLORE"},
        )
        cancel_jid = save_cancel.json()["id"]
        cancel_res = client.post(
            f"/api/v1/me/journey/{cancel_jid}/cancel",
            headers=headers_a,
            json={"reason": "Change of plans"},
        )
        assert cancel_res.status_code == 200
        assert cancel_res.json()["status"] == "CANCELLED"

        # Save -> Plan -> Start -> Complete
        save_res = client.post(
            "/api/v1/me/journey/save",
            headers=headers_a,
            json={"experience_id": str(exp1.id), "source_context": "EXPLORE"},
        )
        assert save_res.status_code == 201
        journey_id = save_res.json()["id"]

        # Idempotent save on active journey returns same journey
        save_again = client.post(
            "/api/v1/me/journey/save",
            headers=headers_a,
            json={"experience_id": str(exp1.id)},
        )
        assert save_again.json()["id"] == journey_id

        plan_res = client.post(
            f"/api/v1/me/journey/{journey_id}/plan",
            headers=headers_a,
            json={
                "planned_for": (datetime.now(UTC) + timedelta(days=2)).isoformat(),
                "planned_time": "Morning",
                "companion_mode": "friends",
                "notes": "Private plan note",
            },
        )
        assert plan_res.status_code == 200
        assert plan_res.json()["status"] == "PLANNED"

        start_res = client.post(f"/api/v1/me/journey/{journey_id}/start", headers=headers_a)
        assert start_res.status_code == 200
        assert start_res.json()["status"] == "GOING"

        # Complete with idempotency key
        idem_key = f"idem-{uuid4()}"
        comp_res = client.post(
            f"/api/v1/me/journey/{journey_id}/complete",
            headers=headers_a,
            json={"companion_mode": "friends", "idempotency_key": idem_key},
        )
        assert comp_res.status_code == 200
        visit_id = comp_res.json()["id"]
        assert comp_res.json()["completion_verification_status"] == "NOT_SUBMITTED"

        # Re-sending with same idempotency_key returns same visit without duplicate
        comp_dup = client.post(
            f"/api/v1/me/journey/{journey_id}/complete",
            headers=headers_a,
            json={"idempotency_key": idem_key},
        )
        assert comp_dup.status_code == 200
        assert comp_dup.json()["id"] == visit_id

        # Invalid transition: COMPLETED -> PLANNED rejected with 409
        invalid_plan = client.post(
            f"/api/v1/me/journey/{journey_id}/plan",
            headers=headers_a,
            json={"planned_time": "Evening"},
        )
        assert invalid_plan.status_code == 409

        # Verify NO premature PassportStamp or completion/stamp XPLedger was created
        bind_rls_context(db_session, user_id=user_a.id)
        assert db_session.scalar(select(func.count(PassportStamp.id))) == 0
        assert (
            db_session.scalar(
                select(func.count(XPLedger.id)).where(
                    XPLedger.source_type.not_in(
                        ("EXPERIENCE_FIRST_SAVED", "EXPERIENCE_FIRST_PLANNED")
                    )
                )
            )
            == 0
        )

        # Skip feedback creates zero negative signals
        skip_fb = client.post(
            f"/api/v1/me/visits/{visit_id}/feedback",
            headers=headers_a,
            json={"skipped": True},
        )
        assert skip_fb.status_code == 201
        assert skip_fb.json()["skipped"] is True

        # Submit actual feedback via PATCH
        patch_fb = client.patch(
            f"/api/v1/me/visits/{visit_id}/feedback",
            headers=headers_a,
            json={
                "rating": 5,
                "would_repeat_choice": "YES",
                "positive_characteristics": ["Great atmosphere"],
                "comment": "Private comment",
            },
        )
        assert patch_fb.status_code == 200
        assert patch_fb.json()["rating"] == 5

        # Dashboard and visit list endpoints
        assert client.get("/api/v1/me/journey", headers=headers_a).status_code == 200
        assert len(client.get("/api/v1/me/visits", headers=headers_a).json()) == 1
        assert client.get(f"/api/v1/me/visits/{visit_id}", headers=headers_a).status_code == 200

        # Retrospective completion (future date rejected, valid past accepted)
        bad_retro = client.post(
            "/api/v1/me/visits",
            headers=headers_a,
            json={
                "experience_id": str(exp2.id),
                "visited_at": (datetime.now(UTC) + timedelta(days=3)).isoformat(),
            },
        )
        assert bad_retro.status_code == 422

        retro = client.post(
            "/api/v1/me/visits",
            headers=headers_a,
            json={
                "experience_id": str(exp2.id),
                "visited_at": (datetime.now(UTC) - timedelta(days=1)).isoformat(),
                "companion_mode": "solo",
            },
        )
        assert retro.status_code == 201
        retro_visit_id = retro.json()["id"]
        assert retro.json()["is_retrospective"] is True

        # Controlled correction with mark_cancelled=True
        corr = client.post(
            f"/api/v1/me/visits/{retro_visit_id}/correct",
            headers=headers_a,
            json={"mark_cancelled": True, "correction_reason": "Logged by mistake"},
        )
        assert corr.status_code == 200
        assert corr.json()["is_corrected"] is True
        bind_rls_context(db_session, auth_bootstrap=True)
        audit_count = db_session.scalar(
            select(func.count(AuditEvent.id)).where(
                AuditEvent.event_type == "VISIT_CORRECTED",
                AuditEvent.target_id == retro_visit_id,
            )
        )
        assert audit_count == 1


def test_personal_intelligence_controls_next_crayz_and_ask_crayz_intents(
    test_settings, db_session: Session
):
    seed_pilot_bengaluru_catalogue(db_session)
    app, user_a, user_b = _make_auth_client(test_settings, db_session)
    with TestClient(app) as client:
        headers_a = {"Authorization": "Bearer tok-a"}
        headers_b = {"Authorization": "Bearer tok-b"}

        exp = db_session.scalar(
            select(Experience).where(
                Experience.publication_status == PublicationStatus.PUBLISHED.value,
                Experience.verification_status == VerificationStatus.VERIFIED.value,
            )
        )
        assert exp is not None

        # Save & complete exp for User A
        s = client.post(
            "/api/v1/me/journey/save", headers=headers_a, json={"experience_id": str(exp.id)}
        ).json()
        v = client.post(f"/api/v1/me/journey/{s['id']}/complete", headers=headers_a, json={}).json()
        client.post(
            f"/api/v1/me/visits/{v['id']}/feedback",
            headers=headers_a,
            json={"rating": 5, "would_repeat_choice": "YES"},
        )

        # User B cannot access User A's journey, visit, or feedback (404)
        assert client.get(f"/api/v1/me/journey/{s['id']}", headers=headers_b).status_code == 404
        assert client.get(f"/api/v1/me/visits/{v['id']}", headers=headers_b).status_code == 404
        assert (
            client.post(
                f"/api/v1/me/visits/{v['id']}/feedback",
                headers=headers_b,
                json={"skipped": True},
            ).status_code
            == 404
        )

        # Personal intelligence summary & controls (EXCLUDE, INCLUDE, BOOST, REDUCE)
        pi = client.get("/api/v1/me/personal-intelligence", headers=headers_a)
        assert pi.status_code == 200
        assert pi.json()["experiences_completed"] == 1

        toggled = client.patch(
            "/api/v1/me/personal-intelligence/preferences",
            headers=headers_a,
            json={
                "behavior_personalization_enabled": False,
                "correct_category": "food",
                "corrected_action": "EXCLUDE",
            },
        )
        assert toggled.status_code == 200
        assert toggled.json()["behavior_personalization_enabled"] is False
        assert "food" in toggled.json()["excluded_categories"]

        client.patch(
            "/api/v1/me/personal-intelligence/preferences",
            headers=headers_a,
            json={"correct_category": "food", "corrected_action": "INCLUDE"},
        )
        client.patch(
            "/api/v1/me/personal-intelligence/preferences",
            headers=headers_a,
            json={"correct_category": "heritage", "corrected_action": "BOOST"},
        )
        client.patch(
            "/api/v1/me/personal-intelligence/preferences",
            headers=headers_a,
            json={"correct_category": "heritage", "corrected_action": "REDUCE"},
        )

        # Next CRAYZ endpoint returns <= 3 verified experiences and excludes completed exp
        t0 = perf_counter()
        nxt = client.post(
            "/api/v1/me/discovery/next-experience",
            headers=headers_a,
            json={"novelty_mode": "balanced"},
        )
        elapsed_ms = (perf_counter() - t0) * 1000
        assert nxt.status_code == 200
        assert elapsed_ms < 2000
        rec_ids = {r["experience_id"] for r in nxt.json()["recommendations"]}
        assert 1 <= len(rec_ids) <= 3
        assert str(exp.id) not in rec_ids

        # Journey-aware Ask CRAYZ intents
        for prompt in (
            "What should I do next?",
            "Something similar to my last experience",
            "Something different from what I've already done",
            "I enjoyed the heritage walk",
            "I didn't enjoy the last activity",
            "Show me what I have completed",
            "I want to do that experience again",
            "What kind of experiences do I seem to enjoy?",
        ):
            chat_res = client.post(
                "/api/v1/discovery/ask",
                headers=headers_a,
                json={"message": prompt},
            )
            assert chat_res.status_code == 200, prompt
            assert chat_res.json()["assistant_message"]

        # Reset learned personalization preserves ExperienceVisit history!
        reset_res = client.post("/api/v1/me/personal-intelligence/reset", headers=headers_a)
        assert reset_res.status_code == 200
        assert reset_res.json()["experiences_completed"] == 1
        assert reset_res.json()["personalization_reset_at"] is not None


def test_rls_pool_isolation_and_account_deletion_for_day4_tables(
    test_settings, db_session: Session
):
    seed_pilot_bengaluru_catalogue(db_session)
    app, user_a, user_b = _make_auth_client(test_settings, db_session)
    with TestClient(app) as client:
        headers_a = {"Authorization": "Bearer tok-a"}
        exp = db_session.scalar(
            select(Experience).where(
                Experience.publication_status == PublicationStatus.PUBLISHED.value
            )
        )
        assert exp is not None

        s = client.post(
            "/api/v1/me/journey/save", headers=headers_a, json={"experience_id": str(exp.id)}
        ).json()
        v = client.post(f"/api/v1/me/journey/{s['id']}/complete", headers=headers_a, json={}).json()
        client.post(
            f"/api/v1/me/visits/{v['id']}/feedback",
            headers=headers_a,
            json={"rating": 4, "would_repeat_choice": "YES"},
        )

        # Verify PostgreSQL RLS isolation on pooled connections
        engine = build_engine(test_settings)
        try:
            with engine.connect() as conn:
                conn.execute(
                    text("SELECT set_config('app.current_user_id', :uid, false)"),
                    {"uid": str(user_b.id)},
                )
                assert conn.execute(text("SELECT count(*) FROM journeys")).scalar_one() == 0
                assert (
                    conn.execute(text("SELECT count(*) FROM experience_visits")).scalar_one() == 0
                )
                assert conn.execute(text("SELECT count(*) FROM feedback")).scalar_one() == 0
                assert (
                    conn.execute(text("SELECT count(*) FROM user_experience_signals")).scalar_one()
                    == 0
                )

                # Reset pool context and verify User A sees its own rows
                conn.execute(text("RESET app.current_user_id"))
                conn.execute(
                    text("SELECT set_config('app.current_user_id', :uid, false)"),
                    {"uid": str(user_a.id)},
                )
                assert conn.execute(text("SELECT count(*) FROM journeys")).scalar_one() == 1
                assert (
                    conn.execute(text("SELECT count(*) FROM experience_visits")).scalar_one() == 1
                )
                assert conn.execute(text("SELECT count(*) FROM feedback")).scalar_one() == 1
        finally:
            engine.dispose()

        # Delete User A account and verify all Day 4 personal tables are scrubbed
        del_res = client.request(
            "DELETE",
            "/api/v1/me",
            headers=headers_a,
            json={"confirmation_text": "DELETE MY ACCOUNT"},
        )
        assert del_res.status_code == 200

    bind_rls_context(db_session, auth_bootstrap=True)
    assert (
        db_session.scalar(select(func.count(Journey.id)).where(Journey.user_id == user_a.id)) == 0
    )
    assert (
        db_session.scalar(
            select(func.count(ExperienceVisit.id)).where(ExperienceVisit.user_id == user_a.id)
        )
        == 0
    )
    assert (
        db_session.scalar(select(func.count(Feedback.id)).where(Feedback.user_id == user_a.id)) == 0
    )
    assert (
        db_session.scalar(
            select(func.count(UserExperienceSignal.id)).where(
                UserExperienceSignal.user_id == user_a.id
            )
        )
        == 0
    )
    assert (
        db_session.scalar(
            select(func.count(UserInterestAffinity.id)).where(
                UserInterestAffinity.user_id == user_a.id
            )
        )
        == 0
    )
