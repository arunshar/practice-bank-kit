"""w070: Reorder a string to follow a given character order."""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections import Counter


def _positions(order: str) -> dict[str, int]:
    """Map each character to its index in order. Raise ValueError for a repeated character."""
    positions = {char: i for i, char in enumerate(order)}
    if len(positions) != len(order):
        raise ValueError("order must not repeat a character")
    return positions


def reorder(target: str, order: str) -> str:
    """Return the characters of target, with those in order arranged as in order.

    Characters that order does not name come last. Raise ValueError when order repeats
    a character.
    """
    _positions(order)
    left = Counter(target)
    # pop removes what was written, so nothing can be written a second time below.
    pieces = [char * left.pop(char) for char in order if char in left]
    pieces += [char for char in target if char in left]
    return "".join(pieces)


class FixedOrder:
    """Variant 1: one long order that is used for many short targets."""

    def __init__(self, order: str) -> None:
        """Raise ValueError when order repeats a character."""
        self._position = _positions(order)

    def reorder(self, target: str) -> str:
        """Return a result that reorder(target, order) could return."""
        count = Counter(target)
        known = sorted((c for c in count if c in self._position), key=self._position.__getitem__)
        pieces = [char * count[char] for char in known]
        pieces += [char for char in target if char not in self._position]
        return "".join(pieces)


def longest_in_order(target: str, order: str, strict: bool = True) -> int:
    """Variant 2: Return the length of the longest subsequence of target that follows order.

    With strict=True the positions in order must grow at every step. With strict=False,
    equal characters may follow each other. Characters outside order are skipped.
    """
    position = _positions(order)
    place = bisect_left if strict else bisect_right
    # last[k] is the smallest final position of a subsequence of length k + 1.
    last: list[int] = []
    for char in target:
        if char not in position:
            continue
        k = place(last, position[char])
        last[k : k + 1] = [position[char]]  # replaces an entry, or appends at the end
    return len(last)


def reorder_keep_others(target: str, order: str) -> str:
    """Variant 3: Return the reordered text in which characters outside order do not move."""
    known = set(_positions(order))
    inside = [char for char in target if char in known]
    arranged = iter(reorder("".join(inside), order))
    return "".join(next(arranged) if char in known else char for char in target)
