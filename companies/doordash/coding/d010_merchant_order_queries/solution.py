"""Merchant, menu, order and dasher queries, written in SQL and run through sqlite3."""
from __future__ import annotations

import sqlite3
import datetime as dt

# The source names the tables but not their columns, so these columns are our own. Money is in integer cents.
# Every timestamp is UTC text in the form YYYY-MM-DD HH:MM:SS, which sorts by time.
SCHEMA = """
CREATE TABLE merchants (
    merchant_id INTEGER PRIMARY KEY,
    name        TEXT NOT NULL,
    city        TEXT NOT NULL,
    active      INTEGER NOT NULL CHECK (active IN (0, 1))
);
CREATE TABLE menu_items (
    item_id       INTEGER PRIMARY KEY,
    merchant_id   INTEGER NOT NULL REFERENCES merchants (merchant_id),
    name          TEXT NOT NULL,
    is_vegetarian INTEGER NOT NULL CHECK (is_vegetarian IN (0, 1))
);
CREATE TABLE dashers (
    dasher_id INTEGER PRIMARY KEY,
    name      TEXT NOT NULL
);
CREATE TABLE orders (
    order_id     INTEGER PRIMARY KEY,
    merchant_id  INTEGER NOT NULL REFERENCES merchants (merchant_id),
    dasher_id    INTEGER REFERENCES dashers (dasher_id),
    status       TEXT NOT NULL CHECK (status IN ('placed', 'delivered', 'cancelled')),
    delivered_at TEXT CHECK (delivered_at IS datetime(delivered_at, '+0 seconds')),
    CHECK ((status = 'delivered') = (delivered_at IS NOT NULL))
);
CREATE TABLE order_items (
    order_id         INTEGER NOT NULL REFERENCES orders (order_id),
    item_id          INTEGER NOT NULL REFERENCES menu_items (item_id),
    quantity         INTEGER NOT NULL CHECK (quantity > 0),
    unit_price_cents INTEGER NOT NULL CHECK (unit_price_cents >= 0),
    PRIMARY KEY (order_id, item_id)
);
"""


# One row per delivered order. The LEFT JOIN keeps an order that has no lines, with total 0.
_ORDER_TOTALS = """
    order_totals AS (
        SELECT o.order_id,
               o.merchant_id,
               COALESCE(SUM(oi.quantity * oi.unit_price_cents), 0) AS total_cents
        FROM orders AS o
        LEFT JOIN order_items AS oi ON oi.order_id = o.order_id
        WHERE o.status = 'delivered'
        GROUP BY o.order_id, o.merchant_id
    )
"""

# One row per merchant that has at least one delivered order.
_MERCHANT_REVENUE = _ORDER_TOTALS + """,
    merchant_revenue AS (
        SELECT m.merchant_id, m.name, m.city, SUM(t.total_cents) AS revenue_cents
        FROM order_totals AS t
        JOIN merchants AS m ON m.merchant_id = t.merchant_id
        GROUP BY m.merchant_id, m.name, m.city
    )
"""


_SQLITE_MAX_INT = 2 ** 63 - 1


def _check_positive_int(value: int, label: str) -> int:
    """Return value, cut to the largest integer that sqlite3 can bind."""
    # bool is a subclass of int in Python, so True would otherwise pass as 1.
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{label} must be a positive integer")
    # No total, row count or day span gets this large, so the cut changes no answer.
    return min(value, _SQLITE_MAX_INT)


def _check_text_time(value: str, pattern: str, label: str) -> dt.datetime:
    """Parse value and insist on the zero-padded form, because SQL compares it as text."""
    try:
        parsed = dt.datetime.strptime(value, pattern)
    except (TypeError, ValueError):
        raise ValueError(f"{label} does not match {pattern}") from None
    # On Linux, strftime does not pad a year below 1000, so the year is written out here.
    if parsed.strftime(pattern.replace("%Y", f"{parsed.year:04d}")) != value:
        raise ValueError(f"{label} does not match {pattern}")
    return parsed


def _check_edges(medium_from: int, large_from: int) -> dict[str, int]:
    """Return the two edges as query parameters."""
    edges = {"medium_from": _check_positive_int(medium_from, "medium_from"),
             "large_from": _check_positive_int(large_from, "large_from")}
    if medium_from >= large_from:
        raise ValueError("medium_from must be below large_from")
    return edges


