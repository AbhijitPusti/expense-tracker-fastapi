import os

# Set before importing the app, because settings load on import.
# Environment variables override .env, so tests never use the real values.
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["JWT_SECRET"] = "test-only-secret-that-is-long-enough-1234"

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.database import create_db_engine, get_db
from app.main import app

ALEMBIC_INI = Path(__file__).resolve().parent.parent / "alembic.ini"


@pytest.fixture
def connection(tmp_path):
    """A connection to a new, empty database that only this test uses."""
    engine = create_db_engine(f"sqlite:///{tmp_path / 'test.db'}")
    with engine.connect() as connection:
        yield connection
    engine.dispose()


@pytest.fixture
def alembic_config(connection):
    config = Config(ALEMBIC_INI)
    config.attributes["connection"] = connection
    return config


@pytest.fixture
def migrated_engine(connection, alembic_config):
    """The test database, with its tables built by the real migrations."""
    command.upgrade(alembic_config, "head")
    connection.commit()
    return connection.engine


@pytest.fixture
def db(migrated_engine):
    with Session(migrated_engine) as session:
        yield session


@pytest.fixture
def client(migrated_engine):
    """An API client whose requests use the test database."""

    def get_test_db():
        with Session(migrated_engine) as session:
            yield session

    app.dependency_overrides[get_db] = get_test_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
