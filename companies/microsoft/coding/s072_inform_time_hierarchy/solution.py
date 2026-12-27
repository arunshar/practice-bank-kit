"""s072: longest inform time in an employee hierarchy, with validation."""

from __future__ import annotations

import re
from typing import Optional, Sequence

_INTEGER = re.compile(r"[+-]?[0-9]+")  # ASCII digits only


def max_inform_time(n: int, manager: Sequence[int], inform_time: Sequence[int]) -> int:
    """Return the largest time at which any employee hears the news.

    Return -1 when the hierarchy is invalid or a list does not have n entries.
    Raise ValueError when n < 1, a value is not an int, or a time is negative.
    """
    times = arrival_times(n, manager, inform_time)
    return max(times) if times else -1


def solve(text: str) -> str:
    """Return the answer for one input: n, then n managers, then n inform times.

    Blank input gives an empty string. A wrong number of values gives "-1".
    Raise ValueError for a token that is not a plain integer, or for n < 1.
    """
    tokens = text.split()
    if not tokens:
        return ""
    for token in tokens:
        if not _INTEGER.fullmatch(token):
            raise ValueError(f"not an integer: {token!r}")
    n, *values = map(int, tokens)
    if n < 1:
        raise ValueError("n must be at least 1")
    if len(values) != 2 * n:
        return "-1"
    return str(max_inform_time(n, values[:n], values[n:]))


def arrival_times(n: int, manager: Sequence[int], inform_time: Sequence[int]) -> list[int]:
    """Return the time at which each employee hears the news, by label.

    Return an empty list where max_inform_time would return -1.
    Raise ValueError in the same cases as max_inform_time.
    """
    tree = _build_tree(n, manager, inform_time)
    if tree is None:
        return []
    order, _ = tree
    elapsed = [0] * n
    for employee in order[1:]:  # order[0] is the root, which hears at time 0
        boss = manager[employee]
        elapsed[employee] = elapsed[boss] + inform_time[boss]
    return elapsed


def slowest_chain(n: int, manager: Sequence[int], inform_time: Sequence[int]) -> list[int]:
    """Return the employees from the root down to the last one to hear the news.

    When several employees tie for last, use the one with the smallest label.
    Return an empty list where max_inform_time would return -1.
    Raise ValueError in the same cases as max_inform_time.
    """
    times = arrival_times(n, manager, inform_time)
    if not times:
        return []
    employee = times.index(max(times))  # index() finds the smallest label
    chain = []
    while employee != -1:
        chain.append(employee)
        employee = manager[employee]
    chain.reverse()
    return chain


def find_cycle(n: int, manager: Sequence[int]) -> list[int]:
    """Return one reporting cycle, or an empty list when there is none.

    Each employee in the result is followed by their own manager. Of all
    cycles, return the one that holds the smallest label, and start there.
    A manager value outside [0, n - 1] ends a chain and is not an error here.
    Raise ValueError when n < 1, the list does not have n entries, or a value
    is not an int.
    """
    _check_size(n)
    _check_ints(manager, "manager")
    if len(manager) != n:
        raise ValueError("manager must have n entries")

    walk_id = [-1] * n  # which walk saw this employee first
    best: list[int] = []
    for start in range(n):
        node = start
        while 0 <= node < n and walk_id[node] == -1:
            walk_id[node] = start
            node = manager[node]
        # Only an employee met twice by the SAME walk lies on a new cycle.
        if 0 <= node < n and walk_id[node] == start:
            cycle = [node]
            current = manager[node]
            while current != node:
                cycle.append(current)
                current = manager[current]
            smallest = cycle.index(min(cycle))
            cycle = cycle[smallest:] + cycle[:smallest]
            if not best or cycle[0] < best[0]:
                best = cycle
    return best


def one_at_a_time_inform_time(
    n: int, manager: Sequence[int], inform_time: Sequence[int]
) -> int:
    """Return the smallest possible finish time when calls are one at a time.

    Employee i now needs inform_time[i] for EACH direct report, talks to one
    report at a time, and chooses the order. A report can start its own calls
    as soon as it has been told.
    Return -1 where max_inform_time would return -1.
    Raise ValueError in the same cases as max_inform_time.
    """
    tree = _build_tree(n, manager, inform_time)
    if tree is None:
        return -1
    order, children = tree
    need = [0] * n  # time from "employee knows" to "whole team knows"
    for employee in reversed(order):  # reports come before their manager
        slowest_first = sorted((need[c] for c in children[employee]), reverse=True)
        for position, rest in enumerate(slowest_first, start=1):
            finish = position * inform_time[employee] + rest
            need[employee] = max(need[employee], finish)
    return need[order[0]]


