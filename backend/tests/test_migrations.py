from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import inspect

from app.database import Base


def test_migrations_match_the_models(connection, alembic_config):
    command.upgrade(alembic_config, "head")

    context = MigrationContext.configure(connection)
    assert compare_metadata(context, Base.metadata) == []


def test_migrations_can_be_reversed(connection, alembic_config):
    command.upgrade(alembic_config, "head")
    assert {"users", "expenses"} <= set(inspect(connection).get_table_names())

    command.downgrade(alembic_config, "base")
    assert inspect(connection).get_table_names() == ["alembic_version"]