def order_sizes(conn: sqlite3.Connection, medium_from: int = 1500,
                large_from: int = 3500) -> list[tuple[int, int, str]]:
    """Return (order_id, total_cents, size) for each delivered order, by order_id."""
    edges = _check_edges(medium_from, large_from)
    sql = f"""
        WITH {_ORDER_TOTALS}
        SELECT order_id,
               total_cents,
               CASE WHEN total_cents < :medium_from THEN 'small'
                    WHEN total_cents < :large_from  THEN 'medium'
                    ELSE 'large'
               END AS size
        FROM order_totals
        ORDER BY order_id
    """
    return conn.execute(sql, edges).fetchall()


def top_merchants(conn: sqlite3.Connection, limit: int = 5) -> list[tuple[int, str, int]]:
    """Return (merchant_id, name, revenue_cents) for the best merchants, highest revenue first."""
    limit = _check_positive_int(limit, "limit")
    sql = f"""
        WITH {_MERCHANT_REVENUE}
        SELECT merchant_id, name, revenue_cents
        FROM merchant_revenue
        ORDER BY revenue_cents DESC, merchant_id
        LIMIT :limit
    """
    return conn.execute(sql, {"limit": limit}).fetchall()


def _menu_share(conn: sqlite3.Connection, pick: str) -> float | None:
    """Return the percentage of active merchants whose menu flag, combined by pick, is 1."""
    # The LEFT JOIN keeps an active merchant with no menu, and COALESCE counts it as 0.
    # NULLIF turns a zero denominator into NULL, so no active merchant gives None.
    sql = f"""
        WITH merchant_menu AS (
            SELECT merchant_id, {pick}(is_vegetarian) AS flag
            FROM menu_items
            GROUP BY merchant_id
        )
        SELECT 100.0 * SUM(COALESCE(mm.flag, 0)) / NULLIF(COUNT(*), 0)
        FROM merchants AS m
        LEFT JOIN merchant_menu AS mm ON mm.merchant_id = m.merchant_id
        WHERE m.active = 1
    """
    return conn.execute(sql).fetchone()[0]


def vegetarian_merchant_percentage(conn: sqlite3.Connection) -> float | None:
    """Return the percentage of active merchants that have a menu with only vegetarian items."""
    # MIN of a 0/1 flag is 1 only when every row holds 1.
    return _menu_share(conn, "MIN")


def dasher_delivery_counts(conn: sqlite3.Connection, start: str,
                           end: str) -> list[tuple[int, str, int]]:
    """Return (dasher_id, name, deliveries) for every dasher, by dasher_id."""
    pattern = "%Y-%m-%d %H:%M:%S"
    if _check_text_time(start, pattern, "start") >= _check_text_time(end, pattern, "end"):
        raise ValueError("start must be before end")
    # Filter and count first, then attach the dashers, so that idle dashers survive with 0.
    sql = """
        WITH counts AS (
            SELECT dasher_id, COUNT(*) AS deliveries
            FROM orders
            WHERE delivered_at >= :start AND delivered_at < :end
            GROUP BY dasher_id
        )
        SELECT d.dasher_id, d.name, COALESCE(c.deliveries, 0)
        FROM dashers AS d
        LEFT JOIN counts AS c ON c.dasher_id = d.dasher_id
        ORDER BY d.dasher_id
    """
    return conn.execute(sql, {"start": start, "end": end}).fetchall()


def order_size_counts(conn: sqlite3.Connection, medium_from: int = 1500,
                      large_from: int = 3500) -> list[tuple[str, int]]:
    """Variant 1: Return (size, orders) for small, medium and large, including sizes with 0."""
    edges = _check_edges(medium_from, large_from)
    sql = f"""
        WITH {_ORDER_TOTALS},
        sizes (position, size, low, high) AS (
            VALUES (1, 'small', 0, :medium_from),
                   (2, 'medium', :medium_from, :large_from),
                   (3, 'large', :large_from, NULL)
        )
        SELECT s.size, COUNT(t.order_id)
        FROM sizes AS s
        LEFT JOIN order_totals AS t
               ON t.total_cents >= s.low AND (s.high IS NULL OR t.total_cents < s.high)
        GROUP BY s.position, s.size
        ORDER BY s.position
    """
    return conn.execute(sql, edges).fetchall()


