"""g116: Largest group of two-digit numbers that share a digit, with variants."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Sequence
from itertools import combinations


def _digits(number: int) -> set[int]:
    """Return the distinct digits of a two-digit number."""
    # bool is a subclass of int, but True is below 10 and is rejected here too.
    if not isinstance(number, int) or not 10 <= number <= 99:
        raise ValueError(f"not a two-digit number: {number!r}")
    return {number // 10, number % 10}


def largest_shared_digit_group(numbers: Sequence[int]) -> int:
    """Return the size of the largest group with one digit in every number."""
    counts = [0] * 10
    for number in numbers:
        # The set counts a number such as 55 once for the digit 5.
        for digit in _digits(number):
            counts[digit] += 1
    return max(counts)


def shared_digit_group_members(numbers: Sequence[int]) -> tuple[int | None, list[int]]:
    """Return (digit, members) for the largest group, in input order.

    Equal sizes go to the smaller digit. An empty input gives (None, []).
    """
    groups: list[list[int]] = [[] for _ in range(10)]
    for number in numbers:
        for digit in _digits(number):
            groups[digit].append(number)
    # max returns the first best index, which is the smallest digit.
    best = max(range(10), key=lambda digit: len(groups[digit]))
    return (best, groups[best]) if groups[best] else (None, [])


def largest_group_any_length(numbers: Iterable[int]) -> int:
    """Solve the base problem for non-negative integers of any length."""
    counts = [0] * 10
    for number in numbers:
        if number < 0:
            raise ValueError("numbers must not be negative")
        for char in set(str(number)):
            counts[int(char)] += 1
    return max(counts)


def largest_pairwise_group(numbers: Sequence[int]) -> int:
    """Return the largest group in which every two numbers share some digit.

    Different pairs may share different digits, as in 12, 23 and 13.
    """
    pairs: Counter[tuple[int, int]] = Counter()
    for number in numbers:
        digits = _digits(number)
        if len(digits) == 2:
            pairs[(min(digits), max(digits))] += 1
    best = largest_shared_digit_group(numbers)
    # The only other possible shape uses three digits a, b, c in pairs.
    for a, b, c in combinations(range(10), 3):
        best = max(best, pairs[a, b] + pairs[b, c] + pairs[a, c])
    return best


def largest_linked_group(numbers: Sequence[int]) -> int:
    """Return the largest group connected by a chain of shared digits.

    This is the union-find problem. It is not the base problem.
    """
    parent = list(range(10))

    def find(digit: int) -> int:
        while parent[digit] != digit:
            parent[digit] = parent[parent[digit]]
            digit = parent[digit]
        return digit

    for number in numbers:
        digits = _digits(number)
        parent[find(min(digits))] = find(max(digits))
    sizes = Counter(find(number % 10) for number in numbers)
    return max(sizes.values(), default=0)


class SharedDigitCounter:
    """Keep the base answer while numbers are added and removed."""

    def __init__(self, numbers: Iterable[int] = ()) -> None:
        self._present: Counter[int] = Counter()
        self._counts = [0] * 10
        for number in numbers:
            self.add(number)

    def add(self, number: int) -> None:
        """Add one copy of a number."""
        for digit in _digits(number):
            self._counts[digit] += 1
        self._present[number] += 1

    def remove(self, number: int) -> None:
        """Remove one copy. Raise KeyError when no copy is present."""
        if self._present[number] == 0:
            raise KeyError(number)
        self._present[number] -= 1
        for digit in _digits(number):
            self._counts[digit] -= 1

    def largest(self) -> int:
        """Return the size of the largest group now."""
        return max(self._counts)
