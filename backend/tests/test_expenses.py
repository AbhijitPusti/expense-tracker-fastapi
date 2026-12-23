import pytest

URL = "/api/expenses"
VEGETABLES = {
    "title": "Vegetables",
    "amount_paise": 12550,
    "category": "Groceries",
    "expense_date": "2026-12-23",
    "note": "Weekly shop",
}


def add_expense(client, headers, **changes) -> dict:
    response = client.post(URL, json=VEGETABLES | changes, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def list_items(client, headers) -> list[dict]:
    response = client.get(URL, headers=headers)
    assert response.status_code == 200
    return response.json()["items"]


# --- Create, read, update, delete ---


def test_create_then_read(client, user_a):
    created = add_expense(client, user_a)

    assert VEGETABLES.items() <= created.items()
    assert "user_id" not in created

    response = client.get(f"{URL}/{created['id']}", headers=user_a)
    assert response.status_code == 200
    assert response.json() == created


def test_note_is_optional(client, user_a):
    without_note = {k: v for k, v in VEGETABLES.items() if k != "note"}
    response = client.post(URL, json=without_note, headers=user_a)

    assert response.status_code == 201
    assert response.json()["note"] is None


def test_list_is_sorted_newest_first(client, user_a):
    assert list_items(client, user_a) == []

    add_expense(client, user_a, title="old", expense_date="2026-12-01")
    add_expense(client, user_a, title="new", expense_date="2026-12-20")
    add_expense(client, user_a, title="old, added later", expense_date="2026-12-01")

    titles = [item["title"] for item in list_items(client, user_a)]
    assert titles == ["new", "old, added later", "old"]


def test_update_changes_only_the_fields_sent(client, user_a):
    created = add_expense(client, user_a)

    response = client.patch(
        f"{URL}/{created['id']}", json={"amount_paise": 9900}, headers=user_a
    )

    assert response.status_code == 200
    expected = created | {"amount_paise": 9900}
    actual = response.json()
    assert actual.pop("updated_at") >= expected.pop("updated_at")
    assert actual == expected
    assert list_items(client, user_a)[0]["amount_paise"] == 9900


def test_update_can_clear_the_note(client, user_a):
    created = add_expense(client, user_a)

    response = client.patch(
        f"{URL}/{created['id']}", json={"note": None}, headers=user_a
    )

    assert response.status_code == 200
    assert response.json()["note"] is None


def test_delete(client, user_a):
    url = f"{URL}/{add_expense(client, user_a)['id']}"

    response = client.delete(url, headers=user_a)
    assert response.status_code == 204
    assert response.content == b""

    assert client.get(url, headers=user_a).status_code == 404
    assert client.delete(url, headers=user_a).status_code == 404


# --- Input rules ---

INVALID_VALUES = [
    ("title", ""),
    ("title", "   "),
    ("title", "x" * 201),
    ("title", "a\0b"),
    ("title", None),
    ("amount_paise", 0),
    ("amount_paise", -1),
    ("amount_paise", 125.5),
    ("amount_paise", "12550"),
    ("amount_paise", 10**12 + 1),
    ("amount_paise", None),
    ("category", "Travel"),
    ("category", None),
    ("expense_date", "2026-02-30"),
    ("expense_date", "23/12/2026"),
    ("expense_date", None),
    ("expense_date", 0),
    ("expense_date", "0"),
    ("expense_date", "2026-12-23T00:00:00"),
    ("note", "x" * 1001),
    ("note", "a\0b"),
    ("user_id", 2),
]


@pytest.mark.parametrize(("field", "value"), INVALID_VALUES)
def test_invalid_values_are_rejected(client, user_a, field, value):
    created = add_expense(client, user_a)
    bad = {field: value}

    create = client.post(URL, json=VEGETABLES | bad, headers=user_a)
    update = client.patch(f"{URL}/{created['id']}", json=bad, headers=user_a)

    assert create.status_code == update.status_code == 422
    assert list_items(client, user_a) == [created]  # nothing added or changed


@pytest.mark.parametrize("field", ["title", "amount_paise", "category", "expense_date"])
def test_required_fields(client, user_a, field):
    incomplete = {k: v for k, v in VEGETABLES.items() if k != field}

    assert client.post(URL, json=incomplete, headers=user_a).status_code == 422


def test_values_at_the_limits_are_accepted(client, user_a):
    add_expense(client, user_a, amount_paise=1)
    add_expense(client, user_a, amount_paise=10**12)
    add_expense(client, user_a, title="x" * 200, note="x" * 1000)
    add_expense(client, user_a, expense_date="2099-01-01")


# --- Who can touch what ---

REQUESTS = [
    ("GET", None),
    ("PATCH", {"title": "Changed by B"}),
    ("DELETE", None),
]


@pytest.mark.parametrize(("method", "body"), REQUESTS)
def test_user_b_cannot_touch_user_a_expense(client, user_a, user_b, method, body):
    expense = add_expense(client, user_a)

    theirs = client.request(
        method, f"{URL}/{expense['id']}", json=body, headers=user_b
    )
    missing = client.request(method, f"{URL}/999999", json=body, headers=user_b)

    assert theirs.status_code == missing.status_code == 404
    assert theirs.json() == missing.json()
    assert list_items(client, user_a) == [expense]  # still there, unchanged


def test_each_user_lists_only_their_own(client, user_a, user_b):
    a_expense = add_expense(client, user_a)
    b_expense = add_expense(client, user_b)

    assert list_items(client, user_a) == [a_expense]
    assert list_items(client, user_b) == [b_expense]


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("GET", "", None),
        ("POST", "", VEGETABLES),
        *((method, "/1", body) for method, body in REQUESTS),
    ],
)
def test_every_route_needs_a_token(client, method, path, body):
    assert client.request(method, URL + path, json=body).status_code == 401


@pytest.mark.parametrize("expense_id", [10**30, -(10**30), 0])
def test_impossible_ids_are_rejected(client, user_a, expense_id):
    assert client.get(f"{URL}/{expense_id}", headers=user_a).status_code == 422
