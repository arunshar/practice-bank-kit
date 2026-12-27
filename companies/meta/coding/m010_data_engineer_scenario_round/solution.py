"""m010: Data engineer round: one scenario through modeling, SQL and Python.

The scenario, the tables and the broken query are constructed for practice. The reports
describe only the format of the round.

- Section 3 (SQL): `fixed_daily_tip_sql` repairs `BROKEN_DAILY_TIP_SQL`.
- Section 4 (Python): `first_overspend_alerts` finds viewers who tip too much too fast.
- Fullstack variant (Python): `values_only_current_user_has`.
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

_FIXED_DAILY_TIP_SQL = """
WITH refund_by_tip AS (
    -- One row per tip, so the join below cannot repeat a tip.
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
        AND t.status = 'settled'            -- in ON, so empty days survive
    LEFT JOIN refund_by_tip r
        ON  r.tip_id = t.tip_id
    WHERE d.date_day <= :end_day            -- keep the days before the start
      AND COALESCE(c.is_test, 0) = 0        -- a missing flag means a real creator
    GROUP BY d.date_day, c.creator_id, c.country
),
rolling AS (
    SELECT
        date_day,
        creator_id,
        country,
        gross_cents,
        refund_cents,
        gross_cents - refund_cents          AS net_cents,
        tippers,
        SUM(gross_cents - refund_cents) OVER (
            PARTITION BY creator_id
            ORDER BY date_day
            ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        )                                   AS net_7d_cents
    FROM daily
)
SELECT date_day, creator_id, country, gross_cents, refund_cents,
       net_cents, tippers, net_7d_cents
FROM rolling
WHERE date_day >= :start_day                -- filter after the window has run
ORDER BY date_day, creator_id
"""

_TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
_MAX_WINDOW_HOURS = 24 * datetime.max.toordinal()  # longer than any gap between two datetimes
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
    """Return the repaired report query as text, with the parameters :start_day and :end_day."""
    return _FIXED_DAILY_TIP_SQL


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


def first_overspend_alerts(tips: Iterable[Tip], limit_cents: int, window_hours: int = 24) -> list[Alert]:
    """Return one Alert for each sender whose settled tips ever go over limit_cents within window_hours."""
    if not _is_int(limit_cents) or limit_cents < 0:
        raise ValueError("limit_cents must be a non-negative integer")
    if not _is_int(window_hours) or window_hours <= 0:
        raise ValueError("window_hours must be a positive integer")
    # timedelta overflows on a huge value, and a window this long already holds every tip.
    window = timedelta(hours=min(window_hours, _MAX_WINDOW_HOURS))

    seen_ids: set[int] = set()
    by_sender: dict[int, list[tuple[datetime, int]]] = defaultdict(list)
    for tip in tips:
        if tip.tip_id in seen_ids:
            raise ValueError(f"duplicate tip_id: {tip.tip_id}")
        seen_ids.add(tip.tip_id)
        if tip.status not in _STATUSES:
            raise ValueError(f"unknown status: {tip.status!r}")
        if not _is_int(tip.amount_cents) or tip.amount_cents <= 0:
            raise ValueError(f"amount_cents must be a positive integer: {tip.amount_cents!r}")
        sent_at = _parse_time(tip.sent_at)
        if tip.status == "settled":
            by_sender[tip.sender_id].append((sent_at, tip.amount_cents))

    alerts: list[Alert] = []
    for sender_id, events in by_sender.items():
        events.sort()
        left = 0
        total = 0
        for i, (now, amount) in enumerate(events):
            total += amount
            # The window is (now - window, now], so a tip exactly one window old is out.
            # Comparing the gap avoids a date before year 1.
            while now - events[left][0] >= window:
                total -= events[left][1]
                left += 1
            # Decide only after the last tip of this second, so input order cannot matter.
            more_now = i + 1 < len(events) and events[i + 1][0] == now
            if not more_now and total > limit_cents:
                alerts.append(Alert(sender_id, now.isoformat(sep=" "), total))
                break
    alerts.sort(key=lambda a: (a.alert_at, a.sender_id))
    return alerts


def values_only_current_user_has(current_user: str, values_by_user: Mapping[str, Iterable[int]]) -> list[int]:
    """Return, in ascending order and without repeats, the values that current_user has and nobody else has."""
    if current_user not in values_by_user:
        raise ValueError(f"unknown user: {current_user!r}")
    mine = set(values_by_user[current_user])
    for user, values in values_by_user.items():
        if user != current_user:
            mine.difference_update(values)
    return sorted(mine)
