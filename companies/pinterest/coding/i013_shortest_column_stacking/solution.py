"""i013: Stack items into the shortest column."""

import heapq
from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from typing import Iterable, List, NamedTuple, Sequence


class Layout(NamedTuple):
    """The result of placing every item.

    columns[i] is the column index of item i, and totals[c] is the final
    height of column c.
    """

    columns: List[int]
    totals: List[int]


@dataclass
class Pin:
    """One placed item. It covers the heights from top up to bottom."""

    item: int  # position in arrival order, starting at 0
    column: int
    top: int
    height: int
    visible: bool = False

    @property
    def _bottom(self) -> int:
        """Return the height at which this item ends."""
        return self.top + self.height


def _check_height(height: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(height, bool) or not isinstance(height, int) or height <= 0:
        raise ValueError(f"an item height must be a positive integer, got {height!r}")


def _check_column_count(k: int) -> None:
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError(f"the number of columns must be at least 1, got {k!r}")


def _check_viewport(start: int, end: int) -> None:
    if start < 0 or end < start:
        raise ValueError(f"a viewport needs 0 <= start <= end, got ({start}, {end})")


def stack_two_columns(heights: Iterable[int]) -> Layout:
    """Place the items onto two columns and return the Layout.

    Raises ValueError when a height is not a positive integer.
    """
    left = right = 0
    columns: List[int] = []
    for height in heights:
        _check_height(height)
        if left <= right:  # "<=" sends a tie to the left column
            left += height
            columns.append(0)
        else:
            right += height
            columns.append(1)
    return Layout(columns, [left, right])


def stack_columns(heights: Iterable[int], k: int) -> Layout:
    """Place the items onto k columns and return the Layout.

    Raises ValueError when k is less than 1 or a height is not a positive
    integer.
    """
    _check_column_count(k)
    # Each entry is (current height, column index). Tuples compare by height
    # first and by index second, so the smallest entry is the leftmost of the
    # shortest columns. Equal heights in index order already form a heap.
    heap = [(0, column) for column in range(k)]
    columns: List[int] = []
    for height in heights:
        _check_height(height)
        total, column = heap[0]
        # heapreplace pops the smallest entry and pushes the new one in one pass.
        heapq.heapreplace(heap, (total + height, column))
        columns.append(column)
    totals = [0] * k
    for total, column in heap:
        totals[column] = total
    return Layout(columns, totals)


def build_pins(heights: Iterable[int], k: int) -> List[Pin]:
    """Place the items onto k columns and return one Pin per item.

    The pins are in arrival order, and every visible flag is False.
    Raises ValueError for the same inputs as stack_columns.
    """
    heights = list(heights)
    layout = stack_columns(heights, k)
    running = [0] * k
    pins: List[Pin] = []
    for item, (height, column) in enumerate(zip(heights, layout.columns)):
        pins.append(Pin(item, column, running[column], height))
        running[column] += height
    return pins


def mark_visible(pins: Sequence[Pin], start: int, end: int) -> List[Pin]:
    """Set the visible flag of every pin for the viewport from start to end.

    Return the visible pins in the order in which they appear in pins.
    A flag left over from an earlier viewport is replaced.
    Raises ValueError unless 0 <= start <= end.
    """
    _check_viewport(start, end)
    shown: List[Pin] = []
    for pin in pins:
        # The overlap must have positive length, so touching does not count
        # and an empty viewport shows nothing.
        pin.visible = min(pin._bottom, end) > max(pin.top, start)
        if pin.visible:
            shown.append(pin)
    return shown


class PinBoard:
    """A board of k columns that accepts items and viewport questions in any order.

    Raises ValueError when k is less than 1.
    """

    def __init__(self, k: int) -> None:
        _check_column_count(k)
        self._heap = [(0, column) for column in range(k)]
        self._count = 0
        # For each column, three parallel lists from top to bottom.
        # Heights are positive, so tops and bottoms are strictly increasing.
        self._items: List[List[int]] = [[] for _ in range(k)]
        self._tops: List[List[int]] = [[] for _ in range(k)]
        self._bottoms: List[List[int]] = [[] for _ in range(k)]

    def add(self, height: int) -> int:
        """Place the next item and return its column index.

        Raises ValueError, and changes nothing, when height is not a positive
        integer.
        """
        _check_height(height)
        top, column = self._heap[0]
        heapq.heapreplace(self._heap, (top + height, column))
        self._items[column].append(self._count)
        self._tops[column].append(top)
        self._bottoms[column].append(top + height)
        self._count += 1
        return column

    def column_heights(self) -> List[int]:
        """Return the current height of every column, from left to right."""
        return [bottoms[-1] if bottoms else 0 for bottoms in self._bottoms]

    def visible_items(self, start: int, end: int) -> List[int]:
        """Return the item numbers visible from start to end, in arrival order.

        Raises ValueError unless 0 <= start <= end.
        """
        _check_viewport(start, end)
        if start == end:
            return []
        shown: List[int] = []
        for items, tops, bottoms in zip(self._items, self._tops, self._bottoms):
            first = bisect_right(bottoms, start)  # first bottom > start
            stop = bisect_left(tops, end)  # first top >= end
            shown.extend(items[first:stop])
        shown.sort()
        return shown
