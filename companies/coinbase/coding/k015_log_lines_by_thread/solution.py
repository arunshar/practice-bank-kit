"""Reference solution for k015: Parse a log file and group entries by thread."""
from __future__ import annotations

import heapq
import re
from datetime import date
from typing import Iterable, Iterator, NamedTuple, Optional


class LogEntry(NamedTuple):
    """One valid log line. The timestamp keeps the exact text of the line."""

    timestamp: str
    thread_id: str
    level: str
    message: str


class ThreadGroup(NamedTuple):
    """One thread id and its entries, from the earliest to the latest."""

    thread_id: str
    entries: list[LogEntry]


# An entry together with its time in milliseconds. The time is only used for ordering.
_Timed = tuple[int, LogEntry]

# [0-9] is used on purpose, because \d also accepts digits of other scripts.
_STAMP = re.compile(
    r"([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})\.([0-9]{3})"
    r"(?:Z|([+-])([0-9]{2}):([0-9]{2}))"
)
_LINE = re.compile(r"([^ ]+) \[([^\[\]\r\n]+)\] ([A-Z]+)(?: (.*))?")


# ---------------------------------------------------------------- parsing

def _to_millis(stamp: str, allow_offset: bool = False) -> Optional[int]:
    """Turn a timestamp into milliseconds on one shared UTC scale, or None when it is bad."""
    match = _STAMP.fullmatch(stamp) if isinstance(stamp, str) else None
    if match is None:
        return None
    year, month, day, hour, minute, second, milli = (int(match[i]) for i in range(1, 8))
    if hour > 23 or minute > 59 or second > 59:
        return None
    try:
        days = date(year, month, day).toordinal()  # this rejects 30 February and year 0
    except ValueError:
        return None
    minutes = (days * 24 + hour) * 60 + minute
    if match[8] is not None:
        off_hour, off_minute = int(match[9]), int(match[10])
        if not allow_offset or off_hour > 23 or off_minute > 59:
            return None
        offset = off_hour * 60 + off_minute
        # 12:00+02:00 is 10:00 UTC, so a plus sign is subtracted.
        minutes += -offset if match[8] == "+" else offset
    return (minutes * 60 + second) * 1000 + milli


def _strip_line_end(line: str) -> str:
    """Remove one trailing line break and keep every other space."""
    if line.endswith("\r\n"):
        return line[:-2]
    return line[:-1] if line.endswith("\n") else line


def _parse(line: str, allow_offset: bool = False) -> Optional[_Timed]:
    match = _LINE.fullmatch(_strip_line_end(line))
    if match is None:
        return None
    time = _to_millis(match[1], allow_offset)
    if time is None:
        return None
    return time, LogEntry(match[1], match[2], match[3], match[4] or "")


def parse_line(line: str) -> Optional[LogEntry]:
    """Return the LogEntry for a valid line, or None for a blank or damaged line."""
    parsed = _parse(line)
    return None if parsed is None else parsed[1]


def _check_lines(lines: Iterable[str]) -> None:
    if isinstance(lines, str):
        raise ValueError("lines must be an iterable of lines, not one string")


def _timed_entries(lines: Iterable[str], allow_offset: bool = False) -> Iterator[_Timed]:
    _check_lines(lines)
    for line in lines:
        parsed = _parse(line, allow_offset)
        if parsed is not None:
            yield parsed


# ---------------------------------------------------------------- base problem

def _group(timed: Iterable[_Timed]) -> list[ThreadGroup]:
    """Sort once by time, then deal the entries out to their threads."""
    # The sort is stable, so entries with equal times stay in file order.
    # The key leaves the entry out, or equal times would be ordered by thread and message.
    ordered = sorted(timed, key=lambda pair: pair[0])
    groups: dict[str, list[LogEntry]] = {}
    for _, entry in ordered:
        groups.setdefault(entry.thread_id, []).append(entry)
    # A dict keeps insertion order, so the thread with the earliest entry is first.
    return [ThreadGroup(thread_id, entries) for thread_id, entries in groups.items()]


def group_by_thread(lines: Iterable[str]) -> list[ThreadGroup]:
    """Return one ThreadGroup for each thread id, with its entries in time order.

    The group with the earliest entry comes first. Equal times keep file order.
    """
    return _group(_timed_entries(lines))


def bad_line_numbers(lines: Iterable[str]) -> list[int]:
    """Return the 1-based numbers of the lines that are damaged. Blank lines do not count."""
    _check_lines(lines)
    return [number for number, line in enumerate(lines, start=1)
            if line.strip() and _parse(line) is None]


# ---------------------------------------------------------------- variants

