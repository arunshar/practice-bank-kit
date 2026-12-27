"""f029: put a RecordCollection into color order through its two methods."""

from typing import Dict, Hashable, Iterable, List, Protocol, Sequence

RED = 0
GREEN = 1
BLUE = 2


class ColorCollection(Protocol):
    """The two methods that the interview question provides."""

    def getColor(self, i: int) -> Hashable:
        """Return the color of the record that is now at index i."""

    def swap(self, i: int, j: int) -> None:
        """Exchange the records at indices i and j."""


class RecordCollection:
    """A small stand-in for the provided class, for running tests by hand."""

    def __init__(self, colors: Iterable[Hashable]) -> None:
        """Hold one record for each given color, in the given order."""
        self._colors: List[Hashable] = list(colors)

    def getColor(self, i: int) -> Hashable:
        """Return the color at index i. Raise IndexError for a bad index."""
        self._check(i)
        return self._colors[i]

    def swap(self, i: int, j: int) -> None:
        """Exchange the records at i and j. Raise IndexError for a bad index."""
        self._check(i)
        self._check(j)
        self._colors[i], self._colors[j] = self._colors[j], self._colors[i]

    def colors(self) -> List[Hashable]:
        """Return a new list of the current colors, for checking results."""
        return list(self._colors)

    def _check(self, i: int) -> None:
        # A plain list would accept -1 and silently use the last record.
        if not 0 <= i < len(self._colors):
            raise IndexError(f"index {i} is outside the collection")


def _check_count(count: int) -> None:
    if isinstance(count, bool) or not isinstance(count, int) or count < 0:
        raise ValueError("count must be an integer that is 0 or more")


def sort_colors(collection: ColorCollection, count: int) -> None:
    """Rearrange the first count records so that 0s precede 1s and 1s precede 2s.

    Change the collection itself and return None. Raise ValueError for an
    invalid count or for a color other than 0, 1 or 2.
    """
    _check_count(count)
    # Invariant before each step:
    #   [0, low) is red, [low, mid) is green,
    #   [mid, high] has not been read, (high, count) is blue.
    low, mid, high = 0, 0, count - 1
    while mid <= high:
        color = collection.getColor(mid)
        if color == RED:
            if low != mid:
                collection.swap(low, mid)
            # Index mid now holds a green record or this same red one.
            low += 1
            mid += 1
        elif color == GREEN:
            mid += 1
        elif color == BLUE:
            if mid != high:
                collection.swap(mid, high)
            # The record that arrived at mid is unread, so mid stays.
            high -= 1
        else:
            raise ValueError(f"unknown color {color!r} at index {mid}")


def sort_in_order(
    collection: ColorCollection, count: int, order: Sequence[Hashable]
) -> None:
    """Rearrange the first count records to follow the color order given.

    Change the collection itself and return None. Raise ValueError for an
    invalid count, for a repeated color in order, or for a record whose color is
    not in order. In each of those cases the collection stays unchanged.
    """
    _check_count(count)
    totals: Dict[Hashable, int] = {color: 0 for color in order}
    if len(totals) != len(order):
        raise ValueError("order must not repeat a color")

    # Pass 1: count each color. This fixes the block that each color will fill.
    for i in range(count):
        color = collection.getColor(i)
        if color not in totals:
            raise ValueError(f"unknown color {color!r} at index {i}")
        totals[color] += 1

    next_slot: Dict[Hashable, int] = {}
    block_end: Dict[Hashable, int] = {}
    start = 0
    for color in order:
        next_slot[color] = start
        start += totals[color]
        block_end[color] = start

    # Pass 2: every step puts one record into its final block.
    for block in order:
        while next_slot[block] < block_end[block]:
            here = next_slot[block]
            color = collection.getColor(here)
            if color != block:
                collection.swap(here, next_slot[color])
            next_slot[color] += 1


if __name__ == "__main__":
    # These are the hand-run tests that the interviewer asks for.
    for sample in ([], [1, 1, 1], [0, 0, 1, 2], [2, 2, 1, 1, 0], [1, 2, 1, 1, 0, 1]):
        records = RecordCollection(sample)
        sort_colors(records, len(sample))
        verdict = "ok" if records.colors() == sorted(sample) else "WRONG"
        print(sample, "->", records.colors(), verdict)
