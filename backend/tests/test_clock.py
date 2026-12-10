from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from app import clock


def test_app_today_uses_the_app_timezone_not_the_server_one():
    expected = datetime.now(ZoneInfo("Africa/Cairo")).date()
    assert clock.app_today() == expected


def test_to_app_date_rolls_over_at_cairo_midnight():
    # 23:30 UTC is already 01:30 the next day in Cairo (UTC+2).
    assert clock.to_app_date(datetime(2026, 12, 9, 23, 30)) == date(2026, 12, 10)
    # 21:30 UTC is still the same day in Cairo.
    assert clock.to_app_date(datetime(2026, 12, 9, 21, 30)) == date(2026, 12, 9)


def test_to_app_date_accepts_aware_timestamps():
    aware = datetime(2026, 7, 1, 22, 30, tzinfo=timezone.utc)
    assert clock.to_app_date(aware) == date(2026, 7, 2)


def test_invalid_timezone_falls_back_instead_of_breaking(monkeypatch):
    monkeypatch.setattr(clock, "APP_TIMEZONE", "Mars/Olympus_Mons")
    # Falls back to the default zone and still answers.
    assert isinstance(clock.app_today(), date)


def test_arabic_date_spells_the_month_out():
    assert clock.arabic_date(date(2026, 12, 6)) == "6 ديسمبر 2026"
    assert clock.arabic_date(date(2026, 1, 31)) == "31 يناير 2026"
    assert clock.arabic_date(date(2027, 7, 1)) == "1 يوليو 2027"


def test_arabic_date_never_returns_an_iso_date():
    for month in range(1, 13):
        written = clock.arabic_date(date(2026, month, 9))
        assert "-" not in written
        assert "/" not in written
        assert any(name in written for name in clock.ARABIC_MONTHS)
