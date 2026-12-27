"""Launch metrics for a new movie, written in SQL and run through sqlite3."""
from __future__ import annotations

import datetime as dt
import sqlite3

# The source names the tables and some columns only, so this schema is our own.
# Every event_time is UTC text in the form YYYY-MM-DD HH:MM:SS, so text comparison follows time.
SCHEMA = """
CREATE TABLE movies (
    movie_id        INTEGER PRIMARY KEY,
    title           TEXT NOT NULL,
    launch_date     TEXT NOT NULL CHECK (launch_date IS date(launch_date)),
    runtime_seconds INTEGER NOT NULL CHECK (runtime_seconds > 0)
);
CREATE TABLE users (
    user_id     INTEGER PRIMARY KEY,
    country     TEXT NOT NULL,
    signup_date TEXT NOT NULL CHECK (signup_date IS date(signup_date))
);
CREATE TABLE impressions (
    impression_id INTEGER PRIMARY KEY,
    event_time    TEXT NOT NULL CHECK (event_time IS datetime(event_time)),
    user_id       INTEGER NOT NULL REFERENCES users (user_id),
    movie_id      INTEGER NOT NULL REFERENCES movies (movie_id),
    country       TEXT NOT NULL,
    device        TEXT NOT NULL,
    clicked       INTEGER NOT NULL CHECK (clicked IN (0, 1))
);
CREATE TABLE watch_events (
    event_id        INTEGER PRIMARY KEY,
    event_time      TEXT NOT NULL CHECK (event_time IS datetime(event_time)),
    user_id         INTEGER NOT NULL REFERENCES users (user_id),
    movie_id        INTEGER NOT NULL REFERENCES movies (movie_id),
    session_id      TEXT NOT NULL,
    country         TEXT NOT NULL,
    device          TEXT NOT NULL,
    event_type      TEXT NOT NULL CHECK (event_type IN ('start', 'progress')),
    seconds_watched INTEGER NOT NULL CHECK (seconds_watched >= 0),
    CHECK (event_type = 'progress' OR seconds_watched = 0)
);
CREATE TABLE subscription_events (
    event_id   INTEGER PRIMARY KEY,
    event_time TEXT NOT NULL CHECK (event_time IS datetime(event_time)),
    user_id    INTEGER NOT NULL REFERENCES users (user_id),
    event_type TEXT NOT NULL CHECK (event_type IN ('start', 'upgrade', 'cancel'))
);
CREATE TABLE user_day_watch (
    watch_date    TEXT NOT NULL,
    movie_id      INTEGER NOT NULL,
    user_id       INTEGER NOT NULL,
    country       TEXT NOT NULL,
    device        TEXT NOT NULL,
    play_starts   INTEGER NOT NULL,
    watch_seconds INTEGER NOT NULL,
    PRIMARY KEY (watch_date, movie_id, user_id, country, device)
);
"""

_MAX_DAYS = 3650

# A column name cannot be a bound parameter. The caller's word therefore only selects one of
# these fixed SQL fragments, and it never enters the SQL text itself.
_DIMENSIONS = {
    "country": "e.country",
    "device": "e.device",
    "cohort": "substr(u.signup_date, 1, 7)",
}


def _launch_week(day_sql: str) -> str:
    """SQL for the first day of the launch week that holds day_sql. Needs movies AS m."""
    return (f"date(m.launch_date, '+' || (CAST(julianday({day_sql}) "
            f"- julianday(m.launch_date) AS INTEGER) / 7 * 7) || ' days')")


_PERIODS = {
    "day": "date(e.event_time)",
    "week": _launch_week("date(e.event_time)"),
}

