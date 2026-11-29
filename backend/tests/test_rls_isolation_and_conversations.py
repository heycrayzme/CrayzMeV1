"""Tests for PostgreSQL RLS, pool isolation, cross-user/admin privacy, Ask CRAYZ, and pilot seed."""

from datetime import date
from uuid import uuid4

from app.auth.schemas import VerifiedExternalIdentity
from app.core.database import bind_rls_context, build_engine
from app.main import create_app
from app.models.catalogue import Experience
from app.models.discovery import (
    DiscoveryConversation,
    DiscoveryMessage,
    UserInterestAffinity,
)
from app.models.enums import PublicationStatus, UserRole, VerificationStatus
from app.models.journeys import Journey
from app.models.users import User, UserIdentity, UserPreference
from app.seeds.pilot_bengaluru import seed_pilot_bengaluru_catalogue
from app.seeds.seed_data import seed_initial_catalogue
from fastapi.testclient import TestClient
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from tests.test_catalogue_admin_and_discovery import FakeAuthProvider, _seed_synthetic_catalogue


def _setup_two_users_and_admin(test_settings, db_session: Session):
    bind_rls_context(db_session, auth_bootstrap=True)
    user_a = User(email="usera@crayzme.test", display_name="User A", role=UserRole.EXPLORER.value)
    user_b = User(email="userb@crayzme.test", display_name="User B", role=UserRole.EXPLORER.value)
    admin = User(email="admin@crayzme.test", display_name="Cat Admin", role=UserRole.ADMIN.value)
    db_session.add_all([user_a, user_b, admin])
    db_session.flush()

    db_session.add_all(
        [
            UserIdentity(
                user_id=user_a.id,
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="uid-a",
            ),
            UserIdentity(
                user_id=user_b.id,
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="uid-b",
            ),
            UserIdentity(
                user_id=admin.id,
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="uid-admin",
            ),
            UserPreference(
                user_id=user_a.id,
                preferred_categories=["nature"],
                budget_max_minor=100000,
            ),
            UserPreference(
                user_id=user_b.id,
                preferred_categories=["heritage"],
                budget_max_minor=30000,
            ),
        ]
    )
    db_session.commit()

    app = create_app(settings_override=test_settings)
    app.state.auth_provider = FakeAuthProvider(
        {
            "token-a": VerifiedExternalIdentity(
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="uid-a",
                email="usera@crayzme.test",
                email_verified=True,
                display_name="User A",
            ),
            "token-b": VerifiedExternalIdentity(
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="uid-b",
                email="userb@crayzme.test",
                email_verified=True,
                display_name="User B",
            ),
            "token-admin": VerifiedExternalIdentity(
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="uid-admin",
                email="admin@crayzme.test",
                email_verified=True,
                display_name="Cat Admin",
            ),
        }
    )
    return TestClient(app), user_a, user_b, admin


