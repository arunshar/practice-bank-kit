"""h043: runs of consecutive impression days, written in SQL and run through sqlite3."""
from __future__ import annotations

import datetime
import sqlite3

# Dates are YYYY-MM-DD text. The CHECK rejects malformed and unreal dates.
SCHEMA = """
CREATE TABLE impressions (
    user_id         INTEGER NOT NULL,
    impression_date TEXT NOT NULL CHECK (impression_date IS date(impression_date))
);
"""

_SQLITE_MAX_INT = 2 ** 63 - 1

# One row per maximal run. julianday() turns a date into a number that grows by 1 per
# day, and the row number also grows by 1 per row, so their difference names the run.
_RUNS = """
    distinct_days AS (
        SELECT DISTINCT user_id, impression_date
        FROM impressions
    ),
    keyed_days AS (
        SELECT user_id,
               impression_date,
               julianday(impression_date) - ROW_NUMBER() OVER (
                   PARTITION BY user_id
                   ORDER BY impression_date
               ) AS run_key
        FROM distinct_days
    ),
    runs AS (
        SELECT user_id,
               MIN(impression_date) AS streak_start_date,
               MAX(impression_date) AS streak_end_date,
               COUNT(*)             AS streak_days
        FROM keyed_days
        GROUP BY user_id, run_key
    )
"""


def _check_int(value: int, smallest: int, label: str) -> int:
    """Return value, cut to the largest integer that sqlite3 can bind."""
    # bool is a subclass of int in Python, so True would otherwise pass as 1.
    if isinstance(value, bool) or not isinstance(value, int) or value < smallest:
        raise ValueError(f"{label} must be an integer of at least {smallest}")
    # No run gets this long, so the cut changes no answer.
    return min(value, _SQLITE_MAX_INT)


def _check_date(value: str, label: str) -> str:
    """Return value if it is a real date in the exact form YYYY-MM-DD."""
    try:
        # Comparing with isoformat() rejects other spellings, such as 20240107.
        if datetime.date.fromisoformat(value).isoformat() == value:
            return value
    except (TypeError, ValueError):
        pass
    raise ValueError(f"{label} must be a real date written as YYYY-MM-DD")


def super_user_streaks(conn: sqlite3.Connection,
                       min_days: int = 7) -> list[tuple[int, str, str]]:
    """Return (user_id, streak_start_date, streak_end_date) for each qualifying streak.

    A streak is a full run of consecutive days, and it qualifies when it has at least
    min_days days. Sort by user_id, then by start date. Raise ValueError when min_days
    is not an integer of at least 1.
    """
    sql = f"""
        WITH {_RUNS}
        SELECT user_id, streak_start_date, streak_end_date
        FROM runs
        WHERE streak_days >= :min_days
        ORDER BY user_id, streak_start_date
    """
    return conn.execute(sql, {"min_days": _check_int(min_days, 1, "min_days")}).fetchall()


def super_user_since(conn: sqlite3.Connection, min_days: int = 7) -> list[tuple[int, str]]:
    """Return (user_id, first_qualified_on) for each super user, sorted by user_id.

    first_qualified_on is the earliest date on which the user completed min_days
    consecutive days. Raise ValueError when min_days is not an integer of at least 1.
    """
    # date() returns NULL for a huge shift, but the WHERE clause leaves no such row.
    sql = f"""
        WITH {_RUNS}
        SELECT user_id,
               date(MIN(streak_start_date), '+' || (:min_days - 1) || ' days')
        FROM runs
        WHERE streak_days >= :min_days
        GROUP BY user_id
        ORDER BY user_id
    """
    return conn.execute(sql, {"min_days": _check_int(min_days, 1, "min_days")}).fetchall()


def longest_streak_per_user(conn: sqlite3.Connection) -> list[tuple[int, str, str, int]]:
    """Return (user_id, start_date, end_date, days) for each user's longest streak.

    Include every user with an impression, sorted by user_id. On a tie, return the
    streak that starts first.
    """
    sql = f"""
        WITH {_RUNS},
        ranked AS (
            SELECT runs.*,
                   ROW_NUMBER() OVER (
                       PARTITION BY user_id
                       ORDER BY streak_days DESC, streak_start_date
                   ) AS place
            FROM runs
        )
        SELECT user_id, streak_start_date, streak_end_date, streak_days
        FROM ranked
        WHERE place = 1
        ORDER BY user_id
    """
    return conn.execute(sql).fetchall()


