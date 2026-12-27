"""Log processing by priority and time window, added to a small existing codebase."""

from bisect import insort
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass

# ---------------------------------------------------------------------------
# Existing code. question.md shows it as models.py, parser.py and report.py.
# ---------------------------------------------------------------------------

PRIORITY_ORDER = ("FATAL", "ERROR", "WARN", "INFO", "DEBUG")


@dataclass(frozen=True)
class LogRecord:
    """One log entry. The class does not check its values."""

    timestamp: int
    priority: str
    service: str
    message: str


def parse_line(line: str) -> LogRecord:
    """Return the record in one `timestamp|priority|service|message` line."""
    parts = line.strip().split("|", 3)
    if len(parts) != 4:
        raise ValueError("a log line needs four fields")
    stamp, priority, service, message = (part.strip() for part in parts)
    if not (stamp.isascii() and stamp.isdigit()):
        raise ValueError("the timestamp must be a whole number of seconds")
    priority = priority.upper()
    if priority not in PRIORITY_ORDER:
        raise ValueError(f"unknown priority {priority!r}")
    return LogRecord(int(stamp), priority, service, message)


def parse_log(text: str) -> list[LogRecord]:
    """Return the records of a log text in line order, without blank lines."""
    return [parse_line(line) for line in text.splitlines() if line.strip()]


def format_record(record: LogRecord) -> str:
    """Return the record as one log line."""
    return f"{record.timestamp}|{record.priority}|{record.service}|{record.message}"


# ---------------------------------------------------------------------------
# New code.
# ---------------------------------------------------------------------------

_RANK = {priority: rank for rank, priority in enumerate(PRIORITY_ORDER)}


def _check_int(value: int, name: str, minimum: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}")


def _check_priority(priority: str) -> None:
    if not isinstance(priority, str) or priority not in _RANK:
        raise ValueError(f"unknown priority {priority!r}")


def _check_record(record: LogRecord) -> None:
    _check_int(record.timestamp, "timestamp", 0)
    _check_priority(record.priority)


def _timestamp(record: LogRecord) -> int:
    return record.timestamp


def group_by_priority(records: Iterable[LogRecord]) -> dict[str, list[LogRecord]]:
    """Part 1: Return every priority level with its records.

    Keys follow PRIORITY_ORDER, and a level without records maps to an empty
    list. Each list is in time order, and equal timestamps keep input order.
    Raise ValueError when a record has a bad timestamp or priority.
    """
    # Creating all keys first fixes both the key order and the empty levels.
    groups: dict[str, list[LogRecord]] = {level: [] for level in PRIORITY_ORDER}
    for record in records:
        _check_record(record)
        groups[record.priority].append(record)
    for group in groups.values():
        group.sort(key=_timestamp)  # list.sort is stable, so ties keep input order
    return groups


def check_grouping(group: Callable[[list[LogRecord]], dict[str, list[LogRecord]]]) -> bool:
    """Part 2: Return whether the given function obeys every rule of Part 1.

    An unexpected exception inside the function also counts as a failure.
    """
    # 10 comes after 5 as a number and before it as text.
    late_info = LogRecord(10, "INFO", "web", "late")
    late_error = LogRecord(10, "ERROR", "db", "late")
    # Neither the services nor the messages of the ties are in sorted order,
    # upward or downward.
    tie_first = LogRecord(5, "ERROR", "db", "m")
    tie_second = LogRecord(5, "ERROR", "web", "z")
    tie_third = LogRecord(5, "ERROR", "api", "a")
    early_error = LogRecord(0, "ERROR", "db", "early")
    fatal = LogRecord(7, "FATAL", "db", "down")
    debug = LogRecord(6, "DEBUG", "api", "trace")
    warn = LogRecord(8, "WARN", "api", "slow")

    def expect(records: list[LogRecord], filled: dict[str, list[LogRecord]]) -> bool:
        given = list(records)
        result = group(given)
        wanted = {level: filled.get(level, []) for level in PRIORITY_ORDER}
        # Dictionary equality ignores key order, so the order has its own check.
        return result == wanted and list(result) == list(PRIORITY_ORDER) and given == records

    def rejects(bad: LogRecord) -> bool:
        # A function may check only the first or only the last record.
        for records in ([bad, fatal, warn], [fatal, bad, warn], [fatal, warn, bad]):
            try:
                group(records)
            except ValueError:
                continue
            return False
        return True

    try:
        return (
            expect([], {})
            and expect([late_info], {"INFO": [late_info]})
            and expect(
                [
                    late_info, late_error, debug, tie_first, warn, tie_second,
                    tie_first, tie_third, fatal, early_error,
                ],
                {
                    "FATAL": [fatal],
                    # The tie pattern must differ from its own reverse.
                    "ERROR": [
                        early_error, tie_first, tie_second, tie_first, tie_third, late_error,
                    ],
                    "WARN": [warn],
                    "INFO": [late_info],
                    "DEBUG": [debug],
                },
            )
            and rejects(LogRecord(1, "NOTICE", "web", "unknown level"))
            and rejects(LogRecord(1, "error", "web", "wrong case"))
            and rejects(LogRecord(1, None, "web", "no level"))
            and rejects(LogRecord(-1, "INFO", "web", "negative time"))
            and rejects(LogRecord(True, "INFO", "web", "boolean time"))
            and rejects(LogRecord(1.0, "INFO", "web", "float time"))
        )
    except Exception:  # any crash of the function under test is a failure
        return False


