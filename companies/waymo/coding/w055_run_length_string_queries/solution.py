"""Queries on a run-length encoded string such as "B1A2E3C1" (which is BAAEEEC)."""

from bisect import bisect_right
from typing import Iterator, List, Optional, Tuple

_DIGITS = "0123456789"


def _runs(encoded: str) -> Iterator[Tuple[str, int]]:
    """Yield (character, count) pairs and raise ValueError on bad input."""
    i, size = 0, len(encoded)
    while i < size:
        char = encoded[i]
        if char in _DIGITS:
            raise ValueError(f"expected a character at index {i}")
        i += 1
        start = i
        while i < size and encoded[i] in _DIGITS:
            i += 1
        if i == start:
            raise ValueError(f"expected a count at index {i}")
        yield char, int(encoded[start:i])


def find(encoded: str, p: int) -> str:
    """Return the character at zero-based position p of the decoded text.

    Raise ValueError if encoded is badly formed or p is not a position of the text.
    """
    end = 0  # decoded length of the runs read so far
    answer: Optional[str] = None
    for char, count in _runs(encoded):
        end += count
        if answer is None and 0 <= p < end:
            answer = char  # keep reading so that the rest is still checked
    if answer is None:
        raise ValueError(f"position {p} is not in a text of length {end}")
    return answer


class RunLengthString:
    """A run-length encoded text that answers repeated queries."""

    def __init__(self, encoded: str) -> None:
        """Store the text. Raise ValueError if encoded is badly formed."""
        self._chars: List[str] = []
        self._ends: List[int] = []  # decoded position just past each run
        self._sorted = True
        end = 0
        for char, count in _runs(encoded):
            if count == 0:
                continue  # an empty run holds no position
            if self._chars and char < self._chars[-1]:
                self._sorted = False
            end += count
            self._chars.append(char)
            self._ends.append(end)
        self._length = end

        # Segment tree of maxima: leaves at size..2*size-1, parents below.
        size = len(self._chars)
        self._tree: List[str] = [""] * size + self._chars
        for node in range(size - 1, 0, -1):
            self._tree[node] = max(self._tree[2 * node], self._tree[2 * node + 1])

    def _run_of(self, p: int) -> int:
        """Return the index of the run that holds position p."""
        if not 0 <= p < self._length:
            raise ValueError(f"position {p} is not in a text of length {self._length}")
        return bisect_right(self._ends, p)  # first run that ends after p

    def _check_query(self, target: str, left: int, right: int) -> Tuple[int, int]:
        """Validate a range query and return the run indices of both ends."""
        if len(target) != 1:
            raise ValueError("target must be exactly one character")
        return self._run_of(left), self._run_of(right)

    def find(self, p: int) -> str:
        """Return the character at zero-based position p of the decoded text.

        Raise ValueError if p is not a position of the text.
        """
        return self._chars[self._run_of(p)]

    def find_by_value(self, target: str, left: int, right: int) -> Optional[str]:
        """Return the largest character in positions left..right that exceeds target.

        The decoded text must be sorted. Both ends are included. Return None if
        no character qualifies or left > right. Raise ValueError if the text is
        not sorted, a position is invalid, or target is not one character.
        """
        if not self._sorted:
            raise ValueError("the decoded text is not sorted")
        _, last = self._check_query(target, left, right)
        if left > right:
            return None
        best = self._chars[last]  # sorted text: the last one is the largest
        return best if best > target else None

    def find_by_value_any_order(
        self, target: str, left: int, right: int
    ) -> Optional[str]:
        """Return the largest character in positions left..right that exceeds target.

        The decoded text may be in any order. Both ends are included. Return None
        if no character qualifies or left > right. Raise ValueError if a position
        is invalid or target is not one character.
        """
        first, last = self._check_query(target, left, right)
        if left > right:
            return None
        size = len(self._chars)
        low, high = first + size, last + size + 1  # half-open leaf range
        best = ""  # smaller than every character
        while low < high:
            if low & 1:
                best = max(best, self._tree[low])
                low += 1
            if high & 1:
                high -= 1
                best = max(best, self._tree[high])
            low //= 2
            high //= 2
        return best if best > target else None
