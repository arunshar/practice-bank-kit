"""Maximum money from k consecutive bag positions (a006)."""

from bisect import bisect_right
from typing import Sequence

MODULUS = 1_000_000_007


def _checked_sorted(k: int, segments: Sequence[Sequence[int]]) -> list[tuple[int, int, int]]:
    """Validate the input and return the segments ordered by start."""
    if type(k) is not int or k < 1:
        raise ValueError("k must be a positive integer")
    checked = []
    for segment in segments:
        if len(segment) != 3:
            raise ValueError("each segment needs start, end and money")
        start, end, money = segment
        if any(type(value) is not int for value in (start, end, money)):
            raise ValueError("segment values must be integers")
        if start < 1 or end < start:
            raise ValueError("a segment needs 1 <= start <= end")
        if money < 0:
            raise ValueError("money must not be negative")
        checked.append((start, end, money))
    checked.sort()
    return checked


def _best_total(k: int, pieces: list[tuple[int, int, int]]) -> int:
    """Return the best total for sorted, disjoint pieces."""
    starts = [start for start, _, _ in pieces]

    # before[i] is the money in all pieces to the left of piece i.
    before = []
    running = 0
    for start, end, money in pieces:
        before.append(running)
        running += (end - start + 1) * money

    def money_up_to(position: int) -> int:
        """Return the money in all bags at or left of position."""
        i = bisect_right(starts, position) - 1  # last piece that has begun
        if i < 0:
            return 0
        start, end, money = pieces[i]
        covered = min(position, end) - start + 1
        return before[i] + covered * money

    best = 0
    for start, end, _ in pieces:
        # The window [start, start + k - 1] begins with this piece.
        best = max(best, money_up_to(start + k - 1) - money_up_to(start - 1))
        # The window [end - k + 1, end] finishes with this piece.
        best = max(best, money_up_to(end) - money_up_to(end - k))
    return best


def calculate_maximum_consecutive_sum(k: int, segments: Sequence[Sequence[int]]) -> int:
    """Return the largest total over any k consecutive positions, modulo 10^9 + 7.

    The input rules and the errors are the same as for max_window_total. The
    modulus applies to the largest true total.
    """
    return max_window_total(k, segments) % MODULUS


def max_window_total(k: int, segments: Sequence[Sequence[int]]) -> int:
    """Return the largest exact total over any k consecutive positions.

    Each segment is [start, end, money] with both ends included, and every
    uncovered position holds 0. The segments may come in any order. Return 0
    when there are no segments. Raise ValueError for invalid values or when two
    segments share a position.
    """
    ordered = _checked_sorted(k, segments)
    for left, right in zip(ordered, ordered[1:]):
        if right[0] <= left[1]:
            raise ValueError("segments must not share a position")
    return _best_total(k, ordered)


def max_window_total_with_overlaps(k: int, segments: Sequence[Sequence[int]]) -> int:
    """Return the largest exact total when segments may share positions.

    A position covered by several segments holds the sum of their money. Return
    0 when there are no segments. Raise ValueError for invalid values.
    """
    # change[p] is how much the money per bag changes on arrival at position p.
    change: dict[int, int] = {}
    for start, end, money in _checked_sorted(k, segments):
        change[start] = change.get(start, 0) + money
        change[end + 1] = change.get(end + 1, 0) - money

    # Between two neighboring change points, every bag holds the same amount.
    points = sorted(change)
    pieces = []
    level = 0
    for point, next_point in zip(points, points[1:]):
        level += change[point]
        if level > 0:
            pieces.append((point, next_point - 1, level))
    return _best_total(k, pieces)