def fixed_length_windows(conn: sqlite3.Connection,
                         days: int = 7) -> list[tuple[int, str, str]]:
    """Return (user_id, first_day, last_day) for each full window of exactly days days.

    A window is full when the user has an impression on each of its days. Windows may
    overlap. Sort by user_id, then by first_day. Raise ValueError when days is not an
    integer of at least 1.
    """
    # The dates are distinct, so the row (days - 1) places back is exactly
    # (days - 1) days earlier only when no day between them is missing.
    sql = """
        WITH distinct_days AS (
            SELECT DISTINCT user_id, impression_date
            FROM impressions
        ),
        paired AS (
            SELECT user_id,
                   LAG(impression_date, :offset) OVER (
                       PARTITION BY user_id
                       ORDER BY impression_date
                   ) AS first_day,
                   impression_date AS last_day
            FROM distinct_days
        )
        SELECT user_id, first_day, last_day
        FROM paired
        WHERE julianday(last_day) - julianday(first_day) = :offset
        ORDER BY user_id, first_day
    """
    return conn.execute(sql, {"offset": _check_int(days, 1, "days") - 1}).fetchall()


def active_streak_users(conn: sqlite3.Connection, as_of: str,
                        min_days: int = 7) -> list[int]:
    """Return the users with an impression on each of the min_days days ending on as_of.

    The day as_of is included, and later impressions are ignored. Sort by user_id.
    Raise ValueError when as_of is not a real YYYY-MM-DD date or when min_days is not
    an integer of at least 1.
    """
    sql = """
        SELECT user_id
        FROM impressions
        WHERE julianday(:as_of) - julianday(impression_date) BETWEEN 0 AND :min_days - 1
        GROUP BY user_id
        HAVING COUNT(DISTINCT impression_date) = :min_days
        ORDER BY user_id
    """
    values = {"as_of": _check_date(as_of, "as_of"),
              "min_days": _check_int(min_days, 1, "min_days")}
    return [user_id for (user_id,) in conn.execute(sql, values)]


def streaks_with_missed_days(conn: sqlite3.Connection, min_days: int = 7,
                             allowed_missed_days: int = 1) -> list[tuple[int, str, str, int]]:
    """Return (user_id, start_date, end_date, active_days) for each qualifying streak.

    Two neighboring impression days of a user share a streak when at most
    allowed_missed_days days were missed between them. active_days counts only days
    with an impression, and it must be at least min_days. Sort by user_id, then by
    start date. Raise ValueError when min_days is not an integer of at least 1 or
    allowed_missed_days is not an integer of at least 0.
    """
    sql = """
        WITH distinct_days AS (
            SELECT DISTINCT user_id, impression_date
            FROM impressions
        ),
        with_previous AS (
            SELECT user_id,
                   impression_date,
                   LAG(impression_date) OVER (
                       PARTITION BY user_id
                       ORDER BY impression_date
                   ) AS previous_date
            FROM distinct_days
        ),
        numbered AS (
            -- A flag of 1 opens a new streak, so the running sum numbers the streaks.
            -- The first day has a NULL previous date and keeps the flag 0.
            SELECT user_id,
                   impression_date,
                   SUM(CASE WHEN julianday(impression_date) - julianday(previous_date) - 1
                                 > :allowed THEN 1 ELSE 0 END) OVER (
                       PARTITION BY user_id
                       ORDER BY impression_date
                       ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
                   ) AS streak_number
            FROM with_previous
        )
        SELECT user_id, MIN(impression_date), MAX(impression_date), COUNT(*)
        FROM numbered
        GROUP BY user_id, streak_number
        HAVING COUNT(*) >= :min_days
        ORDER BY user_id, MIN(impression_date)
    """
    values = {"min_days": _check_int(min_days, 1, "min_days"),
              "allowed": _check_int(allowed_missed_days, 0, "allowed_missed_days")}
    return conn.execute(sql, values).fetchall()
