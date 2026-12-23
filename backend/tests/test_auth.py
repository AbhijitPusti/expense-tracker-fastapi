import datetime as dt

import jwt
import pytest
from sqlalchemy import select

from app import security
from app.config import settings
from app.models import User
from app.rate_limit import signup_limiter

ASHA = {"email": "asha@example.com", "password": "correct horse"}


@pytest.fixture
def asha(client):
    response = client.post("/api/auth/signup", json=ASHA)
    assert response.status_code == 201
    return response.json()


def get_me(client, token):
    return client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})


def test_signup_returns_the_user_without_any_password(client):
    response = client.post("/api/auth/signup", json=ASHA)

    assert response.status_code == 201
    assert response.json().keys() == {"id", "email", "created_at"}
    assert response.json()["email"] == "asha@example.com"
    assert response.json()["created_at"].endswith("Z")  # marked as UTC


def test_signup_stores_only_a_hash(client, asha, db):
    user = db.scalar(select(User))

    assert user.password_hash.startswith("$argon2id$")
    assert ASHA["password"] not in user.password_hash


def test_signup_with_a_taken_email_returns_409(client, asha):
    response = client.post(
        "/api/auth/signup", json=ASHA | {"email": "ASHA@Example.com"}
    )

    assert response.status_code == 409


@pytest.mark.parametrize(
    ("password", "expected"),
    [("x" * 7, 422), ("x" * 8, 201), ("x" * 128, 201), ("x" * 129, 422)],
)
def test_password_length_limits(client, password, expected):
    response = client.post("/api/auth/signup", json=ASHA | {"password": password})

    assert response.status_code == expected


def test_signup_rejects_an_invalid_email(client):
    response = client.post("/api/auth/signup", json=ASHA | {"email": "not-an-email"})

    assert response.status_code == 422


def test_login_token_works_for_me(client, asha):
    response = client.post(
        "/api/auth/login", json=ASHA | {"email": "Asha@Example.com"}
    )
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"

    me = get_me(client, response.json()["access_token"])
    assert me.status_code == 200
    assert me.json() == asha


def test_wrong_password_and_unknown_email_look_the_same(client, asha):
    wrong_password = client.post("/api/auth/login", json=ASHA | {"password": "nope"})
    unknown_email = client.post(
        "/api/auth/login", json=ASHA | {"email": "nobody@example.com"}
    )

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


def test_me_needs_a_token(client):
    response = client.get("/api/auth/me")

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_me_rejects_an_altered_token(client, asha):
    token = client.post("/api/auth/login", json=ASHA).json()["access_token"]
    header, payload, signature = token.split(".")
    altered = "A" if signature[0] != "A" else "B"

    response = get_me(client, f"{header}.{payload}.{altered}{signature[1:]}")

    assert response.status_code == 401


def test_me_rejects_an_expired_token(client, asha):
    expired = jwt.encode(
        {
            "sub": str(asha["id"]),
            "exp": dt.datetime.now(dt.timezone.utc) - dt.timedelta(seconds=1),
        },
        settings.jwt_secret.get_secret_value(),
        algorithm="HS256",
    )

    assert get_me(client, expired).status_code == 401


def test_token_of_a_deleted_user_is_rejected(client, asha, db):
    token = client.post("/api/auth/login", json=ASHA).json()["access_token"]
    db.delete(db.get(User, asha["id"]))
    db.commit()

    assert get_me(client, token).status_code == 401


# --- Limits ---


def login(client, **changes):
    return client.post("/api/auth/login", json=ASHA | changes)


@pytest.mark.parametrize("email", ["asha@example.com", "nobody@example.com"])
def test_login_is_blocked_after_10_wrong_passwords(client, asha, email):
    statuses = [login(client, email=email, password="no").status_code for _ in range(11)]

    assert statuses == [401] * 10 + [429]


def test_a_blocked_email_is_refused_even_with_the_right_password(client, asha):
    for _ in range(10):
        login(client, password="wrong")

    response = login(client, email="ASHA@example.com")  # same account

    assert response.status_code == 429
    assert response.json()["detail"] == "Too many attempts. Try again in 15 minutes."


def test_blocking_one_email_does_not_affect_others(client, asha):
    for _ in range(11):
        login(client, email="nobody@example.com", password="wrong")

    assert login(client).status_code == 200


def test_a_successful_login_resets_the_count(client, asha):
    for _ in range(2):
        for _ in range(9):
            assert login(client, password="wrong").status_code == 401
        assert login(client).status_code == 200


def test_signups_are_limited_but_failed_ones_do_not_count(client, asha, monkeypatch):
    monkeypatch.setattr(signup_limiter, "limit", 2)

    def sign_up(email):
        body = ASHA | {"email": email}
        return client.post("/api/auth/signup", json=body).status_code

    # asha was the first of the two.
    assert [sign_up("asha@example.com") for _ in range(3)] == [409] * 3
    assert sign_up("b@example.com") == 201
    assert sign_up("c@example.com") == 429


def test_busy_server_replies_503_and_does_not_count_the_attempt(
    client, asha, monkeypatch
):
    monkeypatch.setattr(security, "MAX_WAIT_SECONDS", 0.01)
    for _ in range(security.MAX_HASHING):
        security.hashing_slots.acquire()
    try:
        assert {login(client).status_code for _ in range(11)} == {503}
    finally:
        for _ in range(security.MAX_HASHING):
            security.hashing_slots.release()

    assert login(client).status_code == 200