def test_postgresql_rls_policies_runtime_role_and_pool_isolation(
    test_settings, db_session: Session
) -> None:
    # 1. Verify runtime role cannot bypass RLS and has no superuser/createrole privileges
    role_row = db_session.execute(
        text(
            "SELECT rolname, rolsuper, rolcreaterole, rolbypassrls "
            "FROM pg_roles WHERE rolname = current_user"
        )
    ).one()
    assert role_row[1] is False
    assert role_row[2] is False
    assert role_row[3] is False

    # 2. Verify FORCE ROW LEVEL SECURITY on private tables
    rls_rows = db_session.execute(
        text(
            "SELECT relname, relrowsecurity, relforcerowsecurity "
            "FROM pg_class WHERE relname IN ("
            "'users', 'user_preferences', 'discovery_conversations', "
            "'discovery_messages', 'journeys', 'xp_ledger', 'user_interest_affinities')"
        )
    ).all()
    assert len(rls_rows) == 7
    for relname, rowsec, forcesec in rls_rows:
        assert rowsec is True, relname
        assert forcesec is True, relname

    # 3. Verify User A, User B, Admin, and empty-context isolation at PostgreSQL RLS level
    exps = _seed_synthetic_catalogue(db_session)
    _, user_a, user_b, admin = _setup_two_users_and_admin(test_settings, db_session)

    bind_rls_context(db_session, auth_bootstrap=True)
    journey_a = Journey(user_id=user_a.id, experience_id=exps["nature_free"].id, status="SELECTED")
    conv_a = DiscoveryConversation(user_id=user_a.id, title="Private A")
    db_session.add_all([journey_a, conv_a])
    db_session.flush()
    db_session.add(
        DiscoveryMessage(
            conversation_id=conv_a.id, user_id=user_a.id, role="USER", content="Secret A query"
        )
    )
    db_session.commit()

    # Bind as User A -> sees own rows
    bind_rls_context(db_session, user_id=user_a.id)
    assert len(db_session.scalars(select(Journey)).all()) == 1
    assert len(db_session.scalars(select(DiscoveryConversation)).all()) == 1
    assert len(db_session.scalars(select(UserPreference)).all()) == 1

    # Bind as User B -> cannot see User A's journey or conversation
    bind_rls_context(db_session, user_id=user_b.id)
    assert db_session.scalars(select(Journey)).all() == []
    assert db_session.scalars(select(DiscoveryConversation)).all() == []
    prefs_b = db_session.scalars(select(UserPreference)).all()
    assert len(prefs_b) == 1 and prefs_b[0].user_id == user_b.id

    # Bind as Catalogue Admin -> CANNOT see User A's private consumer journeys or conversations
    bind_rls_context(db_session, user_id=admin.id)
    assert db_session.scalars(select(Journey)).all() == []
    assert db_session.scalars(select(DiscoveryConversation)).all() == []
    assert db_session.scalars(select(DiscoveryMessage)).all() == []

    # Verify connection-pool checkin resets RLS variables
    engine = build_engine(test_settings)
    with engine.connect() as conn:
        conn.execute(
            text("SELECT set_config('app.current_user_id', :u, false)"), {"u": str(user_a.id)}
        )
    with engine.connect() as conn2:
        val = conn2.execute(text("SELECT current_setting('app.current_user_id', true)")).scalar()
        assert val in ("", None)
    engine.dispose()


def test_ask_crayz_persistent_context_temp_vs_confirmed_and_cross_user_api_isolation(
    test_settings, db_session: Session
) -> None:
    _seed_synthetic_catalogue(db_session)
    client, user_a, _, _ = _setup_two_users_and_admin(test_settings, db_session)

    with client:
        # Guest Ask CRAYZ session
        guest_ask = client.post(
            "/api/v1/discovery/ask",
            json={
                "message": "Show me free nature walk in Cubbon Park for 60 mins",
                "session_key": "guest-sess-1",
            },
        )
        assert guest_ask.status_code == 200
        g_data = guest_ask.json()
        assert g_data["discovery_response"]["recommendation_count"] <= 3
        assert len(g_data["conversation"]["messages"]) == 2

        # Guest context retained on active fetch with matching session_key, isolated from other guest
        g_active = client.get(
            "/api/v1/discovery/conversations/active",
            headers={"X-Discovery-Session": "guest-sess-1"},
        )
        assert g_active.status_code == 200
        assert len(g_active.json()["messages"]) == 2

        other_guest = client.get(
            "/api/v1/discovery/conversations/active",
            headers={"X-Discovery-Session": "guest-sess-2"},
        )
        assert other_guest.status_code == 200
        assert other_guest.json()["messages"] == []

        # Authenticated User A temporary Ask CRAYZ turn (does NOT overwrite UserPreference yet)
        a_turn = client.post(
            "/api/v1/discovery/ask",
            headers={"Authorization": "Bearer token-a"},
            json={"message": "Pottery workshop under 500 for 2 hours solo"},
        )
        assert a_turn.status_code == 200
        conv_a_id = a_turn.json()["conversation"]["conversation_id"]
        assert a_turn.json()["conversation"]["temporary_overrides"]["budget_max_minor"] == 50000

        bind_rls_context(db_session, user_id=user_a.id)
        pref_before = db_session.scalar(
            select(UserPreference).where(UserPreference.user_id == user_a.id)
        )
        assert pref_before is not None
        assert pref_before.budget_max_minor == 100000  # unchanged until confirmed!

        # User B cannot confirm or reset User A's conversation
        b_forbidden_confirm = client.post(
            f"/api/v1/discovery/conversations/{conv_a_id}/confirm-preferences",
            headers={"Authorization": "Bearer token-b"},
            json={},
        )
        assert b_forbidden_confirm.status_code == 404

        b_forbidden_ask = client.post(
            "/api/v1/discovery/ask",
            headers={"Authorization": "Bearer token-b"},
            json={"message": "hello", "conversation_id": conv_a_id},
        )
        assert b_forbidden_ask.status_code == 404

        # User A explicitly confirms permanent preference update
        a_confirm = client.post(
            f"/api/v1/discovery/conversations/{conv_a_id}/confirm-preferences",
            headers={"Authorization": "Bearer token-a"},
            json={},
        )
        assert a_confirm.status_code == 200
        db_session.expire_all()
        bind_rls_context(db_session, user_id=user_a.id)
        pref_after = db_session.scalar(
            select(UserPreference).where(UserPreference.user_id == user_a.id)
        )
        assert pref_after is not None
        assert pref_after.budget_max_minor == 50000
        affinities = db_session.scalars(select(UserInterestAffinity)).all()
        assert len(affinities) >= 1

        # Reset temporary overrides
        a_reset = client.post(
            f"/api/v1/discovery/conversations/{conv_a_id}/reset",
            headers={"Authorization": "Bearer token-a"},
        )
        assert a_reset.status_code == 200
        assert a_reset.json()["temporary_overrides"] == {}


