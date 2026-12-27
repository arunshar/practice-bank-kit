"""b022: longest substring with at most K distinct characters, plus variants."""

from collections import OrderedDict, defaultdict
from typing import DefaultDict, Iterator, Tuple


def _check_k(k: int) -> None:
    if k < 0:
        raise ValueError("k must be zero or more")


def _windows(s: str, k: int) -> Iterator[Tuple[int, int, int]]:
    """For each right edge, yield (left, right, distinct).

    s[left:right + 1] is the longest substring that ends at right and has at
    most k distinct characters. It is empty (left == right + 1) when k is 0.
    """
    counts: DefaultDict[str, int] = defaultdict(int)
    left = 0
    for right, char in enumerate(s):
        counts[char] += 1
        while len(counts) > k:
            leaving = s[left]
            counts[leaving] -= 1
            if counts[leaving] == 0:
                del counts[leaving]  # len(counts) must equal the distinct count
            left += 1
        yield left, right, len(counts)


def longest_at_most_k(s: str, k: int) -> int:
    """Base problem: length of the longest substring with <= k distinct characters."""
    _check_k(k)
    best = 0
    for left, right, _ in _windows(s, k):
        best = max(best, right - left + 1)
    return best


def longest_at_most_k_text(s: str, k: int) -> str:
    """Variant 1: the leftmost longest substring with <= k distinct characters."""
    _check_k(k)
    best_start, best_length = 0, 0
    for left, right, _ in _windows(s, k):
        length = right - left + 1
        if length > best_length:  # strict, so the leftmost one wins a tie
            best_start, best_length = left, length
    return s[best_start:best_start + best_length]


def longest_exactly_k(s: str, k: int) -> int:
    """Variant 2: longest length with exactly k distinct characters, or 0."""
    _check_k(k)
    best = 0
    for left, right, distinct in _windows(s, k):
        if distinct == k:
            best = max(best, right - left + 1)
    return best


def count_at_most_k(s: str, k: int) -> int:
    """Variant 3a: number of non-empty substrings with <= k distinct characters."""
    _check_k(k)
    # Every start from left to right gives one valid substring ending at right.
    return sum(right - left + 1 for left, right, _ in _windows(s, k))


def count_exactly_k(s: str, k: int) -> int:
    """Variant 3b: number of non-empty substrings with exactly k distinct characters."""
    _check_k(k)
    if k == 0:
        return 0
    return count_at_most_k(s, k) - count_at_most_k(s, k - 1)


class KDistinctStream:
    """Variant 4: best length so far, storing at most k + 1 characters."""

    def __init__(self, k: int) -> None:
        _check_k(k)
        self._k = k
        # Character -> index of its latest use, ordered from oldest use to newest.
        self._last_seen: "OrderedDict[str, int]" = OrderedDict()
        self._left = 0
        self._next_index = 0
        self._best = 0

    def push(self, char: str) -> int:
        """Add one character and return the best length so far."""
        if len(char) != 1:
            raise ValueError("push takes exactly one character")
        self._last_seen[char] = self._next_index
        self._last_seen.move_to_end(char)
        if len(self._last_seen) > self._k:
            # The character whose latest use is oldest leaves the window first.
            _, last_index = self._last_seen.popitem(last=False)
            self._left = last_index + 1
        self._next_index += 1
        self._best = max(self._best, self._next_index - self._left)
        return self._best
