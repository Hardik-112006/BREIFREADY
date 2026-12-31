"""SQLAlchemy engine, session factory, and serverless-safe schema check."""

from collections.abc import Generator
from importlib.util import find_spec
import logging
import os

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

database_url = settings.DATABASE_URL
if os.environ.get("VERCEL") and database_url == "sqlite:///./briefready_dev.db":
    logger.warning("VERCEL detected without DATABASE_URL; falling back to /tmp/briefready_dev.db.")
    database_url = "sqlite:////tmp/briefready_dev.db"

if database_url.startswith("postgresql+psycopg2://") and find_spec("psycopg2") is None:
    database_url = database_url.replace("postgresql+psycopg2://", "postgresql+psycopg://", 1)

is_sqlite = database_url.startswith("sqlite")
connect_args = {"check_same_thread": False} if is_sqlite else {}

engine = create_engine(
    database_url,
    pool_pre_ping=True,
    **({} if is_sqlite else {"pool_recycle": 300}),
    connect_args=connect_args,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# Idempotent column additions for deployments (such as Vercel) that start main:app without running alembic.
_COLUMN_PATCHES = {
    "users": [
        ("skills", "JSON", "JSON"),
        ("min_budget", "INTEGER", "INTEGER"),
        ("is_available", "BOOLEAN NOT NULL DEFAULT TRUE", "BOOLEAN NOT NULL DEFAULT 1"),
    ],
    "projects": [
        ("followups_submitted_at", "TIMESTAMP WITH TIME ZONE", "DATETIME"),
        ("client_comments", "TEXT", "TEXT"),
        ("scenario_tested_at", "TIMESTAMP WITH TIME ZONE", "DATETIME"),
        ("question_round", "INTEGER NOT NULL DEFAULT 0", "INTEGER NOT NULL DEFAULT 0"),
        ("step1_verified_at", "TIMESTAMP WITH TIME ZONE", "DATETIME"),
        ("workflow_status", "VARCHAR(50)", "VARCHAR(50)"),
        ("build_completed", "BOOLEAN NOT NULL DEFAULT FALSE", "BOOLEAN NOT NULL DEFAULT 0"),
        ("build_completed_at", "TIMESTAMP WITH TIME ZONE", "DATETIME"),
        ("build_completed_by_id", "INTEGER", "INTEGER"),
        ("delivery_url", "VARCHAR(500)", "VARCHAR(500)"),
        ("delivery_status", "VARCHAR(30) NOT NULL DEFAULT 'pending'", "VARCHAR(30) NOT NULL DEFAULT 'pending'"),
        ("delivered_at", "TIMESTAMP WITH TIME ZONE", "DATETIME"),
    ],
    "brief_versions": [
        ("is_locked", "BOOLEAN NOT NULL DEFAULT FALSE", "BOOLEAN NOT NULL DEFAULT 0"),
    ],
    "questions": [
        ("bank_question_id", "VARCHAR(30)", "VARCHAR(30)"),
        ("multi_select", "BOOLEAN NOT NULL DEFAULT FALSE", "BOOLEAN NOT NULL DEFAULT 0"),
        ("allow_other", "BOOLEAN NOT NULL DEFAULT TRUE", "BOOLEAN NOT NULL DEFAULT 1"),
        ("is_required", "BOOLEAN NOT NULL DEFAULT TRUE", "BOOLEAN NOT NULL DEFAULT 1"),
        ("selected_options", "TEXT", "TEXT"),
        ("client_comment", "TEXT", "TEXT"),
        ("batch_id", "VARCHAR(64)", "VARCHAR(64)"),
    ],
}


def ensure_schema_current() -> None:
    """Create missing tables/columns idempotently on startup (safe for Vercel serverless)."""
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return
    try:
        import app.models  # noqa: F401
        from app.db.base import Base

        Base.metadata.create_all(bind=engine)
        inspector = inspect(engine)
        dialect_is_sqlite = engine.dialect.name == "sqlite"
        with engine.begin() as conn:
            for table, cols in _COLUMN_PATCHES.items():
                if not inspector.has_table(table):
                    continue
                existing = {c["name"] for c in inspector.get_columns(table)}
                for col_name, pg_type, sqlite_type in cols:
                    if col_name in existing:
                        continue
                    col_def = sqlite_type if dialect_is_sqlite else pg_type
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_def}"))
    except SQLAlchemyError as exc:
        logger.warning("Database schema check skipped/failed at startup: %s", exc)


def get_db() -> Generator[Session, None, None]:
    """Yield a database session and ensure closure after request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
