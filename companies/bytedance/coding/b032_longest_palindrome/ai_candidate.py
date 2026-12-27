"""b032: longest palindromic substring, Manacher's algorithm and the practice variants.

All comparisons use Unicode code points. When several longest pieces exist, the leftmost
one is returned. No function uses recursion.
"""
from __future__ import annotations

from collections.abc import Sequence


def _expand(s: str, left: int, right: int) -> tuple[int, int]:
    """Grow outward from a center and return the palindrome as a half-open range."""
    while left >= 0 and right < len(s) and s[left] == s[right]:
        left -= 1
        right += 1
    return left + 1, right


def longest_palindrome(s: str) -> str:
    """Return the longest palindromic piece by expanding around every center.

    Time O(n^2), extra space O(1).
    """
    best_start, best_end = 0, 0
    for center in range(len(s)):
        for right in (center, center + 1):
            start, end = _expand(s, center, right)
            if end - start > best_end - best_start:
                best_start, best_end = start, end
    return s[best_start:best_end]


def longest_palindrome_dp(s: str) -> str:
    """Return the longest palindromic piece with a table over ranges.

    is_pal[left][right] covers s[left..right] with both ends included. Rows are filled from
    the bottom up, so the inner range is always ready. Time O(n^2), space O(n^2).
    """
    n = len(s)
    is_pal = [[False] * n for _ in range(n)]
    best_start = 0
    best_length = 0
    for left in range(n - 1, -1, -1):
        for right in range(left, n):
            if s[left] != s[right]:
                continue
            if right - left < 2 or is_pal[left + 1][right - 1]:
                is_pal[left][right] = True
                length = right - left + 1
                if length > best_length:
                    best_start = left
                    best_length = length
    return s[best_start:best_start + best_length]


def palindrome_radii(items: Sequence[object]) -> list[int]:
    """Return the longest palindrome length at each of the 2n + 1 centers (Manacher).

    Entry c describes the palindrome whose start plus exclusive end equals c. The items are
    padded with separators, so odd and even lengths share one code path.
    Time O(n), space O(n).
    """
    padded: list[object] = [None] * (2 * len(items) + 1)
    padded[1::2] = items
    size = len(padded)
    radii = [0] * size
    center = 0
    edge = 0
    for i in range(size):
        radius = 0
        if i < edge:
            mirrored = radii[2 * center - i]
            if mirrored <= edge - i:
                # The mirrored palindrome lies inside the known one, so its radius carries over.
                radii[i] = mirrored
                continue
            radius = edge - i
        while (i - radius - 1 >= 0 and i + radius + 1 < size
               and padded[i - radius - 1] == padded[i + radius + 1]):
            radius += 1
        radii[i] = radius
        if i + radius > edge:
            center = i
            edge = i + radius
    return radii


def longest_palindrome_manacher(s: str) -> str:
    """Return the longest palindromic piece in O(n) time and O(n) space."""
    radii = palindrome_radii(s)
    length = max(radii)
    start = (radii.index(length) - length) // 2
    return s[start:start + length]


def longest_palindrome_starts(s: str) -> tuple[int, list[int]]:
    """Return the greatest length and every start index that reaches it, in increasing order."""
    if not s:
        return 0, []
    radii = palindrome_radii(s)
    length = max(radii)
    return length, [(c - length) // 2 for c, radius in enumerate(radii) if radius == length]


def count_palindromic_substrings(s: str) -> int:
    """Return the number of non-empty palindromic pieces, counted by position.

    A center with longest length r also holds r - 2, r - 4 and so on.
    """
    return sum((radius + 1) // 2 for radius in palindrome_radii(s))


class PalindromeChecker:
    """Answer palindrome queries on a fixed string in O(1) time after O(n) setup."""

    def __init__(self, s: str) -> None:
        self._n = len(s)
        self._radii = palindrome_radii(s)

    def is_palindrome(self, left: int, right: int) -> bool:
        """Return whether s[left:right] is a palindrome. An empty range is a palindrome.

        Raises ValueError unless 0 <= left <= right <= len(s).
        """
        if not 0 <= left <= right <= self._n:
            raise ValueError(f"invalid range [{left}, {right}) for length {self._n}")
        return self._radii[left + right] >= right - left


class PalindromeStream:
    """Track the leftmost longest palindrome of a text that arrives in chunks.

    A palindrome may cross chunk borders. A text of n characters costs O(n) time in total,
    however it is split into chunks.
    """

    def __init__(self) -> None:
        self._chars: list[str] = []
        self._best_start = 0
        self._best_length = 0

    def feed(self, chunk: str) -> int:
        """Add a chunk and return the greatest palindrome length so far."""
        if chunk:
            self._chars.extend(chunk)
            radii = palindrome_radii(self._chars)
            self._best_length = max(radii)
            self._best_start = (radii.index(self._best_length) - self._best_length) // 2
        return self._best_length

    def best(self) -> str:
        """Return the leftmost longest palindrome of the text so far."""
        return "".join(self._chars[self._best_start:self._best_start + self._best_length])


if __name__ == "__main__":
    for text in ("", "z", "level up", "noon", "xabay", "abcd"):
        print(repr(text), repr(longest_palindrome(text)), repr(longest_palindrome_manacher(text)))
