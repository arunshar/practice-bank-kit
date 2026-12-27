"""Log aggregation: parse raw event lines, count each event once, and build ranked reports.

Every report shares one pipeline: parse the lines, choose the entries that count, add them up
per (category, user), and rank the users inside each category.
"""
from __future__ import annotations

import re
import zlib
from collections import Counter, deque
from datetime import datetime, timedelta, timezone
from heapq import nsmallest
from typing import Callable, Iterable, Iterator, NamedTuple, Optional

MAX_DIGITS = 18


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


RankKey = Callable[[ReportRow], tuple]


class _Totals:
    """Running event counts and amounts, grouped by category and then by user."""

    def __init__(self) -> None:
        self._groups: dict[str, dict[str, list[int]]] = {}

    def add(self, entry: LogEntry) -> None:
        """Count one entry."""
        users = self._groups.setdefault(entry.category, {})
        cell = users.setdefault(entry.user, [0, 0])
        cell[0] += 1
        cell[1] += entry.amount

    def top(self, k: int, key: RankKey) -> list[ReportRow]:
        """Return the k best rows of each category, with the categories in text order."""
        rows: list[ReportRow] = []
        for category, users in sorted(self._groups.items(), key=lambda item: item[0]):
            candidates = (ReportRow(category, user, events, total)
                          for user, (events, total) in users.items())
            rows.extend(nsmallest(k, candidates, key=key))
        return rows


def _rank_by_total(row: ReportRow) -> tuple:
    return (-row.total, row.user)


def _rank_by_events(row: ReportRow) -> tuple:
    return (-row.events, -row.total, row.user)


def _require_int(name: str, value: int, minimum: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}, got {value!r}")


def _require_lines(lines: Iterable[str]) -> None:
    if isinstance(lines, str):
        raise ValueError("lines must be an iterable of strings, not a single string")


def _to_number(text: str) -> Optional[int]:
    """Convert 1 to MAX_DIGITS ASCII digits to an int, or return None."""
    if len(text) > MAX_DIGITS or not (text.isascii() and text.isdigit()):
        return None
    return int(text)


def parse_line(line: str) -> Optional[LogEntry]:
    """Return the entry on a valid line, or None when the line is damaged or blank."""
    fields = line.split()
    if len(fields) != 5:
        return None
    raw_timestamp, event_id, user, category, raw_amount = fields
    timestamp = _to_number(raw_timestamp)
    amount = _to_number(raw_amount)
    if timestamp is None or amount is None:
        return None
    return LogEntry(timestamp, event_id, user, category, amount)


def _parse_all(lines: Iterable[str]) -> Iterator[LogEntry]:
    """Yield the valid entries in stream order."""
    _require_lines(lines)
    for line in lines:
        entry = parse_line(line)
        if entry is not None:
            yield entry


def _unique(entries: Iterable[LogEntry]) -> Iterator[LogEntry]:
    """Yield the first entry of each event id."""
    seen: set[str] = set()
    for entry in entries:
        if entry.event_id not in seen:
            seen.add(entry.event_id)
            yield entry


def _aggregate(entries: Iterable[LogEntry], k: int, key: RankKey = _rank_by_total) -> list[ReportRow]:
    totals = _Totals()
    for entry in entries:
        totals.add(entry)
    return totals.top(k, key)


def build_report(lines: Iterable[str], k: int) -> list[ReportRow]:
    """Return the k users with the largest totals in each category."""
    _require_int("k", k, 1)
    return _aggregate(_unique(_parse_all(lines)), k)


def summarize_by_user(lines: Iterable[str]) -> list[UserRow]:
    """Return one row per user over all categories, largest total first."""
    totals: dict[str, list[int]] = {}
    for entry in _unique(_parse_all(lines)):
        cell = totals.setdefault(entry.user, [0, 0])
        cell[0] += 1
        cell[1] += entry.amount
    rows = (UserRow(user, events, total) for user, (events, total) in totals.items())
    return sorted(rows, key=lambda row: (-row.total, row.user))


