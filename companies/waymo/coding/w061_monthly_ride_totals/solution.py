"""w061: Monthly ride totals and average rating."""

from __future__ import annotations

import sqlite3
from typing import Iterable, Optional

_ASCII_DIGITS = frozenset("0123456789")
_DAYS_IN_MONTH = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)

# The average is rounded with integers only. For a sum s over n ratings,
# (200 * s + n) / (2 * n) with integer division is the number of hundredths
# with halves going up. ROUND(AVG(...), 2) works on a binary float in SQLite,
# so it turns 41 / 40 = 1.025 into 1.02. NULLIF covers a month with no rating.
_MONTHLY_QUERY = """
SELECT strftime('%Y-%m', ride_date) AS month,
       COUNT(*) AS total_rides,
       ((200 * SUM(ride_rating) + COUNT(ride_rating))
           / NULLIF(2 * COUNT(ride_rating), 0)) / 100.0 AS avg_ride_rating
FROM rides
GROUP BY month
ORDER BY month DESC
"""

# The calendar starts at the first month with a ride and adds one month at a
# time. On an empty table MIN is NULL, and the WHERE clause removes that row.
_ALL_MONTHS_QUERY = """
WITH RECURSIVE
bounds AS (
    SELECT date(MIN(ride_date), 'start of month') AS first_day,
           date(MAX(ride_date), 'start of month') AS last_day
    FROM rides
),
calendar(first_day) AS (
    SELECT first_day FROM bounds WHERE first_day IS NOT NULL
    UNION ALL
    SELECT date(calendar.first_day, '+1 month')
    FROM calendar, bounds
    WHERE calendar.first_day < bounds.last_day
),
monthly AS (
    SELECT date(ride_date, 'start of month') AS first_day,
           COUNT(*) AS total_rides,
           COUNT(ride_rating) AS rated_rides,
           SUM(ride_rating) AS rating_sum
    FROM rides
    GROUP BY 1
)
SELECT strftime('%Y-%m', c.first_day) AS month,
       COALESCE(m.total_rides, 0) AS total_rides,
       ((200 * m.rating_sum + m.rated_rides)
           / NULLIF(2 * m.rated_rides, 0)) / 100.0 AS avg_ride_rating
FROM calendar AS c
LEFT JOIN monthly AS m ON m.first_day = c.first_day
ORDER BY month DESC
"""

_WITH_RATED_QUERY = """
SELECT strftime('%Y-%m', ride_date) AS month,
       COUNT(*) AS total_rides,
       ((200 * SUM(ride_rating) + COUNT(ride_rating))
           / NULLIF(2 * COUNT(ride_rating), 0)) / 100.0 AS avg_ride_rating,
       COUNT(ride_rating) AS rated_rides
FROM rides
GROUP BY month
ORDER BY month DESC
"""


def monthly_ride_stats(
    connection: sqlite3.Connection,
) -> list[tuple[str, int, Optional[float]]]:
    """Return (month, total_rides, avg_ride_rating) rows from the table rides, newest month first."""
    return connection.execute(_MONTHLY_QUERY).fetchall()


def _month_of(ride_date: object) -> str:
    """Check a YYYY-MM-DD date and give back its YYYY-MM part."""
    if not (
        isinstance(ride_date, str)
        and len(ride_date) == 10
        and ride_date[4] == "-"
        and ride_date[7] == "-"
        # str.isdigit would also accept digits outside ASCII.
        and _ASCII_DIGITS.issuperset(ride_date[:4] + ride_date[5:7] + ride_date[8:])
    ):
        raise ValueError(f"ride_date must look like YYYY-MM-DD: {ride_date!r}")
    year, month, day = int(ride_date[:4]), int(ride_date[5:7]), int(ride_date[8:])
    if year == 0:
        raise ValueError(f"year is out of range: {ride_date!r}")
    # The month is checked first, so 0 never indexes the table from the end.
    if not 1 <= month <= 12:
        raise ValueError(f"month is out of range: {ride_date!r}")
    leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
    last_day = _DAYS_IN_MONTH[month - 1] + (1 if month == 2 and leap else 0)
    if not 1 <= day <= last_day:
        raise ValueError(f"day is out of range: {ride_date!r}")
    return ride_date[:7]


def monthly_ride_stats_from_rows(
    rides: Iterable[tuple[object, str, Optional[int], object]],
) -> list[tuple[str, int, Optional[float]]]:
    """Return the monthly_ride_stats rows for (ride_id, ride_date, ride_rating, user_id) tuples.

    Raise ValueError for a bad date, a bad rating or a tuple of the wrong length.
    """
    totals: dict[str, list[int]] = {}  # month -> [rides, rated rides, rating sum]
    for ride in rides:
        if len(ride) != 4:
            raise ValueError(f"a ride needs four fields: {ride!r}")
        _, ride_date, rating, _ = ride
        month = _month_of(ride_date)
        if rating is not None and (type(rating) is not int or not 1 <= rating <= 5):
            raise ValueError(f"ride_rating must be 1 to 5 or None: {rating!r}")
        entry = totals.setdefault(month, [0, 0, 0])
        entry[0] += 1
        if rating is not None:
            entry[1] += 1
            entry[2] += rating
    return [
        (month, count, (200 * total + rated) // (2 * rated) / 100 if rated else None)
        for month, (count, rated, total) in sorted(totals.items(), reverse=True)
    ]


def monthly_ride_stats_all_months(
    connection: sqlite3.Connection,
) -> list[tuple[str, int, Optional[float]]]:
    """Follow-up 1: Return one row for every month from the first ride to the last, newest first."""
    return connection.execute(_ALL_MONTHS_QUERY).fetchall()


def monthly_ride_stats_with_rated(
    connection: sqlite3.Connection,
) -> list[tuple[str, int, Optional[float], int]]:
    """Follow-up 2: Return (month, total_rides, avg_ride_rating, rated_rides) rows, newest first."""
    return connection.execute(_WITH_RATED_QUERY).fetchall()
