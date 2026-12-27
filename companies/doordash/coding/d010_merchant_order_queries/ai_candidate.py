"""SQL queries for merchants, menus, orders and dashers, run through sqlite3.

Every public function takes an open connection, validates its arguments, runs one SQL
statement and returns plain tuples. Shared common table expressions hold the order totals
and the merchant revenue, so that each metric is defined in one place.
"""
from __future__ import annotations

import datetime as dt
import sqlite3

# Money is in integer cents.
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

_TIMESTAMP = "%Y-%m-%d %H:%M:%S"
_DAY = "%Y-%m-%d"
_MAX_INT = 2 ** 63 - 1

# One row per delivered order, including orders without lines.
_ORDER_TOTALS = """
    order_totals AS (
        SELECT o.order_id,
               o.merchant_id,
               COALESCE(SUM(oi.quantity * oi.unit_price_cents), 0) AS total_cents
        FROM orders AS o
        LEFT JOIN order_items AS oi ON oi.order_id = o.order_id
        WHERE o.status = 'delivered'
        GROUP BY o.order_id
    )
"""

# Revenue from delivered orders for each merchant.
_MERCHANT_REVENUE = _ORDER_TOTALS + """,
    merchant_revenue AS (
        SELECT m.merchant_id, m.name, m.city, SUM(t.total_cents) AS revenue_cents
        FROM merchants AS m
        JOIN order_totals AS t ON t.merchant_id = m.merchant_id
        GROUP BY m.name, m.city
    )
"""

_SIZE_LABEL = """
    CASE WHEN total_cents < :medium_from THEN 'small'
         WHEN total_cents < :large_from THEN 'medium'
         ELSE 'large'
    END
"""


