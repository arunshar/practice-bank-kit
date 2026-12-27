"""Creator tipping: daily report query, overspend alerts, and a set-difference helper.

- `fixed_daily_tip_sql` returns the repaired daily report as one SQL statement.
- `first_overspend_alerts` runs a sliding window over each viewer's settled tips in O(n log n).
- `values_only_current_user_has` returns the values that belong to one user alone.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Iterable, Mapping

SCHEMA_SQL = """
CREATE TABLE dim_date (
    date_day DATE PRIMARY KEY
);
CREATE TABLE dim_creator (
    creator_id INTEGER PRIMARY KEY,
    country    TEXT,
    is_test    INTEGER
);
CREATE TABLE fact_tip (
    tip_id       INTEGER PRIMARY KEY,
    sender_id    INTEGER NOT NULL,
    creator_id   INTEGER NOT NULL REFERENCES dim_creator (creator_id),
    sent_at      TIMESTAMP NOT NULL,
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    status       TEXT NOT NULL CHECK (status IN ('settled', 'pending', 'failed'))
);
CREATE TABLE fact_refund (
    refund_id    INTEGER PRIMARY KEY,
    tip_id       INTEGER NOT NULL REFERENCES fact_tip (tip_id),
    refunded_at  TIMESTAMP NOT NULL,
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0)
);
"""

BROKEN_DAILY_TIP_SQL = """
WITH daily AS (
    SELECT
        d.date_day,
        c.creator_id,
        COALESCE(c.country, 'unknown')      AS country,
        COALESCE(SUM(t.amount_cents), 0)    AS gross_cents,
        SUM(r.amount_cents)                 AS refund_cents,
        COUNT(t.sender_id)                  AS tippers
    FROM dim_date d
    CROSS JOIN dim_creator c
    LEFT JOIN fact_tip t
        ON  t.creator_id = c.creator_id
        AND DATE(t.sent_at) = d.date_day
    LEFT JOIN fact_refund r
        ON  r.tip_id = t.tip_id
    WHERE d.date_day BETWEEN :start_day AND :end_day
      AND t.status = 'settled'
      AND c.is_test = 0
    GROUP BY d.date_day, c.creator_id, c.country
)
SELECT
    date_day,
    creator_id,
    country,
    gross_cents,
    refund_cents,
    gross_cents - refund_cents              AS net_cents,
    tippers,
    SUM(gross_cents - refund_cents) OVER (
        ORDER BY date_day, creator_id
        ROWS BETWEEN 7 PRECEDING AND CURRENT ROW
    )                                       AS net_7d_cents
FROM daily
ORDER BY date_day, creator_id
"""

_DAILY_TIP_SQL = """
WITH refund_by_tip AS (
    SELECT tip_id, SUM(amount_cents) AS refund_cents
    FROM fact_refund
    GROUP BY tip_id
),
daily AS (
    SELECT
        d.date_day,
        c.creator_id,
        COALESCE(c.country, 'unknown')      AS country,
        COALESCE(SUM(t.amount_cents), 0)    AS gross_cents,
        COALESCE(SUM(r.refund_cents), 0)    AS refund_cents,
        COUNT(DISTINCT t.sender_id)         AS tippers
    FROM dim_date d
    CROSS JOIN dim_creator c
    LEFT JOIN fact_tip t
        ON  t.creator_id = c.creator_id
        AND DATE(t.sent_at) = d.date_day
        AND t.status = 'settled'
    LEFT JOIN refund_by_tip r
        ON  r.tip_id = t.tip_id
    WHERE d.date_day BETWEEN :start_day AND :end_day
      AND COALESCE(c.is_test, 0) = 0
    GROUP BY d.date_day, c.creator_id, c.country
)
SELECT
    date_day,
    creator_id,
    country,
    gross_cents,
    refund_cents,
    gross_cents - refund_cents              AS net_cents,
    tippers,
    SUM(gross_cents - refund_cents) OVER (
        PARTITION BY creator_id
        ORDER BY date_day
        ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    )                                       AS net_7d_cents
