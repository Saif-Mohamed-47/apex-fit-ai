"""The app's own clock.

Everything the user sees as "today" (the daily AI quota, today's meals, the
workout day rotation, subscription dates) is decided in the user's timezone, not
in the server's. A server running in UTC would otherwise roll the day over at
02:00 or 03:00 in Cairo, which both resets the quota at the wrong moment and
shows the wrong day's meals late at night.

`APP_TIMEZONE` overrides the default; invalid values fall back to it with a
warning instead of breaking every request.
"""

import calendar
import logging
import os
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

logger = logging.getLogger(__name__)

DEFAULT_TIMEZONE = "Africa/Cairo"
APP_TIMEZONE = os.getenv("APP_TIMEZONE", DEFAULT_TIMEZONE)


def _zone() -> ZoneInfo:
    try:
        return ZoneInfo(APP_TIMEZONE)
    except (ZoneInfoNotFoundError, ValueError):
        logger.warning(
            "APP_TIMEZONE=%r is not a valid IANA timezone; falling back to %s",
            APP_TIMEZONE,
            DEFAULT_TIMEZONE,
        )
        return ZoneInfo(DEFAULT_TIMEZONE)


def app_now() -> datetime:
    """The current time in the app timezone (timezone-aware)."""
    return datetime.now(_zone())


def app_today() -> date:
    """The current date in the app timezone."""
    return app_now().date()


def add_months(day: date, months: int) -> date:
    """The same day some calendar months later, clamped to the month's end.

    A license bought on 10 December ends on 10 January, not 9 January, and one
    bought on 31 January ends on 28 (or 29) February instead of spilling into
    March.
    """
    if months == 0:
        return day
    index = day.month - 1 + months
    year = day.year + index // 12
    month = index % 12 + 1
    last = calendar.monthrange(year, month)[1]
    return date(year, month, min(day.day, last))


def app_day_bounds_utc(day: date = None) -> tuple:
    """The app-local day as naive-UTC bounds: start inclusive, end exclusive.

    Stored timestamps are naive UTC, so a query for "today" has to be asked for
    in UTC using the local day's edges, not in local time.
    """
    day = day or app_today()
    zone = _zone()
    start = datetime.combine(day, time.min, tzinfo=zone)
    end = datetime.combine(day + timedelta(days=1), time.min, tzinfo=zone)
    return (
        start.astimezone(ZoneInfo("UTC")).replace(tzinfo=None),
        end.astimezone(ZoneInfo("UTC")).replace(tzinfo=None),
    )


def to_app_datetime(value: datetime) -> datetime:
    """Converts a stored timestamp to an aware datetime in the app timezone.

    Stored timestamps are naive UTC, so a value is treated as UTC when it has no
    timezone attached.
    """
    if value.tzinfo is None:
        value = value.replace(tzinfo=ZoneInfo("UTC"))
    return value.astimezone(_zone())


def to_app_date(value: datetime) -> date:
    """Converts a stored timestamp to the app-local date."""
    return to_app_datetime(value).date()


ARABIC_MONTHS = (
    "يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
    "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر",
)


def arabic_date(value: date) -> str:
    """A date written for an Arabic sentence: 6 ديسمبر 2026.

    An ISO date inside right-to-left text is reordered on screen (2026-12-06
    renders as 06-12-2026), because the hyphens make the digits one run that
    the bidi algorithm flips. Spelling the month out keeps the date in the
    order the sentence reads.
    """
    if value is None:
        return ""
    return f"{value.day} {ARABIC_MONTHS[value.month - 1]} {value.year}"
