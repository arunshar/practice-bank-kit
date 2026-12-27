"""Form a target string by joining subsequences of a source string."""

from __future__ import annotations

from bisect import bisect_right
from typing import Dict, List, Optional


def can_form(source: str, target: str) -> bool:
    """Return True if some number of subsequences of source, joined in order,
    spell target. Return False otherwise. An empty target returns True."""
    available = set(source)
    return all(letter in available for letter in target)


def shortest_way(source: str, target: str) -> int:
    """Return the fewest subsequences of source that, joined in order, spell
    target. Return -1 when no number of them can. An empty target returns 0.

    Both strings may hold up to 100,000 characters.
    """
    return RepeatedSource(source).fewest(target)


def shortest_way_small(source: str, target: str) -> int:
    """Return the same value as shortest_way. Both strings hold at most 1,000
    characters."""
    matched = 0  # target[:matched] is already spelled.
    passes = 0
    while matched < len(target):
        before = matched
        for letter in source:
            if matched < len(target) and letter == target[matched]:
                matched += 1
        if matched == before:
            return -1  # A full scan never met target[matched].
        passes += 1
    return passes


def shortest_pieces(source: str, target: str) -> Optional[List[str]]:
    """Return the pieces of one shortest answer, in order, or None when target
    cannot be formed. An empty target returns [].

    When several shortest answers exist, return the one whose first piece is
    longest, then whose second piece is longest, and so on.
    """
    starts = RepeatedSource(source)._piece_starts(target)
    if starts is None:
        return None
    ends = starts[1:] + [len(target)]
    return [target[start:end] for start, end in zip(starts, ends)]


class RepeatedSource:
    """Answers the shortest_way question for one source and many targets."""

    def __init__(self, source: str) -> None:
        """Store what is needed to answer calls about this source."""
        # For each letter, its indices in source. They are appended in rising
        # order, so each list is already sorted.
        self._positions: Dict[str, List[int]] = {}
        for index, letter in enumerate(source):
            self._positions.setdefault(letter, []).append(index)

    def fewest(self, target: str) -> int:
        """Return the fewest subsequences of the stored source that, joined in
        order, spell target, or -1 when target cannot be formed."""
        starts = self._piece_starts(target)
        return -1 if starts is None else len(starts)

    def _piece_starts(self, target: str) -> Optional[List[int]]:
        """Return the target index where each greedy piece starts."""
        starts: List[int] = []
        # Pretend that a finished piece used the end of source, so the first
        # letter of target opens the first piece like any other new piece.
        last_used = float("inf")
        for index, letter in enumerate(target):
            places = self._positions.get(letter)
            if places is None:
                return None
            slot = bisect_right(places, last_used)  # First place after it.
            if slot == len(places):
                starts.append(index)
                slot = 0
            last_used = places[slot]
        return starts