def equal_order_groups(conn: sqlite3.Connection, groups: int) -> list[tuple[int, int, int]]:
    """Variant 2: Return (order_id, total_cents, group) with group 1 holding the lowest totals."""
    groups = _check_positive_int(groups, "groups")
    sql = f"""
        WITH {_ORDER_TOTALS}
        SELECT order_id,
               total_cents,
               NTILE(:groups) OVER (ORDER BY total_cents, order_id) AS group_number
        FROM order_totals
        ORDER BY total_cents, order_id
    """
    return conn.execute(sql, {"groups": groups}).fetchall()


def top_merchants_with_ties(conn: sqlite3.Connection,
                            limit: int = 5) -> list[tuple[int, str, int, int]]:
    """Variant 3: Return (merchant_id, name, revenue_cents, place) and keep every tie at the cut."""
    limit = _check_positive_int(limit, "limit")
    sql = f"""
        WITH {_MERCHANT_REVENUE},
        ranked AS (
            SELECT merchant_id, name, revenue_cents,
                   RANK() OVER (ORDER BY revenue_cents DESC) AS place
            FROM merchant_revenue
        )
        SELECT merchant_id, name, revenue_cents, place
        FROM ranked
        WHERE place <= :limit
        ORDER BY place, merchant_id
    """
    return conn.execute(sql, {"limit": limit}).fetchall()


def top_merchants_per_city(conn: sqlite3.Connection,
                           limit: int = 5) -> list[tuple[str, int, int, int]]:
    """Variant 4: Return (city, place, merchant_id, revenue_cents) for the best in each city."""
    limit = _check_positive_int(limit, "limit")
    sql = f"""
        WITH {_MERCHANT_REVENUE},
        ranked AS (
            SELECT city, merchant_id, revenue_cents,
                   ROW_NUMBER() OVER (
                       PARTITION BY city ORDER BY revenue_cents DESC, merchant_id
                   ) AS place
            FROM merchant_revenue
        )
        SELECT city, place, merchant_id, revenue_cents
        FROM ranked
        WHERE place <= :limit
        ORDER BY city, place
    """
    return conn.execute(sql, {"limit": limit}).fetchall()


def vegetarian_option_percentage(conn: sqlite3.Connection) -> float | None:
    """Variant 5: Return the percentage of active merchants that have a vegetarian item."""
    return _menu_share(conn, "MAX")


def rolling_deliveries(conn: sqlite3.Connection,
                       days: int = 7) -> list[tuple[int, str, int]]:
    """Variant 6: Return (dasher_id, day, deliveries) where deliveries covers the last days days."""
    days = _check_positive_int(days, "days")
    # day_number counts calendar days, so RANGE measures days. ROWS would count table rows
    # and would reach too far back whenever a dasher skipped a day.
    sql = """
        WITH daily AS (
            SELECT dasher_id,
                   date(delivered_at) AS day,
                   CAST(strftime('%s', date(delivered_at)) AS INTEGER) / 86400 AS day_number,
                   COUNT(*) AS deliveries
            FROM orders
            WHERE status = 'delivered' AND dasher_id IS NOT NULL
            GROUP BY dasher_id, date(delivered_at)
        )
        SELECT dasher_id,
               day,
               SUM(deliveries) OVER (
                   PARTITION BY dasher_id
                   ORDER BY day_number
                   RANGE BETWEEN :reach PRECEDING AND CURRENT ROW
               ) AS recent
        FROM daily
        ORDER BY dasher_id, day
    """
    return conn.execute(sql, {"reach": days - 1}).fetchall()


def deliveries_on_day(conn: sqlite3.Connection, day: str) -> int:
    """Variant 7: Return the number of orders delivered on the calendar day YYYY-MM-DD."""
    _check_text_time(day, "%Y-%m-%d", "day")
    # The bare column on the left lets an index on delivered_at answer the query.
    # 24:00:00 is the end of the day, and every stored time of that day sorts below it.
    sql = """
        SELECT COUNT(*)
        FROM orders
        WHERE delivered_at >= :day || ' 00:00:00'
          AND delivered_at <  :day || ' 24:00:00'
    """
    return conn.execute(sql, {"day": day}).fetchone()[0]


