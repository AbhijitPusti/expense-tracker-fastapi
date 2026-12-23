import datetime as dt
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Lock

import jwt
import pytest
from fastapi import HTTPException

from app import security
from app.config import settings
from app.security import (
    create_access_token,
    hash_password,
    read_user_id,
    verify_password,
)

SECRET = settings.jwt_secret.get_secret_value()


def make_token(secret=SECRET, algorithm="HS256", **changes) -> str:
    """Build a token by hand. Setting a field to None leaves it out."""
    expires = dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=5)
    payload = {"sub": "1", "exp": expires} | changes
    payload = {key: value for key, value in payload.items() if value is not None}
    return jwt.encode(payload, secret, algorithm=algorithm)


def test_password_hash_hides_and_verifies_the_password():
    hashed = hash_password("correct horse")

    assert hashed.startswith("$argon2id$")
    assert "correct horse" not in hashed
    assert verify_password("correct horse", hashed)
    assert not verify_password("wrong horse", hashed)


def test_same_password_gets_a_different_hash_each_time():
    assert hash_password("correct horse") != hash_password("correct horse")


def test_unreadable_hash_never_verifies():
    assert not verify_password("anything", "not-a-hash")


def test_token_holds_the_user_id_and_lasts_60_minutes():
    token = create_access_token(42)
    payload = jwt.decode(token, SECRET, algorithms=["HS256"])

    assert payload["sub"] == "42"
    assert payload["exp"] - payload["iat"] == 60 * 60
    assert read_user_id(token) == 42


def test_expired_token_is_rejected():
    now = dt.datetime.now(dt.timezone.utc)

    assert read_user_id(make_token(exp=now + dt.timedelta(seconds=30))) == 1
    assert read_user_id(make_token(exp=now - dt.timedelta(seconds=1))) is None


@pytest.mark.parametrize(
    "token",
    [
        pytest.param("not-a-token", id="nonsense"),
        pytest.param(make_token(secret="a-different-secret-" * 3), id="wrong secret"),
        pytest.param(make_token(secret=None, algorithm="none"), id="unsigned"),
        pytest.param(make_token(algorithm="HS512"), id="wrong algorithm"),
        pytest.param(make_token(exp=None), id="no expiry"),
        pytest.param(make_token(sub=None), id="no user id"),
        pytest.param(make_token(sub="abc"), id="user id is not a number"),
    ],
)
def test_untrustworthy_token_is_rejected(token):
    assert read_user_id(token) is None


def test_only_a_few_passwords_are_hashed_at_once():
    lock = Lock()
    running = most_running = 0

    def use_slot(_):
        nonlocal running, most_running
        with security.hashing_slot():
            with lock:
                running += 1
                most_running = max(most_running, running)
            time.sleep(0.01)
            with lock:
                running -= 1

    workers = security.MAX_HASHING_OR_WAITING
    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(use_slot, range(workers)))

    assert most_running == security.MAX_HASHING


def test_a_full_queue_is_refused_at_once():
    for _ in range(security.MAX_HASHING_OR_WAITING):
        security.queue_places.acquire()
    try:
        with pytest.raises(HTTPException) as error:
            hash_password("correct horse")
    finally:
        for _ in range(security.MAX_HASHING_OR_WAITING):
            security.queue_places.release()

    assert error.value.status_code == 503
    assert hash_password("correct horse")  # works again afterwards
