import datetime as dt

import jwt
import pytest
from sqlalchemy import select

from app.config import settings
from app.models import User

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
