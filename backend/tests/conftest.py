import os

# Set before importing the app, because settings load on import.
# Environment variables override .env, so tests never use the real values.
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["JWT_SECRET"] = "test-only-secret-that-is-long-enough-1234"

from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from sqlalchemy.schema import CreateSchema, DropSchema

from app.config import settings
from app.database import create_db_engine, get_db
from app.main import app
from app.rate_limit import login_limiter, signup_limiter

ALEMBIC_INI = Path(__file__).resolve().parent.parent / "alembic.ini"

# Optional: the address of a Postgres database to test on instead of SQLite.
POSTGRES_URL = os.environ.get("TEST_DATABASE_URL")


@pytest.fixture(scope="session")
def postgres():
    """An engine for creating and removing each test's schema."""
    engine = create_db_engine(settings.use_psycopg_driver(POSTGRES_URL))
    yield engine
    engine.dispose()


@pytest.fixture
def database_url(request, tmp_path):
    """The address of a new, empty database (or Postgres schema) for one test."""
    if not POSTGRES_URL:
        yield f"sqlite:///{tmp_path / 'test.db'}"
        return

    # A schema is a separate folder of tables. Tests only see and delete their
    # own, so the tables already in the database are never touched.
    postgres = request.getfixturevalue("postgres")
    schema = f"test_{uuid4().hex}"
    with postgres.begin() as connection:
        connection.execute(CreateSchema(schema))
    url = postgres.url.update_query_dict({"options": f"-csearch_path={schema}"})
    yield url.render_as_string(hide_password=False)
    with postgres.begin() as connection:
        connection.execute(DropSchema(schema, cascade=True))


@pytest.fixture(autouse=True)
def fresh_rate_limits():
    """Stop one test's attempts from counting in the next test."""
    login_limiter.clear()
    signup_limiter.clear()


@pytest.fixture
def connection(database_url):
    """A connection to a new, empty database that only this test uses."""
    engine = create_db_engine(database_url)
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


def sign_up_and_log_in(client, email: str) -> dict[str, str]:
    """Create a user and return the headers that prove who they are."""
    account = {"email": email, "password": "correct horse"}
    assert client.post("/api/auth/signup", json=account).status_code == 201
    token = client.post("/api/auth/login", json=account).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def user_a(client):
    return sign_up_and_log_in(client, "a@example.com")


@pytest.fixture
def user_b(client):
    return sign_up_and_log_in(client, "b@example.com")
