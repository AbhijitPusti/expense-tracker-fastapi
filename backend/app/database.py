from collections.abc import Iterator

from sqlalchemy import Engine, MetaData, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
    """Parent of every model. Its metadata is the list of all our tables."""

    # Predictable constraint names, so later migrations can refer to them.
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_name)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


def create_db_engine(url: str) -> Engine:
    engine = create_engine(
        url,
        # Replace connections that the server closed while idle.
        pool_pre_ping=True,
        # Keep saved values, such as password hashes, out of error logs.
        hide_parameters=True,
    )

    if engine.dialect.name == "sqlite":

        @event.listens_for(engine, "connect")
        def enable_foreign_keys(connection, _record):
            # SQLite ignores foreign keys unless each connection asks for them.
            connection.execute("PRAGMA foreign_keys=ON")

    return engine


engine = create_db_engine(settings.database_url)
SessionLocal = sessionmaker(engine)


def get_db() -> Iterator[Session]:
    """Give a request its own session, and close it when the request ends."""
    with SessionLocal() as session:
        yield session
