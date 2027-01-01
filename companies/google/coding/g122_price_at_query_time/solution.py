"""g122: the price in effect at each query time, plus the variants in question.md."""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Iterable, Sequence
from typing import Any

Change = tuple[int, Any]


def _check_time(time: object) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(time, bool) or not isinstance(time, int):
        raise ValueError(f"a timestamp must be an integer, got {time!r}")


def _check_sorted(times: Iterable[int], name: str) -> None:
    """Raise ValueError unless every time is an integer and none goes down."""
    previous = None
    for time in times:
        _check_time(time)
        if previous is not None and time < previous:
            raise ValueError(f"{name} must be sorted by timestamp")
        previous = time


def _sweep(changes: Sequence[Change], sorted_queries: Iterable[int]) -> list[Any]:
    """Answer queries that never go down, with one pass over each list."""
    answers = []
    current = None  # the price before the first change
    used = 0  # changes[:used] are the changes at or before the query
    for query in sorted_queries:
        # "<=" gives a query on a change time the new price. With equal
        # timestamps, the loop runs on to the last pair, so that pair wins.
        while used < len(changes) and changes[used][0] <= query:
            current = changes[used][1]
            used += 1
        answers.append(current)
    return answers


def prices_at_queries(changes: Sequence[Change], queries: Sequence[int]) -> list[Any]:
    """Return one price for each query, where both lists are sorted.

    A query before every change gives None. Raise ValueError if either list
    is not sorted or a timestamp is not an integer.
    """
    _check_sorted((time for time, _ in changes), "changes")
    _check_sorted(queries, "queries")
    return _sweep(changes, queries)


def prices_in_any_order(changes: Sequence[Change], queries: Sequence[int]) -> list[Any]:
    """Return one price for each query, in the order of the queries.

    A query before every change gives None. Raise ValueError if the changes
    are not sorted or a timestamp is not an integer.
    """
    _check_sorted((time for time, _ in changes), "changes")
    times = [time for time, _ in changes]
    answers = []
    for query in queries:
        _check_time(query)
        # count is the number of changes at or before the query.
        count = bisect_right(times, query)
        # Without this guard, index -1 would return the newest price.
        answers.append(changes[count - 1][1] if count else None)
    return answers


def prices_in_any_order_batch(
    changes: Sequence[Change], queries: Sequence[int]
) -> list[Any]:
    """Return the same list as prices_in_any_order."""
    _check_sorted((time for time, _ in changes), "changes")
    for query in queries:
        _check_time(query)
    order = sorted(range(len(queries)), key=queries.__getitem__)
    swept = _sweep(changes, (queries[i] for i in order))
    answers = [None] * len(queries)
    # Put each answer back at the position of its query.
    for i, price in zip(order, swept):
        answers[i] = price
    return answers


class TimeMap:
    """Variant 1: a store whose reads ask for a value at a past time."""

    def __init__(self) -> None:
        # Each key maps to two parallel lists. The times strictly increase,
        # because a write at the same time replaces the last value.
        self._data: dict[str, tuple[list[int], list[str]]] = {}

    def set(self, key: str, value: str, timestamp: int) -> None:
        """Record that key holds value from timestamp onward."""
        _check_time(timestamp)
        times, values = self._data.setdefault(key, ([], []))
        if times and timestamp < times[-1]:
            raise ValueError("writes for one key must arrive in time order")
        if times and timestamp == times[-1]:
            values[-1] = value
        else:
            times.append(timestamp)
            values.append(value)

    def get(self, key: str, timestamp: int) -> str:
        """Return the value of the latest write at or before timestamp, or ""."""
        _check_time(timestamp)
        if key not in self._data:
            return ""
        times, values = self._data[key]
        count = bisect_right(times, timestamp)
        return values[count - 1] if count else ""
