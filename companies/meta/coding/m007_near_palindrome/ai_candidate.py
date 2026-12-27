"""Near palindromes: one deletion, at most k, fewest, and exactly k deletions.

The one-deletion check uses two pointers and constant extra space. The k
versions share a search that tracks the furthest matched position for each
split of the deletions between the left end and the right end.
"""

from __future__ import annotations


def can_be_palindrome_with_one_deletion(s: str) -> bool:
    """Return True if removing zero or one character of s can leave a palindrome.

    Runs in O(n) time and O(1) extra space.
    """
    left, right = 0, len(s) - 1
    while left < right:
        if s[left] != s[right]:
            if s[left + 1] == s[right]:
                return _is_palindrome(s, left + 1, right)
            return _is_palindrome(s, left, right - 1)
        left += 1
        right -= 1
    return True


def can_be_palindrome_with_k_deletions(s: str, k: int) -> bool:
    """Return True if removing at most k characters of s can leave a palindrome.

    Raise ValueError if k is negative. Runs in O(n * (k + 1)) time.
    """
    _validate_k(k)
    return _fits_within(s, k)


def min_deletions_to_palindrome(s: str) -> int:
    """Return the smallest number of removals from s that leaves a palindrome.

    Runs in O(n * (d + 1)) time, where d is the returned value.
    """
    for deletions in range(len(s)):
        if _fits_within(s, deletions):
            return deletions
    return len(s)


def can_be_palindrome_with_exactly_k_deletions(s: str, k: int) -> bool:
    """Return True if removing exactly k characters of s can leave a palindrome.

    A shorter palindrome is always available by removing a middle character,
    so spare deletions can be spent there. Raise ValueError if k is negative.
    """
    _validate_k(k)
    return _fits_within(s, k)


def _validate_k(k: int) -> None:
    if k < 0:
        raise ValueError("k must be zero or more")


def _is_palindrome(s: str, left: int, right: int) -> bool:
    """Check the inclusive range s[left..right]."""
    while left < right:
        if s[left] != s[right]:
            return False
        left += 1
        right -= 1
    return True


def _fits_within(s: str, limit: int) -> bool:
    """Return True if at most limit deletions turn s into a palindrome.

    After a round with `total` deletions, reach[a] is the furthest left pointer
    when a of them were made on the left and total - a on the right.
    """
    n = len(s)
    reach: list[int] = []
    for total in range(limit + 1):
        current: list[int] = []
        for a in range(total + 1):
            left = 0
            if a > 0:
                left = reach[a - 1] + 1
            if a < total:
                left = max(left, reach[a])
            matched = left - a
            right = n - 1 - matched - (total - a)
            while left < right and s[left] == s[right]:
                left += 1
                right -= 1
            if left >= right:
                return True
            current.append(left)
        reach = current
    return False
