import datetime as dt
from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    SecretStr,
)


def as_utc(value: dt.datetime) -> dt.datetime:
    """Label times from SQLite as UTC, because SQLite drops the time zone."""
    return value if value.tzinfo else value.replace(tzinfo=dt.timezone.utc)


Email = Annotated[EmailStr, AfterValidator(str.lower)]
UtcDatetime = Annotated[dt.datetime, AfterValidator(as_utc)]


class SignupRequest(BaseModel):
    email: Email
    # SecretStr shows as ****** if the object is ever printed or logged.
    password: SecretStr = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: Email
    password: SecretStr = Field(max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    """What we reveal about a user. The password hash is left out on purpose."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    created_at: UtcDatetime
