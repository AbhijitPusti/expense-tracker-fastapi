import pytest
from pydantic import ValidationError

from app.config import Settings


def load_settings() -> Settings:
    """Load from environment variables only, ignoring any local .env file."""
    return Settings(_env_file=None)


@pytest.mark.parametrize("name", ["JWT_SECRET", "DATABASE_URL"])
def test_missing_setting_is_rejected(monkeypatch, name):
    monkeypatch.delenv(name)

    with pytest.raises(ValidationError) as error:
        load_settings()

    assert name.lower() in str(error.value)


def test_short_secret_is_rejected_without_being_shown(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "x" * 31)

    with pytest.raises(ValidationError) as error:
        load_settings()

    assert "jwt_secret" in str(error.value)
    assert "xxx" not in str(error.value)


def test_32_character_secret_is_accepted(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "x" * 32)

    assert load_settings().jwt_secret.get_secret_value() == "x" * 32


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        ("postgresql://u:p@host/db", "postgresql+psycopg://u:p@host/db"),
        ("postgres://u:p@host/db", "postgresql+psycopg://u:p@host/db"),
        ("postgresql+psycopg://u:p@host/db", "postgresql+psycopg://u:p@host/db"),
        ("sqlite:///./expenses.db", "sqlite:///./expenses.db"),
    ],
)
def test_database_url_uses_psycopg(monkeypatch, given, expected):
    monkeypatch.setenv("DATABASE_URL", given)

    assert load_settings().database_url == expected
