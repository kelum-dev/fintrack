"""The latest date a Transaction can have: today, in the time zone furthest ahead."""

import datetime as dt

import pytest

from app.transactions.service import latest_date


@pytest.mark.parametrize(
    ("now", "expected"),
    [
        # Kiribati, 14 hours ahead of UTC, starts its day when it is 10:00 the day before in UTC.
        ("2026-11-03T09:59:59+00:00", "2026-11-03"),
        ("2026-11-03T10:00:00+00:00", "2026-11-04"),
        ("2026-12-31T23:00:00+00:00", "2027-01-01"),
        # The zone of the clock that is asked makes no difference.
        ("2026-11-03T20:00:00+10:00", "2026-11-04"),
    ],
)
def test_the_latest_date_is_today_in_the_time_zone_furthest_ahead(now: str, expected: str) -> None:
    assert latest_date(dt.datetime.fromisoformat(now)) == dt.date.fromisoformat(expected)
