import datetime as dt
from enum import StrEnum
from zoneinfo import ZoneInfo

INDIA = ZoneInfo("Asia/Kolkata")


class Period(StrEnum):
    WEEK = "week"
    MONTH = "month"
    THREE_MONTHS = "3months"
    CUSTOM = "custom"


# How many days each rolling period covers, counting today.
ROLLING_DAYS = {Period.WEEK: 7, Period.MONTH: 30, Period.THREE_MONTHS: 90}


def today_in_india(now: dt.datetime | None = None) -> dt.date:
    """Today's date in India, whatever time zone the server uses."""
    now = now or dt.datetime.now(dt.timezone.utc)
    return now.astimezone(INDIA).date()


def rolling_range(period: Period, today: dt.date) -> tuple[dt.date, dt.date]:
    """First and last day of a rolling period. Both days are included."""
    # Today is one of the days, so go back one day fewer than the total.
    return today - dt.timedelta(days=ROLLING_DAYS[period] - 1), today
