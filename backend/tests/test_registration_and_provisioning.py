"""Tests for atomic registration, returning login, feature flags, and PostgreSQL concurrency."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from unittest.mock import patch

import pytest
from app.auth.schemas import BootstrapRequest, VerifiedExternalIdentity
from app.auth.service import bootstrap_authenticated_user
from app.core.config import Settings
from app.core.database import build_session_factory
from app.main import create_app
from app.models.users import User, UserIdentity, UserPreference
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from tests.test_auth_verification import FakeAuthProvider


def _verified_identity(uid: str, email: str, name: str = "Explorer") -> VerifiedExternalIdentity:
    return VerifiedExternalIdentity(
        provider="firebase_google",
        provider_project_id="crayzme-v1-test",
        external_subject=uid,
        email=email,
        email_verified=True,
        display_name=name,
        picture_url="https://example.test/avatar.png",
        auth_time=datetime.now(UTC),
        sign_in_provider="google.com",
    )


def test_first_time_registration_returning_login_and_distinct_identities(
    test_settings: Settings, db_session: Session
) -> None:
    provider = FakeAuthProvider()
    provider.tokens["tok-a"] = _verified_identity("uid-a", "shared@example.test", "Explorer A")
    provider.tokens["tok-b"] = _verified_identity("uid-b", "shared@example.test", "Explorer B")

    settings = test_settings.model_copy(
        update={
            "enable_auth": True,
            "enable_public_registration": True,
            "firebase_project_id": "crayzme-v1-test",
        }
    )
    app = create_app(settings_override=settings)
    app.state.auth_provider = provider

    with TestClient(app) as client:
        # Missing required consent is rejected
        bad = client.post(
            "/api/v1/auth/bootstrap",
            headers={"Authorization": "Bearer tok-a"},
            json={"terms_accepted": False, "privacy_acknowledged": True},
        )
        assert bad.status_code == 422

        # First-time registration succeeds atomically
        first = client.post(
            "/api/v1/auth/bootstrap",
            headers={"Authorization": "Bearer tok-a"},
            json={
                "terms_accepted": True,
                "privacy_acknowledged": True,
                "adult_eligibility_confirmed": True,
                "marketing_consent": False,
            },
        )
        assert first.status_code == 200
        body = first.json()
        assert body["is_new_user"] is True
        assert body["user"]["onboarding_status"] == "NOT_STARTED"
        assert body["user"]["home_city"] == "Bengaluru"
        user_a_id = body["user"]["id"]

        # Returning login / duplicate retry resolves to the exact same internal user
        again = client.post(
            "/api/v1/auth/bootstrap",
            headers={"Authorization": "Bearer tok-a"},
            json={
                "terms_accepted": True,
                "privacy_acknowledged": True,
                "adult_eligibility_confirmed": True,
            },
        )
        assert again.status_code == 200
        assert again.json()["is_new_user"] is False
        assert again.json()["user"]["id"] == user_a_id

        # Distinct Firebase UID with same email does NOT merge automatically
        second_user = client.post(
            "/api/v1/auth/bootstrap",
            headers={"Authorization": "Bearer tok-b"},
            json={
                "terms_accepted": True,
                "privacy_acknowledged": True,
                "adult_eligibility_confirmed": True,
            },
        )
        assert second_user.status_code == 200
        assert second_user.json()["is_new_user"] is True
        assert second_user.json()["user"]["id"] != user_a_id

    assert db_session.scalar(select(func.count(User.id))) == 2
    assert db_session.scalar(select(func.count(UserIdentity.id))) == 2
    assert db_session.scalar(select(func.count(UserPreference.id))) == 2


def test_registration_disabled_blocks_new_users_but_allows_existing_users(
    test_settings: Settings, db_session: Session
) -> None:
    provider = FakeAuthProvider()
    provider.tokens["existing"] = _verified_identity("uid-existing", "existing@example.test")
    provider.tokens["newcomer"] = _verified_identity("uid-new", "newcomer@example.test")

    enabled_settings = test_settings.model_copy(
        update={
            "enable_auth": True,
            "enable_public_registration": True,
            "firebase_project_id": "crayzme-v1-test",
        }
    )
    bootstrap_authenticated_user(
        db_session,
        verified=provider.tokens["existing"],  # type: ignore[arg-type]
        payload=BootstrapRequest(
            terms_accepted=True,
            privacy_acknowledged=True,
            adult_eligibility_confirmed=True,
        ),
        settings=enabled_settings,
    )

    disabled_settings = enabled_settings.model_copy(update={"enable_public_registration": False})
    app = create_app(settings_override=disabled_settings)
    app.state.auth_provider = provider

    with TestClient(app) as client:
        blocked = client.post(
            "/api/v1/auth/bootstrap",
            headers={"Authorization": "Bearer newcomer"},
            json={
                "terms_accepted": True,
                "privacy_acknowledged": True,
                "adult_eligibility_confirmed": True,
            },
        )
        assert blocked.status_code == 403
        assert blocked.json()["error"]["code"] == "registration_disabled"

        allowed = client.post(
            "/api/v1/auth/bootstrap",
            headers={"Authorization": "Bearer existing"},
            json={},
        )
        assert allowed.status_code == 200
        assert allowed.json()["is_new_user"] is False


def test_failed_provisioning_rolls_back_atomically(
    test_settings: Settings, db_session: Session
) -> None:
    settings = test_settings.model_copy(
        update={
            "enable_auth": True,
            "enable_public_registration": True,
            "firebase_project_id": "crayzme-v1-test",
        }
    )
    verified = _verified_identity("uid-rollback", "rollback@example.test")
    payload = BootstrapRequest(
        terms_accepted=True,
        privacy_acknowledged=True,
        adult_eligibility_confirmed=True,
    )

    with (
        patch("app.auth.service._record_audit", side_effect=RuntimeError("simulated failure")),
        pytest.raises(RuntimeError, match="simulated failure"),
    ):
        bootstrap_authenticated_user(
            db_session, verified=verified, payload=payload, settings=settings
        )

    assert db_session.scalar(select(func.count(User.id))) == 0
    assert db_session.scalar(select(func.count(UserIdentity.id))) == 0
    assert db_session.scalar(select(func.count(UserPreference.id))) == 0


def test_concurrent_registration_against_postgresql_creates_single_account(
    migrated_test_engine, test_settings: Settings
) -> None:
    settings = test_settings.model_copy(
        update={
            "enable_auth": True,
            "enable_public_registration": True,
            "firebase_project_id": "crayzme-v1-test",
        }
    )
    verified = _verified_identity("uid-concurrent", "concurrent@example.test")
    payload = BootstrapRequest(
        terms_accepted=True,
        privacy_acknowledged=True,
        adult_eligibility_confirmed=True,
    )
    factory = build_session_factory(migrated_test_engine)

    def _register_once(_idx: int) -> str:
        with factory() as session:
            result = bootstrap_authenticated_user(
                session, verified=verified, payload=payload, settings=settings
            )
            return str(result.user.id)

    with ThreadPoolExecutor(max_workers=4) as pool:
        user_ids = list(pool.map(_register_once, range(4)))

    assert len(set(user_ids)) == 1
    from app.core.database import bind_rls_context

    with factory() as verify_session:
        bind_rls_context(verify_session, auth_bootstrap=True)
        assert verify_session.scalar(select(func.count(User.id))) == 1
        assert verify_session.scalar(select(func.count(UserIdentity.id))) == 1
        assert verify_session.scalar(select(func.count(UserPreference.id))) == 1
