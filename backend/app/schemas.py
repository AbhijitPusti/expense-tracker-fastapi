import datetime as dt
import re
from typing import Annotated, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    EmailStr,
    Field,
    SecretStr,
    StringConstraints,
    model_validator,
)

from app.dates import Period
from app.models import Category

MAX_AMOUNT_PAISE = 10**12  # 1,000 crore rupees, to catch typing mistakes


def as_utc(value: dt.datetime) -> dt.datetime:
    """Label times from SQLite as UTC, because SQLite drops the time zone."""
    return value if value.tzinfo else value.replace(tzinfo=dt.timezone.utc)


def encodable(password: SecretStr) -> SecretStr:
    """Reject broken characters, which would crash the password hashing."""
    try:
        password.get_secret_value().encode()
    except UnicodeEncodeError:
        # "from None" keeps the password out of the error's history.
        raise ValueError("must contain only valid characters") from None
    return password


Email = Annotated[EmailStr, AfterValidator(str.lower)]
UtcDatetime = Annotated[dt.datetime, AfterValidator(as_utc)]
# SecretStr shows as ****** if the object is ever printed or logged.
Password = Annotated[SecretStr, Field(max_length=128), AfterValidator(encodable)]


class SignupRequest(BaseModel):
    email: Email
    password: Password = Field(min_length=8)


class LoginRequest(BaseModel):
    email: Email
    password: Password


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    """What we reveal about a user. The password hash is left out on purpose."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    created_at: UtcDatetime


def without_nul(value: str) -> str:
    """Reject NUL characters, which Postgres cannot store."""
    if "\0" in value:
        raise ValueError("must not contain NUL characters")
    return value


def date_text(value: object) -> object:
    """Allow only YYYY-MM-DD. Pydantic would also read numbers as dates."""
    if not isinstance(value, str) or not re.fullmatch(
        "[0-9]{4}-[0-9]{2}-[0-9]{2}", value
    ):
        raise ValueError("must be a date in YYYY-MM-DD format")
    return value


Title = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=200),
    AfterValidator(without_nul),
]
Note = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=1000),
    AfterValidator(without_nul),
]
ExpenseDate = Annotated[dt.date, BeforeValidator(date_text)]
# strict: reject 125.5, 125.0 and "125" instead of converting them.
AmountPaise = Annotated[int, Field(strict=True, gt=0, le=MAX_AMOUNT_PAISE)]


class ExpenseCreate(BaseModel):
    # forbid: unknown fields, such as user_id, are an error and not ignored.
    model_config = ConfigDict(extra="forbid")

    title: Title
    amount_paise: AmountPaise
    category: Category
    expense_date: ExpenseDate
    note: Note | None = None


class ExpenseUpdate(BaseModel):
    """Every field may be left out, but only note may be set to null."""

    model_config = ConfigDict(extra="forbid")

    # The None defaults only mean "not sent". They are never saved, because the
    # route uses just the fields that were sent. A null that is sent is rejected.
    title: Title = None
    amount_paise: AmountPaise = None
    category: Category = None
    expense_date: ExpenseDate = None
    note: Note | None = None


class ExpenseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    amount_paise: int
    category: Category
    expense_date: dt.date
    note: str | None
    created_at: UtcDatetime
    updated_at: UtcDatetime


class ExpenseFilters(BaseModel):
    """The query parameters of GET /expenses."""

    # forbid: a misspelled filter is an error, instead of showing everything.
    model_config = ConfigDict(extra="forbid")

    period: Period | None = None
    start_date: ExpenseDate | None = None
    end_date: ExpenseDate | None = None
    category: Category | None = None
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0, le=2**31 - 1)

    @model_validator(mode="after")
    def check_dates(self) -> Self:
        if self.period == Period.CUSTOM:
            if self.start_date is None or self.end_date is None:
                raise ValueError("custom period needs start_date and end_date")
            if self.start_date > self.end_date:
                raise ValueError("start_date must not be after end_date")
        elif self.start_date is not None or self.end_date is not None:
            raise ValueError("start_date and end_date need period=custom")
        return self


class ExpenseListResponse(BaseModel):
    items: list[ExpenseResponse]  # one page
    total: int  # how many expenses match the filters, on all pages
    total_amount_paise: int  # what they add up to, on all pages
