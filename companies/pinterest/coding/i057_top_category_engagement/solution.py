"""Top categories by engagement rate in each country, in SQL through sqlite3."""

from __future__ import annotations

import re
import sqlite3
from datetime import date, timedelta

# The two tables of the question. The column types and keys are our own choice.
SCHEMA = """
CREATE TABLE events (
    event_id     INTEGER PRIMARY KEY,
    user_id      INTEGER NOT NULL,
    pin_id       INTEGER NOT NULL,
    event_type   TEXT    NOT NULL CHECK (event_type IN ('impression', 'click')),
    event_ts     TEXT    NOT NULL,
    country_code TEXT    NOT NULL
);
CREATE TABLE pin_info (
    pin_id   INTEGER PRIMARY KEY,
    category TEXT    NOT NULL
);
"""

# The events of the window. The range is half open, so the whole of today counts.
# The column stays bare, so an index on event_ts can serve the filter.
_RECENT = """
    recent AS (
        SELECT user_id, pin_id, event_type, country_code
        FROM events
        WHERE event_ts >= :first_day AND event_ts < :day_after
    )
"""

# One row per (country, category). HAVING runs before any ranking.
_TOTALS = """
    totals AS (
        SELECT r.country_code,
               p.category,
               SUM(CASE WHEN r.event_type = 'impression' THEN 1 ELSE 0 END) AS impressions,
               SUM(CASE WHEN r.event_type = 'click' THEN 1 ELSE 0 END) AS clicks
        FROM recent AS r
        JOIN pin_info AS p ON p.pin_id = r.pin_id
        GROUP BY r.country_code, p.category
        HAVING SUM(CASE WHEN r.event_type = 'impression' THEN 1 ELSE 0 END) >= :min_impressions
    )
"""

_SQLITE_MAX_INT = 2**63 - 1


def _check_count(value: int, label: str) -> int:
    """Return value, cut to the largest integer that sqlite3 can bind."""
    # bool is a subclass of int, so True would otherwise pass as 1.
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{label} must be an integer of at least 1, got {value!r}")
    return min(value, _SQLITE_MAX_INT)


def _bounds(today: str, days: int) -> dict[str, str]:
    """Return the first day of the window and the day after it, as ISO text."""
    # [0-9] and not \d, because \d also matches digits from other scripts.
    if not isinstance(today, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", today):
        raise ValueError(f"today must look like YYYY-MM-DD, got {today!r}")
    last = date.fromisoformat(today)  # raises ValueError for a date such as 2026-02-30
    try:
        first = last - timedelta(days=days - 1)
        after = last + timedelta(days=1)
    except OverflowError as error:
        raise ValueError("the window leaves the supported years") from error
    return {"first_day": first.isoformat(), "day_after": after.isoformat()}


def top_categories(
    conn: sqlite3.Connection,
    today: str,
    days: int = 30,
    min_impressions: int = 2,
    max_rank: int = 2,
) -> list[tuple[str, str, int, int, float, int]]:
    """Return (country_code, category, impressions, clicks, engagement_rate, rank) rows."""
    days = _check_count(days, "days")
    params = _bounds(today, days)
    params["min_impressions"] = _check_count(min_impressions, "min_impressions")
    params["max_rank"] = _check_count(max_rank, "max_rank")
    # CAST stops integer division. The filter on "rank" needs an outer query,
    # because window functions run after WHERE.
    sql = f"""
        WITH {_RECENT}, {_TOTALS},
        ranked AS (
            SELECT country_code, category, impressions, clicks,
                   CAST(clicks AS REAL) / impressions AS engagement_rate,
                   DENSE_RANK() OVER (
                       PARTITION BY country_code
                       ORDER BY CAST(clicks AS REAL) / impressions DESC
                   ) AS "rank"
            FROM totals
        )
        SELECT country_code, category, impressions, clicks, engagement_rate, "rank"
        FROM ranked
        WHERE "rank" <= :max_rank
        ORDER BY country_code, "rank", category
    """
    return conn.execute(sql, params).fetchall()


def top_categories_basic_sql(
    conn: sqlite3.Connection, today: str
) -> list[tuple[str, str, int, int, float, int]]:
    """Variant 1: Return the same rows as top_categories."""
    params = _bounds(today, 30)
    params["min_impressions"] = 2
    # The place of a row is one plus the number of different higher rates in its country.
    sql = f"""
        WITH {_RECENT}, {_TOTALS},
        rated AS (
            SELECT country_code, category, impressions, clicks,
                   CAST(clicks AS REAL) / impressions AS engagement_rate
            FROM totals
        ),
        ranked AS (
            SELECT t.*,
                   1 + (SELECT COUNT(DISTINCT h.engagement_rate)
                        FROM rated AS h
                        WHERE h.country_code = t.country_code
                          AND h.engagement_rate > t.engagement_rate) AS "rank"
            FROM rated AS t
        )
        SELECT country_code, category, impressions, clicks, engagement_rate, "rank"
        FROM ranked
        WHERE "rank" <= 2
        ORDER BY country_code, "rank", category
    """
    return conn.execute(sql, params).fetchall()


def top_categories_by_users(
    conn: sqlite3.Connection, today: str
) -> list[tuple[str, str, int, int, float, int]]:
    """Variant 2: Return (country_code, category, viewers, clickers, engagement_rate, rank) rows."""
    params = _bounds(today, 30)
    # First one row per user and pair, with two flags. Then count the flags.
    sql = f"""
        WITH {_RECENT},
        per_user AS (
            SELECT r.country_code, p.category, r.user_id,
                   MAX(r.event_type = 'impression') AS saw,
                   MAX(r.event_type = 'click') AS tapped
            FROM recent AS r
            JOIN pin_info AS p ON p.pin_id = r.pin_id
            GROUP BY r.country_code, p.category, r.user_id
        ),
        totals AS (
            SELECT country_code, category,
                   COUNT(*) AS viewers,
                   SUM(tapped) AS clickers
            FROM per_user
            WHERE saw = 1
            GROUP BY country_code, category
            HAVING COUNT(*) >= 2
        ),
        ranked AS (
            SELECT country_code, category, viewers, clickers,
                   CAST(clickers AS REAL) / viewers AS engagement_rate,
                   DENSE_RANK() OVER (
                       PARTITION BY country_code
                       ORDER BY CAST(clickers AS REAL) / viewers DESC
                   ) AS "rank"
            FROM totals
        )
        SELECT country_code, category, viewers, clickers, engagement_rate, "rank"
        FROM ranked
        WHERE "rank" <= 2
        ORDER BY country_code, "rank", category
    """
    return conn.execute(sql, params).fetchall()


def unmapped_events(conn: sqlite3.Connection, today: str) -> list[tuple[str, int, int]]:
    """Variant 3: Return (country_code, impressions, clicks) for events without a category."""
    sql = f"""
        WITH {_RECENT}
        SELECT r.country_code,
               SUM(CASE WHEN r.event_type = 'impression' THEN 1 ELSE 0 END),
               SUM(CASE WHEN r.event_type = 'click' THEN 1 ELSE 0 END)
        FROM recent AS r
        LEFT JOIN pin_info AS p ON p.pin_id = r.pin_id
        WHERE p.pin_id IS NULL
        GROUP BY r.country_code
        ORDER BY r.country_code
    """
    return conn.execute(sql, _bounds(today, 30)).fetchall()
