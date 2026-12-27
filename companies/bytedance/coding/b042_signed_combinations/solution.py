"""b042: every distinct combination that hits a target, when values may be negative.

unique_combinations          base question, search that only walks branches that can finish
unique_combinations_plain    the same answer from the short version to write first
solve                        the whole program: input text in, output text out
count_combinations           variant 1: only the number of combinations
unique_combinations_of_size  variant 2: combinations with exactly `size` elements

The two searches recurse once per chosen element, so the call depth is at most
len(numbers) + 1. The question allows 20 elements. Python's default limit is 1000 frames,
so inputs with about 1000 elements or more would need an explicit stack.
"""
from __future__ import annotations

import re
import sys
from collections import Counter
from collections.abc import Sequence
from itertools import accumulate

MAX_LENGTH = 20
MAX_VALUE = 50
MAX_TARGET = 200

# Only the ten ASCII digits count. int() alone would also accept "1_0" and other scripts.
_INTEGER = re.compile(r"[+-]?[0-9]+")


def _check_integers(numbers: Sequence[int], target: int) -> None:
    """Raise ValueError unless every number and the target are plain integers."""
    for value in (*numbers, target):
        if type(value) is not int:
            raise ValueError(f"expected an integer, got {value!r}")


def _reachable_sums(values: Sequence[int]) -> list[set[int]]:
    """reachable[i] holds every sum that some subset of values[i:] can make.

    The empty subset counts, so 0 is in every set.
    """
    reachable: list[set[int]] = [{0} for _ in range(len(values) + 1)]
    for i in range(len(values) - 1, -1, -1):
        later = reachable[i + 1]
        reachable[i] = later | {total + values[i] for total in later}
    return reachable


def unique_combinations(
    numbers: Sequence[int], target: int, include_empty: bool = False
) -> list[list[int]]:
    """Return every distinct combination of elements whose sum is the target.

    The empty combination is left out unless include_empty is true.
    """
    _check_integers(numbers, target)
    values = sorted(numbers)
    reachable = _reachable_sums(values)
    found: list[list[int]] = [[]] if include_empty and target == 0 else []
    path: list[int] = []

    def extend(start: int, remaining: int) -> None:
        for i in range(start, len(values)):
            value = values[i]
            # The first copy at this depth already covers every combination that
            # a later equal copy could start.
            if i > start and value == values[i - 1]:
                continue
            left = remaining - value
            # Take the value only if the elements after it can still make up the rest.
            if left not in reachable[i + 1]:
                continue
            path.append(value)
            if left == 0:
                found.append(path.copy())
            # Do not stop after a hit. Later values can add up to zero.
            extend(i + 1, left)
            path.pop()

    extend(0, target)
    return found


def unique_combinations_plain(numbers: Sequence[int], target: int) -> list[list[int]]:
    """Return the same list as unique_combinations. This is the plain version."""
    _check_integers(numbers, target)
    values = sorted(numbers)
    found: list[list[int]] = []
    path: list[int] = []

    def extend(start: int, remaining: int) -> None:
        if path and remaining == 0:
            found.append(path.copy())
        for i in range(start, len(values)):
            if i > start and values[i] == values[i - 1]:
                continue
            path.append(values[i])
            extend(i + 1, remaining - values[i])
            path.pop()

    extend(0, target)
    return found


def count_combinations(
    numbers: Sequence[int], target: int, include_empty: bool = False
) -> int:
    """Variant 1: Return how many distinct combinations sum to the target."""
    _check_integers(numbers, target)
    ways: Counter[int] = Counter({0: 1})  # sum -> number of combinations so far
    for value, copies in Counter(numbers).items():
        updated: Counter[int] = Counter()
        for total, count in ways.items():
            # A combination is fixed by how many copies of each distinct value it uses.
            for used in range(copies + 1):
                updated[total + used * value] += count
        ways = updated
    answer = ways[target]
    if target == 0 and not include_empty:
        answer -= 1  # the empty combination was counted once
    return answer


def unique_combinations_of_size(
    numbers: Sequence[int], target: int, size: int
) -> list[list[int]]:
    """Variant 2: Return the distinct combinations with exactly `size` elements."""
    _check_integers(numbers, target)
    if type(size) is not int or size < 0:
        raise ValueError(f"size must be a non-negative integer, got {size!r}")
    values = sorted(numbers)
    n = len(values)
    prefix = [0, *accumulate(values)]  # prefix[i] is the sum of the i smallest values
    found: list[list[int]] = []
    path: list[int] = []

    def extend(start: int, remaining: int, needed: int) -> None:
        if needed == 0:
            if remaining == 0:
                found.append(path.copy())
            return
        for i in range(start, n - needed + 1):
            if i > start and values[i] == values[i - 1]:
                continue
            # The smallest possible sum from here only grows with i, so stopping is safe
            # even with negative values, because the number of elements is fixed.
            if prefix[i + needed] - prefix[i] > remaining:
                break
            # The largest sum that starts with values[i] uses the needed - 1 largest values.
            if values[i] + prefix[n] - prefix[n - needed + 1] < remaining:
                continue
            path.append(values[i])
            extend(i + 1, remaining - values[i], needed - 1)
            path.pop()

    extend(0, target, size)
    return found


def parse_input(text: str) -> tuple[list[int], int]:
    """Return the numbers and the target. Raise ValueError on input outside the limits."""
    tokens = text.split()
    for token in tokens:
        if not _INTEGER.fullmatch(token):
            raise ValueError(f"not an integer: {token!r}")
    data = [int(token) for token in tokens]
    if not data:
        raise ValueError("the input is empty")
    length = data[0]
    if not 1 <= length <= MAX_LENGTH:
        raise ValueError(f"n must be from 1 to {MAX_LENGTH}, got {length}")
    if len(data) != length + 2:
        raise ValueError(f"expected {length} numbers and one target after n")
    numbers, target = data[1:-1], data[-1]
    if any(abs(value) > MAX_VALUE for value in numbers):
        raise ValueError(f"each number must be from {-MAX_VALUE} to {MAX_VALUE}")
    if abs(target) > MAX_TARGET:
        raise ValueError(f"the target must be from {-MAX_TARGET} to {MAX_TARGET}")
    return numbers, target


def solve(text: str) -> str:
    """Return one combination per line, or an empty string when there is none."""
    numbers, target = parse_input(text)
    return "\n".join(
        " ".join(map(str, combination))
        for combination in unique_combinations(numbers, target)
    )


if __name__ == "__main__":
    print(solve(sys.stdin.read()))  # print adds the newline, so "no answer" is an empty line
