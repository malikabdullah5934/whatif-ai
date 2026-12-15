"""Neon PostgreSQL SQLAlchemy 2.0 engine, session factory, and health probe."""

from collections.abc import Generator
import logging
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)

_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


def build_engine_kwargs(settings: Settings, db_url: str) -> dict[str, Any]:
    """Build dialect-appropriate SQLAlchemy engine options with SSL for PostgreSQL."""
    kwargs: dict[str, Any] = {
        "pool_pre_ping": True,
        "future": True,
    }

    if db_url.startswith("postgresql"):
        connect_args: dict[str, Any] = {}
        if "sslmode=" not in db_url:
            connect_args["sslmode"] = settings.db_ssl_mode or "require"
        kwargs.update(
            {
                "pool_size": settings.db_pool_size,
                "max_overflow": settings.db_max_overflow,
                "pool_recycle": settings.db_pool_recycle_seconds,
                "connect_args": connect_args,
            }
        )
    elif db_url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}

    return kwargs


def _enable_sqlite_foreign_keys(dbapi_connection: Any, _connection_record: Any) -> None:
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def get_engine() -> Engine | None:
    """Lazily initialize and return the SQLAlchemy Engine, or None if unconfigured."""
    global _engine
    if _engine is not None:
        return _engine

    settings = get_settings()
    db_url = settings.normalized_database_url
    if not db_url:
        return None

    engine = create_engine(db_url, **build_engine_kwargs(settings, db_url))
    if db_url.startswith("sqlite"):
        event.listen(engine, "connect", _enable_sqlite_foreign_keys)

    _engine = engine
    return _engine


def get_session_factory() -> sessionmaker[Session] | None:
    """Return a cached sessionmaker bound to the active engine, or None if unconfigured."""
    global _session_factory
    if _session_factory is not None:
        return _session_factory

    engine = get_engine()
    if engine is None:
        return None

    _session_factory = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )
    return _session_factory


def reset_db_state() -> None:
    """Dispose the active engine and reset cached DB state (useful for tests)."""
    global _engine, _session_factory
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _session_factory = None


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped SQLAlchemy Session."""
    session_factory = get_session_factory()
    if session_factory is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is not configured. Set DATABASE_URL in backend/.env.",
        )

    db = session_factory()
    try:
        yield db
    finally:
        db.close()


def check_database_connection() -> bool:
    """Run a lightweight SELECT 1 probe; return False safely if unconfigured or unreachable."""
    try:
        engine = get_engine()
        if engine is None:
            return False
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError as exc:
        logger.warning("Database health check failed: %s", exc.__class__.__name__)
        return False
    except Exception as exc:  # pragma: no cover - defensive guard
        logger.warning(
            "Unexpected error during database health check: %s",
            exc.__class__.__name__,
        )
        return False