# One row per viewer: the first start of the movie on or after launch day. The event_id
# breaks a tie between two starts in the same second.
_FIRST_PLAYS = """
    ranked_starts AS (
        SELECT e.user_id, e.device, e.event_time,
               date(e.event_time) AS first_day,
               ROW_NUMBER() OVER (
                   PARTITION BY e.user_id ORDER BY e.event_time, e.event_id
               ) AS start_number
        FROM watch_events AS e
        JOIN movies AS m ON m.movie_id = e.movie_id
        WHERE e.movie_id = :movie_id
          AND e.event_type = 'start'
          AND e.event_time >= m.launch_date
    ),
    first_plays AS (
        SELECT user_id, device, event_time, first_day
        FROM ranked_starts
        WHERE start_number = 1
    )
"""


def _check_int(value: int, label: str, low: int, high: int) -> int:
    # bool is a subclass of int in Python, so True would otherwise pass as 1.
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise ValueError(f"{label} must be an integer from {low} to {high}")
    return value


def _check_day(value: str, label: str) -> str:
    """Insist on the zero-padded ASCII form, because SQL compares the day as text."""
    try:
        parsed = dt.datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        raise ValueError(f"{label} must be a day in the form YYYY-MM-DD") from None
    if parsed.isoformat() != value:
        raise ValueError(f"{label} must be a day in the form YYYY-MM-DD")
    return value


def _check_movie(conn: sqlite3.Connection, movie_id: int) -> int:
    _check_int(movie_id, "movie_id", 1, 2 ** 63 - 1)
    if conn.execute("SELECT 1 FROM movies WHERE movie_id = ?", (movie_id,)).fetchone() is None:
        raise ValueError(f"movie_id {movie_id} is not in the movies table")
    return movie_id


# ---------------------------------------------------------------- the three base queries

def launch_funnel(conn: sqlite3.Connection, movie_id: int, period: str = "day",
                  dimension: str = "country") -> list[tuple[str, str, int, int, int, int]]:
    """Return (period_start, slice, impressions, clicks, play_starts, viewers) rows."""
    _check_movie(conn, movie_id)
    if period not in _PERIODS:
        raise ValueError(f"period must be one of {sorted(_PERIODS)}")
    if dimension not in _DIMENSIONS:
        raise ValueError(f"dimension must be one of {sorted(_DIMENSIONS)}")
    # Stacking the two event tables avoids a join between them. A join on user and movie would
    # pair every impression with every start and inflate both counts.
    sql = f"""
        WITH events AS (
            SELECT event_time, user_id, movie_id, country, device,
                   1 AS impression, clicked AS click, 0 AS play_start
            FROM impressions
            WHERE movie_id = :movie_id
            UNION ALL
            SELECT event_time, user_id, movie_id, country, device, 0, 0, 1
            FROM watch_events
            WHERE movie_id = :movie_id AND event_type = 'start'
        )
        SELECT {_PERIODS[period]}       AS period_start,
               {_DIMENSIONS[dimension]} AS slice,
               SUM(e.impression)        AS impressions,
               SUM(e.click)             AS clicks,
               SUM(e.play_start)        AS play_starts,
               COUNT(DISTINCT CASE WHEN e.play_start = 1 THEN e.user_id END) AS viewers
        FROM events AS e
        JOIN movies AS m ON m.movie_id = e.movie_id
        JOIN users  AS u ON u.user_id = e.user_id
        WHERE e.event_time >= m.launch_date
        GROUP BY period_start, slice
        ORDER BY period_start, slice
    """
    return conn.execute(sql, {"movie_id": movie_id}).fetchall()


