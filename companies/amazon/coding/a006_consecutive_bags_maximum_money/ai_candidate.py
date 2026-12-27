"""Maximum money from k consecutive bag positions (a006).

A best window either begins at the start of a segment or finishes at the end of
one, so only 2n windows are scored. Each score is a difference of two prefix
totals found by binary search. The cost is O(n log n) time and O(n) memory.
"""

from bisect import bisect_right
from typing import Optional, Sequence

MODULUS = 1_000_000_007

Piece = tuple[int, int, int]


def _parse(k: int, segments: Sequence[Sequence[int]]) -> list[Piece]:
    """Validate the input and return the segments ordered by start."""
    if type(k) is not int or k < 1:
        raise ValueError("k must be a positive integer")
    pieces: list[Piece] = []
    for segment in segments:
        if len(segment) != 3:
            raise ValueError("each segment must be [start, end, money]")
        if any(type(value) is not int for value in segment):
            raise ValueError("segment values must be integers")
        start, end, money = segment
        if start < 1 or start > end:
            raise ValueError("a segment needs 1 <= start <= end")
        if money < 0:
            raise ValueError("money must not be negative")
        pieces.append((start, end, money))
    return sorted(pieces)


def _parse_disjoint(k: int, segments: Sequence[Sequence[int]]) -> list[Piece]:
    """Validate the input and also require that the segments are disjoint."""
    pieces = _parse(k, segments)
    for (_, previous_end, _), (next_start, _, _) in zip(pieces, pieces[1:]):
        if next_start < previous_end:
            raise ValueError("segments must not overlap")
    return pieces


def _best_window(k: int, pieces: list[Piece], modulus: Optional[int] = None) -> int:
    """Return the best window total over sorted, disjoint pieces.

    When a modulus is given, totals are reduced as they are built so that the
    numbers stay small.
    """
    starts = [start for start, _, _ in pieces]
    prefix = [0]
    for start, end, money in pieces:
        total = prefix[-1] + (end - start + 1) * money
        prefix.append(total % modulus if modulus else total)

    def collected(position: int) -> int:
        """Return the money at or left of position."""
        index = bisect_right(starts, position) - 1
        if index < 0:
            return 0
        start, end, money = pieces[index]
        return prefix[index] + (min(position, end) - start + 1) * money

    def window(left: int) -> int:
        """Return the money in positions left to left + k - 1."""
        total = collected(left + k - 1) - collected(left - 1)
        return total % modulus if modulus else total

    best = 0
    for start, end, _ in pieces:
        best = max(best, window(start), window(end - k + 1))
    return best


def calculate_maximum_consecutive_sum(k: int, segments: Sequence[Sequence[int]]) -> int:
    """Return the largest total over any k consecutive positions, modulo 10^9 + 7."""
    return _best_window(k, _parse_disjoint(k, segments), MODULUS)


def max_window_total(k: int, segments: Sequence[Sequence[int]]) -> int:
    """Return the largest exact total over any k consecutive positions."""
    return _best_window(k, _parse_disjoint(k, segments))


def max_window_total_with_overlaps(k: int, segments: Sequence[Sequence[int]]) -> int:
    """Return the largest exact total when segments may share positions.

    The segments are cut at every boundary into disjoint pieces with a constant
    amount per bag, and the pieces are scored in the same way as before.
    """
    ordered = _parse(k, segments)
    cuts = sorted({start for start, _, _ in ordered} | {end + 1 for _, end, _ in ordered})
    pieces: list[Piece] = []
    for left, right in zip(cuts, cuts[1:]):
        amount = sum(money for start, end, money in ordered if start <= left <= end)
        if amount > 0:
            pieces.append((left, right - 1, amount))
    return _best_window(k, pieces)
