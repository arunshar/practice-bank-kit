"""p119: rank IP addresses by failed logins, and four variants."""

import sys
from collections import Counter, deque
from collections.abc import Iterable, Iterator, Sequence
from heapq import nsmallest

_STATUSES = ("failed", "success")


def rank_failed_logins(logs: Iterable[Sequence[str]]) -> list[str]:
    """Return every IP with a failed login, most failures first, ties by IP text.

    Each entry is [ip, machine, status]. Raise ValueError for an entry that does
    not hold three nonempty strings, or whose status is neither "failed" nor
    "success".
    """
    counts = Counter(ip for ip, _ in _failures(logs))
    # The negative count puts large counts first and keeps the IP text ascending.
    return sorted(counts, key=lambda ip: (-counts[ip], ip))


def rank_failed_pairs(logs: Iterable[Sequence[str]]) -> list[tuple[str, str, int]]:
    """Variant 1: return (ip, machine, failures) rows, most failures first.

    Ties go by IP text and then by machine text. Entries are checked as in
    rank_failed_logins.
    """
    counts = Counter(_failures(logs))
    rows = [(ip, machine, count) for (ip, machine), count in counts.items()]
    return sorted(rows, key=lambda row: (-row[2], row[0], row[1]))


def parse_login_lines(lines: Iterable[str]) -> tuple[list[tuple[str, str, str]], int]:
    """Variant 2: return the valid (ip, machine, status) entries and the skipped count.

    A valid line has exactly three fields separated by whitespace, and the last
    one is "failed" or "success". The count covers damaged and blank lines.
    """
    if isinstance(lines, str):
        raise ValueError("lines must hold one string per line")
    entries = []
    skipped = 0
    for line in lines:
        fields = line.split()
        if len(fields) == 3 and fields[2] in _STATUSES:
            entries.append((fields[0], fields[1], fields[2]))
        else:
            skipped += 1
    return entries, skipped


def top_failed_logins(logs: Iterable[Sequence[str]], k: int) -> list[str]:
    """Variant 3: return the first k items of rank_failed_logins, or all if fewer exist.

    Raise ValueError if k is not an integer of at least 1.
    """
    _require_int("k", k)
    counts = Counter(ip for ip, _ in _failures(logs))
    return nsmallest(k, counts, key=lambda ip: (-counts[ip], ip))


def find_bursts(
    events: Iterable[tuple[int, str, str]], window: int, threshold: int
) -> list[str]:
    """Variant 4: return, ascending, each IP with many failures in a short time.

    Each event is (time, ip, status), and times never decrease. An IP qualifies
    when `threshold` of its failures lie less than `window` seconds apart from
    first to last. Raise ValueError for a time that decreases or is not an integer,
    an unknown status, or a window or threshold that is not an integer of at least 1.
    """
    _require_int("window", window)
    _require_int("threshold", threshold)
    # A deque takes no limit above sys.maxsize, and no queue can grow that long.
    limit = min(threshold, sys.maxsize)
    recent: dict[str, deque[int]] = {}  # the newest `threshold` failure times per IP
    found: set[str] = set()
    previous = None
    for time, ip, status in events:
        if isinstance(time, bool) or not isinstance(time, int):
            raise ValueError(f"not an integer time: {time!r}")
        if previous is not None and time < previous:
            raise ValueError(f"time {time} comes after {previous}")
        previous = time
        if status not in _STATUSES:
            raise ValueError(f"unknown status: {status!r}")
        if status == "success" or ip in found:
            continue
        times = recent.setdefault(ip, deque(maxlen=limit))
        times.append(time)
        if len(times) == threshold and time - times[0] < window:
            found.add(ip)
            del recent[ip]
    return sorted(found)


def _failures(logs: Iterable[Sequence[str]]) -> Iterator[tuple[str, str]]:
    """Check each entry and yield (ip, machine) for each failed login."""
    for entry in logs:
        if (
            not isinstance(entry, (list, tuple))
            or len(entry) != 3
            or not all(isinstance(field, str) and field for field in entry)
            or entry[2] not in _STATUSES
        ):
            raise ValueError(f"not a log entry: {entry!r}")
        if entry[2] == "failed":
            yield entry[0], entry[1]


def _require_int(name: str, value: object) -> None:
    """Raise ValueError unless value is an integer (no boolean) of at least 1."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be an integer of at least 1")
