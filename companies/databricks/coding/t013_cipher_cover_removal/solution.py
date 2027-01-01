"""t013: Cipher cover interval editing.

Every interval is a pair (start, end) of integers with both ends included.
"""

from __future__ import annotations

import random
from typing import Iterable, Optional, Sequence

Interval = tuple[int, int]


# ---------------------------------------------------------------- validation

def _check_int(value: int, name: str) -> None:
    # bool is a subclass of int, so reject it by name.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")


def _check_pieces(pieces: Iterable[Sequence[int]]) -> list[Interval]:
    """Copy the pieces into tuples and check that each one has start <= end."""
    try:
        items = list(pieces)
    except TypeError:
        raise ValueError(f"expected a list of pairs, got {pieces!r}") from None
    result: list[Interval] = []
    for piece in items:
        try:
            start, end = piece
        except (TypeError, ValueError):
            raise ValueError(f"expected (start, end), got {piece!r}") from None
        _check_int(start, "start")
        _check_int(end, "end")
        if start > end:
            raise ValueError(f"start is after end in {piece!r}")
        result.append((start, end))
    return result


def _check_sorted(intervals: Iterable[Sequence[int]]) -> list[Interval]:
    """Also check that the intervals are sorted and share no value."""
    result = _check_pieces(intervals)
    for (_, previous_end), (start, _) in zip(result, result[1:]):
        if start <= previous_end:
            raise ValueError("intervals must be sorted and must not overlap")
    return result


# ----------------------------------------------------------------- base task

def _remove_at(pieces: list[Interval], index: int) -> list[Interval]:
    """Walk the pieces in the given order and edit the one that holds index."""
    _check_int(index, "index")
    if index < 0:
        raise ValueError("index must not be negative")
    if not pieces and index == 0:
        return []  # The source fixes this one case.

    remaining = index  # Values that still have to be skipped.
    for position, (start, end) in enumerate(pieces):
        size = end - start + 1
        if remaining >= size:
            remaining -= size
            continue
        target = start + remaining
        # A side is empty when the target sits on that end. This one rule
        # covers the first, last, middle and single-value cases.
        kept: list[Interval] = []
        if start < target:
            kept.append((start, target - 1))
        if target < end:
            kept.append((target + 1, end))
        return pieces[:position] + kept + pieces[position + 1:]
    raise ValueError("index is past the last covered value")


def delete_from_intervals(
    intervals: Sequence[Interval], index: int
) -> list[Interval]:
    """Return a new list without the covered value at the 0-based index.

    The input is sorted and has no overlaps. It is not changed. Intervals that
    touch stay separate. An empty list with index 0 gives an empty list. Bad
    intervals and any other index outside the covered values raise ValueError.
    """
    return _remove_at(_check_sorted(intervals), index)


# --------------------------------------------------- cipher book, simplified

def read_cover(book: str, cover: Sequence[Interval]) -> str:
    """Return the text that the cover spells, piece by piece in list order.

    Pieces may come in any order and may repeat. A piece that reaches outside
    the book raises ValueError.
    """
    pieces = _check_pieces(cover)
    for start, end in pieces:
        # Without this check, a negative start would read from the end.
        if start < 0 or end >= len(book):
            raise ValueError(f"piece {(start, end)} is outside the book")
    return "".join(book[start:end + 1] for start, end in pieces)


def delete_from_cover(cover: Sequence[Interval], index: int) -> list[Interval]:
    """Return a new cover whose text lacks the character at the given index.

    The index counts through the pieces in list order. Pieces may come in any
    order and may repeat. Nothing is merged. The index rules are the same as
    in delete_from_intervals.
    """
    return _remove_at(_check_pieces(cover), index)


def simplify_cover(cover: Sequence[Interval]) -> list[Interval]:
    """Return the cover with all mergeable neighbors merged.

    Two neighbors in the list merge when the second starts exactly one past
    the end of the first. The order of the covered positions never changes.
    """
    result: list[Interval] = []
    for start, end in _check_pieces(cover):
        if result and start == result[-1][1] + 1:
            result[-1] = (result[-1][0], end)
        else:
            result.append((start, end))
    return result


# --------------------------------------- many deletions and insertions

class _Node:
    """One interval. The tree is ordered by start and heap-ordered by priority."""

    __slots__ = ("start", "end", "priority", "total", "left", "right")

    def __init__(self, start: int, end: int) -> None:
        self.start = start
        self.end = end
        self.priority = random.random()
        self.total = end - start + 1  # Values covered in this whole subtree.
        self.left: Optional[_Node] = None
        self.right: Optional[_Node] = None


def _total(node: Optional[_Node]) -> int:
    return node.total if node else 0


def _refresh(node: _Node) -> None:
    node.total = (
        _total(node.left) + node.end - node.start + 1 + _total(node.right)
    )


def _join(left: Optional[_Node], right: Optional[_Node]) -> Optional[_Node]:
    """Join two trees when every value in left is below every value in right."""
    if left is None:
        return right
    if right is None:
        return left
    if left.priority > right.priority:
        left.right = _join(left.right, right)
        _refresh(left)
        return left
    right.left = _join(left, right.left)
    _refresh(right)
    return right


