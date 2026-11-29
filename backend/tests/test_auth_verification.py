"""Tests for Firebase token verification, error mapping, rate limits, and auth config."""

from datetime import UTC, datetime
from unittest.mock import MagicMock, patch

import pytest
from app.auth.exceptions import (
    AuthDependencyUnavailableError,
    ExpiredTokenError,
    InvalidTokenError,
    RevokedTokenError,
    UnverifiedEmailError,
)
from app.auth.firebase_provider import FirebaseAuthProvider
from app.auth.schemas import VerifiedExternalIdentity
from app.core.config import Settings
from app.main import create_app
from fastapi.testclient import TestClient
from firebase_admin import auth as firebase_auth
from pydantic import ValidationError


class FakeAuthProvider:
    """Isolated test double for AuthIdentityProvider."""

    def __init__(self) -> None:
        self.tokens: dict[str, VerifiedExternalIdentity | Exception] = {}
        self.deleted_subjects: list[str] = []
        self.delete_should_succeed = True

    def verify_id_token(
        self, token: str, *, check_revoked: bool = True
    ) -> VerifiedExternalIdentity:
        outcome = self.tokens.get(token)
        if outcome is None:
            raise InvalidTokenError()
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    def delete_identity(self, external_subject: str) -> bool:
        self.deleted_subjects.append(external_subject)
        return self.delete_should_succeed


def _make_auth_client(
    test_settings: Settings, provider: FakeAuthProvider, *, rate_limit: int = 20
) -> TestClient:
    settings = test_settings.model_copy(
        update={
            "enable_auth": True,
            "enable_public_registration": True,
            "firebase_project_id": "crayzme-v1-test",
            "auth_rate_limit_per_minute": rate_limit,
        }
    )
    app = create_app(settings_override=settings)
    app.state.auth_provider = provider
    return TestClient(app)


def test_session_rejects_missing_invalid_expired_revoked_and_unverified_tokens(
    test_settings: Settings,
) -> None:
    provider = FakeAuthProvider()
    provider.tokens["expired"] = ExpiredTokenError()
    provider.tokens["revoked"] = RevokedTokenError()
    provider.tokens["unverified"] = UnverifiedEmailError()
    provider.tokens["unavailable"] = AuthDependencyUnavailableError()
    provider.tokens["valid"] = VerifiedExternalIdentity(
        provider="firebase_google",
        provider_project_id="crayzme-v1-test",
        external_subject="uid-session-1",
        email="session1@example.test",
        email_verified=True,
        auth_time=datetime.now(UTC),
    )

    with _make_auth_client(test_settings, provider) as client:
        assert client.get("/api/v1/auth/session").status_code == 401
        assert (
            client.get(
                "/api/v1/auth/session", headers={"Authorization": "Bearer unknown"}
            ).status_code
            == 401
        )
        assert (
            client.get(
                "/api/v1/auth/session", headers={"Authorization": "Bearer expired"}
            ).status_code
            == 401
        )
        assert (
            client.get(
                "/api/v1/auth/session", headers={"Authorization": "Bearer revoked"}
            ).status_code
            == 401
        )
        assert (
            client.get(
                "/api/v1/auth/session", headers={"Authorization": "Bearer unverified"}
            ).status_code
            == 403
        )
        assert (
            client.get(
                "/api/v1/auth/session", headers={"Authorization": "Bearer unavailable"}
            ).status_code
            == 503
        )

        ok = client.get("/api/v1/auth/session", headers={"Authorization": "Bearer valid"})
        assert ok.status_code == 200
        assert ok.json() == {
            "authenticated": True,
            "provisioned": False,
            "provider": "firebase_google",
            "user": None,
        }


def test_auth_rate_limit_returns_429(test_settings: Settings) -> None:
    provider = FakeAuthProvider()
    with _make_auth_client(test_settings, provider, rate_limit=5) as client:
        for _ in range(5):
            resp = client.get("/api/v1/auth/session")
            assert resp.status_code == 401
        limited = client.get("/api/v1/auth/session")
        assert limited.status_code == 429
        assert limited.json()["error"]["code"] == "rate_limit_exceeded"


def test_firebase_provider_validates_project_provider_and_verified_email() -> None:
    settings = Settings(
        _env_file=None,
        app_env="test",
        firebase_project_id="crayzme-v1-test",
        enable_auth=True,
    )
    provider = FirebaseAuthProvider(settings)
    provider._app = MagicMock()

    with patch("app.auth.firebase_provider.firebase_auth.verify_id_token") as verify_mock:
        verify_mock.return_value = {
            "aud": "wrong-project",
            "uid": "u1",
            "email": "a@example.test",
            "email_verified": True,
            "firebase": {"sign_in_provider": "google.com"},
        }
        with pytest.raises(InvalidTokenError, match="audience"):
            provider.verify_id_token("tok")

        verify_mock.return_value = {
            "aud": "crayzme-v1-test",
            "uid": "u1",
            "email": "a@example.test",
            "email_verified": False,
            "firebase": {"sign_in_provider": "google.com"},
        }
        with pytest.raises(UnverifiedEmailError):
            provider.verify_id_token("tok")

        verify_mock.side_effect = firebase_auth.ExpiredIdTokenError("expired", None)
        with pytest.raises(ExpiredTokenError):
            provider.verify_id_token("tok")


def test_production_config_rejects_auth_emulator() -> None:
    with pytest.raises(ValidationError, match="emulator"):
        Settings(
            _env_file=None,
            app_env="production",
            database_url="postgresql+psycopg://prod_user:strong_secret@db.internal:5432/crayzme_prod",
            allowed_origins=["https://crayzme.in"],
            trusted_hosts=["api.crayzme.in"],
            public_site_url="https://crayzme.in",
            auth_emulator_enabled=True,
            firebase_auth_emulator_host="127.0.0.1:9099",
        )
