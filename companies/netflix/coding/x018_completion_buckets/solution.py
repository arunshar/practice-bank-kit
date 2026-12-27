"""Viewers per movie, counted by how much of the movie they completed (x018)."""

from __future__ import annotations

import sqlite3
from bisect import bisect_right
from collections.abc import Iterable, Iterator, Sequence

Row = tuple[int, int, int, int, int]

MAX_ID = 10**9
MAX_PCT = 100

_DIGITS = frozenset("0123456789")


def _check_int(name: str, value: object, high: int | None) -> None:
    """Reject anything that is not an int from 0 to high. A bool is not an int here."""
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"{name} must be an integer")
    if value < 0 or (high is not None and value > high):
        raise ValueError(f"{name} is out of range: {value}")


def _check_thresholds(thresholds: Sequence[int], size: int | None = 3) -> list[int]:
    """Return a checked copy. size=None accepts any length from 1 up."""
    cuts = list(thresholds)
    if not cuts or (size is not None and len(cuts) != size):
        raise ValueError("wrong number of thresholds")
    for cut in cuts:
        _check_int("threshold", cut, MAX_PCT)
    if any(left >= right for left, right in zip(cuts, cuts[1:])):
        raise ValueError("thresholds must be strictly increasing")
    return cuts


def _check_event(event: Sequence[int]) -> tuple[int, int, int]:
    if not isinstance(event, (tuple, list)) or len(event) != 3:
        raise ValueError("an event must be (user_id, movie_id, pct)")
    user_id, movie_id, pct = event
    _check_int("user_id", user_id, MAX_ID)
    _check_int("movie_id", movie_id, MAX_ID)
    _check_int("pct", pct, MAX_PCT)
    return user_id, movie_id, pct


def _best_pct(events: Iterable[Sequence[int]]) -> dict[tuple[int, int], int]:
    """Map each (user_id, movie_id) pair to its largest percentage."""
    best: dict[tuple[int, int], int] = {}
    for event in events:
        user_id, movie_id, pct = _check_event(event)
        key = (user_id, movie_id)
        # -1 is below every valid pct, so a first event with 0 is stored too.
        if pct > best.get(key, -1):
            best[key] = pct
    return best


def _tally(
    cuts: Sequence[int], final_pct: dict[tuple[int, int], int]
) -> dict[int, list[int]]:
    """Count the pairs of each movie by bucket."""
    counts: dict[int, list[int]] = {}
    for (_, movie_id), pct in final_pct.items():
        slots = counts.setdefault(movie_id, [0] * (len(cuts) + 1))
        # bisect_right gives the number of cuts <= pct, which is the bucket.
        slots[bisect_right(cuts, pct)] += 1
    return counts


def _rows(counts: dict[int, list[int]]) -> list[Row]:
    return [(movie_id, *counts[movie_id]) for movie_id in sorted(counts)]


def count_by_bucket(
    thresholds: Sequence[int], events: Iterable[Sequence[int]]
) -> list[Row]:
    """Return one row (movie_id, c0, c1, c2, c3) per movie, by ascending movie_id.

    Each event is (user_id, movie_id, pct). The largest pct of a user and movie
    decides the bucket of that user. Raise ValueError for invalid input.
    """
    cuts = _check_thresholds(thresholds)
    return _rows(_tally(cuts, _best_pct(events)))


def _parse_line(line: str, size: int) -> list[int]:
    """Read exactly size numbers, written in ASCII digits, separated by spaces."""
    fields = [field for field in line.split(" ") if field]
    if len(fields) != size:
        raise ValueError(f"expected {size} fields, got {len(fields)}")
    for field in fields:
        if not _DIGITS.issuperset(field):
            raise ValueError(f"not a number: {field!r}")
    return [int(field) for field in fields]


def answer_from_text(text: str) -> str:
    """Return the output lines for the whole input text, joined by newlines.

    Raise ValueError if the text does not follow the input format.
    """
    lines = [line.removesuffix("\r") for line in text.split("\n")]
    while lines and not lines[-1].strip(" "):
        lines.pop()
    if len(lines) < 2:
        raise ValueError("the thresholds or the event count is missing")
    thresholds = _parse_line(lines[0], 3)
    (n,) = _parse_line(lines[1], 1)
    if len(lines) - 2 != n:
        raise ValueError(f"expected {n} events, got {len(lines) - 2}")
    rows = count_by_bucket(thresholds, (_parse_line(line, 3) for line in lines[2:]))
    return "\n".join(" ".join(map(str, row)) for row in rows)


def movies_by_finishers(
    thresholds: Sequence[int], events: Iterable[Sequence[int]]
) -> list[int]:
    """Return the movie ids by descending count in the last bucket.

    Equal counts are ordered by ascending movie_id.
    """
    finishers = {row[0]: row[-1] for row in count_by_bucket(thresholds, events)}
    return sorted(finishers, key=lambda movie_id: (-finishers[movie_id], movie_id))


def count_by_many_buckets(
    thresholds: Sequence[int], events: Iterable[Sequence[int]]
) -> list[tuple[int, tuple[int, ...]]]:
    """Return one row (movie_id, counts) per movie, by ascending movie_id.

    There may be one or more thresholds, and counts has one more entry than
    thresholds. Raise ValueError for invalid input.
    """
    cuts = _check_thresholds(thresholds, size=None)
    counts = _tally(cuts, _best_pct(events))
    return [(movie_id, tuple(counts[movie_id])) for movie_id in sorted(counts)]