def _split(
    node: Optional[_Node], value: int
) -> tuple[Optional[_Node], Optional[_Node]]:
    """Split into values below value and values from value upward.

    An interval that holds values on both sides is cut into two nodes.
    """
    if node is None:
        return None, None
    if value <= node.start:
        below, rest = _split(node.left, value)
        node.left = None
        _refresh(node)
        # A cut can put a new node with a high priority into rest, so join by
        # priority. Attaching rest below node could make the tree very deep.
        return below, _join(rest, node)
    if value > node.end:
        node.right, above = _split(node.right, value)
        _refresh(node)
        return node, above
    # Here start < value <= end, so the cut falls inside this interval.
    upper = _join(_Node(value, node.end), node.right)
    node.end = value - 1
    node.right = None
    _refresh(node)
    return node, upper


class DynamicIntervalSet:
    """Covered integers that change through many deletions and insertions.

    The class must stay fast when it holds a huge number of intervals.
    """

    def __init__(self, intervals: Sequence[Interval] = ()) -> None:
        """Start from sorted intervals without overlaps, else ValueError."""
        self._root: Optional[_Node] = None
        for start, end in _check_sorted(intervals):
            self._root = _join(self._root, _Node(start, end))

    def covered_count(self) -> int:
        """Return how many integers are covered."""
        return _total(self._root)

    def value_at(self, index: int) -> int:
        """Return the covered integer at the 0-based index, else ValueError."""
        _check_int(index, "index")
        if not 0 <= index < self.covered_count():
            raise ValueError("index is outside the covered values")
        node = self._root
        while node is not None:
            before = _total(node.left)
            size = node.end - node.start + 1
            if index < before:
                node = node.left
            elif index < before + size:
                return node.start + index - before
            else:
                index -= before + size
                node = node.right
        raise AssertionError("subtree totals are wrong")

    def contains(self, value: int) -> bool:
        """Return True when the value is covered."""
        _check_int(value, "value")
        node = self._root
        while node is not None:
            if value < node.start:
                node = node.left
            elif value > node.end:
                node = node.right
            else:
                return True
        return False

    def delete_at_index(self, index: int) -> Optional[int]:
        """Remove the covered value at the 0-based index and return that value.

        Index 0 on an empty set changes nothing and returns None. Any other
        index outside the covered values raises ValueError.
        """
        _check_int(index, "index")
        if self._root is None and index == 0:
            return None
        value = self.value_at(index)
        below, rest = _split(self._root, value)
        _, above = _split(rest, value + 1)
        self._root = _join(below, above)
        return value

    def insert_value(self, value: int) -> bool:
        """Cover one more value and return True, or False when it was covered.

        The new value joins an interval that ends at value - 1 and an interval
        that starts at value + 1. Other touching intervals stay separate.
        """
        if self.contains(value):
            return False
        below, above = _split(self._root, value)
        start = end = value

        # Take the last interval below when it touches the new value.
        node = below
        while node is not None and node.right is not None:
            node = node.right
        if node is not None and node.end == value - 1:
            start = node.start
            below, _ = _split(below, start)

        # Take the first interval above when it touches the new value.
        node = above
        while node is not None and node.left is not None:
            node = node.left
        if node is not None and node.start == value + 1:
            end = node.end
            _, above = _split(above, end + 1)

        self._root = _join(_join(below, _Node(start, end)), above)
        return True

    def get_intervals(self) -> list[Interval]:
        """Return the current intervals as a new sorted list."""
        result: list[Interval] = []
        stack: list[_Node] = []
        node = self._root
        while stack or node is not None:
            while node is not None:
                stack.append(node)
                node = node.left
            node = stack.pop()
            result.append((node.start, node.end))
            node = node.right
        return result


# ------------------------------------------------------- at most k additions

def minimize_intervals_with_k_additions(
    intervals: Sequence[Interval], k: int
) -> tuple[int, list[int]]:
    """Return the fewest intervals after at most k added values, and the values.

    Intervals that already touch count as one. The added values are in
    ascending order, and no value is added without need. When two gaps of the
    same size compete, the one further left is filled. A negative k raises
    ValueError.
    """
    _check_int(k, "k")
    if k < 0:
        raise ValueError("k must not be negative")
    checked = _check_sorted(intervals)
    # Touching intervals have a gap of size 0, so joining them is free.
    gaps = [
        (right_start - left_end - 1, left_end + 1)
        for (_, left_end), (right_start, _) in zip(checked, checked[1:])
    ]
    count = len(checked)
    filled: list[tuple[int, int]] = []
    for size, first in sorted(gaps):  # Smallest gap first, then leftmost.
        if size > k:
            break
        k -= size
        count -= 1
        filled.append((first, size))
    # Sorting the few gaps is cheaper than sorting every added value.
    filled.sort()
    return count, [v for first, size in filled for v in range(first, first + size)]
