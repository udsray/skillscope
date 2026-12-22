"""How Alembic connects. Runs for every `alembic` command and for the tests' migrations."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from skillscope.config import sqlalchemy_url
from skillscope.models import Base

config = context.config
if config.config_file_name is not None and config.attributes.get("configure_logger", True):
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def url() -> str:
    # Tests pass a URL through config.attributes; everything else uses $DATABASE_URL.
    return sqlalchemy_url(config.attributes.get("database_url"))


def run_migrations_offline() -> None:
    """`alembic upgrade head --sql`: print the SQL instead of running it."""
    context.configure(url=url(), target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = create_engine(url(), poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
