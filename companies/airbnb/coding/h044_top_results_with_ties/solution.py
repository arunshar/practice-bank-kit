"""Top listings by booked nights, with an explicit tie rule, in SQL through sqlite3."""

from __future__ import annotations

import sqlite3

# The source gives no schema, so these two tables are our own.
SCHEMA = """
CREATE TABLE listings (
    listing_id INTEGER PRIMARY KEY,
    name       TEXT NOT NULL,
    city       TEXT NOT NULL
);
CREATE TABLE bookings (
    booking_id INTEGER PRIMARY KEY,
    listing_id INTEGER NOT NULL REFERENCES listings (listing_id),
    nights     INTEGER NOT NULL CHECK (nights > 0),
    status     TEXT NOT NULL CHECK (status IN ('completed', 'cancelled'))
);
"""

# One row per listing that has at least one completed booking.
_TOTALS = """
    totals AS (
        SELECT l.listing_id, l.name, l.city, SUM(b.nights) AS nights
        FROM bookings AS b
        JOIN listings AS l ON l.listing_id = b.listing_id
        WHERE b.status = 'completed'
        GROUP BY l.listing_id, l.name, l.city
    )
"""

# The tie rule decides the ranking function. Only ROW_NUMBER needs the listing_id
# tie-breaker. Adding it to RANK or DENSE_RANK would make every row distinct.
_WINDOW_PLACE = {
    "exact": "ROW_NUMBER() OVER ({partition} ORDER BY nights DESC, listing_id)",
    "with_ties": "RANK() OVER ({partition} ORDER BY nights DESC)",
    "distinct_values": "DENSE_RANK() OVER ({partition} ORDER BY nights DESC)",
}

# The same three places, written as counts over the rows h that come before row t.
_COUNTED_PLACE = {
    "exact": """SELECT COUNT(*) FROM totals AS h
                WHERE h.nights > t.nights
                   OR (h.nights = t.nights AND h.listing_id < t.listing_id)""",
    "with_ties": "SELECT COUNT(*) FROM totals AS h WHERE h.nights > t.nights",
    "distinct_values": "SELECT COUNT(DISTINCT h.nights) FROM totals AS h WHERE h.nights > t.nights",
}

_SQLITE_MAX_INT = 2**63 - 1


def _check_count(value: int, label: str) -> int:
    """Return value, cut to the largest integer that sqlite3 can bind."""
    # bool is a subclass of int, so True would otherwise pass as 1.
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{label} must be an integer of at least 1, got {value!r}")
    return min(value, _SQLITE_MAX_INT)  # no table holds this many rows


def _check_rule(ties: str) -> str:
    """Return ties when it is a known rule. Only known text ever reaches the SQL string."""
    if not isinstance(ties, str) or ties not in _WINDOW_PLACE:
        raise ValueError(f"ties must be one of {sorted(_WINDOW_PLACE)}, got {ties!r}")
    return ties


def top_listings(
    conn: sqlite3.Connection, limit: int, ties: str = "with_ties"
) -> list[tuple[int, int, str, int]]:
    """Return (place, listing_id, name, nights) for the listings whose place is at most limit."""
    limit = _check_count(limit, "limit")
    place = _WINDOW_PLACE[_check_rule(ties)].format(partition="")
    # The filter needs an outer query, because WHERE runs before window functions.
    sql = f"""
        WITH {_TOTALS},
        ranked AS (
            SELECT {place} AS place, listing_id, name, nights
            FROM totals
        )
        SELECT place, listing_id, name, nights
        FROM ranked
        WHERE place <= :limit
        ORDER BY place, listing_id
    """
    return conn.execute(sql, {"limit": limit}).fetchall()


def compare_places(conn: sqlite3.Connection) -> list[tuple[int, int, int, int, int]]:
    """Variant 1: Return (listing_id, nights, exact, with_ties, distinct_values) for each listing."""
    columns = ", ".join(
        f"{expression.format(partition='')} AS {rule}"
        for rule, expression in _WINDOW_PLACE.items()
    )
    sql = f"""
        WITH {_TOTALS}
        SELECT listing_id, nights, {columns}
        FROM totals
        ORDER BY nights DESC, listing_id
    """
    return conn.execute(sql).fetchall()


def top_listings_per_city(
    conn: sqlite3.Connection, limit: int, ties: str = "with_ties"
) -> list[tuple[str, int, int, int]]:
    """Variant 2: Return (city, place, listing_id, nights) for the top places inside each city."""
    limit = _check_count(limit, "limit")
    place = _WINDOW_PLACE[_check_rule(ties)].format(partition="PARTITION BY city")
    sql = f"""
        WITH {_TOTALS},
        ranked AS (
            SELECT city, {place} AS place, listing_id, nights
            FROM totals
        )
        SELECT city, place, listing_id, nights
        FROM ranked
        WHERE place <= :limit
        ORDER BY city, place, listing_id
    """
    return conn.execute(sql, {"limit": limit}).fetchall()


def nth_highest_total(conn: sqlite3.Connection, n: int) -> int | None:
    """Variant 3: Return the n-th highest distinct number of nights, or None."""
    n = _check_count(n, "n")
    sql = f"""
        WITH {_TOTALS}
        SELECT DISTINCT nights
        FROM totals
        ORDER BY nights DESC
        LIMIT 1 OFFSET :skipped
    """
    row = conn.execute(sql, {"skipped": n - 1}).fetchone()
    return None if row is None else row[0]


def top_listings_basic_sql(
    conn: sqlite3.Connection, limit: int, ties: str = "with_ties"
) -> list[tuple[int, int, str, int]]:
    """Variant 4: Return the same rows as top_listings."""
    limit = _check_count(limit, "limit")
    rows_before = _COUNTED_PLACE[_check_rule(ties)]
    sql = f"""
        WITH {_TOTALS},
        ranked AS (
            SELECT 1 + ({rows_before}) AS place, t.listing_id, t.name, t.nights
            FROM totals AS t
        )
        SELECT place, listing_id, name, nights
        FROM ranked
        WHERE place <= :limit
        ORDER BY place, listing_id
    """
    return conn.execute(sql, {"limit": limit}).fetchall()


def cutoff_splits_tie(conn: sqlite3.Connection, limit: int) -> bool:
    """Variant 5: Return True when the "exact" rule drops a listing that ties with one it keeps."""
    limit = _check_count(limit, "limit")
    # The cut splits a tie when the last kept row and the first dropped row are equal.
    sql = f"""
        WITH {_TOTALS},
        edge AS (
            SELECT nights
            FROM totals
            ORDER BY nights DESC, listing_id
            LIMIT 2 OFFSET :before_edge
        )
        SELECT COUNT(*) = 2 AND MIN(nights) = MAX(nights) FROM edge
    """
    return bool(conn.execute(sql, {"before_edge": limit - 1}).fetchone()[0])
