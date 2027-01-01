"""g149: count pairs of touching substrings that use the same set of letters."""

from __future__ import annotations

from bisect import insort
from collections.abc import Iterator


def _letter_numbers(s: str) -> list[int]:
    """Map a..z to 0..25. Raise ValueError for any other character."""
    if any(not "a" <= char <= "z" for char in s):
        raise ValueError("the string may hold only the letters a to z")
    return [ord(char) - ord("a") for char in s]


def _matching_blocks(s: str) -> Iterator[tuple[int, range, range]]:
    """Yield (j, starts, ends) so that every i in starts and k in ends fits with j."""
    letters = _letter_numbers(s)
    n = len(letters)

    # following[i] is the next index with the same letter as index i, or n.
    following = [n] * n
    nearest: dict[int, int] = {}
    for i in range(n - 1, -1, -1):
        following[i] = nearest.get(letters[i], n)
        nearest[letters[i]] = i

    # One index for each letter on each side of the split, nearest to the split first.
    behind: list[int] = []  # the last place of each letter at or before j
    ahead = sorted(nearest.values())  # the first place of each letter after j
    last: dict[int, int] = {}  # letter -> its index in behind

    for j in range(n - 1):
        # Index j moves from the right side to the left side.
        letter = letters[j]
        ahead.pop(0)
        if following[j] < n:
            insort(ahead, following[j])
        if letter in last:
            behind.remove(last[letter])
        behind.insert(0, j)
        last[letter] = j

        left_set = right_set = 0  # letter sets as 26-bit numbers
        for size in range(1, min(len(behind), len(ahead)) + 1):
            # Here each side has its first `size` distinct letters.
            left_set |= 1 << letters[behind[size - 1]]
            right_set |= 1 << letters[ahead[size - 1]]
            if left_set == right_set:
                low = behind[size] + 1 if size < len(behind) else 0
                high = ahead[size] - 1 if size < len(ahead) else n - 1
                yield (
                    j,
                    range(low, behind[size - 1] + 1),
                    range(ahead[size - 1], high + 1),
                )


def count_matching_splits(s: str) -> int:
    """Return the number of triplets (i, j, k) with equal letter sets on both sides.

    Raise ValueError when a character is not a lowercase letter from a to z.
    """
    return sum(len(starts) * len(ends) for _, starts, ends in _matching_blocks(s))


def longest_matching_split(s: str) -> tuple[int, int, int] | None:
    """Return the triplet (i, j, k) that covers the most characters, or None.

    Equal lengths go to the smaller i, and then to the smaller j.
    Raise ValueError when a character is not a lowercase letter from a to z.
    """
    best: tuple[int, int, int] | None = None
    best_key = (0, 0, 0)
    for j, starts, ends in _matching_blocks(s):
        i, k = starts[0], ends[-1]
        key = (i - k, i, j)  # a longer pair has a smaller i - k
        if best is None or key < best_key:
            best, best_key = (i, j, k), key
    return best


def count_matching_splits_with_counts(s: str) -> int:
    """Return the number of triplets in which every letter appears equally often on both sides.

    Raise ValueError when a character is not a lowercase letter from a to z.
    """
    letters = _letter_numbers(s)
    n = len(letters)
    total = 0
    for j in range(n - 1):
        surplus = [0] * 26  # copies on the left minus copies on the right
        uneven = 0  # how many letters have a surplus that is not 0
        for size in range(1, min(j + 1, n - 1 - j) + 1):
            for letter, change in ((letters[j + 1 - size], 1), (letters[j + size], -1)):
                before = surplus[letter]
                surplus[letter] = before + change
                uneven += (before + change != 0) - (before != 0)
            total += uneven == 0
    return total
