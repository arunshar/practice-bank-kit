"""Reference solution for a020: Log aggregation and group-by report."""
from __future__ import annotations

import re
import zlib
from collections import deque
from datetime import datetime, timezone
from heapq import nsmallest
from typing import Callable, Iterable, Iterator, NamedTuple, Optional

MAX_DIGITS = 18
_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
# [0-9] and not \d, because \d also matches digits from other scripts.
_STAMP = re.compile(r"([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})"
                    r"(?:Z|([+-])([0-9]{2}):([0-9]{2}))")


class LogEntry(NamedTuple):
    """One valid log line."""

    timestamp: int
    event_id: str
    user: str
    category: str
    amount: int


class ReportRow(NamedTuple):
    """One user's numbers inside one category."""

    category: str
    user: str
    events: int
    total: int


class UserRow(NamedTuple):
    """One user's numbers over all categories."""

    user: str
    events: int
    total: int


class Quality(NamedTuple):
    """How many lines were kept, repeated, damaged and blank."""

    kept: int
    repeated: int
    damaged: int
    blank: int


class GroupRow(NamedTuple):
    """One group's event count and newest timestamp."""

    name: str
    events: int
    last_seen: int


# totals[category][user] == [events, total]
_Totals = dict[str, dict[str, list[int]]]


# ---------------------------------------------------------------- checks and parsing

def _check_whole(name: str, number: int, least: int) -> None:
    """Reject anything that is not an int of at least `least`. A bool is rejected too."""
    if isinstance(number, bool) or not isinstance(number, int) or number < least:
        raise ValueError(f"{name} must be an integer of at least {least}, got {number!r}")


def _parse_number(text: str) -> Optional[int]:
    """Read 1 to MAX_DIGITS ASCII digits. str.isdigit alone would also accept other scripts."""
    if len(text) <= MAX_DIGITS and text.isascii() and text.isdigit():
        return int(text)
    return None


def parse_line(line: str) -> Optional[LogEntry]:
    """Return the LogEntry for a valid line, or None for a damaged or blank line."""
    fields = line.split()
    if len(fields) != 5:
        return None
    timestamp, amount = _parse_number(fields[0]), _parse_number(fields[4])
    if timestamp is None or amount is None:  # 0 is valid, so test for None explicitly
        return None
    return LogEntry(timestamp, fields[1], fields[2], fields[3], amount)


def _check_lines(lines: Iterable[str]) -> None:
    if isinstance(lines, str):
        raise ValueError("lines must be an iterable of lines, not one string")


def _valid_entries(lines: Iterable[str]) -> Iterator[LogEntry]:
    _check_lines(lines)
    for line in lines:
        entry = parse_line(line)
        if entry is not None:
            yield entry


def _first_entries(lines: Iterable[str]) -> Iterator[LogEntry]:
    """Yield the first valid entry of each event id, in stream order."""
    seen: set[str] = set()
    for entry in _valid_entries(lines):
        if entry.event_id not in seen:
            seen.add(entry.event_id)
            yield entry


# ---------------------------------------------------------------- grouping and ranking

def _add_entry(totals: _Totals, entry: LogEntry) -> None:
    cell = totals.setdefault(entry.category, {}).setdefault(entry.user, [0, 0])
    cell[0] += 1
    cell[1] += entry.amount


def _by_total(row: ReportRow) -> tuple[int, str]:
    return (-row.total, row.user)


def _by_events(row: ReportRow) -> tuple[int, str]:
    return (-row.events, row.user)


def _top_rows(totals: _Totals, k: int,
              key: Callable[[ReportRow], tuple[int, str]] = _by_total) -> list[ReportRow]:
    """Take categories in text order, and the k best users of each one."""
    report: list[ReportRow] = []
    for category in sorted(totals):
        rows = (ReportRow(category, user, events, total)
                for user, (events, total) in totals[category].items())
        report.extend(nsmallest(k, rows, key=key))  # keeps at most k rows, returns them sorted
    return report


def _report(entries: Iterable[LogEntry], k: int,
            key: Callable[[ReportRow], tuple[int, str]] = _by_total) -> list[ReportRow]:
    totals: _Totals = {}
    for entry in entries:
        _add_entry(totals, entry)
    return _top_rows(totals, k, key)


# ---------------------------------------------------------------- base problem and variants

def build_report(lines: Iterable[str], k: int) -> list[ReportRow]:
    """Return the k users with the largest totals in each category.

    Categories go in text order, totals go from largest to smallest, and tied totals go by user name.
    Each event id counts once, through its first valid line.
    """
    _check_whole("k", k, 1)
    return _report(_first_entries(lines), k)