def build_report_by_events(lines: Iterable[str], k: int) -> list[ReportRow]:
    """Return the k most active users in each category, ranked by their number of events."""
    _require_int("k", k, 1)
    return _aggregate(_unique(_parse_all(lines)), k, _rank_by_events)


def build_report_latest(lines: Iterable[str], k: int) -> list[ReportRow]:
    """Return the report when a repeated event id is a correction of the earlier line."""
    _require_int("k", k, 1)
    latest: dict[str, LogEntry] = {}
    for entry in _parse_all(lines):
        current = latest.get(entry.event_id)
        if current is None or entry.timestamp >= current.timestamp:
            latest[entry.event_id] = entry
    return _aggregate(latest.values(), k)


def build_report_between(lines: Iterable[str], k: int, start: int, end: int) -> list[ReportRow]:
    """Return the report for the events with start <= timestamp < end."""
    _require_int("k", k, 1)
    if start > end:
        raise ValueError(f"start {start} must not be after end {end}")
    in_range = (entry for entry in _parse_all(lines) if start <= entry.timestamp < end)
    return _aggregate(_unique(in_range), k)


class LiveReport:
    """Keep the report data up to date while lines arrive one at a time."""

    def __init__(self, k: int) -> None:
        _require_int("k", k, 1)
        self._k = k
        self._seen: set[str] = set()
        self._totals = _Totals()

    def add(self, line: str) -> bool:
        """Take one line and return True when it changed the report data."""
        entry = parse_line(line)
        if entry is None or entry.event_id in self._seen:
            return False
        self._seen.add(entry.event_id)
        self._totals.add(entry)
        return True

    def report(self) -> list[ReportRow]:
        """Return the report over all the lines added so far."""
        return self._totals.top(self._k, _rank_by_total)


def _unique_within(entries: Iterable[LogEntry], window: int) -> Iterator[LogEntry]:
    """Yield the entries that count when an id is remembered for `window` time units."""
    recent: deque[LogEntry] = deque()
    recent_ids: set[str] = set()
    for entry in entries:
        if recent and entry.timestamp < recent[-1].timestamp:
            raise ValueError(f"timestamp {entry.timestamp} is out of order")
        while recent and entry.timestamp - recent[0].timestamp > window:
            recent_ids.discard(recent.popleft().event_id)
        if entry.event_id in recent_ids:
            continue
        recent.append(entry)
        recent_ids.add(entry.event_id)
        yield entry


def build_report_short_memory(lines: Iterable[str], k: int, window: int) -> list[ReportRow]:
    """Return the report while remembering each counted event id for only `window` time units."""
    _require_int("k", k, 1)
    _require_int("window", window, 0)
    return _aggregate(_unique_within(_parse_all(lines), window), k)


def check_quality(lines: Iterable[str]) -> Quality:
    """Return the number of kept, repeated, damaged and blank lines."""
    _require_lines(lines)
    seen: set[str] = set()
    repeated = damaged = blank = 0
    for line in lines:
        entry = parse_line(line)
        if entry is None:
            if line.strip():
                damaged += 1
            else:
                blank += 1
        elif entry.event_id in seen:
            repeated += 1
        else:
            seen.add(entry.event_id)
    return Quality(len(seen), repeated, damaged, blank)


class GroupRow(NamedTuple):
    """One group's event count and newest timestamp."""

    name: str
    events: int
    last_seen: int


def keep_latest(events: Iterable[tuple[str, int]]) -> list[tuple[str, int]]:
    """Return one pair per event id with its largest timestamp."""
    newest: dict[str, int] = {}
    for event_id, timestamp in events:
        newest[event_id] = max(timestamp, newest.get(event_id, timestamp))
    return list(newest.items())


def _user_actions(logs: Iterable[str]) -> Iterator[list[str]]:
    _require_lines(logs)
    return (fields for fields in map(str.split, logs) if len(fields) == 2)