class CompletionTracker:
    """Bucket counts that are up to date after every event."""

    def __init__(self, thresholds: Sequence[int]) -> None:
        """Start with no events. Raise ValueError for invalid thresholds."""
        self._cuts = _check_thresholds(thresholds)
        # The bucket of a pair is enough. Its exact percentage is not needed.
        self._bucket: dict[tuple[int, int], int] = {}
        self._counts: dict[int, list[int]] = {}

    def record(self, user_id: int, movie_id: int, pct: int) -> None:
        """Add one event. Raise ValueError and change nothing if it is invalid."""
        _check_event((user_id, movie_id, pct))
        key = (user_id, movie_id)
        new = bisect_right(self._cuts, pct)
        old = self._bucket.get(key)
        if old is not None and new <= old:
            return
        slots = self._counts.setdefault(movie_id, [0, 0, 0, 0])
        if old is not None:
            slots[old] -= 1
        slots[new] += 1
        self._bucket[key] = new

    def counts(self, movie_id: int) -> tuple[int, int, int, int]:
        """Return (c0, c1, c2, c3) for one movie, or four zeros if it is unknown."""
        _check_int("movie_id", movie_id, MAX_ID)
        c0, c1, c2, c3 = self._counts.get(movie_id, (0, 0, 0, 0))
        return c0, c1, c2, c3

    def rows(self) -> list[Row]:
        """Return one row (movie_id, c0, c1, c2, c3) per movie, by ascending id."""
        return _rows(self._counts)


def count_by_latest(
    thresholds: Sequence[int], events: Iterable[Sequence[int]]
) -> list[Row]:
    """Return the rows of count_by_bucket, but let the latest event decide.

    Each event is (time, user_id, movie_id, pct). If the largest time of a user
    and movie occurs more than once, the larger pct of those events counts.
    """
    cuts = _check_thresholds(thresholds)
    latest: dict[tuple[int, int], tuple[int, int]] = {}
    for event in events:
        if not isinstance(event, (tuple, list)) or len(event) != 4:
            raise ValueError("an event must be (time, user_id, movie_id, pct)")
        time = event[0]
        _check_int("time", time, None)
        user_id, movie_id, pct = _check_event(event[1:])
        key = (user_id, movie_id)
        # Tuples compare by time first and by percentage second.
        if key not in latest or (time, pct) > latest[key]:
            latest[key] = (time, pct)
    return _rows(_tally(cuts, {key: pct for key, (_, pct) in latest.items()}))


def count_sorted_stream(
    thresholds: Sequence[int], events: Iterable[Sequence[int]]
) -> Iterator[Row]:
    """Return an iterator over the rows of count_by_bucket.

    The events must be ordered by movie_id and then by user_id. Invalid
    thresholds raise ValueError at the call. An invalid or misplaced event
    raises ValueError when the iterator reaches it.
    """
    # The check runs here because a generator body would delay it.
    return _sorted_rows(_check_thresholds(thresholds), events)


def _sorted_rows(cuts: list[int], events: Iterable[Sequence[int]]) -> Iterator[Row]:
    current: tuple[int, int] | None = None  # (movie_id, user_id)
    best = 0
    slots = [0, 0, 0, 0]
    for event in events:
        user_id, movie_id, pct = _check_event(event)
        key = (movie_id, user_id)
        if key == current:
            best = max(best, pct)
            continue
        if current is not None:
            if key < current:
                raise ValueError("events are not ordered by movie_id and user_id")
            slots[bisect_right(cuts, best)] += 1  # The previous user is complete.
            if movie_id != current[0]:
                yield (current[0], *slots)
                slots = [0, 0, 0, 0]
        current, best = key, pct
    if current is not None:
        slots[bisect_right(cuts, best)] += 1
        yield (current[0], *slots)


def count_with_sql(
    connection: sqlite3.Connection, thresholds: Sequence[int]
) -> list[Row]:
    """Return the rows of count_by_bucket for the table watch_event.

    The table has the integer columns user_id, movie_id and pct.
    """
    t1, t2, t3 = _check_thresholds(thresholds)
    query = """
        WITH final_pct AS (
            SELECT user_id, movie_id, MAX(pct) AS pct
            FROM watch_event
            GROUP BY user_id, movie_id
        )
        SELECT movie_id,
               SUM(CASE WHEN pct < :t1 THEN 1 ELSE 0 END) AS c0,
               SUM(CASE WHEN pct >= :t1 AND pct < :t2 THEN 1 ELSE 0 END) AS c1,
               SUM(CASE WHEN pct >= :t2 AND pct < :t3 THEN 1 ELSE 0 END) AS c2,
               SUM(CASE WHEN pct >= :t3 THEN 1 ELSE 0 END) AS c3
        FROM final_pct
        GROUP BY movie_id
        ORDER BY movie_id
    """
    parameters = {"t1": t1, "t2": t2, "t3": t3}
    return [tuple(row) for row in connection.execute(query, parameters)]
