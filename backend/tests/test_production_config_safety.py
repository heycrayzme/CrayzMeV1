"""Tests verifying production configuration fail-safe invariants."""

from __future__ import annotations

import pytest
from app.core.config import Settings
from pydantic import ValidationError


def _valid_prod_kwargs() -> dict[str, object]:
    return {
        "_env_file": None,
        "app_env": "production",
        "enable_api_docs": False,
        "log_level": "INFO",
        "auth_emulator_enabled": False,
        "firebase_auth_emulator_host": None,
        "enable_auth": True,
        "firebase_project_id": "crayzme-prod",
        "database_url": "postgresql+psycopg://prod_user:strong_secret@db.internal:5432/crayzme",
        "allowed_origins": ["https://crayzme.com"],
        "trusted_hosts": ["api.crayzme.com"],
        "public_site_url": "https://crayzme.com",
    }


def test_production_config_accepts_valid_hardened_settings():
    s = Settings(**_valid_prod_kwargs())
    assert s.docs_url is None
    assert s.app_env == "production"


@pytest.mark.parametrize(
    "override",
    [
        {"enable_api_docs": True},
        {"log_level": "DEBUG"},
        {"auth_emulator_enabled": True, "firebase_auth_emulator_host": "127.0.0.1:9099"},
        {"database_url": "postgresql+psycopg://crayzme_app:crayzme_local_dev_only@db:5432/app"},
        {"allowed_origins": ["http://localhost:3000"]},
        {"allowed_origins": ["*"]},
        {"trusted_hosts": ["localhost"]},
        {"trusted_hosts": ["*"]},
        {"public_site_url": "http://crayzme.com"},
        {"enable_auth": True, "firebase_project_id": None},
    ],
)
def test_production_config_rejects_unsafe_overrides(override: dict[str, object]):
    kwargs = {**_valid_prod_kwargs(), **override}
    with pytest.raises((ValidationError, ValueError)):
        Settings(**kwargs)