def weekly_completion(conn: sqlite3.Connection, movie_id: int, as_of: str,
                      days: int = 7, percent: int = 90) -> list[tuple[str, str, int, int, float]]:
    """Return (week_start, device, viewers, completers, completion_rate) rows."""
    params = {"movie_id": _check_movie(conn, movie_id),
              "as_of": _check_day(as_of, "as_of"),
              "percent": _check_int(percent, "percent", 1, 100),
              "days": _check_int(days, "days", 1, _MAX_DAYS)}
    # Every viewer gets the same number of days, and viewers whose days are not over yet are
    # left out. The start row itself always joins, so no viewer drops out of viewer_totals.
    sql = f"""
        WITH {_FIRST_PLAYS},
        viewer_totals AS (
            SELECT f.user_id, f.device, f.first_day,
                   SUM(w.seconds_watched) AS seconds
            FROM first_plays AS f
            JOIN watch_events AS w
              ON w.user_id = f.user_id
             AND w.movie_id = :movie_id
             AND w.event_time >= f.event_time
             AND w.event_time <  date(f.first_day, '+' || :days || ' days')
            WHERE date(f.first_day, '+' || (:days - 1) || ' days') <= :as_of
            GROUP BY f.user_id, f.device, f.first_day
        ),
        flagged AS (
            SELECT {_launch_week('t.first_day')} AS week_start,
                   t.device,
                   CASE WHEN 100 * t.seconds >= :percent * m.runtime_seconds
                        THEN 1 ELSE 0 END AS completed
            FROM viewer_totals AS t
            JOIN movies AS m ON m.movie_id = :movie_id
        )
        SELECT week_start, device, COUNT(*), SUM(completed), 1.0 * SUM(completed) / COUNT(*)
        FROM flagged
        GROUP BY week_start, device
        ORDER BY week_start, device
    """
    return conn.execute(sql, params).fetchall()


def viewer_retention(conn: sqlite3.Connection, movie_id: int,
                     as_of: str) -> list[tuple[str, str, int, float | None, float | None]]:
    """Return (first_day, home_country, viewers, day_1_rate, day_7_rate) rows."""
    params = {"movie_id": _check_movie(conn, movie_id), "as_of": _check_day(as_of, "as_of")}
    # active_days holds one row per user and day, so the two LEFT JOINs cannot multiply rows.
    # COUNT(column) skips NULL, so it counts only the viewers who came back.
    sql = f"""
        WITH {_FIRST_PLAYS},
        active_days AS (
            SELECT DISTINCT e.user_id, date(e.event_time) AS active_day
            FROM watch_events AS e
            JOIN movies AS m ON m.movie_id = :movie_id
            WHERE e.event_type = 'start' AND e.event_time >= m.launch_date
        )
        SELECT f.first_day,
               u.country,
               COUNT(*) AS viewers,
               CASE WHEN date(f.first_day, '+1 day') <= :as_of
                    THEN 1.0 * COUNT(d1.user_id) / COUNT(*) END AS day_1_rate,
               CASE WHEN date(f.first_day, '+7 days') <= :as_of
                    THEN 1.0 * COUNT(d7.user_id) / COUNT(*) END AS day_7_rate
        FROM first_plays AS f
        JOIN users AS u ON u.user_id = f.user_id
        LEFT JOIN active_days AS d1
               ON d1.user_id = f.user_id AND d1.active_day = date(f.first_day, '+1 day')
        LEFT JOIN active_days AS d7
               ON d7.user_id = f.user_id AND d7.active_day = date(f.first_day, '+7 days')
        WHERE f.first_day <= :as_of
        GROUP BY f.first_day, u.country
        ORDER BY f.first_day, u.country
    """
    return conn.execute(sql, params).fetchall()


# ---------------------------------------------------------------- the other listed metrics

