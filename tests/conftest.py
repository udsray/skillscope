"""Shared fixtures. Database tests run against a real Postgres, never a mock.

Each test session creates a throwaway schema, applies the Alembic migrations to it, and drops
it at the end, so tests never touch your local data. Locally, start Postgres first with
`docker compose up -d`; without it, database tests are skipped (in CI they fail instead).
"""

import os
import uuid
from collections.abc import Iterator
from pathlib import Path
from urllib.parse import quote

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text

from skillscope.api.main import create_app
from skillscope.config import database_url, sqlalchemy_url

ROOT = Path(__file__).resolve().parents[1]


def with_search_path(url: str, schema: str) -> str:
    """Point every connection made from `url` at `schema` first."""
    separator = "&" if "?" in url else "?"
    return f"{url}{separator}options={quote(f'-csearch_path={schema}')}"


def apply_migrations(url: str) -> None:
    config = Config(str(ROOT / "alembic.ini"))
    config.attributes["database_url"] = url
    config.attributes["configure_logger"] = False
    command.upgrade(config, "head")


@pytest.fixture(scope="session")
def db_url() -> Iterator[str]:
    """URL of a fresh, migrated schema for this test session."""
    base = database_url()
    try:
        admin = psycopg.connect(base, connect_timeout=3, autocommit=True)
    except psycopg.OperationalError as exc:
        message = f"Postgres isn't reachable at {base} ({exc}). Start it: docker compose up -d"
        if os.environ.get("CI"):
            pytest.fail(message)
        pytest.skip(message)

    schema = f"test_{uuid.uuid4().hex[:8]}"
    with admin:
        admin.execute(f"CREATE SCHEMA {schema}")
        url = with_search_path(base, schema)
        try:
            apply_migrations(url)
            yield url
        finally:
            admin.execute(f"DROP SCHEMA {schema} CASCADE")


@pytest.fixture(scope="session")
def engine(db_url: str) -> Iterator[Engine]:
    engine = create_engine(sqlalchemy_url(db_url))
    yield engine
    engine.dispose()


@pytest.fixture
def clean_db(engine: Engine) -> Engine:
    """Empty tables before a test, so each test sees only the rows it inserts."""
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE postings RESTART IDENTITY CASCADE"))
    return engine


@pytest.fixture
def client(db_url: str, clean_db: Engine) -> Iterator[TestClient]:
    with TestClient(create_app(db_url)) as test_client:
        yield test_client
