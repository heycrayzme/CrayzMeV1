"""Tests for user profile, preferences, onboarding readiness, isolation, and account deletion."""

from datetime import UTC, datetime, timedelta

from app.auth.schemas import VerifiedExternalIdentity
from app.core.config import Settings
from app.main import create_app
from app.models.enums import UserStatus
from app.models.users import User, UserIdentity, UserPreference
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from tests.fixtures.catalogue_fixtures import create_synthetic_category
from tests.test_auth_verification import FakeAuthProvider


def _identity(uid: str, email: str, *, auth_age_seconds: int = 10) -> VerifiedExternalIdentity:
    return VerifiedExternalIdentity(
        provider="firebase_google",
        provider_project_id="crayzme-v1-test",
        external_subject=uid,
        email=email,
        email_verified=True,
        display_name=f"User {uid}",
        auth_time=datetime.now(UTC) - timedelta(seconds=auth_age_seconds),
        sign_in_provider="google.com",
    )


def _setup_client(test_settings: Settings, provider: FakeAuthProvider) -> TestClient:
    settings = test_settings.model_copy(
        update={
            "enable_auth": True,
            "enable_public_registration": True,
            "firebase_project_id": "crayzme-v1-test",
            "recent_auth_max_age_seconds": 300,
        }
    )
    app = create_app(settings_override=settings)
    app.state.auth_provider = provider
    return TestClient(app)


def _register(client: TestClient, token: str) -> dict:
    resp = client.post(
        "/api/v1/auth/bootstrap",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "terms_accepted": True,
            "privacy_acknowledged": True,
            "adult_eligibility_confirmed": True,
        },
    )
    assert resp.status_code == 200
    return resp.json()["user"]


def test_profile_preferences_onboarding_and_cross_user_isolation(
    test_settings: Settings, db_session: Session
) -> None:
    create_synthetic_category(db_session, slug="nature", name="Nature", display_order=1)
    create_synthetic_category(db_session, slug="heritage", name="Heritage", display_order=2)
    db_session.commit()

    provider = FakeAuthProvider()
    provider.tokens["tok-a"] = _identity("uid-a", "a@example.test")
    provider.tokens["tok-b"] = _identity("uid-b", "b@example.test")

    with _setup_client(test_settings, provider) as client:
        # Unauthenticated access rejected
        assert client.get("/api/v1/me").status_code == 401
        assert client.get("/api/v1/me/preferences").status_code == 401

        user_a = _register(client, "tok-a")
        user_b = _register(client, "tok-b")

        # Update permitted profile fields
        patch_ok = client.patch(
            "/api/v1/me",
            headers={"Authorization": "Bearer tok-a"},
            json={"display_name": "Aarav K", "locality": "Indiranagar", "marketing_consent": True},
        )
        assert patch_ok.status_code == 200
        assert patch_ok.json()["display_name"] == "Aarav K"
        assert patch_ok.json()["locality"] == "Indiranagar"
        assert patch_ok.json()["marketing_consent"] is True

        # Reject protected-field tampering
        patch_forbidden = client.patch(
            "/api/v1/me",
            headers={"Authorization": "Bearer tok-a"},
            json={"role": "ADMIN"},
        )
        assert patch_forbidden.status_code == 422

        # User B still sees only User B's untouched profile
        me_b = client.get("/api/v1/me", headers={"Authorization": "Bearer tok-b"})
        assert me_b.status_code == 200
        assert me_b.json()["id"] == user_b["id"]
        assert me_b.json()["id"] != user_a["id"]
        assert me_b.json()["locality"] is None

        # Invalid category & negative budget rejected
        assert (
            client.put(
                "/api/v1/me/preferences",
                headers={"Authorization": "Bearer tok-a"},
                json={"preferred_categories": ["nonexistent-cat"]},
            ).status_code
            == 422
        )
        assert (
            client.put(
                "/api/v1/me/preferences",
                headers={"Authorization": "Bearer tok-a"},
                json={"budget_min_minor": -50},
            ).status_code
            == 422
        )

        # Valid PUT + partial PATCH preserves unspecified fields
        put_ok = client.put(
            "/api/v1/me/preferences",
            headers={"Authorization": "Bearer tok-a"},
            json={
                "preferred_city": "Bengaluru",
                "preferred_categories": ["nature"],
                "preferred_companion_modes": ["SOLO"],
                "preferred_duration_minutes": 120,
                "budget_min_minor": 0,
                "budget_max_minor": 50000,
            },
        )
        assert put_ok.status_code == 200

        patch_pref = client.patch(
            "/api/v1/me/preferences",
            headers={"Authorization": "Bearer tok-a"},
            json={"exploration_preference": "ADVENTUROUS"},
        )
        assert patch_pref.status_code == 200
        pref_data = patch_pref.json()
        assert pref_data["preferred_categories"] == ["nature"]
        assert pref_data["exploration_preference"] == "ADVENTUROUS"

        # Onboarding readiness reflects completed core sections
        onboarding = client.get("/api/v1/me/onboarding", headers={"Authorization": "Bearer tok-a"})
        assert onboarding.status_code == 200
        assert onboarding.json()["ready_for_recommendations"] is True
        assert "interests" in onboarding.json()["completed_sections"]


def test_account_deletion_requires_recent_auth_and_blocks_reprovisioning(
    test_settings: Settings, db_session: Session
) -> None:
    provider = FakeAuthProvider()
    provider.tokens["stale"] = _identity("uid-del", "del@example.test", auth_age_seconds=900)
    provider.tokens["fresh"] = _identity("uid-del", "del@example.test", auth_age_seconds=10)

    with _setup_client(test_settings, provider) as client:
        user_data = _register(client, "fresh")

        # Stale auth rejected
        stale_resp = client.request(
            "DELETE",
            "/api/v1/me",
            headers={"Authorization": "Bearer stale"},
            json={"confirmation_text": "DELETE MY ACCOUNT"},
        )
        assert stale_resp.status_code == 403
        assert stale_resp.json()["error"]["code"] == "recent_auth_required"

        # Fresh auth with transient external delete failure still durably deletes locally
        provider.delete_should_succeed = False
        del_resp = client.request(
            "DELETE",
            "/api/v1/me",
            headers={"Authorization": "Bearer fresh"},
            json={"confirmation_text": "DELETE MY ACCOUNT", "reason": "testing"},
        )
        assert del_resp.status_code == 200
        assert del_resp.json()["status"] == "deleted"
        assert del_resp.json()["external_identity_deleted"] is False

        # Deleted account cannot access /me or silently reprovision via /bootstrap
        assert (
            client.get("/api/v1/me", headers={"Authorization": "Bearer fresh"}).status_code == 403
        )
        reprovision = client.post(
            "/api/v1/auth/bootstrap",
            headers={"Authorization": "Bearer fresh"},
            json={
                "terms_accepted": True,
                "privacy_acknowledged": True,
                "adult_eligibility_confirmed": True,
            },
        )
        assert reprovision.status_code == 403
        assert reprovision.json()["error"]["code"] == "account_deleted"

    deleted_user = db_session.scalar(select(User).where(User.id == user_data["id"]))
    assert deleted_user is not None
    assert deleted_user.status == UserStatus.DELETED.value
    assert deleted_user.email is None
    assert (
        db_session.scalar(select(UserPreference).where(UserPreference.user_id == deleted_user.id))
        is None
    )
    identity = db_session.scalar(
        select(UserIdentity).where(UserIdentity.user_id == deleted_user.id)
    )
    assert identity is not None
    assert identity.revoked_at is not None
