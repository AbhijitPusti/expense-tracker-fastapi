import datetime as dt
from collections.abc import Iterator
from contextlib import contextmanager
from threading import BoundedSemaphore
from typing import Annotated

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import User

ALGORITHM = "HS256"
TOKEN_LIFETIME = dt.timedelta(minutes=60)

# Each password check needs 64 MiB, so only a few may run at the same time.
MAX_HASHING = 2
# Also limit the queue, so that waiting logins can't take every worker thread
# and block the rest of the API.
MAX_HASHING_OR_WAITING = 10
MAX_WAIT_SECONDS = 5

hashing_slots = BoundedSemaphore(MAX_HASHING)
queue_places = BoundedSemaphore(MAX_HASHING_OR_WAITING)

password_hasher = PasswordHasher()

# Checked when an email is unknown, so that login takes as long as it does for
# a real user and its speed does not reveal which emails have accounts.
DUMMY_HASH = password_hasher.hash("no account uses this password")

# auto_error=False lets get_current_user give every failure the same 401.
bearer_scheme = HTTPBearer(auto_error=False)


@contextmanager
def hashing_slot() -> Iterator[None]:
    """Wait for a turn to use the password hasher, or reply 503."""
    busy = HTTPException(
        status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="The server is busy. Please try again.",
        headers={"Retry-After": str(MAX_WAIT_SECONDS)},
    )
    if not queue_places.acquire(blocking=False):
        raise busy
    try:
        if not hashing_slots.acquire(timeout=MAX_WAIT_SECONDS):
            raise busy
        try:
            yield
        finally:
            hashing_slots.release()
    finally:
        queue_places.release()


def hash_password(password: str) -> str:
    with hashing_slot():
        return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        with hashing_slot():
            return password_hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def create_access_token(user_id: int) -> str:
    now = dt.datetime.now(dt.timezone.utc)
    payload = {"sub": str(user_id), "iat": now, "exp": now + TOKEN_LIFETIME}
    return jwt.encode(
        payload, settings.jwt_secret.get_secret_value(), algorithm=ALGORITHM
    )


def read_user_id(token: str) -> int | None:
    """Return the user id from a valid token, or None if it can't be trusted."""
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret.get_secret_value(),
            algorithms=[ALGORITHM],  # never trust the algorithm named in the token
            options={"require": ["sub", "exp"]},
        )
        return int(payload["sub"])
    except (jwt.InvalidTokenError, ValueError):
        return None


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    user_id = read_user_id(credentials.credentials) if credentials else None
    user = db.get(User, user_id) if user_id is not None else None
    if user is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


# Routes that need a logged-in user declare a parameter of this type.
CurrentUser = Annotated[User, Depends(get_current_user)]
