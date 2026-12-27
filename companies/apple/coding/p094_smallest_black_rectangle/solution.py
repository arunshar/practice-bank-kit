"""p094: smallest upright rectangle that holds every black pixel."""

from __future__ import annotations

import threading
from typing import Callable, Optional, Sequence

Box = tuple[int, int, int, int]


def _first_true(low: int, high: int, test: Callable[[int], bool]) -> int:
    """Return the first i in [low, high) with test(i) true, or high if none.

    `test` must be false up to some point and true after it.
    """
    while low < high:
        mid = (low + high) // 2
        if test(mid):
            high = mid
        else:
            low = mid + 1
    return low


def min_area(image: Sequence[Sequence[str]], row: int, col: int) -> int:
    """Return the area of the smallest rectangle around the black region.

    (row, col) must be a black cell, and the black cells must be connected.
    Raise ValueError if the grid is empty or (row, col) is not a black cell
    inside it. Connectivity is trusted and not checked.
    """
    if not image or not image[0]:
        raise ValueError("the image must not be empty")
    rows, cols = len(image), len(image[0])
    if not (0 <= row < rows and 0 <= col < cols) or image[row][col] != "1":
        raise ValueError("(row, col) must be a black cell of the image")

    def row_black(r: int) -> bool:
        return any(image[r][c] == "1" for c in range(cols))

    def col_black(c: int) -> bool:
        return any(image[r][c] == "1" for r in range(rows))

    # The black rows and the black columns are unbroken runs around the known
    # cell. bottom and right are one past the last black line.
    top = _first_true(0, row, row_black)
    bottom = _first_true(row + 1, rows, lambda r: not row_black(r))
    left = _first_true(0, col, col_black)
    right = _first_true(col + 1, cols, lambda c: not col_black(c))
    return (bottom - top) * (right - left)


class LiveImage:
    """A thread-safe image that always knows the box around its black cells."""

    def __init__(self, rows: int, cols: int) -> None:
        if rows < 1 or cols < 1:
            raise ValueError("the image needs at least one row and one column")
        self._cells = [bytearray(cols) for _ in range(rows)]
        self._row_count = [0] * rows
        self._col_count = [0] * cols
        self._lock = threading.Lock()
        # Writers replace this whole tuple, so a reader never sees a mix.
        self._box: Optional[Box] = None

    def set_pixel(self, row: int, col: int, black: bool) -> None:
        """Set one cell. Raise IndexError if it is outside the image."""
        if not (0 <= row < len(self._row_count) and 0 <= col < len(self._col_count)):
            raise IndexError("cell outside the image")
        with self._lock:
            if bool(self._cells[row][col]) == bool(black):
                return
            step = 1 if black else -1
            self._cells[row][col] = 1 if black else 0
            self._row_count[row] += step
            self._col_count[col] += step
            self._box = self._grown(row, col) if black else self._shrunk()

    def bounding_box(self) -> Optional[Box]:
        """Return (top, bottom, left, right), inclusive, or None if all white."""
        return self._box

    def _grown(self, row: int, col: int) -> Box:
        if self._box is None:
            return row, row, col, col
        top, bottom, left, right = self._box
        return min(top, row), max(bottom, row), min(left, col), max(right, col)

    def _shrunk(self) -> Optional[Box]:
        assert self._box is not None  # an erased cell was inside the box
        top, bottom, left, right = self._box
        while top <= bottom and self._row_count[top] == 0:
            top += 1
        if top > bottom:
            return None
        while self._row_count[bottom] == 0:
            bottom -= 1
        while self._col_count[left] == 0:
            left += 1
        while self._col_count[right] == 0:
            right -= 1
        return top, bottom, left, right
