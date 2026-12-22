"""The models in skillscope/models.py must describe exactly the schema the migrations build."""

from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import Engine

from skillscope.models import Base


def test_models_match_migrations(engine: Engine):
    with engine.connect() as conn:
        differences = compare_metadata(MigrationContext.configure(conn), Base.metadata)

    assert differences == [], (
        "models.py and the migrations disagree. Add a migration (never edit an old one) "
        f"or fix the model: {differences}"
    )
