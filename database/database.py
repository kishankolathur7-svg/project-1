from contextlib import contextmanager
from pathlib import Path
import os

from dotenv import load_dotenv

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError
from sqlalchemy.orm import scoped_session, sessionmaker
from sqlalchemy.pool import NullPool


BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


def normalize_database_url(value):

    if not value or not value.strip():
        raise RuntimeError(
            "DATABASE_URL is missing. "
            "Configure it inside your .env file."
        )

    value = value.strip()

    if value.startswith("postgres://"):

        value = (
            "postgresql+psycopg://"
            + value[len("postgres://"):]
        )

    elif value.startswith("postgresql://"):

        value = (
            "postgresql+psycopg://"
            + value[len("postgresql://"):]
        )

    if (
        "[YOUR-PASSWORD]" in value
        or "your_postgresql_connection_string" in value
    ):
        raise RuntimeError(
            "DATABASE_URL still contains a placeholder."
        )

    try:

        parsed = make_url(value)

    except ArgumentError:

        raise RuntimeError(
            "Invalid DATABASE_URL. "
            "Copy the PostgreSQL connection URI from Supabase."
        ) from None

    if parsed.drivername not in {
        "postgresql+psycopg",
        "sqlite",
        "sqlite+pysqlite",
    }:
        raise RuntimeError(
            "Unsupported database driver."
        )

    if parsed.get_backend_name() == "postgresql":

        if not parsed.host or not parsed.username or not parsed.database:

            raise RuntimeError(
                "The PostgreSQL connection URL is incomplete."
            )

    return parsed


# Compatibility with previous imports
_normalize_database_url = normalize_database_url


DATABASE_URL = os.getenv("DATABASE_URL")

SQLALCHEMY_DATABASE_URL = normalize_database_url(
    DATABASE_URL
)


# Detect Supabase Transaction pooler
IS_TRANSACTION_POOLER = (
    SQLALCHEMY_DATABASE_URL.get_backend_name() == "postgresql"
    and (
        SQLALCHEMY_DATABASE_URL.host or ""
    ).lower().endswith(".pooler.supabase.com")
    and SQLALCHEMY_DATABASE_URL.port == 6543
)


engine_options = {
    "pool_pre_ping": True,
    "echo": False,
}


if SQLALCHEMY_DATABASE_URL.get_backend_name() == "postgresql":

    engine_options["connect_args"] = {
        "connect_timeout": 10,
        "sslmode": "require",
    }

    if IS_TRANSACTION_POOLER:

        # Supabase Transaction pooling does not support
        # automatic prepared statements.
        engine_options["connect_args"]["prepare_threshold"] = None

        # Supabase already manages connection pooling.
        engine_options["poolclass"] = NullPool

else:

    engine_options["connect_args"] = {
        "check_same_thread": False,
    }


engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    **engine_options,
)


SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
)


db_session = scoped_session(SessionLocal)


def get_db():

    session = SessionLocal()

    try:

        yield session

    finally:

        session.close()


@contextmanager
def get_db_session():

    session = SessionLocal()

    try:

        yield session
        session.commit()

    except Exception:

        session.rollback()
        raise

    finally:

        session.close()


def test_connection():

    with engine.connect() as connection:

        result = connection.execute(
            text("SELECT 1")
        ).scalar()

        return result == 1


def ensure_tables():

    from backend.models import Base

    schema = (
        "public"
        if engine.dialect.name == "postgresql"
        else None
    )

    before = set(
        inspect(engine).get_table_names(
            schema=schema
        )
    )

    Base.metadata.create_all(
        bind=engine,
        checkfirst=True,
    )

    after = set(
        inspect(engine).get_table_names(
            schema=schema
        )
    )

    return {
        "existing_before": sorted(before),
        "created": sorted(after - before),
        "existing_after": sorted(after),
    }


def init_db(app=None):

    if app is None:
        return

    @app.teardown_appcontext
    def remove_session(exception=None):

        db_session.remove()