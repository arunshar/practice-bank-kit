"""b082: largest rectangle in a histogram.

Main solution: a stack of bar indices whose heights strictly increase from bottom to top.
A bar is popped when a bar that is not taller arrives, and its widest rectangle is measured then.
Time O(n), extra space O(n). No function is recursive, so input size cannot hit a recursion limit.
"""
from typing import Iterator, List, Sequence, Tuple


def _check_heights(heights: Sequence[int]) -> None:
    """Raise ValueError if any bar has a negative height."""
    for height in heights:
        if height < 0:
            raise ValueError("heights must not be negative")


def largest_rectangle_area(heights: Sequence[int]) -> int:
    """Return the largest rectangle area inside a histogram of unit-width bars."""
    _check_heights(heights)
    n = len(heights)
    open_bars: List[int] = []  # indices, heights strictly increasing from bottom to top
    best = 0
    for right in range(n + 1):
        # A virtual bar of height 0 after the last bar closes everything that is still open.
        current = heights[right] if right < n else 0
        while open_bars and heights[open_bars[-1]] >= current:
            height = heights[open_bars.pop()]
            # The bar now on top is the nearest shorter bar on the left.
            left = open_bars[-1] + 1 if open_bars else 0
            best = max(best, height * (right - left))
        open_bars.append(right)
    return best


def largest_rectangle_area_brute(heights: Sequence[int]) -> int:
    """Try every start bar and extend right with a running minimum. Time O(n^2), space O(1)."""
    _check_heights(heights)
    best = 0
    for start in range(len(heights)):
        lowest = heights[start]
        for end in range(start, len(heights)):
            lowest = min(lowest, heights[end])
            best = max(best, lowest * (end - start + 1))
    return best


def _candidate_rectangles(heights: Sequence[int]) -> Iterator[Tuple[int, int, int]]:
    """Yield one (start, end, height) per bar, where end is exclusive.

    For a run of equal bars that shares one widest rectangle, the last bar of the run yields it.
    The earlier equal bars yield narrower rectangles that are valid but not the best.
    """
    n = len(heights)
    open_bars: List[int] = []
    for right in range(n + 1):
        current = heights[right] if right < n else 0
        while open_bars and heights[open_bars[-1]] >= current:
            height = heights[open_bars.pop()]
            left = open_bars[-1] + 1 if open_bars else 0
            yield left, right, height
        open_bars.append(right)


def largest_rectangle_bounds(heights: Sequence[int]) -> Tuple[int, int, int, int]:
    """Variant 1: return (area, start, end, height) with end exclusive.

    Ties go to the smallest start and then to the smallest end.
    A best area of 0 gives (0, 0, 0, 0).
    """
    _check_heights(heights)
    best = (0, 0, 0, 0)  # a zero-area candidate never replaces this, because its end is at least 1
    for start, end, height in _candidate_rectangles(heights):
        area = height * (end - start)
        if area > best[0] or (area == best[0] and (start, end) < (best[1], best[2])):
            best = (area, start, end, height)
    return best


def largest_rectangle_weighted(heights: Sequence[int], widths: Sequence[int]) -> int:
    """Variant 2: bar i has width widths[i], which must be at least 1."""
    _check_heights(heights)
    if len(widths) != len(heights):
        raise ValueError("heights and widths must have the same length")
    edges = [0]  # edges[i] is the x coordinate of the left side of bar i
    for width in widths:
        if width < 1:
            raise ValueError("widths must be at least 1")
        edges.append(edges[-1] + width)
    best = 0
    for start, end, height in _candidate_rectangles(heights):
        best = max(best, height * (edges[end] - edges[start]))
    return best


def largest_rectangle_in_matrix(matrix: Sequence[Sequence[int]]) -> int:
    """Variant 3: the largest all-ones rectangle in a 0/1 matrix. Time O(R*C), space O(C)."""
    if not matrix:
        return 0
    columns = len(matrix[0])
    for row in matrix:
        if len(row) != columns:
            raise ValueError("all rows must have the same length")
        # type() rejects booleans and floats that compare equal to 0 or 1.
        if any(type(cell) is not int or cell not in (0, 1) for cell in row):
            raise ValueError("cells must be the integers 0 or 1")
    # heights[c] counts the consecutive ones in column c that end at the current row.
    heights = [0] * columns
    best = 0
    for row in matrix:
        for c, cell in enumerate(row):
            heights[c] = heights[c] + 1 if cell == 1 else 0
        best = max(best, largest_rectangle_area(heights))
    return best
