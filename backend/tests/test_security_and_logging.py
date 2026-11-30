"""Security boundary, correlation ID, CORS, and log sanitization tests."""

import json
import logging
from uuid import UUID

import pytest
from app.core.config import Settings
from app.core.logging import JsonLogFormatter
from app.core.security import AuthenticationNotConfiguredError, require_authenticated_actor
from app.main import create_app
from fastapi import APIRouter
from fastapi.testclient import TestClient


def test_security_headers_and_correlation_id_roundtrip(client: TestClient) -> None:
    response = client.get("/health", headers={"X-Correlation-ID": "trace-day1-check-01"})
    assert response.status_code == 200
    assert response.headers["X-Correlation-ID"] == "trace-day1-check-01"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"


def test_invalid_correlation_id_is_replaced_with_generated_uuid(client: TestClient) -> None:
    malicious = "bad\r\nX-Injected: evil"
    response = client.get("/health", headers={"X-Correlation-ID": malicious})
    assert response.status_code == 200
    generated = response.headers["X-Correlation-ID"]
    parsed = UUID(generated, version=4)
    assert str(parsed) == generated
    assert generated != malicious
    assert "\r" not in generated and "\n" not in generated
    assert "X-Injected" not in response.headers


def test_cors_allows_configured_origin_and_blocks_unknown_origin(client: TestClient) -> None:
    allowed = client.get("/health", headers={"Origin": "http://localhost:3000"})
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:3000"

    disallowed = client.get("/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in disallowed.headers


def test_structured_logger_redacts_secrets_and_tokens() -> None:
    formatter = JsonLogFormatter()
    record = logging.LogRecord(
        name="crayzme.security",
        level=logging.INFO,
        pathname=__file__,
        lineno=10,
        msg=(
            "Connecting postgresql+psycopg://crayzme_app:supersecret@db:5432/app "
            "with Bearer eyJhbGciOiJIUzI1NiJ9.payload.sig"
        ),
        args=(),
        exc_info=None,
    )
    record.password = "plain-password"
    record.authorization_header = "Bearer secret-token"

    rendered = json.loads(formatter.format(record))
    assert "supersecret" not in rendered["message"]
    assert "eyJhbGciOiJIUzI1NiJ9" not in rendered["message"]
    assert rendered["password"] == "[REDACTED]"
    assert rendered["authorization_header"] == "[REDACTED]"


def test_auth_boundary_has_no_dev_bypass() -> None:
    with pytest.raises(AuthenticationNotConfiguredError):
        require_authenticated_actor()


def test_unhandled_exception_returns_safe_500_without_stacktrace(test_settings: Settings) -> None:
    app = create_app(settings_override=test_settings)
    boom_router = APIRouter()

    @boom_router.get("/boom-test")
    def trigger_boom() -> None:
        raise RuntimeError("sensitive internal detail")

    app.include_router(boom_router)

    with TestClient(app, raise_server_exceptions=False) as safe_client:
        response = safe_client.get("/boom-test")

    assert response.status_code == 500
    body = response.json()
    assert body["error"]["code"] == "internal_server_error"
    assert "sensitive internal detail" not in response.text