def _positive_int(value: int, label: str) -> int:
    """Validate a positive integer and cap it at the largest value SQLite can bind."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{label} must be a positive integer")
    return min(value, _MAX_INT)


def _parse_time(value: str, pattern: str, label: str) -> dt.datetime:
    """Parse a zero-padded time string or raise ValueError."""
    try:
        parsed = dt.datetime.strptime(value, pattern)
    except (TypeError, ValueError):
        raise ValueError(f"{label} must match {pattern}") from None
    # On Linux, strftime does not pad a year below 1000, so the year is written out here.
    if parsed.strftime(pattern.replace("%Y", f"{parsed.year:04d}")) != value:
        raise ValueError(f"{label} must match {pattern}")
    return parsed


def _size_edges(medium_from: int, large_from: int) -> dict[str, int]:
    """Validate the two size edges and return them as query parameters."""
    edges = {"medium_from": _positive_int(medium_from, "medium_from"),
             "large_from": _positive_int(large_from, "large_from")}
    if medium_from >= large_from:
        raise ValueError("medium_from must be below large_from")
    return edges


def order_sizes(conn: sqlite3.Connection, medium_from: int = 1500,
                large_from: int = 3500) -> list[tuple[int, int, str]]:
    """Return (order_id, total_cents, size) for each delivered order, by order_id."""
    sql = f"""
        WITH {_ORDER_TOTALS}
        SELECT order_id, total_cents, {_SIZE_LABEL} AS size
        FROM order_totals
        ORDER BY order_id
    """
    return conn.execute(sql, _size_edges(medium_from, large_from)).fetchall()


def top_merchants(conn: sqlite3.Connection, limit: int = 5) -> list[tuple[int, str, int]]:
    """Return (merchant_id, name, revenue_cents), highest revenue first."""
    sql = f"""
        WITH {_MERCHANT_REVENUE}
        SELECT merchant_id, name, revenue_cents
        FROM merchant_revenue
        ORDER BY revenue_cents DESC, merchant_id
        LIMIT :limit
    """
    return conn.execute(sql, {"limit": _positive_int(limit, "limit")}).fetchall()


def _active_share(conn: sqlite3.Connection, combine: str) -> float | None:
    """Return the share of active merchants whose combined menu flag is set, in percent."""
    sql = f"""
        WITH menus AS (
            SELECT merchant_id, {combine}(is_vegetarian) AS flag
            FROM menu_items
            GROUP BY merchant_id
        )
        SELECT 100.0 * COUNT(CASE WHEN menus.flag = 1 THEN 1 END) / NULLIF(COUNT(*), 0)
        FROM merchants
        LEFT JOIN menus USING (merchant_id)
        WHERE merchants.active = 1
    """
    return conn.execute(sql).fetchone()[0]


def vegetarian_merchant_percentage(conn: sqlite3.Connection) -> float | None:
    """Return the percentage of active merchants whose menu is entirely vegetarian."""
    return _active_share(conn, "MIN")


def dasher_delivery_counts(conn: sqlite3.Connection, start: str,
                           end: str) -> list[tuple[int, str, int]]:
    """Return (dasher_id, name, deliveries) for every dasher, by dasher_id."""
    if _parse_time(start, _TIMESTAMP, "start") >= _parse_time(end, _TIMESTAMP, "end"):
        raise ValueError("start must be before end")
    sql = """
        SELECT d.dasher_id, d.name, COUNT(o.order_id) AS deliveries
        FROM dashers AS d
        LEFT JOIN orders AS o
               ON o.dasher_id = d.dasher_id
              AND o.status = 'delivered'
              AND o.delivered_at BETWEEN :start AND :end
        GROUP BY d.dasher_id, d.name
        ORDER BY d.dasher_id
    """
    return conn.execute(sql, {"start": start, "end": end}).fetchall()


def order_size_counts(conn: sqlite3.Connection, medium_from: int = 1500,
                      large_from: int = 3500) -> list[tuple[str, int]]:
    """Return (size, orders) for small, medium and large, including sizes with 0."""
    sql = f"""
        WITH {_ORDER_TOTALS},
        labelled AS (
            SELECT order_id, {_SIZE_LABEL} AS size
            FROM order_totals
        ),
        sizes (position, size) AS (
            VALUES (1, 'small'), (2, 'medium'), (3, 'large')
        )
        SELECT s.size, COUNT(l.order_id) AS orders
        FROM sizes AS s
        LEFT JOIN labelled AS l ON l.size = s.size
        GROUP BY s.position, s.size
        ORDER BY s.position
    """
    return conn.execute(sql, _size_edges(medium_from, large_from)).fetchall()


def equal_order_groups(conn: sqlite3.Connection, groups: int) -> list[tuple[int, int, int]]:
    """Return (order_id, total_cents, group), with the lowest totals in group 1."""
    sql = f"""
        WITH {_ORDER_TOTALS}
        SELECT order_id,
               total_cents,
               NTILE(:groups) OVER (ORDER BY total_cents, order_id) AS group_number
        FROM order_totals
        ORDER BY total_cents, order_id
    """
    return conn.execute(sql, {"groups": _positive_int(groups, "groups")}).fetchall()


def top_merchants_with_ties(conn: sqlite3.Connection,
                            limit: int = 5) -> list[tuple[int, str, int, int]]:
    """Return (merchant_id, name, revenue_cents, place), keeping every tie at the cut."""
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
    return conn.execute(sql, {"limit": _positive_int(limit, "limit")}).fetchall()


def top_merchants_per_city(conn: sqlite3.Connection,
                           limit: int = 5) -> list[tuple[str, int, int, int]]:
    """Return (city, place, merchant_id, revenue_cents) for the best merchants in each city."""
    sql = f"""
        WITH {_MERCHANT_REVENUE},
        ranked AS (
            SELECT city, merchant_id, revenue_cents,
                   ROW_NUMBER() OVER (
                       PARTITION BY city
                       ORDER BY revenue_cents DESC, merchant_id
                   ) AS place
            FROM merchant_revenue
        )
        SELECT city, place, merchant_id, revenue_cents
        FROM ranked
        WHERE place <= :limit
        ORDER BY city, place
    """
    return conn.execute(sql, {"limit": _positive_int(limit, "limit")}).fetchall()


def vegetarian_option_percentage(conn: sqlite3.Connection) -> float | None:
    """Return the percentage of active merchants that offer a vegetarian item."""
    return _active_share(conn, "MAX")


def rolling_deliveries(conn: sqlite3.Connection,
                       days: int = 7) -> list[tuple[int, str, int]]:
    """Return (dasher_id, day, deliveries), totalled over the last `days` days."""
    sql = """
        WITH daily AS (
            SELECT dasher_id, date(delivered_at) AS day, COUNT(*) AS deliveries
            FROM orders
            WHERE status = 'delivered' AND dasher_id IS NOT NULL
            GROUP BY dasher_id, date(delivered_at)
        )
        SELECT dasher_id,
               day,
               SUM(deliveries) OVER (
                   PARTITION BY dasher_id
                   ORDER BY day
                   ROWS BETWEEN :reach PRECEDING AND CURRENT ROW
               ) AS recent
        FROM daily
        ORDER BY dasher_id, day
    """
    return conn.execute(sql, {"reach": _positive_int(days, "days") - 1}).fetchall()


def deliveries_on_day(conn: sqlite3.Connection, day: str) -> int:
    """Return the number of orders delivered on the calendar day YYYY-MM-DD."""
    _parse_time(day, _DAY, "day")
    sql = """
        SELECT COUNT(*)
        FROM orders
        WHERE delivered_at >= :day || ' 00:00:00'
          AND delivered_at < :day || ' 24:00:00'
    """
    return conn.execute(sql, {"day": day}).fetchone()[0]


def add_indexes(conn: sqlite3.Connection) -> None:
    """Create the index that serves lookups by delivery time."""
    conn.execute("CREATE INDEX IF NOT EXISTS orders_by_delivery "
                 "ON orders (delivered_at, dasher_id)")


def merchant_sizes(conn: sqlite3.Connection, medium_from: int = 10,
                   large_from: int = 100) -> list[tuple[int, int, str]]:
    """Return (merchant_id, delivered_orders, size) for every merchant, by merchant_id."""
    sql = """
        WITH totals AS (
            SELECT m.merchant_id, COUNT(o.order_id) AS total_cents
            FROM merchants AS m
            LEFT JOIN orders AS o
                   ON o.merchant_id = m.merchant_id AND o.status = 'delivered'
            GROUP BY m.merchant_id
        )
        SELECT merchant_id, total_cents AS delivered_orders, """ + _SIZE_LABEL + """ AS size
        FROM totals
        ORDER BY merchant_id
    """
    return conn.execute(sql, _size_edges(medium_from, large_from)).fetchall()


def top_merchants_by_orders(conn: sqlite3.Connection,
                            limit: int = 5) -> list[tuple[int, str, int]]:
    """Return (merchant_id, name, delivered_orders), busiest first."""
    sql = """
        SELECT merchant_id, name, COUNT(*) AS delivered_orders
        FROM merchants
        JOIN orders USING (merchant_id)
        WHERE status = 'delivered'
        GROUP BY merchant_id
        ORDER BY delivered_orders DESC, merchant_id
        LIMIT :limit
    """
    return conn.execute(sql, {"limit": _positive_int(limit, "limit")}).fetchall()


def top_dashers_by_completion(conn: sqlite3.Connection,
                              limit: int = 5) -> list[tuple[int, str, int, int, float]]:
    """Return (dasher_id, name, delivered, finished, percent), best completion rate first."""
    sql = """
        SELECT dasher_id,
               name,
               COUNT(CASE WHEN status = 'delivered' THEN 1 END) AS delivered,
               COUNT(*) AS finished,
               100.0 * COUNT(CASE WHEN status = 'delivered' THEN 1 END) / COUNT(*) AS percent
        FROM dashers
        JOIN orders USING (dasher_id)
        WHERE status <> 'placed'
        GROUP BY dasher_id
        ORDER BY percent DESC, dasher_id
        LIMIT :limit
    """
    return conn.execute(sql, {"limit": _positive_int(limit, "limit")}).fetchall()


def top_revenue_levels(conn: sqlite3.Connection,
                       limit: int = 5) -> list[tuple[int, str, int, int]]:
    """Return (merchant_id, name, revenue_cents, level) for the highest revenue values."""
    sql = f"""
        WITH {_MERCHANT_REVENUE},
        levelled AS (
            SELECT merchant_id, name, revenue_cents,
                   DENSE_RANK() OVER (ORDER BY revenue_cents DESC) AS level
            FROM merchant_revenue
        )
        SELECT merchant_id, name, revenue_cents, level
        FROM levelled
        WHERE level <= :limit
        ORDER BY level, merchant_id
    """
    return conn.execute(sql, {"limit": _positive_int(limit, "limit")}).fetchall()