FROM daily
ORDER BY date_day, creator_id
"""

_TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
_MAX_WINDOW_HOURS = 24 * datetime.max.toordinal()
_STATUSES = frozenset({"settled", "pending", "failed"})


@dataclass(frozen=True)
class Tip:
    """One row of fact_tip, with sent_at as UTC text "YYYY-MM-DD HH:MM:SS"."""

    tip_id: int
    sender_id: int
    creator_id: int
    sent_at: str
    amount_cents: int
    status: str


@dataclass(frozen=True)
class Alert:
    """The first moment at which one sender went over the limit."""

    sender_id: int
    alert_at: str
    total_cents: int


def fixed_daily_tip_sql() -> str:
    """Return the repaired report query, with the parameters :start_day and :end_day."""
    return _DAILY_TIP_SQL


def _is_int(value: object) -> bool:
    """True for a real integer. A bool is a subclass of int, so it is refused."""
    return isinstance(value, int) and not isinstance(value, bool)


def _parse_time(text: str) -> datetime:
    """Parse the exact text format. The round trip refuses unpadded and non-ASCII digits."""
    try:
        parsed = datetime.strptime(text, _TIME_FORMAT)
    except (TypeError, ValueError):
        raise ValueError(f"bad timestamp: {text!r}") from None
    if parsed.isoformat(sep=" ") != text:
        raise ValueError(f"bad timestamp: {text!r}")
    return parsed


def _settled_tips_by_sender(tips: Iterable[Tip]) -> dict[int, list[tuple[datetime, int]]]:
    """Validate the rows and group the settled ones as (time, amount) pairs per sender."""
    seen_ids: set[int] = set()
    by_sender: dict[int, list[tuple[datetime, int]]] = defaultdict(list)
    for tip in tips:
        if tip.status not in _STATUSES:
            raise ValueError(f"unknown status: {tip.status!r}")
        if not _is_int(tip.amount_cents) or tip.amount_cents <= 0:
            raise ValueError(f"amount_cents must be a positive integer: {tip.amount_cents!r}")
        if tip.status != "settled":
            continue
        if tip.tip_id in seen_ids:
            raise ValueError(f"duplicate tip_id: {tip.tip_id}")
        seen_ids.add(tip.tip_id)
        by_sender[tip.sender_id].append((_parse_time(tip.sent_at), tip.amount_cents))
    return by_sender


def first_overspend_alerts(tips: Iterable[Tip], limit_cents: int, window_hours: int = 24) -> list[Alert]:
    """Return one Alert per sender at the first tip time whose window total exceeds limit_cents."""
    if not _is_int(limit_cents) or limit_cents < 0:
        raise ValueError("limit_cents must be a non-negative integer")
    if not _is_int(window_hours) or window_hours <= 0:
        raise ValueError("window_hours must be a positive integer")
    window = timedelta(hours=min(window_hours, _MAX_WINDOW_HOURS))

    alerts: list[Alert] = []
    for sender_id, events in _settled_tips_by_sender(tips).items():
        events.sort(key=lambda event: event[0])
        left = 0
        total = 0
        for now, amount in events:
            total += amount
            while now - events[left][0] >= window:
                total -= events[left][1]
                left += 1
            if total > limit_cents:
                alerts.append(Alert(sender_id, now.isoformat(sep=" "), total))
                break
    return sorted(alerts, key=lambda alert: (alert.alert_at, alert.sender_id))


def values_only_current_user_has(current_user: str, values_by_user: Mapping[str, Iterable[int]]) -> list[int]:
    """Return the values that only current_user has, ascending and without repeats."""
    if current_user not in values_by_user:
        raise ValueError(f"unknown user: {current_user!r}")
    unique = set(values_by_user[current_user])
    for user, values in values_by_user.items():
        if user != current_user:
            unique.difference_update(values)
    return sorted(unique)
