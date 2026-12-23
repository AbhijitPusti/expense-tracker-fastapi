from logging.config import fileConfig

from alembic import context

from app import models  # noqa: F401  (registers the tables on Base.metadata)
from app.config import settings
from app.database import Base, engine

config = context.config


def migrate(**options) -> None:
    context.configure(target_metadata=Base.metadata, **options)
    with context.begin_transaction():
        context.run_migrations()


# Tests pass in a connection to their own temporary database.
test_connection = config.attributes.get("connection")

if test_connection is not None:
    migrate(connection=test_connection)
else:
    fileConfig(config.config_file_name, disable_existing_loggers=False)
    if context.is_offline_mode():  # alembic upgrade head --sql
        migrate(url=settings.database_url, literal_binds=True)
    else:
        with engine.connect() as connection:
            migrate(connection=connection)
