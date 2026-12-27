"""l020: Unique combinations that sum to a target, with its variants.

One iterative backtracking search over the sorted values serves every function
that lists combinations. Counting uses dynamic programming over sums, and the
splitting variant uses binary search on the answer.
"""

from __future__ import annotations

from collections import Counter
from functools import lru_cache
from typing import List, Optional, Sequence, Tuple


def _require_int(value: object, minimum: int, name: str) -> None:
    """Raise ValueError unless value is a plain int of at least minimum."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}, got {value!r}")


def _validate(candidates: Sequence[int], target: int) -> None:
    _require_int(target, 1, "target")
    for value in candidates:
        _require_int(value, 1, "candidate")


def _next_distinct(values: Sequence[int]) -> List[int]:
    """Map each index of a sorted list to the index where the next value starts."""
    following = list(range(1, len(values) + 1))
    for i in range(len(values) - 2, 0, -1):
        if values[i] == values[i + 1]:
            following[i] = following[i + 1]
    return following


def _suffix_sums(values: Sequence[int], target: int) -> List[int]:
    """Return bit sets where bit s of entry i says that values[i:] can form s."""
    mask = (1 << (target + 1)) - 1
    reach = [1] * (len(values) + 1)
    for i in range(len(values) - 1, -1, -1):
        reach[i] = (reach[i + 1] | (reach[i + 1] << values[i])) & mask
    return reach


def _search(
    values: Sequence[int],
    target: int,
    reuse: bool = False,
    reach: Optional[List[int]] = None,
) -> List[List[int]]:
    """List the combinations of sorted positive values that sum to target.

    With reuse, a chosen value stays available at the next depth. With reach,
    a value is chosen only when the elements after it can form the rest.
    """
    following = _next_distinct(values)
    results: List[List[int]] = []
    path: List[int] = []  # indices of the chosen elements
    remaining = target
    i = 0
    while True:
        if reach is not None:
            while (
                i < len(values)
                and values[i] <= remaining
                and not (reach[i + 1] >> (remaining - values[i])) & 1
            ):
                i = following[i]

        if i < len(values) and values[i] <= remaining:
            path.append(i)
            remaining -= values[i]
            if remaining > 0:
                i = i if reuse else i + 1
                continue
            results.append([values[index] for index in path])

        if not path:
            return results
        last = path.pop()
        remaining += values[last]
        i = following[last]


@lru_cache(maxsize=1024)
def _search_with_reuse(values: Tuple[int, ...], target: int) -> List[List[int]]:
    """Search over distinct sorted values, remembering recent queries."""
    return _search(values, target, reuse=True)


def unique_combinations(candidates: Sequence[int], target: int) -> List[List[int]]:
    """Return every distinct combination of candidates that sums to target.

    Each list element is used at most once. Combinations are nondecreasing and
    are listed in lexicographic order.
    """
    _validate(candidates, target)
    return _search(sorted(candidates), target)


def combinations_with_reuse(candidates: Sequence[int], target: int) -> List[List[int]]:
    """Return every distinct combination when values may be used repeatedly.

    A value that appears more than once in the input counts as one value.
    """
    _validate(candidates, target)
    return _search_with_reuse(tuple(sorted(set(candidates))), target)


def count_unique_combinations(candidates: Sequence[int], target: int) -> int:
    """Return the number of distinct combinations without listing them."""
    _validate(candidates, target)
    ways = [1] + [0] * target
    for value, copies in Counter(candidates).items():
        updated = ways[:]
        for total in range(value, target + 1):
            for used in range(1, min(copies, total // value) + 1):
                updated[total] += ways[total - used * value]
        ways = updated
    return ways[target]


def unique_combinations_few_answers(
    candidates: Sequence[int], target: int
) -> List[List[int]]:
    """Return the result of unique_combinations, skipping hopeless branches.

    Precomputed suffix sums ensure that every partial combination the search
    builds can still reach the target.
    """
    _validate(candidates, target)
    values = sorted(candidates)
    return _search(values, target, reach=_suffix_sums(values, target))


def min_largest_part_sum(numbers: Sequence[int], parts: int) -> int:
    """Return the smallest possible largest sum over exactly `parts` parts.

    The parts are contiguous and non-empty. The answer lies between the average
    part sum and the total, so binary search over that range finds it.
    """
    _require_int(parts, 1, "parts")
    for value in numbers:
        _require_int(value, 0, "number")
    if parts > len(numbers):
        raise ValueError("parts cannot exceed the number of elements")

    def fits(limit: int) -> bool:
        """Fill parts greedily and report whether they stay within the budget."""
        used, current = 1, 0
        for value in numbers:
            if current + value > limit:
                used += 1
                current = value
            else:
                current += value
        return used <= parts

    total = sum(numbers)
    low, high = total // parts, total
    while low < high:
        middle = (low + high) // 2
        if fits(middle):
            high = middle
        else:
            low = middle + 1
    return low