class InformTimeTracker:
    """Answer the longest inform time while single inform times change.

    The reporting lines are fixed. Raise ValueError when the arguments are
    malformed or the hierarchy is invalid.
    """

    def __init__(self, n: int, manager: Sequence[int], inform_time: Sequence[int]):
        tree = _build_tree(n, manager, inform_time)
        if tree is None:
            raise ValueError("invalid hierarchy")
        order, children = tree
        self._n = n
        self._time = list(inform_time)

        # Preorder positions make every team one contiguous block:
        # employee e sits at first[e], and the team ends before last[e].
        size = [1] * n
        for employee in reversed(order[1:]):
            size[manager[employee]] += size[employee]
        self._first = first = [0] * n
        for employee in order:
            position = first[employee] + 1
            for report in children[employee]:
                first[report] = position
                position += size[report]
        self._last = [first[e] + size[e] for e in range(n)]

        # Segment tree: best[v] is the maximum below v, and it includes the
        # additions stored at v but not those stored at ancestors of v.
        width = 1
        while width < n:
            width *= 2
        self._width = width
        self._added = [0] * (2 * width)
        self._best = [0] * (2 * width)
        elapsed = [0] * n
        for employee in order[1:]:
            boss = manager[employee]
            elapsed[employee] = elapsed[boss] + inform_time[boss]
        for employee in range(n):
            self._best[width + first[employee]] = elapsed[employee]
        for v in range(width - 1, 0, -1):
            self._best[v] = max(self._best[2 * v], self._best[2 * v + 1])

    def set_time(self, employee: int, minutes: int) -> None:
        """Give one employee a new inform time.

        Raise ValueError, and change nothing, for an unknown employee or a
        time that is not a non-negative int.
        """
        if type(employee) is not int or not 0 <= employee < self._n:
            raise ValueError(f"unknown employee: {employee!r}")
        if type(minutes) is not int or minutes < 0:
            raise ValueError("a time must be a non-negative int")
        delta = minutes - self._time[employee]
        self._time[employee] = minutes
        # Everyone below the employee shifts by delta. The employee does not.
        self._add(self._first[employee] + 1, self._last[employee], delta)

    def longest(self) -> int:
        """Return the largest time at which any employee hears the news."""
        return self._best[1]

    def _add(self, low: int, high: int, delta: int) -> None:
        """Add delta to every position in the half-open range [low, high)."""
        if low >= high or delta == 0:
            return
        left, right = low + self._width, high + self._width
        first_leaf, last_leaf = left, right - 1
        while left < right:
            if left & 1:
                self._best[left] += delta
                self._added[left] += delta
                left += 1
            if right & 1:
                right -= 1
                self._best[right] += delta
                self._added[right] += delta
            left //= 2
            right //= 2
        for leaf in (first_leaf, last_leaf):
            v = leaf // 2
            while v:
                below = max(self._best[2 * v], self._best[2 * v + 1])
                self._best[v] = below + self._added[v]
                v //= 2


def _check_size(n: int) -> None:
    if type(n) is not int or n < 1:
        raise ValueError("n must be an int of at least 1")


def _check_ints(values: Sequence[int], name: str) -> None:
    for value in values:
        if type(value) is not int:  # this also rejects True and False
            raise ValueError(f"{name} holds a value that is not an int: {value!r}")


def _build_tree(
    n: int, manager: Sequence[int], inform_time: Sequence[int]
) -> Optional[tuple[list[int], list[list[int]]]]:
    """Return (employees with managers first, reports of each), or None if invalid."""
    _check_size(n)
    _check_ints(manager, "manager")
    _check_ints(inform_time, "inform_time")
    if any(minutes < 0 for minutes in inform_time):
        raise ValueError("an inform time must not be negative")
    if len(manager) != n or len(inform_time) != n:
        return None

    children: list[list[int]] = [[] for _ in range(n)]
    order: list[int] = []  # starts with the roots, then grows level by level
    for employee, boss in enumerate(manager):
        if boss == -1:
            order.append(employee)
        elif 0 <= boss < n:  # never index with an unchecked negative label
            children[boss].append(employee)
        else:
            return None
    if len(order) != 1:
        return None

    for employee in order:  # the list grows while we read it
        order.extend(children[employee])
    # With one root and in-range managers, a missing employee means a cycle.
    return (order, children) if len(order) == n else None


if __name__ == "__main__":
    import sys

    print(solve(sys.stdin.read()))