def summarize_by_user(lines: Iterable[str]) -> list[UserRow]:
    """Return one row per user over all categories, largest total first, ties by user name."""
    totals: dict[str, list[int]] = {}
    for entry in _first_entries(lines):
        cell = totals.setdefault(entry.user, [0, 0])
        cell[0] += 1
        cell[1] += entry.amount
    rows = [UserRow(user, events, total) for user, (events, total) in totals.items()]
    return sorted(rows, key=lambda row: (-row.total, row.user))


def build_report_by_events(lines: Iterable[str], k: int) -> list[ReportRow]:
    """Return the k users with the most events in each category, ties by user name."""
    _check_whole("k", k, 1)
    return _report(_first_entries(lines), k, _by_events)


def build_report_latest(lines: Iterable[str], k: int) -> list[ReportRow]:
    """Return the same report as build_report, but the line with the largest timestamp speaks for its event.

    When timestamps tie, the later line in the stream wins.
    """
    _check_whole("k", k, 1)
    latest: dict[str, LogEntry] = {}
    for entry in _valid_entries(lines):
        held = latest.get(entry.event_id)
        if held is None or entry.timestamp >= held.timestamp:
            latest[entry.event_id] = entry
    return _report(latest.values(), k)


def build_report_between(lines: Iterable[str], k: int, start: int, end: int) -> list[ReportRow]:
    """Return the report over the counted events with start <= timestamp < end."""
    _check_whole("k", k, 1)
    if start > end:
        raise ValueError(f"start {start} is after end {end}")
    return _report((e for e in _first_entries(lines) if start <= e.timestamp < end), k)


# ---------------------------------------------------------------- follow-ups

class LiveReport:
    """Accept log lines one at a time and give the current report on request."""

    def __init__(self, k: int) -> None:
        """Keep k users per category in each report."""
        _check_whole("k", k, 1)
        self._k = k
        self._seen: set[str] = set()
        self._totals: _Totals = {}

    def add(self, line: str) -> bool:
        """Take one line. Return True when it changed the report data, and False otherwise."""
        entry = parse_line(line)
        if entry is None or entry.event_id in self._seen:
            return False
        self._seen.add(entry.event_id)
        _add_entry(self._totals, entry)
        return True

    def report(self) -> list[ReportRow]:
        """Return the same rows as build_report on every line added so far."""
        return _top_rows(self._totals, self._k)


def _entries_with_window(lines: Iterable[str], window: int) -> Iterator[LogEntry]:
    """Forget an event id once its counted line is more than `window` old."""
    remembered: set[str] = set()
    by_age: deque[tuple[int, str]] = deque()  # counted lines, oldest first
    previous: Optional[int] = None
    for entry in _valid_entries(lines):
        if previous is not None and entry.timestamp < previous:
            raise ValueError(f"timestamp {entry.timestamp} comes after {previous}")
        previous = entry.timestamp
        while by_age and entry.timestamp - by_age[0][0] > window:
            remembered.remove(by_age.popleft()[1])
        if entry.event_id not in remembered:
            remembered.add(entry.event_id)
            by_age.append((entry.timestamp, entry.event_id))
            yield entry


def build_report_short_memory(lines: Iterable[str], k: int, window: int) -> list[ReportRow]:
    """Return the report when a line is ignored only if its event was counted at most `window` earlier.

    Raise ValueError when a valid line has a smaller timestamp than the valid line before it.
    """
    _check_whole("k", k, 1)
    _check_whole("window", window, 0)
    return _report(_entries_with_window(lines, window), k)


def check_quality(lines: Iterable[str]) -> Quality:
    """Return how many lines were kept, repeated an earlier event, were damaged, or were blank."""
    _check_lines(lines)
    seen: set[str] = set()
    repeated = damaged = blank = 0
    for line in lines:
        entry = parse_line(line)
        if entry is not None:
            if entry.event_id in seen:
                repeated += 1
            seen.add(entry.event_id)
        elif line.strip():
            damaged += 1
        else:
            blank += 1
    return Quality(len(seen), repeated, damaged, blank)


# ---------------------------------------------------------------- variants named by the source

def keep_latest(events: Iterable[tuple[str, int]]) -> list[tuple[str, int]]:
    """Return one (event_id, timestamp) pair per id, holding the largest timestamp of that id.

    The ids stay in the order of their first appearance.
    """
    latest: dict[str, int] = {}
    for event_id, timestamp in events:
        if event_id not in latest or timestamp > latest[event_id]:
            latest[event_id] = timestamp
    return list(latest.items())  # a dict keeps the order in which its keys first arrived


def _add_action(counts: dict[str, dict[str, int]], user: str, action: str, times: int = 1) -> None:
    actions = counts.setdefault(user, {})
    actions[action] = actions.get(action, 0) + times


def _pairs(logs: Iterable[str]) -> Iterator[tuple[str, str]]:
    """Yield (user, action) for every line with exactly two fields."""
    _check_lines(logs)
    for line in logs:
        fields = line.split()
        if len(fields) == 2:
            yield fields[0], fields[1]


