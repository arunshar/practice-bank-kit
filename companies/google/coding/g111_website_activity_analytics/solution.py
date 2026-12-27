"""Website activity analytics (g111).

A record is a mapping with the keys "user_id" (int), "timestamp"
("YYYY-MM-DD HH:MM:SS") and "activity" (a non-empty string).
"""

import re
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Any, Iterable, Mapping

Record = Mapping[str, Any]

# [0-9] matches only the ten ASCII digits, unlike \d or str.isdigit.
_TIMESTAMP = re.compile(
    r"([0-9]{4})-([0-9]{2})-([0-9]{2}) ([0-9]{2}):([0-9]{2}):([0-9]{2})"
)
_EPOCH = datetime(1970, 1, 1)


def _parse(record: Record) -> tuple[int, int, str]:
    """Validate one record and return (user_id, seconds, activity)."""
    try:
        user_id = record["user_id"]
        stamp = record["timestamp"]
        activity = record["activity"]
    except (KeyError, TypeError) as error:
        raise ValueError(f"record lacks a required field: {record!r}") from error
    if not isinstance(user_id, int) or isinstance(user_id, bool):
        raise ValueError(f"user_id must be an integer: {user_id!r}")
    if not isinstance(activity, str) or not activity:
        raise ValueError(f"activity must be a non-empty string: {activity!r}")
    match = _TIMESTAMP.fullmatch(stamp) if isinstance(stamp, str) else None
    if match is None:
        raise ValueError(f"malformed timestamp: {stamp!r}")
    # datetime raises ValueError for impossible values such as month 13.
    moment = datetime(*(int(part) for part in match.groups()))
    return user_id, (moment - _EPOCH) // timedelta(seconds=1), activity


def unique_users_per_activity(records: Iterable[Record]) -> dict[str, int]:
    """Return {activity: number of different users who did it}."""
    users: defaultdict[str, set[int]] = defaultdict(set)
    for record in records:
        user_id, _, activity = _parse(record)
        users[activity].add(user_id)
    return {activity: len(ids) for activity, ids in users.items()}


def _total_of_sessions(events: list[tuple[int, str]]) -> int | None:
    """Sum the finished sessions of one user, or return None if there is none.

    events holds the (seconds, activity) pairs of the logins and logouts.
    """
    # Collapse each second to the set of things that happened in it, so that
    # duplicates and input order cannot change the answer.
    moments: defaultdict[int, set[str]] = defaultdict(set)
    for seconds, activity in events:
        moments[seconds].add(activity)

    start: int | None = None  # login time of the open session
    total: int | None = None
    for seconds in sorted(moments):
        kinds = moments[seconds]
        if start is None:
            if "login" in kinds:
                start = seconds
            if "logout" in kinds and start is not None:
                total = (total or 0) + seconds - start
                start = None
        elif "logout" in kinds:
            total = (total or 0) + seconds - start
            start = seconds if "login" in kinds else None
    return total


def _scan(records: Iterable[Record]) -> tuple[set[int], dict[int, int]]:
    """Return (all user ids, {user_id: seconds} for finished sessions)."""
    everyone: set[int] = set()
    events: defaultdict[int, list[tuple[int, str]]] = defaultdict(list)
    for record in records:
        user_id, seconds, activity = _parse(record)
        everyone.add(user_id)
        if activity in ("login", "logout"):
            events[user_id].append((seconds, activity))
    totals: dict[int, int] = {}
    for user_id, own in events.items():
        total = _total_of_sessions(own)
        if total is not None:
            totals[user_id] = total
    return everyone, totals


def time_on_site_per_user(records: Iterable[Record]) -> dict[int, int]:
    """Return {user_id: seconds on site} for users with a finished session."""
    return _scan(records)[1]


def average_time_on_site(
    records: Iterable[Record], *, count_all_users: bool = False
) -> float:
    """Return the average seconds on site per user.

    By default the divisor is the number of users with a finished session. With
    count_all_users=True it is the number of users in the records. The result
    is 0.0 when the divisor is zero.
    """
    everyone, totals = _scan(records)
    divisor = len(everyone) if count_all_users else len(totals)
    return sum(totals.values()) / divisor if divisor else 0.0


# SQL practice for SQLite, over a table events(user_id, ts, activity).

UNIQUE_USERS_SQL = """
SELECT activity, COUNT(DISTINCT user_id) AS users
FROM events
GROUP BY activity
"""
"""Query that returns one (activity, number of different users) row each."""

TIME_PER_USER_SQL = """
WITH moment AS (
    SELECT user_id,
           CAST(strftime('%s', ts) AS INTEGER) AS t,
           MAX(activity = 'login') AS has_in,
           MAX(activity = 'logout') AS has_out
    FROM events
    WHERE activity IN ('login', 'logout')
    GROUP BY user_id, t
),
-- A second with only a login leaves a session open, and one with only a logout
-- leaves it closed. A second with both leaves the state as it was. So the state
-- comes from the latest earlier second that had exactly one of the two. The
-- value t * 2 + has_in makes MAX pick that second and keep its flag.
state AS (
    SELECT *,
           COALESCE(MAX(CASE WHEN has_in <> has_out THEN t * 2 + has_in END)
                    OVER earlier, 0) & 1 AS was_open
    FROM moment
    WINDOW earlier AS (PARTITION BY user_id ORDER BY t
                       ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING)
),
marked AS (
    SELECT user_id, t, has_in, has_out, was_open,
           CASE WHEN has_in = 1 AND has_out = was_open THEN t END AS opened_at
    FROM state
),
closing AS (
    SELECT user_id, has_out, was_open, has_in,
           CASE WHEN was_open = 1
                THEN t - MAX(opened_at) OVER (
                         PARTITION BY user_id ORDER BY t
                         ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING)
                ELSE 0 END AS seconds
    FROM marked
)
SELECT user_id, SUM(seconds) AS seconds
FROM closing
WHERE has_out = 1 AND (was_open = 1 OR has_in = 1)
GROUP BY user_id
"""
"""Query that returns (user_id, seconds) for users with a finished session."""
