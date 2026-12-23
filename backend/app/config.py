from pathlib import Path

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        extra="ignore",
        # Without this, a validation error would print the rejected secret.
        hide_input_in_errors=True,
    )

    database_url: str = Field(min_length=1)
    jwt_secret: SecretStr = Field(min_length=32)

    @field_validator("database_url")
    @classmethod
    def use_psycopg_driver(cls, url: str) -> str:
        """Name the psycopg 3 driver explicitly, whatever SQLAlchemy defaults to."""
        for prefix in ("postgresql://", "postgres://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url.removeprefix(prefix)
        return url


# Created on import, so the app cannot start with missing or invalid settings.
settings = Settings()