def watch_time_percentiles(conn: sqlite3.Connection,
                           movie_id: int) -> list[tuple[str, str, int, int, int]]:
    """Variant 1: Return (week_start, device, viewers, median_seconds, p90_seconds) rows."""
    _check_movie(conn, movie_id)
    # Nearest rank: the p-th percentile of n values sits at place ceil(p * n / 100).
    sql = f"""
        WITH viewer_weeks AS (
            SELECT {_PERIODS['week']} AS week_start, e.device, e.user_id,
                   SUM(e.seconds_watched) AS seconds
            FROM watch_events AS e
            JOIN movies AS m ON m.movie_id = e.movie_id
            WHERE e.movie_id = :movie_id AND e.event_time >= m.launch_date
            GROUP BY week_start, e.device, e.user_id
        ),
        placed AS (
            SELECT week_start, device, seconds,
                   ROW_NUMBER() OVER (PARTITION BY week_start, device ORDER BY seconds) AS place,
                   COUNT(*)     OVER (PARTITION BY week_start, device) AS viewers
            FROM viewer_weeks
        )
        SELECT week_start, device, COUNT(*),
               MAX(CASE WHEN place = (50 * viewers + 99) / 100 THEN seconds END),
               MAX(CASE WHEN place = (90 * viewers + 99) / 100 THEN seconds END)
        FROM placed
        GROUP BY week_start, device
        ORDER BY week_start, device
    """
    return conn.execute(sql, {"movie_id": movie_id}).fetchall()


def subscription_conversion(conn: sqlite3.Connection, movie_id: int, as_of: str,
                            days: int = 7) -> list[tuple[str, str, int, int, float]]:
    """Variant 2: Return (first_seen_day, country, exposed, converted, conversion_rate) rows."""
    params = {"movie_id": _check_movie(conn, movie_id), "as_of": _check_day(as_of, "as_of"),
              "days": _check_int(days, "days", 1, _MAX_DAYS)}
    sql = """
        WITH ranked_views AS (
            SELECT i.user_id, i.country, i.event_time, date(i.event_time) AS seen_day,
                   ROW_NUMBER() OVER (
                       PARTITION BY i.user_id ORDER BY i.event_time, i.impression_id
                   ) AS view_number
            FROM impressions AS i
            JOIN movies AS m ON m.movie_id = i.movie_id
            WHERE i.movie_id = :movie_id AND i.event_time >= m.launch_date
        ),
        exposed AS (
            -- The latest earlier subscription event decides the state. No event means no plan.
            SELECT v.user_id, v.country, v.event_time, v.seen_day
            FROM ranked_views AS v
            WHERE v.view_number = 1
              AND date(v.seen_day, '+' || (:days - 1) || ' days') <= :as_of
              AND COALESCE((SELECT s.event_type
                            FROM subscription_events AS s
                            WHERE s.user_id = v.user_id AND s.event_time < v.event_time
                            ORDER BY s.event_time DESC, s.event_id DESC
                            LIMIT 1), 'cancel') = 'cancel'
        ),
        flagged AS (
            SELECT x.seen_day, x.country,
                   CASE WHEN EXISTS (
                       SELECT 1
                       FROM subscription_events AS s
                       WHERE s.user_id = x.user_id
                         AND s.event_type = 'start'
                         AND s.event_time >= x.event_time
                         AND s.event_time <  date(x.seen_day, '+' || :days || ' days')
                   ) THEN 1 ELSE 0 END AS converted
            FROM exposed AS x
        )
        SELECT seen_day, country, COUNT(*), SUM(converted), 1.0 * SUM(converted) / COUNT(*)
        FROM flagged
        GROUP BY seen_day, country
        ORDER BY seen_day, country
    """
    return conn.execute(sql, params).fetchall()


