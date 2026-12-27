"""Fewest single-letter replacements that make a password follow a palindrome rule."""

from __future__ import annotations

from collections import Counter
from string import ascii_lowercase

_LETTERS = frozenset(ascii_lowercase)


def _validate(password: str, k: int, *, whole_blocks: bool) -> None:
    """Raise ValueError when the arguments break the stated constraints."""
    if not password:
        raise ValueError("password must not be empty")
    # str.islower() accepts letters such as "é", so compare with a to z.
    if not _LETTERS.issuperset(password):
        raise ValueError("password must hold only the letters a to z")
    if not isinstance(k, int) or isinstance(k, bool):
        raise ValueError("k must be an integer")
    if not 1 <= k <= len(password):
        raise ValueError("k must be between 1 and the password length")
    if whole_blocks and len(password) % k != 0:
        raise ValueError("the password length must be a multiple of k")


def _changes_to_unify(letters: str) -> int:
    """Cost of making all letters equal: keep the most common one."""
    return len(letters) - max(Counter(letters).values())


def _mirror_pool(password: str, k: int, r: int) -> str:
    """Letters at offset r or at its mirror k - 1 - r, over all blocks."""
    mirror = k - 1 - r
    if r == mirror:  # The middle offset of an odd block must be taken once.
        return password[r::k]
    return password[r::k] + password[mirror::k]


def min_block_changes(password: str, k: int) -> int:
    """Return the fewest replacements that make every block a palindrome.

    Blocks are the consecutive, non-overlapping pieces of exactly k letters.
    Raise ValueError if the password is empty, holds anything other than the
    letters a to z, or if k is not an integer from 1 to the password length
    that divides the password length.
    """
    _validate(password, k, whole_blocks=True)
    changes = 0
    for start in range(0, len(password), k):
        left, right = start, start + k - 1
        while left < right:
            # Each position is in one mirrored pair, so pairs never interact.
            if password[left] != password[right]:
                changes += 1
            left += 1
            right -= 1
    return changes


def min_periodic_changes(password: str, k: int) -> int:
    """Return the fewest replacements for the repeating rule.

    The result must repeat with period k, and each block of k letters must be
    a palindrome. Raise ValueError under the same conditions as
    min_block_changes.
    """
    _validate(password, k, whole_blocks=True)
    # (k + 1) // 2 offsets cover each {r, k - 1 - r} set exactly once.
    return sum(
        _changes_to_unify(_mirror_pool(password, k, r))
        for r in range((k + 1) // 2)
    )


def min_window_changes(password: str, k: int) -> int:
    """Return the fewest replacements that make every length-k substring a palindrome.

    Overlapping substrings count too, and the password length need not be a
    multiple of k. Raise ValueError if the password is empty, holds anything
    other than the letters a to z, or if k is not an integer from 1 to the
    password length.
    """
    _validate(password, k, whole_blocks=False)
    if k == 1:
        return 0
    if k == len(password):  # There is one window, so no overlap constrains it.
        return min_block_changes(password, k)
    # Two neighboring windows force s[i] == s[i + 2] everywhere.
    if k % 2 == 1:
        # Mirrored positions already share parity, so two free letters remain.
        return _changes_to_unify(password[::2]) + _changes_to_unify(password[1::2])
    # An even window mirrors an even index onto an odd one: one letter remains.
    return _changes_to_unify(password)


def repair_periodic_password(password: str, k: int) -> str:
    """Return a password that meets the repeating rule with the fewest replacements.

    When several results need the same number of replacements, return the one
    that comes first alphabetically. Raise ValueError under the same
    conditions as min_block_changes.
    """
    _validate(password, k, whole_blocks=True)
    block = [""] * k
    for r in range((k + 1) // 2):
        counts = Counter(_mirror_pool(password, k, r))
        # Highest count first, then the smallest letter.
        keep = min(counts, key=lambda letter: (-counts[letter], letter))
        block[r] = block[k - 1 - r] = keep
    return "".join(block) * (len(password) // k)
