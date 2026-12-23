import json

import pytest

from app.main import MAX_BODY_BYTES

SECRET = "my-secret-password"


@pytest.mark.parametrize(
    "body",
    [
        pytest.param(f'{{"password": "{SECRET}"}}', id="missing email"),
        pytest.param(
            f'{{"email": "a@example.com", "password": "{SECRET * 8}"}}',
            id="password too long",
        ),
        # These two crashed the default reply, which logged the whole request.
        pytest.param(f'{{"password": "{SECRET}", "x": NaN}}', id="NaN"),
        pytest.param(
            f'{{"password": "{SECRET}", "x": "\\ud800"}}', id="broken character"
        ),
        pytest.param(
            f'{{"email": "a@example.com", "password": "{SECRET}\\ud800"}}',
            id="broken character in password",
        ),
    ],
)
@pytest.mark.parametrize("route", ["signup", "login"])
def test_submitted_passwords_are_not_repeated_or_logged(client, caplog, route, body):
    response = client.post(
        f"/api/auth/{route}",
        content=body,
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 422
    assert SECRET not in response.text
    assert SECRET not in caplog.text


def test_reply_still_says_what_is_wrong(client):
    response = client.post("/api/auth/login", json={"email": "a@example.com"})

    assert response.json() == {
        "detail": [
            {"type": "missing", "loc": ["body", "password"], "msg": "Field required"}
        ]
    }


def test_broken_character_in_a_field_name_does_not_crash(client, user_a):
    response = client.post(
        "/api/expenses",
        content='{"\\ud800": 1}',
        headers=user_a | {"Content-Type": "application/json"},
    )

    assert response.status_code == 422


def test_request_size_limit(client):
    def send(size: int) -> int:
        start = b'{"email": "a@example.com", "password": "wrong"'
        body = start + b" " * (size - len(start) - 1) + b"}"
        headers = {"Content-Type": "application/json"}
        return client.post("/api/auth/login", content=body, headers=headers).status_code

    assert send(MAX_BODY_BYTES) == 401  # accepted, then refused as a wrong login
    assert send(MAX_BODY_BYTES + 1) == 413


def test_largest_valid_expense_fits_in_the_size_limit(client, user_a):
    # Each of these characters takes 12 bytes in JSON, the most possible.
    expense = {
        "title": "😀" * 200,
        "note": "😀" * 1000,
        "amount_paise": 10**12,
        "category": "Electronics",
        "expense_date": "2026-12-23",
    }
    response = client.post(
        "/api/expenses",
        content=json.dumps(expense),
        headers=user_a | {"Content-Type": "application/json"},
    )

    assert response.status_code == 201
