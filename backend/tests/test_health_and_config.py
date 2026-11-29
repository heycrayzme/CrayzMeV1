"""Tests for application startup, health, readiness, and configuration validation."""

import pytest
from app.core.config import Settings
from app.main import create_app
from fastapi.testclient import TestClient
from pydantic import ValidationError


def test_health_endpoint_returns_ok_without_secrets(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body == {
        "status": "ok",
        "service": "CRAYZME API Test",
        "environment": "test",
    }
    assert "database_url" not in body


def test_readiness_endpoint_confirms_database_connectivity(client: TestClient) -> None:
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "checks": {"database": "ok"},
    }


def test_readiness_endpoint_returns_503_when_database_unreachable() -> None:
    unreachable_settings = Settings(
        app_env="test",
        database_url="postgresql+psycopg://invalid:invalid@127.0.0.1:59999/nonexistent",
        trusted_hosts=["testserver"],
    )
    app = create_app(settings_override=unreachable_settings)
    with TestClient(app) as broken_client:
        response = broken_client.get("/ready")
    assert response.status_code == 503
    assert response.json() == {
        "status": "not_ready",
        "checks": {"database": "unavailable"},
    }


def test_platform_config_exposes_only_safe_public_metadata(client: TestClient) -> None:
    response = client.get("/api/v1/platform/config")
    assert response.status_code == 200
    body = response.json()
    assert body["product_name"] == "CRAYZME"
    assert body["primary_tagline"] == "Follow what you love."
    assert body["secondary_tagline"] == "Experiences beyond routine."
    assert body["supported_geography"] == "Bengaluru, India"
    assert body["features"]["guest_discovery"] is True
    assert body["features"]["auth_enabled"] is False
    assert "database_url" not in str(body)


def test_production_configuration_rejects_development_defaults() -> None:
    with pytest.raises(ValidationError, match="development credentials or loopback"):
        Settings(
            _env_file=None,
            app_env="production",
            database_url=(
                "postgresql+psycopg://crayzme_app:crayzme_local_dev_only"
                "@127.0.0.1:5434/crayzme_v1_dev"
            ),
            allowed_origins=["https://crayzme.in"],
            trusted_hosts=["api.crayzme.in"],
            public_site_url="https://crayzme.in",
        )


def test_production_configuration_rejects_docs_and_wildcard_cors() -> None:
    with pytest.raises(ValidationError, match="ENABLE_API_DOCS must be false"):
        Settings(
            _env_file=None,
            app_env="production",
            database_url="postgresql+psycopg://prod_user:strong_secret@db.internal:5432/crayzme_prod",
            allowed_origins=["https://crayzme.in"],
            trusted_hosts=["api.crayzme.in"],
            public_site_url="https://crayzme.in",
            enable_api_docs=True,
        )

    with pytest.raises(ValidationError, match="Wildcard"):
        Settings(
            _env_file=None,
            app_env="production",
            database_url="postgresql+psycopg://prod_user:strong_secret@db.internal:5432/crayzme_prod",
            allowed_origins=["*"],
            trusted_hosts=["api.crayzme.in"],
            public_site_url="https://crayzme.in",
        )


def test_valid_production_configuration_disables_docs() -> None:
    prod_settings = Settings(
        _env_file=None,
        app_env="production",
        database_url="postgresql+psycopg://prod_user:strong_secret@db.internal:5432/crayzme_prod",
        allowed_origins=["https://crayzme.in"],
        trusted_hosts=["api.crayzme.in"],
        public_site_url="https://crayzme.in",
        enable_api_docs=False,
    )
    assert prod_settings.docs_url is None
    assert prod_settings.openapi_url is None
