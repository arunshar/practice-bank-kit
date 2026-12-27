"""b032: longest palindromic substring, then Manacher's algorithm.

Every function here is iterative, so the input length is not limited by Python's
recursion limit. Characters are compared as Unicode code points.

Tie rule for every function that returns a piece: the leftmost longest piece wins.
"""
from __future__ import annotations

from collections.abc import Sequence


def longest_palindrome(s: str) -> str:
    """Base problem: grow outward from every center.

    Time O(n^2). Extra space O(1) apart from the returned piece.
    """
    n = len(s)
    best_start = 0
    best_length = 0
    for center in range(n):
        # (center, center) is an odd center and (center, center + 1) is an even center.
        for left, right in ((center, center), (center, center + 1)):
            while left >= 0 and right < n and s[left] == s[right]:
                left -= 1
                right += 1
            # The loop stops one step too far on both sides, so the piece is s[left+1:right].
            length = right - left - 1
            if length > best_length:  # strict, so an equal later piece never replaces it
                best_start = left + 1
                best_length = length
    return s[best_start:best_start + best_length]


def longest_palindrome_dp(s: str) -> str:
    """Variant 1: the table version. Time O(n^2) and space O(n^2)."""
    n = len(s)
    best_start = 0
    best_length = 0
    # is_pal[left][right] says whether s[left..right], with both ends included, is a palindrome.
    is_pal = [[False] * n for _ in range(n)]
    for length in range(1, n + 1):  # shorter pieces first, because the recurrence needs them
        for left in range(n - length + 1):
            right = left + length - 1
            if s[left] == s[right] and (length <= 2 or is_pal[left + 1][right - 1]):
                is_pal[left][right] = True
                if length > best_length:
                    best_start = left
                    best_length = length
    return s[best_start:best_start + best_length]


def palindrome_radii(items: Sequence[object]) -> list[int]:
    """Return a list with one number for each of the 2n + 1 centers.

    Entry c is the length of the longest palindrome whose start plus end equals c, where
    the end is exclusive. That palindrome is items[(c - r) // 2 : (c + r) // 2] for r = entry c.

    This is Manacher's algorithm. Time O(n) and space O(n).
    """
    # Position 2k + 1 of the padded list holds items[k], and every even position holds a
    # separator. Two positions at equal distance from a center have the same parity, so a
    # separator is only ever compared with a separator. No input value can cause a clash.
    padded: list[object] = [None] * (2 * len(items) + 1)
    padded[1::2] = items
    size = len(padded)
    radii = [0] * size
    center = 0  # center of the known palindrome that reaches farthest right
    edge = 0  # its last padded position, so edge == center + radii[center]
    for i in range(size):
        radius = 0
        if i < edge:
            # The mirror position tells us about i, but only up to the edge.
            radius = min(edge - i, radii[2 * center - i])
        while (i - radius - 1 >= 0 and i + radius + 1 < size
               and padded[i - radius - 1] == padded[i + radius + 1]):
            radius += 1
        radii[i] = radius
        if i + radius > edge:
            center = i
            edge = i + radius
    return radii


def longest_palindrome_manacher(s: str) -> str:
    """Follow-up 1: the same answer as longest_palindrome. Time O(n) and space O(n)."""
    radii = palindrome_radii(s)
    length = max(radii)  # there is at least one center, even for the empty string
    start = (radii.index(length) - length) // 2  # index() finds the leftmost center
    return s[start:start + length]


def longest_palindrome_starts(s: str) -> tuple[int, list[int]]:
    """Variant 2: return the greatest length and every start index that reaches it.

    The starts are in increasing order. The empty string gives (0, []).
    """
    if not s:
        return 0, []
    radii = palindrome_radii(s)
    length = max(radii)
    return length, [(c - length) // 2 for c, radius in enumerate(radii) if radius == length]


def count_palindromic_substrings(s: str) -> int:
    """Variant 3: return the number of non-empty palindromic pieces, counted by position."""
    # A center whose longest palindrome has length r also holds r - 2, r - 4 and so on.
    # The number of positive lengths in that list is r / 2 rounded up.
    return sum((radius + 1) // 2 for radius in palindrome_radii(s))


class PalindromeChecker:
    """Variant 4: many range queries on one fixed string."""

    def __init__(self, s: str) -> None:
        self._n = len(s)
        self._radii = palindrome_radii(s)

    def is_palindrome(self, left: int, right: int) -> bool:
        """Return whether s[left:right] is a palindrome. The end `right` is exclusive.

        An empty range is a palindrome. A range outside the string raises ValueError.
        """
        # Without this check, a negative index would silently read from the end of the list.
        if not 0 <= left <= right <= self._n:
            raise ValueError(f"range [{left}, {right}) does not fit a string of length {self._n}")
        return self._radii[left + right] >= right - left


class PalindromeStream:
    """Variant 5: the text arrives in chunks, and the answer stays current.

    The padded list of palindrome_radii is built one entry at a time. `_center` is always
    the smallest center whose palindrome reaches the last padded entry, so it marks the
    longest palindrome that ends at the current end of the text.
    A feed of k characters into a text of total length n keeps the whole run at O(n) time.
    """

    def __init__(self) -> None:
        self._padded: list[object] = [None]
        self._radii: list[int] = [0]  # final for every center before _center
        self._center = 0
        self._best_start = 0
        self._best_length = 0

    def feed(self, chunk: str) -> int:
        """Return the greatest palindrome length after adding this chunk."""
        for ch in chunk:
            self._append(ch)
            self._append(None)
            # The last entry is a separator now, so the radius equals a real length.
            length = self._radii[self._center]
            if length > self._best_length:
                self._best_length = length
                self._best_start = (self._center - length) // 2
        return self._best_length

    def best(self) -> str:
        """Return the leftmost longest palindrome of the text so far."""
        first = 2 * self._best_start + 1
        letters = self._padded[first:first + 2 * self._best_length:2]
        return "".join(str(ch) for ch in letters)

    def _append(self, entry: object) -> None:
        padded, radii = self._padded, self._radii
        edge = len(padded) - 1  # the last position before this entry
        padded.append(entry)
        radii.append(0)
        while True:
            before = self._center - radii[self._center] - 1
            if before >= 0 and padded[before] == entry:
                radii[self._center] += 1  # the palindrome at _center now reaches the new entry
                return
            # The radius of _center is final. Find the next center that reaches the old edge.
            old = self._center
            i = old + 1
            while i <= edge and radii[2 * old - i] < edge - i:
                radii[i] = radii[2 * old - i]  # strictly inside the edge, so it is final
                i += 1
            self._center = i
            if i > edge:
                return  # the new entry is its own center, with radius 0
            radii[i] = edge - i


if __name__ == "__main__":
    for text in ("", "z", "level up", "noon", "xabay", "abcd"):
        print(repr(text), repr(longest_palindrome(text)), repr(longest_palindrome_manacher(text)))
