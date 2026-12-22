"""Settings read from the environment. Nothing here reads .env files: export variables instead."""

import os

DEFAULT_DATABASE_URL = "postgresql://skillscope:skillscope@localhost:5432/skillscope"


def database_url() -> str:
    """The Postgres URL in libpq form (postgresql://...), used by psycopg directly."""
    return os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL)


def sqlalchemy_url(url: str | None = None) -> str:
    """The same URL with the driver SQLAlchemy should use (postgresql+psycopg://...)."""
    url = url or database_url()
    for prefix in ("postgresql://", "postgres://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix) :]
    return url
