import datetime as dt

import pytest

from app.routers import expenses

URL = "/api/expenses"
TODAY = dt.date(2026, 12, 23)


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch):
    monkeypatch.setattr(expenses, "today_in_india", lambda: TODAY)


def add(client, headers, date, amount=100, category="Others"):
    expense = {
        "title": str(date),
        "amount_paise": amount,
        "category": category,
        "expense_date": str(date),
    }
    response = client.post(URL, json=expense, headers=headers)
    assert response.status_code == 201


def fetch(client, headers, **params) -> dict:
    response = client.get(URL, params=params, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def dates(result) -> list[str]:
    return [item["expense_date"] for item in result["items"]]


@pytest.mark.parametrize(
    ("period", "first_day"),
    [("week", "2026-12-17"), ("month", "2026-11-24"), ("3months", "2026-09-25")],
)
def test_rolling_period_boundaries(client, user_a, period, first_day):
    first = dt.date.fromisoformat(first_day)
    one_day = dt.timedelta(days=1)
    for date in (first - one_day, first, TODAY, TODAY + one_day):
        add(client, user_a, date)

    result = fetch(client, user_a, period=period)

    assert dates(result) == ["2026-12-23", first_day]
    assert result["total"] == 2


def test_custom_period_includes_both_ends(client, user_a):
    for day in (9, 10, 15, 20, 21):
        add(client, user_a, f"2026-12-{day:02}")

    result = fetch(
        client,
        user_a,
        period="custom",
        start_date="2026-12-10",
        end_date="2026-12-20",
    )

    assert dates(result) == ["2026-12-20", "2026-12-15", "2026-12-10"]


def test_custom_period_can_be_a_single_day(client, user_a):
    for day in (9, 10, 11):
        add(client, user_a, f"2026-12-{day:02}")

    day = "2026-12-10"
    result = fetch(client, user_a, period="custom", start_date=day, end_date=day)

    assert dates(result) == [day]


def test_no_period_means_everything(client, user_a):
    add(client, user_a, "2001-01-01")
    add(client, user_a, "2099-01-01")

    assert dates(fetch(client, user_a)) == ["2099-01-01", "2001-01-01"]


def test_category_works_alone_and_with_a_period(client, user_a):
    add(client, user_a, "2026-12-23", 1, "Health")
    add(client, user_a, "2026-12-23", 10, "Leisure")
    add(client, user_a, "2026-01-01", 100, "Health")

    health = fetch(client, user_a, category="Health")
    health_this_week = fetch(client, user_a, category="Health", period="week")

    assert health["total_amount_paise"] == 101
    assert health_this_week["total_amount_paise"] == 1


def test_pages_do_not_overlap_and_totals_cover_every_page(client, user_a):
    for amount in (1, 2, 3, 4, 5):  # same date, so the id decides the order
        add(client, user_a, "2026-12-23", amount)

    pages = [fetch(client, user_a, limit=2, offset=n) for n in (0, 2, 4, 6)]

    amounts = [[item["amount_paise"] for item in page["items"]] for page in pages]
    assert amounts == [[5, 4], [3, 2], [1], []]
    assert all(page["total"] == 5 for page in pages)
    assert all(page["total_amount_paise"] == 15 for page in pages)


def test_default_page_size_is_20(client, user_a):
    for _ in range(21):
        add(client, user_a, "2026-12-23")

    result = fetch(client, user_a)

    assert len(result["items"]) == 20
    assert result["total"] == 21


def test_no_matches_gives_zero_totals(client, user_a):
    assert fetch(client, user_a) == {"items": [], "total": 0, "total_amount_paise": 0}


def test_totals_never_include_another_user(client, user_a, user_b):
    add(client, user_a, "2026-12-23", 100)
    add(client, user_b, "2026-12-23", 999)

    result = fetch(client, user_a, period="week", category="Others")

    assert result["total"] == 1
    assert result["total_amount_paise"] == 100


@pytest.mark.parametrize(
    "query",
    [
        "period=year",
        "period=custom",
        "period=custom&start_date=2026-12-01",
        "period=custom&end_date=2026-12-01",
        "period=custom&start_date=2026-12-02&end_date=2026-12-01",
        "period=custom&start_date=2026-02-30&end_date=2026-03-01",
        "period=week&start_date=2026-12-01&end_date=2026-12-02",
        "start_date=2026-12-01",
        "end_date=2026-12-01",
        "category=Travel",
        "catgory=Health",
        "user_id=1",
        "limit=0",
        "limit=101",
        "offset=-1",
        f"offset={10**30}",
    ],
)
def test_invalid_filters_are_rejected(client, user_a, query):
    assert client.get(f"{URL}?{query}", headers=user_a).status_code == 422


def test_limit_of_1_and_100_are_accepted(client, user_a):
    fetch(client, user_a, limit=1)
    fetch(client, user_a, limit=100)
