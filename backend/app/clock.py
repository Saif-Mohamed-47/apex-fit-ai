"""The app's own clock.

Everything the user sees as "today" (the daily AI quota, today's meals, the
workout day rotation, subscription dates) is decided in the user's timezone, not
in the server's. A server running in UTC would otherwise roll the day over at
02:00 or 03:00 in Cairo, which both resets the quota at the wrong moment and
shows the wrong day's meals late at night.

`APP_TIMEZONE` overrides the default; invalid values fall back to it with a
warning instead of breaking every request.
"""

import logging
import os
from datetime import date, datetime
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


def to_app_date(value: datetime) -> date:
    """Converts a stored timestamp to the app-local date.

    Stored timestamps are naive UTC, so a value is treated as UTC when it has no
    timezone attached.
    """
    if value.tzinfo is None:
        value = value.replace(tzinfo=ZoneInfo("UTC"))
    return value.astimezone(_zone()).date()
