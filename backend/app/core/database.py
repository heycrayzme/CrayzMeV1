"""SQLAlchemy 2.x database engine, session management, RLS context binding, and pool isolation."""

import logging
from collections.abc import Generator
from uuid import UUID

from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings

logger = logging.getLogger("crayzme.db")


def _reset_pool_connection_rls(dbapi_connection, _connection_record) -> None:
    """Clear any session-level RLS identity variables before returning connection to pool."""
    try:
        cursor = dbapi_connection.cursor()
        cursor.execute(
            "SELECT set_config('app.current_user_id', '', false), "
            "set_config('app.current_session_key', '', false), "
            "set_config('app.rls_context', '', false)"
        )
        cursor.close()
        if not dbapi_connection.autocommit:
            dbapi_connection.rollback()
    except Exception:
        logger.debug("Failed resetting pooled connection RLS context", exc_info=True)


def build_engine(settings: Settings) -> Engine:
    """Create a configured SQLAlchemy engine for PostgreSQL with pool identity isolation."""
    engine = create_engine(
        settings.database_url,
        pool_pre_ping=True,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        future=True,
    )
    event.listen(engine, "checkin", _reset_pool_connection_rls)
    return engine


def build_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Create a session factory bound to the given engine."""
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def bind_rls_context(
    db: Session,
    *,
    user_id: UUID | None = None,
    session_key: str | None = None,
    auth_bootstrap: bool = False,
) -> None:
    """Bind PostgreSQL session-local RLS identity context for the active request."""
    db.execute(
        text(
            "SELECT set_config('app.current_user_id', :uid, false), "
            "set_config('app.current_session_key', :skey, false), "
            "set_config('app.rls_context', :ctx, false)"
        ),
        {
            "uid": str(user_id) if user_id else "",
            "skey": session_key or "",
            "ctx": "auth_bootstrap" if auth_bootstrap else "",
        },
    )


def check_database_connectivity(engine: Engine) -> bool:
    """Run a lightweight query to verify live PostgreSQL connectivity."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


def get_db_session(session_factory: sessionmaker[Session]) -> Generator[Session, None, None]:
    """Yield a database session and ensure RLS identity reset and closure after request."""
    session = session_factory()
    try:
        yield session
    finally:
        try:
            session.rollback()
            bind_rls_context(session)
        except Exception:
            logger.debug("Failed resetting session RLS context on close", exc_info=True)
        session.close()
