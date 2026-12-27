"""x020: a streaming analytics model, SQL reports on it, and event deduplication."""
from __future__ import annotations

import datetime
import math
import sqlite3
from collections import OrderedDict, deque

# Every time is UTC text in the form YYYY-MM-DD HH:MM:SS, so text order is time order.
# The CHECK rules reject other spellings and dates that do not exist.
SCHEMA = """
CREATE TABLE app_user (
    user_id      INTEGER PRIMARY KEY,
    country      TEXT NOT NULL
);

CREATE TABLE title (
    title_id     INTEGER PRIMARY KEY,
    title_name   TEXT NOT NULL
);

-- One row for each subscription, from its start to its cancellation.
CREATE TABLE subscription (
    subscription_id INTEGER PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES app_user (user_id),
    started_at      TEXT NOT NULL CHECK (started_at IS datetime(started_at)),
    ended_at        TEXT CHECK (ended_at IS datetime(ended_at)),
    CHECK (ended_at IS NULL OR ended_at > started_at)
);

-- One row for each period on one plan. valid_from is inside the period, valid_to is not.
CREATE TABLE subscription_plan (
    subscription_id INTEGER NOT NULL REFERENCES subscription (subscription_id),
    plan_name       TEXT NOT NULL,
    valid_from      TEXT NOT NULL CHECK (valid_from IS datetime(valid_from)),
    valid_to        TEXT CHECK (valid_to IS datetime(valid_to)),
    PRIMARY KEY (subscription_id, valid_from),
    CHECK (valid_to IS NULL OR valid_to > valid_from)
);

-- Events exactly as they arrived. The same event_id can appear many times.
CREATE TABLE raw_playback_event (
    event_id        TEXT NOT NULL,
    user_id         INTEGER NOT NULL,
    title_id        INTEGER NOT NULL,
    session_id      TEXT NOT NULL,
    event_type      TEXT NOT NULL CHECK (event_type IN ('start', 'heartbeat', 'stop')),
    event_ts        TEXT NOT NULL CHECK (event_ts IS datetime(event_ts)),
    ingested_ts     TEXT NOT NULL CHECK (ingested_ts IS datetime(ingested_ts)),
    watched_seconds INTEGER NOT NULL
                    CHECK (typeof(watched_seconds) = 'integer' AND watched_seconds >= 0)
);

-- One row for each real event. watched_seconds is the time since the previous event
-- of the same session, so the values can be added up.
CREATE TABLE playback_event (
    event_id        TEXT PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES app_user (user_id),
    title_id        INTEGER NOT NULL REFERENCES title (title_id),
    session_id      TEXT NOT NULL,
    event_type      TEXT NOT NULL,
    event_ts        TEXT NOT NULL,
    ingested_ts     TEXT NOT NULL,
    watched_seconds INTEGER NOT NULL
);
CREATE INDEX playback_by_time ON playback_event (event_ts, title_id, watched_seconds);
CREATE INDEX playback_by_user ON playback_event (user_id, event_ts);
"""

_SQLITE_MAX_INT = 2 ** 63 - 1


def open_database() -> sqlite3.Connection:
    """Return a new empty in-memory database with the tables of SCHEMA."""
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON")  # sqlite3 leaves this off by default.
    conn.executescript(SCHEMA)
    return conn


# ---------------------------------------------------------------- input checks

