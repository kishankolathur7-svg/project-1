"""Database engine, session management, and schema initialization."""

from contextlib import contextmanager
import os
from urllib.parse import quote_plus, unquote
from dotenv import load_dotenv
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import scoped_session, sessionmaker

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL environment variable is not configured")


def _normalize_database_url(url: str) -> str:
    """Use psycopg v3 driver and safely URL-encode unencoded password characters."""
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]

    if "://" in url and "@" in url:
        scheme, rest = url.split("://", 1)
        auth, host_part = rest.rsplit("@", 1)
        if ":" in auth:
            user, password = auth.split(":", 1)
            if any(ch in password for ch in "@:/?#[] "):
                password = quote_plus(unquote(password))
            url = f"{scheme}://{user}:{password}@{host_part}"

    return url


SQLALCHEMY_DATABASE_URL = _normalize_database_url(DATABASE_URL)

# Create SQLAlchemy database engine
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    pool_pre_ping=True,
    echo=False,
)

# Create database session factory
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)

db_session = scoped_session(SessionLocal)


# Provide database sessions (generator dependency style)
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def get_db_session():
    """Transactional context manager that commits on success and rolls back on error."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def test_connection() -> bool:
    """Run a lightweight SELECT 1 query to verify PostgreSQL connectivity."""
    with engine.connect() as connection:
        result = connection.execute(text("SELECT 1")).scalar()
        return result == 1


def ensure_tables() -> dict:
    """Safely create any missing tables registered in Base.metadata without dropping data."""
    from backend.models import Base

    inspector = inspect(engine)
    existing_before = set(inspector.get_table_names(schema="public"))

    Base.metadata.create_all(bind=engine, checkfirst=True)

    inspector = inspect(engine)
    existing_after = set(inspector.get_table_names(schema="public"))
    created = sorted(existing_after - existing_before)

    return {
        "existing_before": sorted(existing_before),
        "created": created,
        "existing_after": sorted(existing_after),
    }


def init_db(app=None):
    """Integrate SQLAlchemy session teardown with Flask."""
    if app is not None:
        @app.teardown_appcontext
        def remove_session(exception=None):
            db_session.remove()
