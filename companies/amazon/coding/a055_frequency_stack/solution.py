"""a055: Maximum frequency stack, with three practice variants."""

import heapq
from typing import Dict, List, Tuple


def _check_integer(val: int) -> None:
    # bool is a subclass of int, and True == 1 would merge two different inputs.
    if isinstance(val, bool) or not isinstance(val, int):
        raise ValueError(f"expected an integer, got {val!r}")


class FrequencyStack:
    """A container of integers whose pop removes the value with the most copies.

    A tie goes to the tied value that was pushed most recently.
    """

    def __init__(self) -> None:
        """Create an empty container."""
        # Number of live copies of each value.
        self._count: Dict[int, int] = {}
        # _levels[f - 1] lists, in push order, each value whose f-th live copy
        # exists. The number of levels is therefore the highest frequency.
        self._levels: List[List[int]] = []

    def push(self, val: int) -> None:
        """Add one copy of val. Raise ValueError if val is not an integer."""
        _check_integer(val)
        freq = self._count.get(val, 0) + 1
        self._count[val] = freq
        if freq > len(self._levels):  # val sets a new highest frequency
            self._levels.append([])
        self._levels[freq - 1].append(val)

    def pop(self) -> int:
        """Remove one copy of the most frequent value and return that value.

        A tie goes to the value pushed most recently. Raise IndexError if empty.
        """
        if not self._levels:
            raise IndexError("pop from an empty FrequencyStack")
        val = self._levels[-1].pop()
        if not self._levels[-1]:  # nobody has this frequency any more
            self._levels.pop()
        if self._count[val] == 1:
            del self._count[val]  # free the slot, so that a new value can reuse it
        else:
            self._count[val] -= 1
        return val

    def peek(self) -> int:
        """Return the value that the next pop would return, and change nothing.

        Raise IndexError if empty.
        """
        if not self._levels:
            raise IndexError("peek at an empty FrequencyStack")
        return self._levels[-1][-1]


class SmallestTieFrequencyStack:
    """A container of integers whose pop removes the value with the most copies.

    A tie goes to the smallest tied value.
    """

    def __init__(self) -> None:
        """Create an empty container."""
        self._count: Dict[int, int] = {}
        # One (-frequency, value) entry per live copy. The smallest entry has
        # the highest frequency, and then the smallest value.
        self._heap: List[Tuple[int, int]] = []

    def push(self, val: int) -> None:
        """Add one copy of val. Raise ValueError if val is not an integer."""
        _check_integer(val)
        freq = self._count.get(val, 0) + 1
        self._count[val] = freq
        heapq.heappush(self._heap, (-freq, val))

    def pop(self) -> int:
        """Remove one copy of the most frequent value and return that value.

        A tie goes to the smallest value. Raise IndexError if empty.
        """
        if not self._heap:
            raise IndexError("pop from an empty SmallestTieFrequencyStack")
        # The entry is never stale. A value with c copies owns the entries for
        # frequencies 1 to c, and its entry for c leaves the heap first.
        neg_freq, val = heapq.heappop(self._heap)
        if neg_freq == -1:
            del self._count[val]
        else:
            self._count[val] = -neg_freq - 1
        return val


class DiscardFrequencyStack:
    """A FrequencyStack that can also remove a copy of a chosen value."""

    def __init__(self) -> None:
        """Create an empty container."""
        self._count: Dict[int, int] = {}
        # Same levels as FrequencyStack. A value occurs at most once per level,
        # so an insertion-ordered dict can stand in for each list.
        self._levels: List[Dict[int, None]] = []

    def push(self, val: int) -> None:
        """Add one copy of val. Raise ValueError if val is not an integer."""
        _check_integer(val)
        freq = self._count.get(val, 0) + 1
        self._count[val] = freq
        if freq > len(self._levels):
            self._levels.append({})
        self._levels[freq - 1][val] = None

    def pop(self) -> int:
        """Remove one copy of the most frequent value and return that value.

        A tie goes to the value pushed most recently. Raise IndexError if empty.
        """
        if not self._levels:
            raise IndexError("pop from an empty DiscardFrequencyStack")
        val, _ = self._levels[-1].popitem()  # popitem takes the newest key
        self._after_removal(val)
        return val

    def discard(self, val: int) -> bool:
        """Remove the most recently pushed remaining copy of val.

        Return True if a copy was removed and False if val has no copies.
        Raise ValueError if val is not an integer.
        """
        _check_integer(val)
        freq = self._count.get(val, 0)
        if freq == 0:
            return False
        del self._levels[freq - 1][val]
        self._after_removal(val)
        return True

    def _after_removal(self, val: int) -> None:
        # Only the top level can become empty. A lower level still holds every
        # value that is present in the level above it.
        if not self._levels[-1]:
            self._levels.pop()
        if self._count[val] == 1:
            del self._count[val]
        else:
            self._count[val] -= 1
