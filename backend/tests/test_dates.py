import datetime as dt

import pytest

from app.dates import Period, rolling_range, today_in_india


@pytest.mark.parametrize(
    ("utc_time", "expected_day"),
    [
        ("2026-12-23T18:29:59+00:00", 23),  # 23:59:59 in India
        ("2026-12-23T18:30:00+00:00", 24),  # midnight in India
    ],
)
def test_today_changes_at_midnight_in_india(utc_time, expected_day):
    now = dt.datetime.fromisoformat(utc_time)

    assert today_in_india(now) == dt.date(2026, 12, expected_day)


@pytest.mark.parametrize(
    ("period", "first_day", "days"),
    [
        (Period.WEEK, dt.date(2026, 12, 17), 7),
        (Period.MONTH, dt.date(2026, 11, 24), 30),
        (Period.THREE_MONTHS, dt.date(2026, 9, 25), 90),
    ],
)
def test_rolling_ranges_include_today(period, first_day, days):
    today = dt.date(2026, 12, 23)
    start, end = rolling_range(period, today)

    assert (start, end) == (first_day, today)
    assert (end - start).days + 1 == days
