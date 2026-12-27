"""w059: users with no ride in one week, written in SQL and run through sqlite3."""
from __future__ import annotations

import datetime
import sqlite3

# Dates are text. The CHECK accepts YYYY-MM-DD with or without HH:MM:SS.
SCHEMA = """
CREATE TABLE users (
    user_id INTEGER PRIMARY KEY,
    city    TEXT
);
CREATE TABLE rides (
    ride_id     INTEGER PRIMARY KEY,
    ride_date   TEXT NOT NULL
                CHECK (ride_date IS date(ride_date) OR ride_date IS datetime(ride_date)),
    ride_rating REAL,
    user_id     INTEGER
);
"""


def _bounds(end_date: str, days: int) -> tuple[datetime.date, dict[str, str]]:
    """Validate the input and return the first day and the two bound values."""
    # bool is a subclass of int in Python, so True would otherwise pass as 1.
    if isinstance(days, bool) or not isinstance(days, int) or days < 1:
        raise ValueError("days must be an integer of at least 1")
    try:
        end = datetime.date.fromisoformat(end_date)
        # Comparing with isoformat() rejects other spellings, such as 20240707.
        if end.isoformat() != end_date:
            raise ValueError
    except (TypeError, ValueError):
        raise ValueError("end_date must be a real date written as YYYY-MM-DD") from None
    try:
        first = end - datetime.timedelta(days=days - 1)
        after = end + datetime.timedelta(days=1)
    except OverflowError:
        raise ValueError("the date range leaves years 1 to 9999") from None
    # The range is half open: first <= ride_date < after. A time of day on the last
    # date sorts below the next date, so late rides stay inside.
    return first, {"first": first.isoformat(), "after": after.isoformat()}


# A user is active when this finds a row.
_RODE_IN_RANGE = """
    EXISTS (SELECT 1 FROM rides AS r
            WHERE r.user_id = u.user_id
              AND r.ride_date >= :first AND r.ride_date < :after)
"""


def count_inactive_users(conn: sqlite3.Connection, end_date: str = "2024-07-07",
                         days: int = 7) -> sqlite3.Cursor:
    """Return the executed cursor with one row and the column inactive_user_count.

    It counts the users with no ride in the days calendar days that end on end_date.
    """
    _, values = _bounds(end_date, days)
    # The date test sits in ON. In WHERE it would drop the unmatched users.
    return conn.execute("""
        SELECT COUNT(*) AS inactive_user_count
        FROM users AS u
        LEFT JOIN rides AS r
               ON r.user_id = u.user_id
              AND r.ride_date >= :first
              AND r.ride_date < :after
        WHERE r.ride_id IS NULL
    """, values)


def list_inactive_users(conn: sqlite3.Connection, end_date: str = "2024-07-07",
                        days: int = 7) -> sqlite3.Cursor:
    """Variant 1: Return the executed cursor with the user_id of each inactive user."""
    _, values = _bounds(end_date, days)
    return conn.execute(f"""
        SELECT u.user_id
        FROM users AS u
        WHERE NOT {_RODE_IN_RANGE}
        ORDER BY u.user_id
    """, values)


def inactive_users_by_city(conn: sqlite3.Connection, end_date: str = "2024-07-07",
                           days: int = 7) -> sqlite3.Cursor:
    """Variant 2: Return the executed cursor with city and inactive_user_count."""
    _, values = _bounds(end_date, days)
    # Every user stays in the input, so a city with only active users shows 0.
    return conn.execute(f"""
        SELECT u.city,
               SUM(CASE WHEN {_RODE_IN_RANGE} THEN 0 ELSE 1 END) AS inactive_user_count
        FROM users AS u
        GROUP BY u.city
        ORDER BY u.city
    """, values)


def split_inactive_users(conn: sqlite3.Connection, end_date: str = "2024-07-07",
                         days: int = 7) -> sqlite3.Cursor:
    """Variant 3: Return the executed cursor with never_rode_count and rode_other_days_count."""
    _, values = _bounds(end_date, days)
    # SUM over no rows is NULL, so COALESCE turns it into 0.
    return conn.execute(f"""
        SELECT COALESCE(SUM(CASE WHEN has_any THEN 0 ELSE 1 END), 0) AS never_rode_count,
               COALESCE(SUM(CASE WHEN has_any THEN 1 ELSE 0 END), 0) AS rode_other_days_count
        FROM (
            SELECT EXISTS (SELECT 1 FROM rides AS r
                           WHERE r.user_id = u.user_id) AS has_any
            FROM users AS u
            WHERE NOT {_RODE_IN_RANGE}
        ) AS inactive
    """, values)


def count_lapsed_users(conn: sqlite3.Connection, end_date: str = "2024-07-07",
                       days: int = 7) -> sqlite3.Cursor:
    """Variant 4: Return the executed cursor with the column lapsed_user_count."""
    first, values = _bounds(end_date, days)
    try:
        values["earlier"] = (first - datetime.timedelta(days=days)).isoformat()
    except OverflowError:
        raise ValueError("the date range leaves years 1 to 9999") from None
    return conn.execute(f"""
        SELECT COUNT(*) AS lapsed_user_count
        FROM users AS u
        WHERE EXISTS (SELECT 1 FROM rides AS r
                      WHERE r.user_id = u.user_id
                        AND r.ride_date >= :earlier AND r.ride_date < :first)
          AND NOT {_RODE_IN_RANGE}
    """, values)
