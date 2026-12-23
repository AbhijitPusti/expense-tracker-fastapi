import pytest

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
