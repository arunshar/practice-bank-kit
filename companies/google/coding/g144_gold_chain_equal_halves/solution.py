"""g144: Remove one link from a gold chain and cut the rest into equal pieces.

A pair (removed, cut) means: take out the link at index removed (from 0), join the
rest, and cut it so that the left piece has cut links. Both pieces keep at least one link.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections.abc import Iterator, Sequence
from itertools import accumulate


def _check_positive(weights: Sequence[int]) -> None:
    if any(weight <= 0 for weight in weights):
        raise ValueError("every link must have a positive weight")


def _pairs(weights: Sequence[int]) -> Iterator[tuple[int, int]]:
    """Yield the valid pairs for positive weights, by removed index."""
    prefix = [0, *accumulate(weights)]
    total = prefix[-1]
    # Positive weights make every prefix sum different, so each value has one position.
    links_for = {value: count for count, value in enumerate(prefix)}
    for removed, weight in enumerate(weights):
        half, odd = divmod(total - weight, 2)
        if odd:
            continue
        # The left piece ends before the removed link, or exactly where it was.
        count = links_for.get(half)
        if count is not None and 1 <= count <= removed:
            yield removed, count
            continue
        # The left piece spans the removed link, so its weight is added back for the lookup.
        count = links_for.get(half + weight)
        if count is not None and count >= removed + 2:
            yield removed, count - 1


def can_split_after_removal(weights: Sequence[int]) -> bool:
    """Return whether some removal and some cut give two pieces of equal weight.

    Raise ValueError when a weight is not positive.
    """
    _check_positive(weights)
    return next(_pairs(weights), None) is not None


def find_remove_cut_pairs(weights: Sequence[int]) -> list[tuple[int, int]]:
    """Return every valid pair (removed, cut), ordered by removed.

    Raise ValueError when a weight is not positive.
    """
    _check_positive(weights)
    return list(_pairs(weights))


def find_remove_cut_pairs_any_weights(weights: Sequence[int]) -> list[tuple[int, int]]:
    """Return every valid pair (removed, cut) in sorted order, for any integer weights."""
    prefix = [0, *accumulate(weights)]
    total, n = prefix[-1], len(weights)
    counts_for: dict[int, list[int]] = {}
    for count, value in enumerate(prefix):
        counts_for.setdefault(value, []).append(count)

    def between(value: int, low: int, high: int) -> list[int]:
        """Return the prefix lengths from low to high whose sum is value."""
        counts = counts_for.get(value, [])
        return counts[bisect_left(counts, low) : bisect_right(counts, high)]

    pairs: list[tuple[int, int]] = []
    for removed, weight in enumerate(weights):
        half, odd = divmod(total - weight, 2)
        if odd:
            continue
        # When the last link is removed, n - 2 keeps one link for the right piece.
        pairs += [(removed, count) for count in between(half, 1, min(removed, n - 2))]
        pairs += [(removed, count - 1) for count in between(half + weight, removed + 2, n - 1)]
    return pairs


def balance_link(weights: Sequence[int]) -> int | None:
    """Return the index of the link whose left side and right side weigh the same, or None.

    Both sides must have at least one link. Raise ValueError when a weight is not positive.
    """
    _check_positive(weights)
    total, left = sum(weights), 0
    for i, weight in enumerate(weights):
        # With positive weights, left is 0 only when the left side is empty.
        if left > 0 and 2 * left + weight == total:
            return i
        left += weight
    return None


def removals_for_equal_pieces(weights: Sequence[int], pieces: int) -> list[int]:
    """Return each index whose removal lets the rest be cut into that many equal pieces.

    Every piece keeps at least one link. Raise ValueError when a weight is not
    positive or pieces is below 2.
    """
    _check_positive(weights)
    if pieces < 2:
        raise ValueError("pieces must be at least 2")
    prefix = [0, *accumulate(weights)]
    sums = set(prefix)
    answer: list[int] = []
    for removed, weight in enumerate(weights):
        target, rest = divmod(prefix[-1] - weight, pieces)
        if rest or target == 0:
            continue
        before = prefix[removed]
        # An edge past the removed link sits weight further along the original chain.
        edges = (k * target for k in range(1, pieces))
        if all((edge if edge <= before else edge + weight) in sums for edge in edges):
            answer.append(removed)
    return answer
