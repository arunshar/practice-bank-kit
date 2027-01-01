"""b022: longest substring with at most K distinct characters, plus variants.

All functions share one sliding window whose left edge only moves forward, so
each of them runs in linear expected time and keeps at most k + 1 counters.
"""

from typing import Dict, Iterator, Tuple


def _validate_k(k: int) -> None:
    if k < 0:
        raise ValueError("k must be non-negative")


def _sliding_windows(s: str, k: int) -> Iterator[Tuple[int, int, int]]:
    """Yield (left, right, distinct) for the longest valid window ending at each right."""
    counts: Dict[str, int] = {}
    left = 0
    for right, char in enumerate(s):
        counts[char] = counts.get(char, 0) + 1
        while len(counts) > k:
            outgoing = s[left]
            counts[outgoing] -= 1
            if counts[outgoing] == 0:
                del counts[outgoing]
            left += 1
        yield left, right, len(counts)


def lengthOfLongestSubstringKDistinct(s: str, k: int) -> int:
    """Return the length of the longest substring with at most k distinct characters."""
    _validate_k(k)
    return max((right - left + 1 for left, right, _ in _sliding_windows(s, k)), default=0)


def longest_at_most_two(s: str) -> int:
    """Return the length of the longest substring with at most two distinct characters."""
    return lengthOfLongestSubstringKDistinct(s, 2)


def longest_at_most_k_text(s: str, k: int) -> str:
    """Return the leftmost longest substring with at most k distinct characters."""
    _validate_k(k)
    best = ""
    for left, right, _ in _sliding_windows(s, k):
        if right - left + 1 > len(best):
            best = s[left:right + 1]
    return best


def longest_exactly_k(s: str, k: int) -> int:
    """Return the longest length with exactly k distinct characters, or 0 if none exists."""
    _validate_k(k)
    return max(
        (
            right - left + 1
            for left, right, distinct in _sliding_windows(s, k)
            if distinct == k
        ),
        default=0,
    )


def count_at_most_k(s: str, k: int) -> int:
    """Count the non-empty substrings with at most k distinct characters."""
    _validate_k(k)
    return sum(right - left + 1 for left, right, _ in _sliding_windows(s, k))


def count_exactly_k(s: str, k: int) -> int:
    """Count the non-empty substrings with exactly k distinct characters."""
    _validate_k(k)
    return count_at_most_k(s, k) - count_at_most_k(s, k - 1)


class KDistinctStream:
    """Track the best length over a stream while storing at most k + 1 characters."""

    def __init__(self, k: int) -> None:
        _validate_k(k)
        self._k = k
        self._last_seen: Dict[str, int] = {}  # character -> index of its latest use
        self._left = 0
        self._position = 0
        self._best = 0

    def push(self, char: str) -> int:
        """Consume one character and return the best length so far."""
        if len(char) != 1:
            raise ValueError("push expects exactly one character")
        self._last_seen[char] = self._position
        if len(self._last_seen) > self._k:
            oldest = next(iter(self._last_seen))
            self._left = self._last_seen.pop(oldest) + 1
        self._position += 1
        self._best = max(self._best, self._position - self._left)
        return self._best