def test_pilot_bengaluru_seed_idempotency_and_eligibility_edge_cases(
    test_settings, db_session: Session
) -> None:
    seed_initial_catalogue(db_session)
    first = seed_pilot_bengaluru_catalogue(db_session)
    assert first["pilot_total"] == 25
    second = seed_pilot_bengaluru_catalogue(db_session)
    assert second["pilot_created"] == 0

    pub_count = db_session.scalar(
        select(func.count(Experience.id)).where(
            Experience.publication_status == PublicationStatus.PUBLISHED.value,
            Experience.verification_status == VerificationStatus.VERIFIED.value,
        )
    )
    assert pub_count == 12

    app = create_app(settings_override=test_settings)
    with TestClient(app) as c:
        # Geo distance, date, transport, and format constraints against real pilot catalogue
        resp = c.post(
            "/api/v1/discovery/recommendations",
            json={
                "intent": {
                    "starting_city": "Bengaluru",
                    "starting_locality": "Indiranagar",
                    "max_distance_km": 12.0,
                    "preferred_date": str(date(2026, 12, 5)),
                    "transport_modes": ["METRO"],
                    "experience_format": "DIY",
                    "available_minutes": 180,
                    "budget_max_minor": 30000,
                }
            },
        )
        assert resp.status_code == 200
        assert 1 <= resp.json()["recommendation_count"] <= 3

        # Trigger analytics event endpoint
        ev_resp = c.post(
            "/api/v1/discovery/analytics/events",
            json={"event_type": "RECOMMENDATION_VIEWED", "metadata": {"surface": "discover"}},
        )
        assert ev_resp.status_code == 204
        assert uuid4() is not None


def test_eligibility_hard_constraints_and_guest_session_precedence(
    test_settings, db_session: Session
) -> None:
    _seed_synthetic_catalogue(db_session)
    app = create_app(settings_override=test_settings)
    with TestClient(app) as c:
        # Guest session preferences fallback + distance/city/date/transport/difficulty branches
        r_city = c.post(
            "/api/v1/discovery/recommendations",
            json={"intent": {"starting_city": "Mysuru"}},
        )
        assert r_city.status_code == 200
        assert r_city.json()["recommendation_count"] == 0

        r_dist = c.post(
            "/api/v1/discovery/recommendations",
            json={
                "intent": {
                    "starting_city": "Bengaluru",
                    "starting_locality": "Whitefield",
                    "max_distance_km": 1.0,
                }
            },
        )
        assert r_dist.status_code == 200
        assert r_dist.json()["recommendation_count"] == 0

        r_sess = c.post(
            "/api/v1/discovery/recommendations",
            json={
                "intent": {"starting_city": "Bengaluru"},
                "session_preferences": {
                    "preferred_categories": ["creative-experiences"],
                    "preferred_companion_modes": ["SOLO"],
                    "preferred_transport_modes": ["METRO"],
                    "preferred_duration_minutes": 180,
                    "budget_max_minor": 50000,
                    "exploration_preference": "ADVENTUROUS",
                    "experience_format": "HOSTED",
                },
            },
        )
        assert r_sess.status_code == 200
        assert r_sess.json()["recommendations"][0]["slug"] == "synth-pottery-studio"

        r_diff = c.post(
            "/api/v1/discovery/recommendations",
            json={
                "intent": {
                    "starting_city": "Bengaluru",
                    "difficulty_preference": "EASY",
                    "transport_modes": ["HELICOPTER"],
                }
            },
        )
        assert r_diff.status_code == 200
