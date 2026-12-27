"""g112: Swap Adjacent in LR String.

One move turns "XL" into "LX" or "RX" into "XR" at one place in the string.
"""

from itertools import zip_longest
from typing import Iterator, List, Optional, Tuple

_ALPHABET = frozenset("LRX")

# (letter, index in start, index in result) for one non-X letter.
_Trip = Tuple[str, int, int]


def _letters(text: str) -> Iterator[Tuple[str, int]]:
    """Yield (letter, index) for every non-X letter, from left to right."""
    return ((ch, i) for i, ch in enumerate(text) if ch != "X")


def _check(start: str, result: str) -> None:
    """Raise ValueError for unequal lengths or a letter outside L, R and X."""
    if len(start) != len(result):
        raise ValueError("start and result must have the same length")
    if not (_ALPHABET.issuperset(start) and _ALPHABET.issuperset(result)):
        raise ValueError("only the letters L, R and X are allowed")


def _trips(start: str, result: str) -> Iterator[Optional[_Trip]]:
    """Pair the k-th non-X letter of both strings, one pair at a time.

    Yield None, and stop, as soon as result is known to be unreachable.
    """
    for before, after in zip_longest(_letters(start), _letters(result)):
        # Moves never add or remove an L or an R.
        if before is None or after is None:
            yield None
            return
        (a, i), (b, j) = before, after
        # The order is fixed, an L only travels left, an R only travels right.
        if a != b or (a == "L" and j > i) or (a == "R" and j < i):
            yield None
            return
        yield a, i, j


def can_transform(start: str, result: str) -> bool:
    """Return True if some sequence of moves turns start into result."""
    _check(start, result)
    return all(trip is not None for trip in _trips(start, result))


def fewest_moves(start: str, result: str) -> Optional[int]:
    """Return the smallest number of moves from start to result, or None."""
    _check(start, result)
    total = 0
    for trip in _trips(start, result):
        if trip is None:
            return None
        # One move shifts exactly one letter by exactly one place.
        total += abs(trip[1] - trip[2])
    return total


def move_list(start: str, result: str) -> Optional[List[int]]:
    """Return one shortest list of moves from start to result, or None.

    Each entry is the 0-based index of the left letter of the changed pair.
    Entries are in the order in which the moves are made.
    """
    _check(start, result)
    trips: List[_Trip] = []
    for trip in _trips(start, result):
        if trip is None:
            return None
        trips.append(trip)

    moves: List[int] = []
    # First every L, from the leftmost one. Its path to the target is free.
    for letter, i, j in trips:
        if letter == "L":
            moves.extend(range(i - 1, j - 1, -1))  # i-1, i-2, ..., j
    # Then every R, from the rightmost one.
    for letter, i, j in reversed(trips):
        if letter == "R":
            moves.extend(range(i, j))  # i, i+1, ..., j-1
    return moves
