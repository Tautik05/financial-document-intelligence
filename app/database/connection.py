from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import DATABASE_URL, validate_settings


# ============================================================================
# DATABASE ENGINE
# ============================================================================

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
)

validate_settings()

# ============================================================================
# ORM BASE
# ============================================================================


class Base(DeclarativeBase):
    pass


# ============================================================================
# SESSION FACTORY
# ============================================================================

SessionLocal = sessionmaker(
    bind=engine,
    class_=Session,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


# ============================================================================
# FASTAPI DATABASE DEPENDENCY
# ============================================================================


def get_db() -> Generator[Session, None, None]:
    """
    Provide a SQLAlchemy database session.

    The session is automatically closed after
    the request finishes.
    """

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()