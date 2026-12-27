"""Share of highly active users per country, run through sqlite3."""

import re
import sqlite3
from datetime import datetime
from typing import Iterable, List, Optional, Sequence, Tuple

SCHEMA = """
CREATE TABLE impressions (
    impression_id INTEGER,
    user_id       TEXT,
    pin_id        TEXT,
    surface       TEXT,
    impression_ts TEXT,
    country_code  TEXT
)
"""

# Returns (country_code, active_users, highly_active_users, highly_active_pct)
# for the 7 calendar days that end on :today.
QUERY = """
WITH windowed AS (
    SELECT country_code, user_id, surface, date(impression_ts) AS day
    FROM impressions
    -- A half-open range on the raw column keeps all of today and can use an index.
    WHERE impression_ts >= date(:today, '-6 days')
      AND impression_ts <  date(:today, '+1 day')
      AND country_code IS NOT NULL
      AND user_id IS NOT NULL
),
per_day AS (
    -- One row per user, country and date.
    SELECT country_code, user_id, day, COUNT(DISTINCT surface) AS surfaces
    FROM windowed
    GROUP BY country_code, user_id, day
),
per_user AS (
    -- One row per user and country.
    SELECT country_code,
           COUNT(*) AS active_days,
           MAX(surfaces) AS best_day_surfaces
    FROM per_day
    GROUP BY country_code, user_id
)
SELECT country_code,
       COUNT(*) AS active_users,
       SUM(CASE WHEN active_days >= 4 AND best_day_surfaces >= 3
                THEN 1 ELSE 0 END) AS highly_active_users,
       -- Integer division gives the number of hundredths of a percent, with
       -- halves rounded up. ROUND on a float can round 0.075 down to 0.07.
       (20000 * SUM(CASE WHEN active_days >= 4 AND best_day_surfaces >= 3
                         THEN 1 ELSE 0 END) + COUNT(*)) / (2 * COUNT(*)) / 100.0
           AS highly_active_pct
FROM per_user
GROUP BY country_code
ORDER BY highly_active_pct DESC, country_code ASC
"""

Row = Tuple[object, Optional[str], object, Optional[str], Optional[str], Optional[str]]
Report = List[Tuple[str, int, int, float]]

_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_TIMESTAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}")


def _check(value: object, pattern: "re.Pattern[str]", layout: str) -> None:
    """Raise ValueError unless value is a real date or time in the layout."""
    if not isinstance(value, str) or not pattern.fullmatch(value):
        raise ValueError(f"bad date or timestamp: {value!r}")
    datetime.strptime(value, layout)  # rejects values such as 2026-02-30


def highly_active_report(rows: Iterable[Sequence[object]], today: str) -> Report:
    """Return the per-country report for the 7 days that end on today.

    Each row is (impression_id, user_id, pin_id, surface, impression_ts,
    country_code). The result holds (country_code, active_users,
    highly_active_users, highly_active_pct) tuples in the required order.
    """
    _check(today, _DATE, "%Y-%m-%d")
    if today == "9999-12-31":
        # date(today, '+1 day') is NULL here, which would silently drop every row.
        raise ValueError("today must have a following day")
    data = [tuple(row) for row in rows]
    for row in data:
        if len(row) != 6:
            raise ValueError(f"a row needs 6 fields: {row!r}")
        if row[4] is not None:
            _check(row[4], _TIMESTAMP, "%Y-%m-%d %H:%M:%S")

    connection = sqlite3.connect(":memory:")
    try:
        connection.execute(SCHEMA)
        connection.executemany("INSERT INTO impressions VALUES (?, ?, ?, ?, ?, ?)", data)
        return connection.execute(QUERY, {"today": today}).fetchall()
    finally:
        connection.close()
