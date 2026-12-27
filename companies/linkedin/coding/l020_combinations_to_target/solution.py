"""l020: Unique combinations that sum to a target, with its variants."""

from collections import Counter
from typing import List, Sequence


def _check_positive_int(value: object, name: str) -> None:
    """Raise ValueError unless value is an int of at least 1 (bool is refused)."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a positive integer, got {value!r}")


def _check_inputs(candidates: Sequence[int], target: int) -> None:
    _check_positive_int(target, "target")
    for value in candidates:
        _check_positive_int(value, "every candidate")


def _next_larger_index(values: Sequence[int]) -> List[int]:
    """For sorted values, map each index to the first index with a larger value."""
    n = len(values)
    jump = [n] * n
    for i in range(n - 2, -1, -1):
        jump[i] = jump[i + 1] if values[i] == values[i + 1] else i + 1
    return jump


def _search(values: Sequence[int], target: int, step: int) -> List[List[int]]:
    """Depth-first search over sorted positive values with an explicit stack.

    step is 1 when an element is spent once it is chosen, and 0 when the same
    element may be chosen again. No other part of the search changes.
    """
    n = len(values)
    jump = _next_larger_index(values)
    results: List[List[int]] = []
    chosen: List[int] = []  # indices on the current path
    remaining = target
    i = 0  # next index to try at the current depth
    while True:
        if i < n and values[i] <= remaining:
            chosen.append(i)
            remaining -= values[i]
            if remaining > 0:
                i += step  # go one level deeper
                continue
            results.append([values[k] for k in chosen])
        # Either an answer was saved or no value fits here, so undo one choice.
        if not chosen:
            return results
        last = chosen.pop()
        remaining += values[last]
        # Equal values would rebuild the same combinations at this depth.
        i = jump[last]


def unique_combinations(candidates: Sequence[int], target: int) -> List[List[int]]:
    """Return every distinct combination of candidates that sums to target.

    Each list element may be used at most once. Each combination is in
    nondecreasing order and the combinations are in lexicographic order.
    Return [] when there is none. The input is not modified.
    Raise ValueError when target or any candidate is not a positive integer.
    """
    _check_inputs(candidates, target)
    return _search(sorted(candidates), target, step=1)


def combinations_with_reuse(candidates: Sequence[int], target: int) -> List[List[int]]:
    """Return every distinct combination when a value may be used any number of times.

    A value that is repeated in the input counts as one value. The output
    order, the empty result and the errors match unique_combinations.
    """
    _check_inputs(candidates, target)
    return _search(sorted(set(candidates)), target, step=0)


def count_unique_combinations(candidates: Sequence[int], target: int) -> int:
    """Return how many combinations unique_combinations would return.

    It must stay fast when that number is too large to list.
    Raise ValueError when target or any candidate is not a positive integer.
    """
    _check_inputs(candidates, target)
    ways = [1] + [0] * target  # ways[s]: distinct combinations with sum s
    for value, copies in Counter(candidates).items():
        # Go downward so ways[s - k * value] still excludes this value.
        for s in range(target, value - 1, -1):
            for used in range(1, min(copies, s // value) + 1):
                ways[s] += ways[s - used * value]
    return ways[target]


def unique_combinations_few_answers(
    candidates: Sequence[int], target: int
) -> List[List[int]]:
    """Return exactly what unique_combinations returns, with the same errors.

    It must stay fast when very few combinations reach the target, even if a
    huge number of smaller sums can be formed.
    """
    _check_inputs(candidates, target)
    values = sorted(candidates)
    n = len(values)
    jump = _next_larger_index(values)

    # Bit s of reach[i] is 1 when some subset of values[i:] sums to s.
    mask = (1 << (target + 1)) - 1
    reach = [1] * (n + 1)
    for i in range(n - 1, -1, -1):
        reach[i] = (reach[i + 1] | (reach[i + 1] << values[i])) & mask

    results: List[List[int]] = []
    chosen: List[int] = []
    remaining = target
    i = 0
    while True:
        # Move to the next value that can still be completed to the target.
        while (reach[i] >> remaining) & 1:
            rest = remaining - values[i]
            if rest >= 0 and (reach[i + 1] >> rest) & 1:
                break
            i = jump[i]
        else:
            if not chosen:
                return results
            last = chosen.pop()
            remaining += values[last]
            i = jump[last]
            continue
        chosen.append(i)
        remaining -= values[i]
        if remaining > 0:
            i += 1
            continue
        results.append([values[k] for k in chosen])
        last = chosen.pop()
        remaining += values[last]
        i = jump[last]


def min_largest_part_sum(numbers: Sequence[int], parts: int) -> int:
    """Return the smallest possible value of the largest part sum.

    numbers is cut into exactly `parts` non-empty contiguous parts.
    Raise ValueError when a number is not a non-negative integer, or when
    parts is not an integer from 1 to len(numbers).
    """
    _check_positive_int(parts, "parts")
    for value in numbers:
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"every number must be a non-negative integer, got {value!r}")
    if parts > len(numbers):
        raise ValueError("there are more parts than numbers")

    def parts_needed(limit: int) -> int:
        """Fewest parts when no part sum may exceed limit (limit >= max)."""
        count, current = 1, 0
        for value in numbers:
            if current + value > limit:
                count += 1
                current = 0
            current += value
        return count

    low, high = max(numbers), sum(numbers)
    while low < high:
        middle = (low + high) // 2
        if parts_needed(middle) <= parts:
            high = middle
        else:
            low = middle + 1
    return low
