"""FastAPI dependencies shared across v1 routes."""

from collections.abc import Generator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.database import get_db_session


def get_app_settings(request: Request) -> Settings:
    """Return application settings attached to app state."""
    return request.app.state.settings


def get_app_engine(request: Request) -> Engine:
    """Return SQLAlchemy engine attached to app state."""
    return request.app.state.engine


def get_db(request: Request) -> Generator[Session, None, None]:
    """Yield a scoped SQLAlchemy session from app state."""
    yield from get_db_session(request.app.state.session_factory)


SettingsDep = Annotated[Settings, Depends(get_app_settings)]
EngineDep = Annotated[Engine, Depends(get_app_engine)]
DbSessionDep = Annotated[Session, Depends(get_db)]
