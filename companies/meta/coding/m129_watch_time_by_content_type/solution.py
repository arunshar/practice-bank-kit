"""Average total watch time per user for AI and non-AI content."""

import sqlite3
from typing import Dict, Iterable, List, Mapping, Optional, Tuple

Event = Tuple[str, object, str, object]
Tally = Dict[str, Dict[str, int]]

_KEYS = ("ai_content", "non_ai_content")
_MAX_MS = 200_000
_DIGITS = frozenset("0123456789")


def _is_number_text(text: str) -> bool:
    return bool(text) and all(ch in _DIGITS for ch in text)


def _parse_duration(raw: object) -> Optional[int]:
    """Return the duration as an int, or None when it is missing.

    Out-of-range values stay out of range but are clamped, so that huge
    inputs cannot overflow the database or the int parser.
    """
    if raw is None:
        return None
    if isinstance(raw, str):
        text = raw.strip()
        if text in ("", "NA"):
            return None
        negative = text.startswith("-")
        body = text[1:] if negative else text
        if not _is_number_text(body):
            raise ValueError(f"malformed duration: {raw!r}")
        body = body.lstrip("0") or "0"
        value = int(body) if len(body) <= 7 else _MAX_MS + 1
        value = -value if negative else value
    elif isinstance(raw, int) and not isinstance(raw, bool):
        value = raw
    else:
        raise ValueError(f"malformed duration: {raw!r}")
    return max(-1, min(value, _MAX_MS + 1))


def _check_flags(flags: Mapping[str, bool]) -> None:
    for content_id, flag in flags.items():
        if not isinstance(flag, bool):
            raise ValueError(f"flag for {content_id!r} is not a boolean: {flag!r}")


def tally_watch_time(events: Iterable[Event], flags: Mapping[str, bool]) -> Tally:
    """Return each user's summed valid duration, per output key.

    The result maps "ai_content" and "non_ai_content" to {user_id: total}.
    A user appears under a key only with at least one valid event there.
    """
    _check_flags(flags)
    tally: Tally = {key: {} for key in _KEYS}
    for user_id, _timestamp, content_id, raw in events:
        duration = _parse_duration(raw)
        if duration is None or not 0 <= duration <= _MAX_MS:
            continue
        is_ai = flags.get(content_id)
        if is_ai is None:  # no flag, so the event cannot be classified
            continue
        totals = tally["ai_content" if is_ai else "non_ai_content"]
        totals[user_id] = totals.get(user_id, 0) + duration
    return tally


def combine_tallies(tallies: Iterable[Tally]) -> Tally:
    """Return one tally equal to the tally of all the underlying events."""
    merged: Tally = {key: {} for key in _KEYS}
    for tally in tallies:
        for key in _KEYS:
            for user_id, total in tally[key].items():
                merged[key][user_id] = merged[key].get(user_id, 0) + total
    return merged


def averages(tally: Tally) -> Dict[str, float]:
    """Return the mean per-user total for each key, or 0.0 with no users."""
    return {
        key: sum(tally[key].values()) / len(tally[key]) if tally[key] else 0.0
        for key in _KEYS
    }


def average_watch_time(
    events: Iterable[Event], flags: Mapping[str, bool]
) -> Dict[str, float]:
    """Return the average total watch time per user for both kinds of content."""
    return averages(tally_watch_time(events, flags))


def average_watch_time_all_users(
    events: Iterable[Event], flags: Mapping[str, bool]
) -> Dict[str, float]:
    """Return both averages taken over every user counted in either category."""
    tally = tally_watch_time(events, flags)
    users = set(tally["ai_content"]) | set(tally["non_ai_content"])
    return {
        key: sum(tally[key].values()) / len(users) if users else 0.0 for key in _KEYS
    }


def _two_decimals(total: int, count: int) -> str:
    """Format total / count with halves rounded up, using integers only."""
    if count == 0:
        return "0.00"
    hundredths = (200 * total + count) // (2 * count)
    return f"{hundredths // 100}.{hundredths % 100:02d}"


def _parse_count(line: str) -> int:
    text = line.strip()
    if not _is_number_text(text):
        raise ValueError(f"expected a line count, got {line!r}")
    return int(text)


def report_from_text(text: str) -> str:
    """Read the text input format and return the two output lines."""
    lines = text.rstrip().splitlines()
    if not lines:
        raise ValueError("empty input")

    n = _parse_count(lines[0])
    if len(lines) < n + 2:
        raise ValueError("input ends before the flag count")
    events: List[Event] = []
    for line in lines[1 : n + 1]:
        fields = line.split()
        if len(fields) == 3:  # blank duration
            fields.append("")
        if len(fields) != 4:
            raise ValueError(f"bad view line: {line!r}")
        events.append((fields[0], fields[1], fields[2], fields[3]))

    m = _parse_count(lines[n + 1])
    flag_lines = lines[n + 2 :]
    if len(flag_lines) != m:
        raise ValueError(f"expected {m} flag lines, got {len(flag_lines)}")
    flags: Dict[str, bool] = {}
    for line in flag_lines:
        fields = line.split()
        if len(fields) != 2 or fields[1] not in ("true", "false"):
            raise ValueError(f"bad flag line: {line!r}")
        flag = fields[1] == "true"
        if flags.setdefault(fields[0], flag) != flag:
            raise ValueError(f"conflicting flags for {fields[0]!r}")

    tally = tally_watch_time(events, flags)
    return "\n".join(
        f"{key}: {_two_decimals(sum(tally[key].values()), len(tally[key]))}"
        for key in _KEYS
    )


_QUERY = """
WITH per_user AS (
    SELECT c.is_ai AS is_ai, v.user_id AS user_id, SUM(v.duration) AS total
    FROM views AS v
    JOIN content AS c ON c.content_id = v.content_id
    WHERE v.duration BETWEEN 0 AND 200000  -- NULL fails this test too
    GROUP BY c.is_ai, v.user_id
)
SELECT is_ai, AVG(total) FROM per_user GROUP BY is_ai
"""


def sql_average_watch_time(
    events: Iterable[Event], flags: Mapping[str, bool]
) -> Dict[str, float]:
    """Return the same result as average_watch_time, computed by a SQL query."""
    _check_flags(flags)
    db = sqlite3.connect(":memory:")
    try:
        db.execute("CREATE TABLE views (user_id TEXT, content_id TEXT, duration INTEGER)")
        db.execute("CREATE TABLE content (content_id TEXT PRIMARY KEY, is_ai INTEGER)")
        db.executemany(
            "INSERT INTO views VALUES (?, ?, ?)",
            ((u, c, _parse_duration(d)) for u, _t, c, d in events),
        )
        db.executemany("INSERT INTO content VALUES (?, ?)", flags.items())
        result = {key: 0.0 for key in _KEYS}
        for is_ai, mean in db.execute(_QUERY):
            result["ai_content" if is_ai else "non_ai_content"] = mean
        return result
    finally:
        db.close()


if __name__ == "__main__":
    import sys

    print(report_from_text(sys.stdin.read()))
