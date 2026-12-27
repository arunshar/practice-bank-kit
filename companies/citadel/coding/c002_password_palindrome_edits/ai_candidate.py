"""Minimum character replacements for block, periodic and sliding-window palindrome rules.

Every rule splits the password into groups of positions that must hold the same
letter. A group is repaired most cheaply by keeping its most frequent letter, so
each function finds its groups and adds up the cost of each one.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from string import ascii_lowercase

_ALPHABET = frozenset(ascii_lowercase)


def _check_password(password: str) -> None:
    """Raise ValueError unless the password is non-empty and uses only a to z."""
    if not password:
        raise ValueError("password must not be empty")
    if any(ch not in _ALPHABET for ch in password):
        raise ValueError("password must contain only the letters a to z")


def _check_k(password: str, k: int, *, must_divide: bool) -> None:
    """Raise ValueError unless k is a usable block or window length."""
    if isinstance(k, bool) or not isinstance(k, int):
        raise ValueError("k must be an integer")
    if k < 1 or k > len(password):
        raise ValueError("k must be between 1 and the password length")
    if must_divide and len(password) % k:
        raise ValueError("the password length must be a multiple of k")


def _group_cost(letters: Iterable[str]) -> int:
    """Return the replacements needed to make all the given letters equal."""
    counts = Counter(letters)
    return sum(counts.values()) - max(counts.values(), default=0)


def min_block_changes(password: str, k: int) -> int:
    """Return the fewest replacements that make every k-letter block a palindrome.

    Runs in O(n) time and O(1) extra space.
    """
    _check_password(password)
    _check_k(password, k, must_divide=True)
    half = k // 2
    changes = 0
    for start in range(0, len(password), k):
        end = start + k - 1
        for offset in range(half):
            if password[start + offset] != password[end - offset]:
                changes += 1
    return changes


def min_periodic_changes(password: str, k: int) -> int:
    """Return the fewest replacements that give one palindromic block, repeated.

    Offset r and its mirror k - 1 - r must hold the same letter in every block,
    so each mirrored pair of offsets forms one group. Runs in O(n) time.
    """
    _check_password(password)
    _check_k(password, k, must_divide=True)
    changes = 0
    for r in range(k // 2):
        mirror = k - 1 - r
        changes += _group_cost(password[r::k] + password[mirror::k])
    return changes


def min_window_changes(password: str, k: int) -> int:
    """Return the fewest replacements that make every k-letter substring a palindrome.

    Neighboring windows force password[i] == password[i + 2], so each parity
    class holds a single letter. An even k also mirrors even positions onto odd
    ones, which merges the two classes. Runs in O(n) time.
    """
    _check_password(password)
    _check_k(password, k, must_divide=False)
    if k == 1:
        return 0
    if k % 2 == 0:
        return _group_cost(password)
    return _group_cost(password[0::2]) + _group_cost(password[1::2])


def repair_periodic_password(password: str, k: int) -> str:
    """Return the cheapest repair under the repeating rule.

    Among repairs with the fewest replacements, the alphabetically first one is
    returned. Runs in O(n) time.
    """
    _check_password(password)
    _check_k(password, k, must_divide=True)
    block = [""] * k
    for r in range((k + 1) // 2):
        offsets = {r, k - 1 - r}
        counts = Counter(ch for i, ch in enumerate(password) if i % k in offsets)
        top = max(counts.values())
        letter = min(ch for ch, count in counts.items() if count == top)
        for offset in offsets:
            block[offset] = letter
    return "".join(block) * (len(password) // k)
