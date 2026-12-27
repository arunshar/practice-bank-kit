"""Visible people in a queue: reference solutions.

heights[i] is the height of person i, and index 0 is the front of the line.
Two people see each other when everyone strictly between them is strictly
shorter than both.
"""

from __future__ import annotations

from collections.abc import Sequence


def _check_height(value: int) -> None:
    """Raise ValueError unless value is a positive integer."""
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"a height must be a positive integer, got {value!r}")


def _check_heights(heights: Sequence[int]) -> None:
    """Raise ValueError unless every height is a positive integer."""
    for value in heights:
        _check_height(value)


def visible_counts(heights: Sequence[int]) -> list[int]:
    """Return, for each person, how many people at larger indices they can see.

    Raise ValueError if a height repeats or is not a positive integer.
    """
    _check_heights(heights)
    if len(set(heights)) != len(heights):
        raise ValueError("heights must be distinct")

    answer = [0] * len(heights)
    # Heights behind the current person that nobody nearer hides.
    # The nearest and shortest one is at the end of the list.
    stack: list[int] = []
    for i in range(len(heights) - 1, -1, -1):
        height = heights[i]
        seen = 0
        while stack and stack[-1] < height:
            stack.pop()  # Person i sees them, and hides them from the front.
            seen += 1
        if stack:
            seen += 1  # The first taller person is visible and blocks the rest.
        answer[i] = seen
        stack.append(height)
    return answer


def visible_counts_with_ties(heights: Sequence[int]) -> list[int]:
    """Return the same counts as visible_counts, but allow repeated heights.

    A person between two others blocks the view when they are as tall as
    either one. Raise ValueError if a height is not a positive integer.
    """
    _check_heights(heights)
    answer = [0] * len(heights)
    stack: list[int] = []  # Strictly decreasing from bottom to top.
    for i in range(len(heights) - 1, -1, -1):
        height = heights[i]
        seen = 0
        while stack and stack[-1] < height:
            stack.pop()
            seen += 1
        if stack:
            seen += 1
            if stack[-1] == height:
                stack.pop()  # Person i now hides the equal person.
        answer[i] = seen
        stack.append(height)
    return answer


def visible_counts_both_sides(heights: Sequence[int]) -> list[int]:
    """Return, for each person, how many people they can see on both sides.

    Heights may repeat. Raise ValueError if a height is not a positive integer.
    """
    behind = visible_counts_with_ties(heights)
    # The rule is symmetric, so a reversed line gives the other direction.
    ahead = visible_counts_with_ties(list(reversed(heights)))
    ahead.reverse()
    return [a + b for a, b in zip(ahead, behind)]


class GrowingQueue:
    """A line of people that grows at the back. Heights may repeat."""

    def __init__(self) -> None:
        """Start with an empty line."""
        self._counts: list[int] = []
        # (index, height) of the people who may still see a newcomer.
        self._open: list[tuple[int, int]] = []

    def join(self, height: int) -> int:
        """Add a person at the back and return how many people can see them.

        Raise ValueError if height is not a positive integer.
        """
        _check_height(height)
        viewers = 0
        while self._open and self._open[-1][1] < height:
            index, _ = self._open.pop()  # The newcomer blocks this person.
            self._counts[index] += 1
            viewers += 1
        if self._open:
            index, top_height = self._open[-1]
            self._counts[index] += 1
            viewers += 1
            if top_height == height:
                self._open.pop()  # An equal newcomer also blocks this person.
        self._open.append((len(self._counts), height))
        self._counts.append(0)
        return viewers

    def counts(self) -> list[int]:
        """Return, for each person, how many people behind them they can see."""
        return list(self._counts)


def can_see_pairs(
    heights: Sequence[int], pairs: Sequence[tuple[int, int]]
) -> list[bool]:
    """Return, for each index pair, whether the two people see each other.

    Heights may repeat, and a pair may be given in either order. Raise
    ValueError for an invalid height, an invalid index or two equal indices.
    """
    _check_heights(heights)
    n = len(heights)
    # Nearest person at least as tall, behind (n if none) and ahead (-1).
    blocker_behind = [n] * n
    blocker_ahead = [-1] * n
    stack: list[int] = []
    for j in range(n):
        while stack and heights[stack[-1]] < heights[j]:
            blocker_behind[stack.pop()] = j
        if stack:
            blocker_ahead[j] = stack[-1]
            if heights[stack[-1]] == heights[j]:
                blocker_behind[stack.pop()] = j
        stack.append(j)

    result: list[bool] = []
    for first, second in pairs:
        for index in (first, second):
            if (
                isinstance(index, bool)
                or not isinstance(index, int)
                or not 0 <= index < n
            ):
                raise ValueError(f"index out of range or invalid: {index!r}")
        if first == second:
            raise ValueError("a pair needs two different people")
        i, j = min(first, second), max(first, second)
        # The shorter of the two must meet the other as their first blocker.
        result.append(blocker_behind[i] == j or blocker_ahead[j] == i)
    return result
