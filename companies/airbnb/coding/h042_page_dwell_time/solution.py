"""h042: page dwell time from event logs.

The table is page_events(session_id, user_id, page_id, event_time), all text.
Times look like '2026-09-01 10:00:30' and are in UTC.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Iterable

_TIME_FORMAT = "%Y-%m-%d %H:%M:%S"

# Every event next to the time of the event that follows it in the session.
_EVENTS_WITH_NEXT = """
WITH ordered_events AS (
    SELECT
        session_id,
        user_id,
        page_id,
        event_time,
        LEAD(event_time) OVER (
            PARTITION BY session_id
            ORDER BY event_time
        ) AS next_event_time
    FROM page_events
)"""

# SQLite has no timestamp type, so both ends become whole epoch seconds.
_GAP = (
    "CAST(strftime('%s', next_event_time) AS INTEGER)"
    " - CAST(strftime('%s', event_time) AS INTEGER)"
)


def page_dwell_sql() -> str:
    """Return the query for session_id, user_id, page_id, event_time, dwell_seconds.

    The last event of each session is left out.
    Rows are sorted by session_id and then by event_time.
    """
    return f"""{_EVENTS_WITH_NEXT}
SELECT session_id, user_id, page_id, event_time, {_GAP} AS dwell_seconds
FROM ordered_events
WHERE next_event_time IS NOT NULL
ORDER BY session_id, event_time
"""


def page_dwell_with_last_sql() -> str:
    """Return the query for the same five columns, with every event kept.

    dwell_seconds is null for the last event of a session.
    Rows are sorted by session_id and then by event_time.
    """
    return f"""{_EVENTS_WITH_NEXT}
SELECT session_id, user_id, page_id, event_time, {_GAP} AS dwell_seconds
FROM ordered_events
ORDER BY session_id, event_time
"""


def page_dwell_basic_sql() -> str:
    """Return a query with the same result as page_dwell_sql().

    The query uses only plain SQL-92 features: joins, grouping and subqueries.
    """
    # The next event is the earliest event that is strictly later.
    return f"""
SELECT session_id, user_id, page_id, event_time, {_GAP} AS dwell_seconds
FROM (
    SELECT
        e.session_id,
        e.user_id,
        e.page_id,
        e.event_time,
        (
            SELECT MIN(later.event_time)
            FROM page_events AS later
            WHERE later.session_id = e.session_id
              AND later.event_time > e.event_time
        ) AS next_event_time
    FROM page_events AS e
) AS ordered_events
WHERE next_event_time IS NOT NULL
ORDER BY session_id, event_time
"""


def page_dwell_capped_sql() -> str:
    """Return the base query without rows above the parameter :max_gap_seconds.

    A dwell time equal to the limit stays in the result.
    """
    return f"""{_EVENTS_WITH_NEXT}
SELECT session_id, user_id, page_id, event_time, {_GAP} AS dwell_seconds
FROM ordered_events
WHERE next_event_time IS NOT NULL
  AND {_GAP} <= :max_gap_seconds
ORDER BY session_id, event_time
"""


def page_summary_sql() -> str:
    """Return the query for page_id, measured_visits, average_dwell_seconds.

    Only visits with a next event in their session count.
    Rows are sorted by the average from high to low, and then by page_id.
    """
    return f"""{_EVENTS_WITH_NEXT}
SELECT
    page_id,
    COUNT(*) AS measured_visits,
    AVG({_GAP}) AS average_dwell_seconds
FROM ordered_events
WHERE next_event_time IS NOT NULL
GROUP BY page_id
ORDER BY average_dwell_seconds DESC, page_id
"""


def _parse_time(text: str) -> datetime:
    """Parse the one accepted time format, or raise ValueError."""
    moment = datetime.strptime(text, _TIME_FORMAT)
    # strptime also accepts '2026-9-1 1:2:3', so compare with the full form.
    if moment.isoformat(sep=" ") != text:
        raise ValueError(f"event_time must look like 2026-09-01 10:00:30, not {text!r}")
    return moment


def page_dwell_rows(
    events: Iterable[tuple[str, str, str, str]],
) -> list[tuple[str, str, str, str, int]]:
    """Return (session_id, user_id, page_id, event_time, dwell_seconds) tuples.

    The input rows are (session_id, user_id, page_id, event_time) in any order.
    The last event of each session is left out. The result is sorted by
    session_id and then by event_time. Raise ValueError for a row that is not
    four non-empty text fields, for a time that is not 'YYYY-MM-DD HH:MM:SS',
    and for two events of one session with the same time.
    """
    sessions: dict[str, list[tuple[datetime, str, str, str]]] = defaultdict(list)
    for row in events:
        if len(row) != 4 or not all(isinstance(x, str) and x for x in row):
            raise ValueError(f"expected four non-empty text fields, got {row!r}")
        session_id, user_id, page_id, event_time = row
        sessions[session_id].append((_parse_time(event_time), user_id, page_id, event_time))

    result = []
    for session_id in sorted(sessions):
        visits = sorted(sessions[session_id], key=lambda visit: visit[0])
        # zip stops one short, which leaves out the last event.
        for current, following in zip(visits, visits[1:]):
            moment, user_id, page_id, event_time = current
            if following[0] == moment:
                raise ValueError(f"session {session_id!r} has two events at {event_time}")
            seconds = int((following[0] - moment).total_seconds())
            result.append((session_id, user_id, page_id, event_time, seconds))
    return result
