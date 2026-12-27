"""u056: total replacement cost to make every substring a palindrome."""

from __future__ import annotations


def total_palindrome_cost(s: str) -> int:
    """Return the sum, over all substrings of s, of the fewest single-character
    replacements that make that substring a palindrome.

    Characters are compared exactly. The empty string returns 0.
    """
    n = len(s)

    # Positions of each character, in increasing order.
    positions: dict[str, list[int]] = {}
    for index, char in enumerate(s):
        positions.setdefault(char, []).append(index)

    # Start from the cost if every mirrored pair were a mismatch, then take
    # away the pairs whose two characters are equal.
    equal_pairs = sum(_mirror_count(group, n) for group in positions.values())
    return _all_mirrored_pairs(n) - equal_pairs


def substring_cost(s: str, l: int, r: int) -> int:
    """Return the fewest single-character replacements that make s[l..r]
    (both ends included) a palindrome.

    Raise ValueError unless 0 <= l <= r < len(s).
    """
    if not 0 <= l <= r < len(s):
        raise ValueError("indices must satisfy 0 <= l <= r < len(s)")
    mismatches = 0
    while l < r:
        if s[l] != s[r]:
            mismatches += 1
        l += 1
        r -= 1
    return mismatches


def _all_mirrored_pairs(n: int) -> int:
    """A substring of length L has L // 2 mirrored pairs, and n - L + 1
    substrings have that length."""
    return sum((n - length + 1) * (length // 2) for length in range(2, n + 1))


def _mirror_count(group: list[int], n: int) -> int:
    """Sum min(i + 1, n - j) over all pairs i < j of the sorted positions."""
    total = 0
    lo, hi = 0, len(group) - 1
    while lo < hi:
        left_room = group[lo] + 1   # places for the substring's left end
        right_room = n - group[hi]  # places for the substring's right end
        if left_room <= right_room:
            # Every partner of lo up to hi has at least right_room on its
            # right, so left_room is the minimum for all hi - lo pairs.
            total += left_room * (hi - lo)
            lo += 1
        else:
            # Symmetric case: right_room is the minimum for all pairs of hi.
            total += right_room * (hi - lo)
            hi -= 1
    return total


if __name__ == "__main__":
    print(total_palindrome_cost(input().strip()))