def _as_dicts(counts: dict[str, Counter]) -> dict[str, dict[str, int]]:
    return {user: dict(actions) for user, actions in counts.items()}


def count_by_user(logs: Iterable[str]) -> dict[str, dict[str, int]]:
    """Return the number of each action for each user."""
    counts: dict[str, Counter] = {}
    for user, action in _user_actions(logs):
        counts.setdefault(user, Counter())[action] += 1
    return _as_dicts(counts)


def summarize_groups(lines: Iterable[str], group_by: str = "user",
                     sort_by: str = "count") -> list[GroupRow]:
    """Return one row per group, ranked by count or by recency."""
    if group_by not in {"user", "category"}:
        raise ValueError(f"unknown group_by {group_by!r}")
    if sort_by not in {"count", "recent"}:
        raise ValueError(f"unknown sort_by {sort_by!r}")
    times: dict[str, list[int]] = {}
    for entry in _unique(_parse_all(lines)):
        times.setdefault(getattr(entry, group_by), []).append(entry.timestamp)
    rows = [GroupRow(name, len(seen), max(seen)) for name, seen in times.items()]
    if sort_by == "count":
        return sorted(rows, key=lambda row: (-row.events, row.name))
    return sorted(rows, key=lambda row: (-row.last_seen, row.name))


class EventHistory:
    """Keep every version of each event."""

    def __init__(self) -> None:
        self._versions: dict[str, list[tuple[int, str]]] = {}

    def add(self, event_id: str, timestamp: int, value: str) -> None:
        self._versions.setdefault(event_id, []).append((timestamp, value))

    def current(self, event_id: str) -> Optional[tuple[int, str]]:
        """Return the version with the largest timestamp."""
        versions = self._versions.get(event_id)
        if not versions:
            return None
        return max(reversed(versions), key=lambda version: version[0])

    def rollback(self, event_id: str) -> bool:
        """Return True when a version was removed."""
        versions = self._versions.get(event_id)
        if not versions:
            return False
        versions.pop()
        return True

    def history(self, event_id: str) -> list[tuple[int, str]]:
        """Return the versions, oldest add first."""
        return list(self._versions.get(event_id, []))


def to_epoch_seconds(text: str) -> Optional[int]:
    """Return the UTC seconds of a timestamp with a zone, or None."""
    shape = r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(Z|[+-]([01][0-9]|2[0-3]):[0-5][0-9])"
    if not re.fullmatch(shape, text):
        return None
    try:
        local = datetime.strptime(text[:19], "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return None
    offset = timedelta()
    if text[19] != "Z":
        offset = timedelta(hours=int(text[20:22]), minutes=int(text[23:25]))
        if text[19] == "-":
            offset = -offset
    since = local - datetime(1970, 1, 1) - offset
    return since // timedelta(seconds=1)


def split_counts(logs: Iterable[str], parts: int,
                 hot_users: Iterable[str] = ()) -> list[dict[str, dict[str, int]]]:
    """Return one count table per machine."""
    _require_int("parts", parts, 1)
    if isinstance(hot_users, str):
        raise ValueError("hot_users must be a collection of names")
    hot = set(hot_users)
    sent: Counter = Counter()
    tables: list[dict[str, Counter]] = [{} for _ in range(parts)]
    for user, action in _user_actions(logs):
        if user in hot:
            index = sent[user] % parts
            sent[user] += 1
        else:
            index = zlib.crc32(user.encode("utf-8", "surrogatepass")) % parts
        tables[index].setdefault(user, Counter())[action] += 1
    return [_as_dicts(table) for table in tables]


def merge_counts(tables: Iterable[dict[str, dict[str, int]]]) -> dict[str, dict[str, int]]:
    """Return the sum of the tables."""
    merged: dict[str, Counter] = {}
    for table in tables:
        for user, actions in table.items():
            merged.setdefault(user, Counter()).update(actions)
    return _as_dicts(merged)
