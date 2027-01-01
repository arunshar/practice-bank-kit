"""g141: Fewest brush strokes that paint a fence of uneven planks, with follow-ups."""

from __future__ import annotations

from collections.abc import Sequence
from itertools import chain
from typing import Any, NamedTuple


class Stroke(NamedTuple):
    """One stroke over planks left to right, counted from 1, with both ends included.

    A "vertical" stroke has left equal to right, and height is the height of that plank.
    A "horizontal" stroke paints the row at this height, where the lowest row is 1.
    """

    kind: str
    left: int
    right: int
    height: int


def _check(heights: Sequence[int]) -> None:
    if any(height < 0 for height in heights):
        raise ValueError("a plank height must not be negative")


def min_paint_strokes(heights: Sequence[int]) -> int:
    """Return the fewest strokes that paint the whole fence.

    Raise ValueError for a negative height.
    """
    _check(heights)
    # Each entry is [height, planks, strokes]: a run of planks that are at least this
    # tall, and the strokes already needed for everything above this height.
    stack = [[0, 0, 0]]
    for height in chain(heights, [0]):  # The last 0 closes every open run.
        while stack[-1][0] > height:
            top, planks, strokes = stack.pop()
            base = max(height, stack[-1][0])
            # Either every plank gets its own stroke, or full rows cover base to top.
            cost = min(planks, top - base + strokes)
            if stack[-1][0] < base:
                stack.append([base, planks, cost])
            else:
                stack[-1][1] += planks
                stack[-1][2] += cost
        if stack[-1][0] < height:
            stack.append([height, 0, 0])
        stack[-1][1] += 1
    return stack[0][2]


def min_paint_strokes_short(heights: Sequence[int]) -> int:
    """Return the same answer for a fence with at most a few hundred distinct heights.

    The calls can nest as deep as the number of distinct heights plus one, so a
    fence with about 1,000 nested heights can raise RecursionError.
    """
    _check(heights)

    def solve(left: int, right: int, base: int) -> int:
        if left == right:
            return 0
        low = min(heights[left:right])
        strokes, start = low - base, left
        for i in range(left, right + 1):
            if i == right or heights[i] == low:
                strokes += solve(start, i, low)
                start = i + 1
        return min(right - left, strokes)

    return solve(0, len(heights), 0)


def paint_plan(heights: Sequence[int]) -> list[Stroke]:
    """Return one smallest set of strokes that paints the whole fence.

    A run uses vertical strokes when both choices cost the same. Raise
    ValueError for a negative height.
    """
    _check(heights)
    # Entry: [height, first plank, planks, strokes above height, closed runs above it].
    # Closed run: (base, top, first plank, planks, all vertical?, closed runs above it).
    stack: list[list[Any]] = [[0, 0, 0, 0, []]]
    for i, height in enumerate(chain(heights, [0])):
        while stack[-1][0] > height:
            top, left, planks, strokes, inner = stack.pop()
            base = max(height, stack[-1][0])
            by_rows = top - base + strokes
            run = (base, top, left, planks, planks <= by_rows, inner)
            if stack[-1][0] < base:
                stack.append([base, left, planks, min(planks, by_rows), [run]])
            else:
                stack[-1][2] += planks
                stack[-1][3] += min(planks, by_rows)
                stack[-1][4].append(run)
        if stack[-1][0] < height:
            stack.append([height, i, 0, 0, []])
        stack[-1][2] += 1

    plan: list[Stroke] = []
    todo = stack[0][4][::-1]
    while todo:
        base, top, left, planks, all_vertical, inner = todo.pop()
        if all_vertical:
            plan += [Stroke("vertical", i + 1, i + 1, heights[i]) for i in range(left, left + planks)]
        else:
            plan += [Stroke("horizontal", left + 1, left + planks, h) for h in range(base + 1, top + 1)]
            todo += inner[::-1]
    return plan


def min_paint_strokes_limited(heights: Sequence[int], max_length: int) -> int:
    """Return the fewest strokes when a horizontal stroke covers at most max_length planks.

    Raise ValueError for a negative height or for max_length below 1.
    """
    _check(heights)
    if max_length < 1:
        raise ValueError("max_length must be at least 1")
    levels = sorted(set(heights) - {0})
    # Rows between two neighboring levels exist on the same planks, so they act as one band.
    bands = [high - low for low, high in zip([0, *levels], levels)]
    count_up_to = {height: k for k, height in enumerate([0, *levels])}

    # State: for each band, how many more planks its latest strokes still cover.
    best: dict[tuple[int, ...], int] = {(0,) * len(bands): 0}
    for height in heights:
        k = count_up_to[height]
        above = (0,) * (len(bands) - k)  # A shorter plank ends every stroke above it.
        following: dict[tuple[int, ...], int] = {}
        for state, cost in best.items():
            extra = sum(band for band, left in zip(bands[:k], state) if left == 0)
            by_rows = tuple((left or max_length) - 1 for left in state[:k]) + above
            by_plank = tuple(max(left - 1, 0) for left in state[:k]) + above
            for target, total in ((by_rows, cost + extra), (by_plank, cost + 1)):
                if total < following.get(target, total + 1):
                    following[target] = total
        best = following
    return min(best.values())


def fewest_horizontal_strokes(heights: Sequence[int]) -> int:
    """Return the fewest strokes when only horizontal strokes are allowed.

    Raise ValueError for a negative height.
    """
    _check(heights)
    return sum(max(now - before, 0) for before, now in zip([0, *heights], heights))