def count_by_user(logs: Iterable[str]) -> dict[str, dict[str, int]]:
    """Return {user: {action: count}} for lines that read "user action"."""
    counts: dict[str, dict[str, int]] = {}
    for user, action in _pairs(logs):
        _add_action(counts, user, action)
    return counts


def summarize_groups(lines: Iterable[str], group_by: str = "user",
                     sort_by: str = "count") -> list[GroupRow]:
    """Return one GroupRow per user or per category, ranked by event count or by newest timestamp.

    Ties go by name. Each event id counts once, through its first valid line.
    """
    if group_by not in ("user", "category"):
        raise ValueError(f"group_by must be 'user' or 'category', got {group_by!r}")
    if sort_by not in ("count", "recent"):
        raise ValueError(f"sort_by must be 'count' or 'recent', got {sort_by!r}")
    groups: dict[str, list[int]] = {}  # name -> [events, last_seen]
    for entry in _first_entries(lines):
        name = entry.user if group_by == "user" else entry.category
        cell = groups.setdefault(name, [0, 0])
        cell[0] += 1
        cell[1] = max(cell[1], entry.timestamp)  # 0 is a safe start: timestamps are never negative
    rows = [GroupRow(name, events, last) for name, (events, last) in groups.items()]
    column = 1 if sort_by == "count" else 2
    return sorted(rows, key=lambda row: (-row[column], row.name))


class EventHistory:
    """Keep every version of each event, so that the newest write can be undone."""

    def __init__(self) -> None:
        # Each stack item is (version, best version up to and including this one).
        self._stacks: dict[str, list[tuple[tuple[int, str], tuple[int, str]]]] = {}

    def add(self, event_id: str, timestamp: int, value: str) -> None:
        """Record one version of an event."""
        stack = self._stacks.setdefault(event_id, [])
        version = (timestamp, value)
        best = version if not stack or timestamp >= stack[-1][1][0] else stack[-1][1]
        stack.append((version, best))

    def current(self, event_id: str) -> Optional[tuple[int, str]]:
        """Return the (timestamp, value) with the largest timestamp, or None for an unknown id."""
        stack = self._stacks.get(event_id)
        return stack[-1][1] if stack else None

    def rollback(self, event_id: str) -> bool:
        """Return True after removing the version added last, and False when there is none."""
        stack = self._stacks.get(event_id)
        if not stack:
            return False
        stack.pop()
        if not stack:
            del self._stacks[event_id]
        return True

    def history(self, event_id: str) -> list[tuple[int, str]]:
        """Return every (timestamp, value) still held for the id, oldest add first."""
        return [version for version, _ in self._stacks.get(event_id, [])]


def to_epoch_seconds(text: str) -> Optional[int]:
    """Return the seconds since 1970-01-01 UTC for a timestamp with a zone, or None if it is not valid."""
    match = _STAMP.fullmatch(text)
    if match is None:
        return None
    year, month, day, hour, minute, second = (int(part) for part in match.groups()[:6])
    sign, zone_hours, zone_minutes = match.groups()[6:]
    offset = 0
    if sign is not None:
        if int(zone_hours) > 23 or int(zone_minutes) > 59:
            return None
        offset = (int(zone_hours) * 60 + int(zone_minutes)) * 60
        if sign == "-":
            offset = -offset
    try:
        moment = datetime(year, month, day, hour, minute, second, tzinfo=timezone.utc)
    except ValueError:  # for example month 13 or 29 February in a common year
        return None
    return int((moment - _EPOCH).total_seconds()) - offset  # local time minus offset is UTC


def split_counts(logs: Iterable[str], parts: int,
                 hot_users: Iterable[str] = ()) -> list[dict[str, dict[str, int]]]:
    """Return one count table per machine, keeping each user on one machine unless the user is hot.

    The lines of a hot user are dealt to the machines in turn.
    """
    _check_whole("parts", parts, 1)
    if isinstance(hot_users, str):
        raise ValueError("hot_users must be a collection of names, not one string")
    hot = set(hot_users)
    turns: dict[str, int] = {}
    tables: list[dict[str, dict[str, int]]] = [{} for _ in range(parts)]
    for user, action in _pairs(logs):
        if user in hot:
            index = turns.get(user, 0)
            turns[user] = (index + 1) % parts
        else:
            # crc32 gives the same value in every process. The built-in hash of a str does not.
            index = zlib.crc32(user.encode("utf-8", "surrogatepass")) % parts
        _add_action(tables[index], user, action)
    return tables


def merge_counts(tables: Iterable[dict[str, dict[str, int]]]) -> dict[str, dict[str, int]]:
    """Return the sum of several count tables, leaving the inputs unchanged."""
    merged: dict[str, dict[str, int]] = {}
    for table in tables:
        for user, actions in table.items():
            for action, times in actions.items():
                _add_action(merged, user, action, times)
    return merged