def add_indexes(conn: sqlite3.Connection) -> None:
    """Variant 7: Return nothing after preparing the database for deliveries_on_day."""
    # dasher_id comes second so that dasher_delivery_counts can read the index alone.
    conn.execute("CREATE INDEX IF NOT EXISTS orders_by_delivery "
                 "ON orders (delivered_at, dasher_id)")


def merchant_sizes(conn: sqlite3.Connection, medium_from: int = 10,
                   large_from: int = 100) -> list[tuple[int, int, str]]:
    """Variant 8: Return (merchant_id, delivered_orders, size) for every merchant, by merchant_id."""
    edges = _check_edges(medium_from, large_from)
    # The status test sits in ON, so a merchant with no delivered order stays with 0.
    sql = """
        WITH counts AS (
            SELECT m.merchant_id, COUNT(o.order_id) AS delivered_orders
            FROM merchants AS m
            LEFT JOIN orders AS o
                   ON o.merchant_id = m.merchant_id AND o.status = 'delivered'
            GROUP BY m.merchant_id
        )
        SELECT merchant_id,
               delivered_orders,
               CASE WHEN delivered_orders < :medium_from THEN 'small'
                    WHEN delivered_orders < :large_from  THEN 'medium'
                    ELSE 'large'
               END AS size
        FROM counts
        ORDER BY merchant_id
    """
    return conn.execute(sql, edges).fetchall()


def top_merchants_by_orders(conn: sqlite3.Connection,
                            limit: int = 5) -> list[tuple[int, str, int]]:
    """Variant 9: Return (merchant_id, name, delivered_orders) for the busiest merchants, busiest first."""
    limit = _check_positive_int(limit, "limit")
    sql = """
        SELECT m.merchant_id, m.name, COUNT(*) AS delivered_orders
        FROM orders AS o
        JOIN merchants AS m ON m.merchant_id = o.merchant_id
        WHERE o.status = 'delivered'
        GROUP BY m.merchant_id, m.name
        ORDER BY delivered_orders DESC, m.merchant_id
        LIMIT :limit
    """
    return conn.execute(sql, {"limit": limit}).fetchall()


def top_dashers_by_completion(conn: sqlite3.Connection,
                              limit: int = 5) -> list[tuple[int, str, int, int, float]]:
    """Variant 10: Return (dasher_id, name, delivered, finished, percent) for the best completion rates."""
    limit = _check_positive_int(limit, "limit")
    # A placed order is still open, so it is in neither number. A comparison is 0 or 1 in SQLite.
    sql = """
        SELECT d.dasher_id,
               d.name,
               SUM(o.status = 'delivered') AS delivered,
               COUNT(*) AS finished,
               100.0 * SUM(o.status = 'delivered') / COUNT(*) AS percent
        FROM orders AS o
        JOIN dashers AS d ON d.dasher_id = o.dasher_id
        WHERE o.status IN ('delivered', 'cancelled')
        GROUP BY d.dasher_id, d.name
        ORDER BY percent DESC, d.dasher_id
        LIMIT :limit
    """
    return conn.execute(sql, {"limit": limit}).fetchall()


def top_revenue_levels(conn: sqlite3.Connection,
                       limit: int = 5) -> list[tuple[int, str, int, int]]:
    """Variant 11: Return (merchant_id, name, revenue_cents, level) for the limit highest revenue values."""
    limit = _check_positive_int(limit, "limit")
    # DENSE_RANK numbers the distinct values 1, 2, 3 with no gaps after a tie.
    sql = f"""
        WITH {_MERCHANT_REVENUE},
        ranked AS (
            SELECT merchant_id, name, revenue_cents,
                   DENSE_RANK() OVER (ORDER BY revenue_cents DESC) AS level
            FROM merchant_revenue
        )
        SELECT merchant_id, name, revenue_cents, level
        FROM ranked
        WHERE level <= :limit
        ORDER BY level, merchant_id
    """
    return conn.execute(sql, {"limit": limit}).fetchall()