def group_with_continuations(lines: Iterable[str]) -> list[ThreadGroup]:
    """Like group_by_thread, but a line that is not valid belongs to the valid line above it.

    Its text is added to that entry's message after a newline character.
    """
    _check_lines(lines)
    blocks: list[tuple[int, LogEntry, list[str]]] = []
    for line in lines:
        parsed = _parse(line)
        if parsed is not None:
            blocks.append((parsed[0], parsed[1], [parsed[1].message]))
        elif blocks:
            blocks[-1][2].append(_strip_line_end(line))
        # A continuation before the first valid line has no owner, so it is dropped.
    return _group((time, entry._replace(message="\n".join(parts)))
                  for time, entry, parts in blocks)


def group_between(lines: Iterable[str], start: str, end: str) -> list[ThreadGroup]:
    """Like group_by_thread, for entries with start <= timestamp < end only."""
    low, high = _to_millis(start), _to_millis(end)
    if low is None or high is None:
        raise ValueError("start and end must be valid timestamps")
    if low > high:
        raise ValueError("start must not be after end")
    return _group(pair for pair in _timed_entries(lines) if low <= pair[0] < high)


def group_with_offsets(lines: Iterable[str]) -> list[ThreadGroup]:
    """Like group_by_thread, but a timestamp may end in Z or in an offset such as +02:00."""
    return _group(_timed_entries(lines, allow_offset=True))


# ---------------------------------------------------------------- follow-ups

def longest_gaps(lines: Iterable[str]) -> dict[str, int]:
    """Return the longest silence of each thread, in milliseconds.

    A silence is the time between two neighboring entries of one thread. A thread with
    one entry has the value 0.
    """
    last_time: dict[str, int] = {}
    longest: dict[str, int] = {}
    for time, entry in sorted(_timed_entries(lines), key=lambda pair: pair[0]):
        thread_id = entry.thread_id
        gap = time - last_time.get(thread_id, time)
        longest[thread_id] = max(longest.get(thread_id, 0), gap)
        last_time[thread_id] = time
    return longest


def merge_sources(sources: Iterable[Iterable[str]]) -> Iterator[LogEntry]:
    """Yield the valid entries of all sources in time order.

    Each source must already be in time order, and a source that goes back in time raises
    ValueError. For equal times, the source that was given first comes first.
    """
    if isinstance(sources, str):
        raise ValueError("sources must be an iterable of sources")
    source_list = list(sources)
    for source in source_list:
        _check_lines(source)

    def keyed(index: int, source: Iterable[str]) -> Iterator[tuple[int, int, LogEntry]]:
        previous: Optional[int] = None
        for time, entry in _timed_entries(source):
            if previous is not None and time < previous:
                raise ValueError(f"source {index} is not in time order")
            previous = time
            yield time, index, entry

    streams = [keyed(index, source) for index, source in enumerate(source_list)]
    # heapq.merge holds one waiting entry per source.
    merged = heapq.merge(*streams, key=lambda item: (item[0], item[1]))
    return (entry for _, _, entry in merged)


class LiveLog:
    """Puts a live stream of lines in time order when lines may arrive a little late.

    A valid line may be at most max_late_ms older than the newest line seen so far. An
    older one is left out, and the attribute too_late counts it.
    """

    def __init__(self, max_late_ms: int) -> None:
        if isinstance(max_late_ms, bool) or not isinstance(max_late_ms, int) or max_late_ms < 0:
            raise ValueError("max_late_ms must be an integer of at least 0")
        self.too_late = 0
        self._max_late = max_late_ms
        self._newest: Optional[int] = None
        self._arrivals = 0
        self._waiting: list[tuple[int, int, LogEntry]] = []  # a heap by time, then arrival
        self._finished = False

    def add(self, line: str) -> list[LogEntry]:
        """Take one line and return, in time order, the entries that can no longer be overtaken."""
        if self._finished:
            raise ValueError("the log is already finished")
        parsed = _parse(line)
        if parsed is None:
            return []
        time, entry = parsed
        if self._newest is not None and time < self._newest - self._max_late:
            self.too_late += 1
            return []
        self._newest = time if self._newest is None else max(self._newest, time)
        heapq.heappush(self._waiting, (time, self._arrivals, entry))
        self._arrivals += 1
        # A later arrival with exactly the limit time belongs after the ones waiting now,
        # so an entry at the limit is already safe.
        limit = self._newest - self._max_late
        released: list[LogEntry] = []
        while self._waiting and self._waiting[0][0] <= limit:
            released.append(heapq.heappop(self._waiting)[2])
        return released

    def finish(self) -> list[LogEntry]:
        """End the stream and return the entries that were still held, in time order."""
        self._finished = True
        released = [entry for _, _, entry in sorted(self._waiting, key=lambda item: item[:2])]
        self._waiting.clear()
        return released
