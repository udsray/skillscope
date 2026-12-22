"""Runs the seed loader against a real Postgres schema built by the Alembic migrations."""

from collections.abc import Iterator

import psycopg
import pytest
from sqlalchemy import Engine

from skillscope.worker.seed_listings import rows_from, upsert_postings

from .test_seed_listings import LISTING


@pytest.fixture
def conn(db_url: str, clean_db: Engine) -> Iterator[psycopg.Connection]:
    with psycopg.connect(db_url) as connection:
        yield connection


def test_upsert_is_idempotent(conn: psycopg.Connection):
    listings = [LISTING, {**LISTING, "id": "b2"}]

    upsert_postings(conn, rows_from(listings))
    upsert_postings(conn, rows_from(listings))

    assert conn.execute("SELECT count(*) FROM postings").fetchone()[0] == 2


def test_upsert_updates_changed_fields(conn: psycopg.Connection):
    upsert_postings(conn, rows_from([LISTING]))
    upsert_postings(conn, rows_from([{**LISTING, "active": False}]))

    active = conn.execute(
        "SELECT active FROM postings WHERE external_id = 'simplify:a12775f1'"
    ).fetchone()[0]
    assert active is False
