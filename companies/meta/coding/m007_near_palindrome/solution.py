"""Reference solution for m007: near palindromes."""

from __future__ import annotations


def can_be_palindrome_with_one_deletion(s: str) -> bool:
    """Return True if removing zero or one character of s can leave a palindrome.

    The empty string and one-character strings are palindromes.
    """
    left, right = 0, len(s) - 1
    while left < right:
        if s[left] != s[right]:
            # One of these two characters has to go, so try both choices.
            return _is_palindrome(s, left + 1, right) or _is_palindrome(
                s, left, right - 1
            )
        left += 1
        right -= 1
    return True


def can_be_palindrome_with_k_deletions(s: str, k: int) -> bool:
    """Return True if removing at most k characters of s can leave a palindrome.

    Raise ValueError if k is negative. A k larger than len(s) is allowed.
    """
    _check_k(k)
    return _fewest_deletions(s, k) is not None


def min_deletions_to_palindrome(s: str) -> int:
    """Return the smallest number of removals from s that leaves a palindrome.

    Return 0 for the empty string.
    """
    fewest = _fewest_deletions(s, len(s))
    assert fewest is not None  # Removing every character is enough.
    return fewest


def can_be_palindrome_with_exactly_k_deletions(s: str, k: int) -> bool:
    """Return True if removing exactly k characters of s can leave a palindrome.

    The empty string is a palindrome. Return False if k is larger than len(s).
    Raise ValueError if k is negative.
    """
    _check_k(k)
    # A palindrome of length L contains one of length L - 1 (drop a middle
    # character), so any spare deletions can be used up.
    return k <= len(s) and _fewest_deletions(s, k) is not None


def _check_k(k: int) -> None:
    if k < 0:
        raise ValueError("k must be zero or more")


def _is_palindrome(s: str, left: int, right: int) -> bool:
    """Check s[left..right], with both ends included."""
    while left < right:
        if s[left] != s[right]:
            return False
        left += 1
        right -= 1
    return True


def _fewest_deletions(s: str, limit: int) -> int | None:
    """Return the fewest deletions if that is at most limit, else None.

    Fix how many characters were deleted on the left (a) and on the right (b).
    The only thing left to track is how many outer pairs were matched, and more
    pairs is never worse. best[a] holds that maximum for b = deleted - a.
    """
    n = len(s)
    best = [0]
    for deleted in range(limit + 1):
        if deleted > 0:
            # Reach (a, b) from (a - 1, b) or from (a, b - 1).
            best = [
                max(
                    best[a - 1] if a > 0 else 0,
                    best[a] if a < deleted else 0,
                )
                for a in range(deleted + 1)
            ]
        for a in range(deleted + 1):
            left = best[a] + a
            right = n - 1 - best[a] - (deleted - a)
            while left < right and s[left] == s[right]:
                left += 1
                right -= 1
            if left >= right:
                return deleted
            best[a] = left - a
    return None