def logs_in_window(records: Iterable[LogRecord], at: int, window_seconds: int) -> list[LogRecord]:
    """Part 3: Return the records in the fixed window that contains the time `at`.

    Windows start at whole multiples of window_seconds. A window holds its
    start and does not hold its end. The result is in time order, and equal
    timestamps keep input order. Raise ValueError on a bad argument or record.
    """
    _check_int(at, "at", 0)
    _check_int(window_seconds, "window_seconds", 1)
    start = at - at % window_seconds
    end = start + window_seconds
    found = []
    for record in records:
        _check_record(record)
        if start <= record.timestamp < end:
            found.append(record)
    found.sort(key=_timestamp)
    return found


def logs_in_trailing_window(
    records: Iterable[LogRecord], at: int, window_seconds: int
) -> list[LogRecord]:
    """Variant 1: Return the records of the last window_seconds seconds up to `at`.

    A record at `at` counts, and a record at `at - window_seconds` does not.
    Order and errors follow logs_in_window.
    """
    _check_int(at, "at", 0)
    _check_int(window_seconds, "window_seconds", 1)
    found = []
    for record in records:
        _check_record(record)
        if at - window_seconds < record.timestamp <= at:
            found.append(record)
    found.sort(key=_timestamp)
    return found


def logs_in_priority_windows(
    records: Iterable[LogRecord], at: int, seconds_by_priority: Mapping[str, int]
) -> dict[str, list[LogRecord]]:
    """Variant 2: Return the groups of Part 1 with a trailing window per level.

    seconds_by_priority must hold exactly the levels of PRIORITY_ORDER. Raise
    ValueError otherwise, and on a bad time, length or record.
    """
    _check_int(at, "at", 0)
    if set(seconds_by_priority) != set(PRIORITY_ORDER):
        raise ValueError("seconds_by_priority must hold every priority level and no other key")
    for seconds in seconds_by_priority.values():
        _check_int(seconds, "window length", 1)
    groups = group_by_priority(records)
    return {
        level: [r for r in group if at - seconds_by_priority[level] < r.timestamp <= at]
        for level, group in groups.items()
    }


class LogArchive:
    """Variant 3: Answer many fixed-window questions while records arrive in any order."""

    def __init__(self, window_seconds: int) -> None:
        """Create an empty archive. Raise ValueError when window_seconds is below 1."""
        _check_int(window_seconds, "window_seconds", 1)
        self._window_seconds = window_seconds
        # Window number -> records of that window in time order.
        self._windows: dict[int, list[LogRecord]] = {}

    def add(self, record: LogRecord) -> None:
        """Store one record. A bad record raises ValueError and changes nothing."""
        _check_record(record)
        window = self._windows.setdefault(record.timestamp // self._window_seconds, [])
        # insort places an equal key after the existing ones, so ties keep add order.
        insort(window, record, key=_timestamp)

    def window(self, at: int, least_urgent: str = "DEBUG") -> list[LogRecord]:
        """Return the records in the window of `at` that are at least as urgent as given.

        Records are in time order, and equal timestamps keep the order of the
        add calls. Raise ValueError on a bad time or priority.
        """
        _check_int(at, "at", 0)
        _check_priority(least_urgent)
        limit = _RANK[least_urgent]
        # get() keeps a question about a silent window from creating an entry.
        window = self._windows.get(at // self._window_seconds, [])
        return [record for record in window if _RANK[record.priority] <= limit]
