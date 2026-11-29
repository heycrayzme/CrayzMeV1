"""Pytest configuration and real PostgreSQL test fixtures."""

import os
from collections.abc import Generator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from app.core.config import Settings, clear_settings_cache
from app.core.database import bind_rls_context, build_engine, build_session_factory
from app.main import create_app
from app.models import Base
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

DEFAULT_TEST_DB_URL = (
    "postgresql+psycopg://crayzme_app:crayzme_local_dev_only@127.0.0.1:5434/crayzme_v1_test"
)


def _get_test_database_url() -> str:
    return os.environ.get("TEST_DATABASE_URL", DEFAULT_TEST_DB_URL)


@pytest.fixture(scope="session")
def test_settings() -> Settings:
    """Isolated test environment settings targeting crayzme_v1_test."""
    return Settings(
        _env_file=None,
        app_name="CRAYZME API Test",
        app_env="test",
        database_url=_get_test_database_url(),
        allowed_origins=["http://localhost:3000"],
        trusted_hosts=["localhost", "127.0.0.1", "testserver"],
        log_level="WARNING",
        enable_api_docs=True,
        enable_auth=False,
        enable_public_registration=False,
    )


@pytest.fixture(scope="session")
def migrated_test_engine(test_settings: Settings):
    """Apply Alembic migrations from scratch to the dedicated PostgreSQL test DB."""
    backend_root = Path(__file__).resolve().parents[1]
    alembic_cfg = Config(str(backend_root / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(backend_root / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", test_settings.database_url)

    command.upgrade(alembic_cfg, "head")
    engine = build_engine(test_settings)
    yield engine
    engine.dispose()


@pytest.fixture(autouse=True)
def clean_database(migrated_test_engine) -> Generator[None, None, None]:
    """Truncate all application tables before each test for deterministic isolation."""
    table_names = ", ".join(f'"{table.name}"' for table in reversed(Base.metadata.sorted_tables))
    with migrated_test_engine.begin() as conn:
        conn.execute(text(f"TRUNCATE TABLE {table_names} RESTART IDENTITY CASCADE"))
    yield
    clear_settings_cache()


@pytest.fixture()
def db_session(migrated_test_engine) -> Generator[Session, None, None]:
    """Provide a SQLAlchemy session connected to crayzme_v1_test."""
    factory = build_session_factory(migrated_test_engine)
    with factory() as session:
        bind_rls_context(session, auth_bootstrap=True)
        yield session
        bind_rls_context(session)


@pytest.fixture()
def app(test_settings: Settings):
    """FastAPI application wired to the PostgreSQL test database."""
    return create_app(settings_override=test_settings)


@pytest.fixture()
def client(app) -> Generator[TestClient, None, None]:
    """FastAPI TestClient running application lifespan."""
    with TestClient(app) as test_client:
        yield test_client