def weekly_churn(conn: sqlite3.Connection, movie_id: int,
                 as_of: str) -> list[tuple[str, str, int, int, int, float]]:
    """Variant 3: Return (week_start, country, members, upgraded, cancelled, churn_rate) rows."""
    params = {"movie_id": _check_movie(conn, movie_id), "as_of": _check_day(as_of, "as_of")}
    # The first week is the one that ends just before launch. It is the baseline.
    sql = """
        WITH RECURSIVE weeks (week_start) AS (
            SELECT date(launch_date, '-7 days')
            FROM movies
            WHERE movie_id = :movie_id AND date(launch_date, '-1 day') <= :as_of
            UNION ALL
            SELECT date(week_start, '+7 days')
            FROM weeks
            WHERE date(week_start, '+13 days') <= :as_of
        ),
        members AS (
            SELECT w.week_start, u.user_id, u.country
            FROM weeks AS w
            CROSS JOIN users AS u
            WHERE COALESCE((SELECT s.event_type
                            FROM subscription_events AS s
                            WHERE s.user_id = u.user_id AND s.event_time < w.week_start
                            ORDER BY s.event_time DESC, s.event_id DESC
                            LIMIT 1), 'cancel') <> 'cancel'
        ),
        changes AS (
            SELECT p.week_start, p.user_id, p.country,
                   MAX(CASE WHEN s.event_type = 'upgrade' THEN 1 ELSE 0 END) AS upgraded,
                   MAX(CASE WHEN s.event_type = 'cancel'  THEN 1 ELSE 0 END) AS cancelled
            FROM members AS p
            LEFT JOIN subscription_events AS s
                   ON s.user_id = p.user_id
                  AND s.event_time >= p.week_start
                  AND s.event_time <  date(p.week_start, '+7 days')
            GROUP BY p.week_start, p.user_id, p.country
        )
        SELECT week_start, country, COUNT(*), SUM(upgraded), SUM(cancelled),
               1.0 * SUM(cancelled) / COUNT(*)
        FROM changes
        GROUP BY week_start, country
        ORDER BY week_start, country
    """
    return conn.execute(sql, params).fetchall()


def launch_ranking(conn: sqlite3.Connection, as_of: str,
                   days: int = 7) -> list[tuple[str, int, int, int, int]]:
    """Variant 4: Return (country, place, movie_id, viewers, watch_seconds) rows."""
    params = {"as_of": _check_day(as_of, "as_of"),
              "days": _check_int(days, "days", 1, _MAX_DAYS)}
    # Each movie is measured over its own first days, so an old title gains nothing from age.
    sql = """
        WITH openings AS (
            SELECT e.country, e.movie_id,
                   COUNT(DISTINCT CASE WHEN e.event_type = 'start' THEN e.user_id END) AS viewers,
                   SUM(e.seconds_watched) AS watch_seconds
            FROM watch_events AS e
            JOIN movies AS m ON m.movie_id = e.movie_id
            WHERE e.event_time >= m.launch_date
              AND e.event_time <  date(m.launch_date, '+' || :days || ' days')
              AND date(m.launch_date, '+' || (:days - 1) || ' days') <= :as_of
            GROUP BY e.country, e.movie_id
        )
        SELECT country,
               RANK() OVER (PARTITION BY country ORDER BY viewers DESC) AS place,
               movie_id, viewers, watch_seconds
        FROM openings
        WHERE viewers > 0
        ORDER BY country, place, movie_id
    """
    return conn.execute(sql, params).fetchall()


# ---------------------------------------------------------------- one pipeline step

def rebuild_user_day(conn: sqlite3.Connection, day: str) -> int:
    """Variant 5: Return the number of user_day_watch rows that now exist for the given day."""
    params = {"day": _check_day(day, "day")}
    # Delete and insert run in one transaction, so a second run or a late event is safe.
    # The explicit BEGIN covers a connection in autocommit mode, where "with conn" starts none.
    # The range on the bare column lets a warehouse read one date partition.
    with conn:
        if not conn.in_transaction:
            conn.execute("BEGIN")
        conn.execute("DELETE FROM user_day_watch WHERE watch_date = :day", params)
        written = conn.execute("""
            INSERT INTO user_day_watch
            SELECT :day, movie_id, user_id, country, device,
                   SUM(CASE WHEN event_type = 'start' THEN 1 ELSE 0 END),
                   SUM(seconds_watched)
            FROM watch_events
            WHERE event_time >= :day AND event_time < date(:day, '+1 day')
            GROUP BY movie_id, user_id, country, device
        """, params)
    return written.rowcount
