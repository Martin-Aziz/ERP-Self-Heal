from __future__ import annotations

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.db.base import Base


_engine: Engine | None = None
_session_factory = None


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = create_engine(settings.database_url, pool_pre_ping=True)
    return _engine


def get_session_factory():
    global _session_factory
    if _session_factory is None:
        _session_factory = sessionmaker(bind=get_engine(), autoflush=False, autocommit=False, class_=Session)
    return _session_factory


def init_db() -> None:
    # Import models to register with SQLAlchemy metadata.
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=get_engine())


def get_db() -> Session:
    db = get_session_factory()()
    try:
        yield db
    finally:
        db.close()