def _check_time(text: str, label: str) -> datetime.datetime:
    """Parse YYYY-MM-DD HH:MM:SS and refuse every other spelling."""
    try:
        moment = datetime.datetime.strptime(text, "%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        moment = None
    # The round trip refuses forms such as 2026-3-1, which break text order.
    if moment is None or moment.isoformat(sep=" ") != text:
        raise ValueError(f"{label} must look like YYYY-MM-DD HH:MM:SS, got {text!r}")
    return moment


def _check_day(text: str, label: str) -> str:
    if not isinstance(text, str):
        raise ValueError(f"{label} must look like YYYY-MM-DD, got {text!r}")
    _check_time(text + " 00:00:00", label)
    return text


def _check_positive_int(value: int, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{label} must be a positive integer, got {value!r}")
    return value


def _check_id(value: int, label: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) \
            or not -_SQLITE_MAX_INT - 1 <= value <= _SQLITE_MAX_INT:
        raise ValueError(f"{label} must be a 64-bit integer, got {value!r}")


def _check_plan_name(value: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError("plan_name must be a non-empty string")


# ---------------------------------------------------------------- Part A: loading and history

# The WITH clause follows INSERT, because sqlite3 reports rowcount only for statements
# that begin with INSERT.
_MERGE_RAW = """
INSERT INTO playback_event (event_id, user_id, title_id, session_id, event_type,
                            event_ts, ingested_ts, watched_seconds)
WITH ranked AS (
    SELECT r.*,
           ROW_NUMBER() OVER (
               PARTITION BY r.event_id
               ORDER BY r.ingested_ts, r.rowid
           ) AS copy_number
    FROM raw_playback_event AS r
    JOIN app_user AS u ON u.user_id = r.user_id
    JOIN title    AS t ON t.title_id = r.title_id
)
SELECT event_id, user_id, title_id, session_id, event_type,
       event_ts, ingested_ts, watched_seconds
FROM ranked
WHERE copy_number = 1
ON CONFLICT (event_id) DO NOTHING
"""


def merge_raw_events(conn: sqlite3.Connection) -> int:
    """Copy new events from raw_playback_event to playback_event.

    Each event_id ends up in playback_event once, however often this function runs.
    Rows with an unknown user or title are skipped and stay in the raw table.
    Return the number of rows added.
    """
    with conn:
        return conn.execute(_MERGE_RAW).rowcount


def start_subscription(conn: sqlite3.Connection, subscription_id: int, user_id: int,
                       plan_name: str, started_at: str) -> None:
    """Record a new subscription and its first plan.

    Raise ValueError for a bad id, plan name or time, for a repeated subscription_id
    and for an unknown user.
    """
    _check_id(subscription_id, "subscription_id")
    _check_id(user_id, "user_id")
    _check_plan_name(plan_name)
    _check_time(started_at, "started_at")
    try:
        with conn:  # Both rows are written, or neither is.
            conn.execute(
                "INSERT INTO subscription (subscription_id, user_id, started_at) "
                "VALUES (?, ?, ?)", (subscription_id, user_id, started_at))
            conn.execute(
                "INSERT INTO subscription_plan (subscription_id, plan_name, valid_from) "
                "VALUES (?, ?, ?)", (subscription_id, plan_name, started_at))
    except sqlite3.IntegrityError as error:
        raise ValueError(f"cannot start subscription {subscription_id}: {error}") from error


def _open_plan(conn: sqlite3.Connection, subscription_id: int, at: str) -> str:
    """Return the plan that is still open, and check that it began before `at`."""
    row = conn.execute(
        "SELECT plan_name, valid_from FROM subscription_plan "
        "WHERE subscription_id = ? AND valid_to IS NULL", (subscription_id,)).fetchone()
    if row is None:
        raise ValueError(f"subscription {subscription_id} is not active")
    if at <= row[1]:
        raise ValueError(f"the change at {at} is not after {row[1]}")
    return row[0]


def _close_plan(conn: sqlite3.Connection, subscription_id: int, at: str) -> None:
    conn.execute("UPDATE subscription_plan SET valid_to = ? "
                 "WHERE subscription_id = ? AND valid_to IS NULL", (at, subscription_id))


def change_plan(conn: sqlite3.Connection, subscription_id: int, plan_name: str,
                changed_at: str) -> bool:
    """Move an active subscription to plan_name at changed_at, and keep the old plan.

    Return False and write nothing when the subscription is already on that plan.
    Raise ValueError when the subscription is unknown or cancelled, or when changed_at
    is not later than the start of the current plan. Also raise it for a bad id, plan
    name or time.
    """
    _check_id(subscription_id, "subscription_id")
    _check_plan_name(plan_name)
    _check_time(changed_at, "changed_at")
    if _open_plan(conn, subscription_id, changed_at) == plan_name:
        return False
    with conn:
        _close_plan(conn, subscription_id, changed_at)
        conn.execute(
            "INSERT INTO subscription_plan (subscription_id, plan_name, valid_from) "
            "VALUES (?, ?, ?)", (subscription_id, plan_name, changed_at))
    return True


def cancel_subscription(conn: sqlite3.Connection, subscription_id: int,
                        ended_at: str) -> None:
    """End an active subscription and its current plan at ended_at.

    Raise ValueError for a bad id or time, for a subscription that is unknown or already
    cancelled, and when ended_at is not later than the start of the current plan.
    """
    _check_id(subscription_id, "subscription_id")
    _check_time(ended_at, "ended_at")
    _open_plan(conn, subscription_id, ended_at)
    with conn:
        _close_plan(conn, subscription_id, ended_at)
        conn.execute("UPDATE subscription SET ended_at = ? WHERE subscription_id = ?",
                     (ended_at, subscription_id))


def plan_at(conn: sqlite3.Connection, subscription_id: int, moment: str) -> str | None:
    """Return the plan that was active at that moment, or None when there was none."""
    _check_id(subscription_id, "subscription_id")
    _check_time(moment, "moment")
    row = conn.execute(
        "SELECT plan_name FROM subscription_plan "
        "WHERE subscription_id = :id AND valid_from <= :at "
        "  AND (valid_to IS NULL OR :at < valid_to)",
        {"id": subscription_id, "at": moment}).fetchone()
    return None if row is None else row[0]


# ---------------------------------------------------------------- Part B: SQL reports

_DAILY_STARTS = """
SELECT date(started_at) AS start_day, COUNT(DISTINCT user_id) AS new_subscribers
FROM subscription
GROUP BY date(started_at)
ORDER BY start_day
"""

_DAILY_FIRST_STARTS = """
WITH first_start AS (
    SELECT user_id, MIN(started_at) AS started_at
    FROM subscription
    GROUP BY user_id
)
SELECT date(started_at) AS start_day, COUNT(*) AS new_subscribers
FROM first_start
GROUP BY date(started_at)
ORDER BY start_day
"""

_DAILY_WITH_ZEROS = """
WITH RECURSIVE calendar (day) AS (
    SELECT :first_day
    UNION ALL
    SELECT date(day, '+1 day') FROM calendar WHERE day < :last_day
)
SELECT c.day, COUNT(DISTINCT s.user_id) AS new_subscribers
FROM calendar AS c
LEFT JOIN subscription AS s ON date(s.started_at) = c.day
GROUP BY c.day
ORDER BY c.day
"""


def daily_new_subscribers(conn: sqlite3.Connection,
                          first_time_only: bool = False) -> list[tuple[str, int]]:
    """Return (day, users) for each day with a subscription start, in day order.

    A user counts once per day. With first_time_only, a user counts only on the day
    of their first subscription.
    """
    query = _DAILY_FIRST_STARTS if first_time_only else _DAILY_STARTS
    return conn.execute(query).fetchall()


def daily_new_subscribers_between(conn: sqlite3.Connection, first_day: str,
                                  last_day: str) -> list[tuple[str, int]]:
    """Return (day, users) for every day from first_day to last_day, both included.

    A day without a subscription start gets 0.
    """
    _check_day(first_day, "first_day")
    _check_day(last_day, "last_day")
    if last_day < first_day:
        raise ValueError("last_day must not come before first_day")
    return conn.execute(_DAILY_WITH_ZEROS,
                        {"first_day": first_day, "last_day": last_day}).fetchall()


# {rank} is RANK or ROW_NUMBER. It is chosen in the code below, never by a caller.
_TOP_TITLES = """
WITH title_time AS (
    SELECT title_id, SUM(watched_seconds) AS total_seconds
    FROM playback_event
    WHERE event_ts >= :window_start
      AND event_ts <  :as_of
    GROUP BY title_id
    HAVING SUM(watched_seconds) > 0
),
ranked AS (
    SELECT title_id, total_seconds,
           {rank}() OVER (ORDER BY total_seconds DESC{tie_break}) AS position
    FROM title_time
)
SELECT r.title_id, t.title_name, r.total_seconds
FROM ranked AS r
JOIN title AS t ON t.title_id = r.title_id
WHERE r.position <= :size
ORDER BY r.total_seconds DESC, r.title_id
"""


def top_titles(conn: sqlite3.Connection, as_of: str, days: int = 7, limit: int = 10,
               keep_ties: bool = False) -> list[tuple[int, str, int]]:
    """Return (title_id, title_name, total watched seconds) for the most watched titles.

    Count the events from `days` days before as_of (included) up to as_of (excluded).
    The largest total comes first, and the smaller title_id wins a tie. With keep_ties,
    also return every title that ties with the last place.
    """
    end = _check_time(as_of, "as_of")
    _check_positive_int(days, "days")
    _check_positive_int(limit, "limit")
    try:
        window_start = end - datetime.timedelta(days=days)
    except OverflowError as error:
        raise ValueError("days reaches back before year 1") from error
    query = _TOP_TITLES.format(rank="RANK" if keep_ties else "ROW_NUMBER",
                               tie_break="" if keep_ties else ", title_id")
    return conn.execute(query, {"window_start": window_start.isoformat(sep=" "),
                                "as_of": as_of,
                                "size": min(limit, _SQLITE_MAX_INT)}).fetchall()


_FIRST_PLAY = """
SELECT user_id, MIN(event_ts) AS first_play_ts
FROM playback_event
GROUP BY user_id
ORDER BY user_id
"""

_FIRST_TITLE = """
WITH ordered AS (
    SELECT user_id, event_ts, title_id,
           ROW_NUMBER() OVER (
               PARTITION BY user_id
               ORDER BY event_ts, event_id
           ) AS play_number
    FROM playback_event
)
SELECT user_id, event_ts AS first_play_ts, title_id
FROM ordered
WHERE play_number = 1
ORDER BY user_id
"""


def first_play_times(conn: sqlite3.Connection) -> list[tuple[int, str]]:
    """Return (user_id, first_play_ts) for each user with playback, by user_id."""
    return conn.execute(_FIRST_PLAY).fetchall()


def first_played_titles(conn: sqlite3.Connection) -> list[tuple[int, str, int]]:
    """Return (user_id, first_play_ts, title_id) for each user with playback, by user_id.

    When two events share the earliest time, the smaller event_id wins.
    """
    return conn.execute(_FIRST_TITLE).fetchall()


# ---------------------------------------------------------------- Part C: deduplication

def _is_finite_number(value: object) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:  # An int that no float can hold, such as 10 ** 400.
        return False


def _check_seconds(value: float, label: str) -> float:
    if not _is_finite_number(value) or value <= 0:
        raise ValueError(f"{label} must be a positive finite number, got {value!r}")
    return value


class _ArrivalChecker:
    """Refuse empty ids and arrival times that go backward."""

    def __init__(self) -> None:
        self._last = -math.inf

    def check(self, event_id: str, now: float) -> None:
        if not isinstance(event_id, str) or not event_id:
            raise ValueError("event_id must be a non-empty string")
        if not _is_finite_number(now) or now < self._last:
            raise ValueError(f"arrival time {now!r} is invalid after {self._last!r}")
        self._last = now


class WindowDeduper:
    """Tell new events from repeats, exactly, within the last window_seconds."""

    def __init__(self, window_seconds: float) -> None:
        self._window = _check_seconds(window_seconds, "window_seconds")
        self._arrivals = _ArrivalChecker()
        self._seen: set[str] = set()
        # (accepted time, id), oldest first. All ids live equally long, so the
        # order of acceptance is also the order of expiry.
        self._order: deque[tuple[float, str]] = deque()

    def accept(self, event_id: str, now: float) -> bool:
        """Return True when the event is new, and False when it is a repeat.

        An event is a repeat when the same id was accepted less than window_seconds
        before now. A repeat does not extend the window. Raise ValueError for an empty
        id, for a time that is not a finite number and for a time before the previous call.
        """
        self._arrivals.check(event_id, now)
        while self._order and now - self._order[0][0] >= self._window:
            self._seen.remove(self._order.popleft()[1])
        if event_id in self._seen:
            return False
        self._seen.add(event_id)
        self._order.append((now, event_id))
        return True

    def __len__(self) -> int:
        """Return the number of ids held after the last call."""
        return len(self._seen)


class BoundedDeduper:
    """Tell new events from repeats while holding at most `capacity` ids.

    The attribute early_evictions counts the ids that were dropped before their
    lifetime ended. While it is 0, no repeat was missed because of the capacity.
    """

    def __init__(self, capacity: int, ttl_seconds: float) -> None:
        self._capacity = _check_positive_int(capacity, "capacity")
        self._ttl = _check_seconds(ttl_seconds, "ttl_seconds")
        self._arrivals = _ArrivalChecker()
        # id -> last sighting, least recent first. Each sighting restarts the lifetime,
        # so one order serves both the expiry and the capacity rule.
        self._last_seen: OrderedDict[str, float] = OrderedDict()
        self.early_evictions = 0

    def accept(self, event_id: str, now: float) -> bool:
        """Return True when the event looks new, and False when it is a known repeat.

        An id is known for less than ttl_seconds after its last sighting, and a repeat
        counts as a sighting. When a new id does not fit, the id with the oldest
        sighting is dropped. Raise ValueError as in WindowDeduper.
        """
        self._arrivals.check(event_id, now)
        while self._last_seen:
            oldest_id, seen_at = next(iter(self._last_seen.items()))
            if now - seen_at < self._ttl:
                break
            del self._last_seen[oldest_id]
        is_new = event_id not in self._last_seen
        if is_new and len(self._last_seen) == self._capacity:
            self._last_seen.popitem(last=False)
            self.early_evictions += 1
        self._last_seen[event_id] = now
        self._last_seen.move_to_end(event_id)
        return is_new

    def __len__(self) -> int:
        """Return the number of ids held after the last call."""
        return len(self._last_seen)
