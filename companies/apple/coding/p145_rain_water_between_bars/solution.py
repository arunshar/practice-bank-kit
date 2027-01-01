"""p145: rain water held between bars, with four practice variants."""

from __future__ import annotations

import heapq
from collections.abc import Sequence


def _check_heights(heights: Sequence[int]) -> None:
    for height in heights:
        if height < 0:
            raise ValueError("heights must not be negative")


def trapped_water(heights: Sequence[int]) -> int:
    """Return the total water that stays between bars of width 1."""
    _check_heights(heights)
    left, right = 0, len(heights) - 1
    left_max = right_max = total = 0
    while left < right:
        # The higher of the two current ends is at least as high as every bar
        # already passed, so the lower end knows its water level.
        if heights[left] <= heights[right]:
            left_max = max(left_max, heights[left])
            total += left_max - heights[left]
            left += 1
        else:
            right_max = max(right_max, heights[right])
            total += right_max - heights[right]
            right -= 1
    return total


def water_by_column(heights: Sequence[int]) -> list[int]:
    """Variant 1: return the water above each bar."""
    _check_heights(heights)
    levels = []
    highest = 0
    for height in heights:
        highest = max(highest, height)
        levels.append(highest)  # highest bar from the left end up to here
    highest = 0
    for i in range(len(heights) - 1, -1, -1):
        highest = max(highest, heights[i])
        levels[i] = min(levels[i], highest) - heights[i]
    return levels


def totals_after_each_bar(heights: Sequence[int]) -> list[int]:
    """Variant 2: return the total for the first 1, 2, ..., n bars."""
    _check_heights(heights)
    totals: list[int] = []
    total = 0
    walls: list[int] = []  # indices of bars whose heights strictly decrease
    for i, height in enumerate(heights):
        while walls and heights[walls[-1]] <= height:
            floor = heights[walls.pop()]
            if not walls:
                break  # nothing on the left holds water above this floor
            left = walls[-1]
            total += (min(heights[left], height) - floor) * (i - left - 1)
        walls.append(i)
        totals.append(total)
    return totals


def trapped_water_with_widths(heights: Sequence[int], widths: Sequence[int]) -> int:
    """Variant 3: return the total when bar i is widths[i] wide."""
    if len(heights) != len(widths):
        raise ValueError("heights and widths must have the same length")
    if any(width < 1 for width in widths):
        raise ValueError("every width must be at least 1")
    return sum(water * width for water, width in zip(water_by_column(heights), widths))


def trapped_water_grid(grid: Sequence[Sequence[int]]) -> int:
    """Variant 4: return the total for a rectangle of cells."""
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    for row in grid:
        if len(row) != cols:
            raise ValueError("all rows must have the same length")
        _check_heights(row)
    if rows == 0 or cols == 0:
        return 0
    seen = [[False] * cols for _ in range(rows)]
    border: list[tuple[int, int, int]] = []  # (water level, row, column)
    for r in range(rows):
        for c in range(cols):
            if r in (0, rows - 1) or c in (0, cols - 1):
                seen[r][c] = True
                border.append((grid[r][c], r, c))
    heapq.heapify(border)
    total = 0
    while border:
        level, r, c = heapq.heappop(border)  # the lowest place where water can leave
        for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if 0 <= nr < rows and 0 <= nc < cols and not seen[nr][nc]:
                seen[nr][nc] = True
                inner = max(level, grid[nr][nc])
                total += inner - grid[nr][nc]
                heapq.heappush(border, (inner, nr, nc))
    return total
