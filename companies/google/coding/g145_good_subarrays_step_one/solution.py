"""g145: total of all subarrays whose neighbors always rise by one or always fall by one."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Sequence


def sum_good_subarrays(arr: Sequence[int]) -> int:
    """Return the sum of the element sums over all good subarrays."""
    total = 0
    # For the blocks that end at the current index: how many rise by one at every
    # step, and what all their elements add up to. The same pair for falling blocks.
    up_count = up_sum = 0
    down_count = down_sum = 0
    for i, value in enumerate(arr):
        if i > 0 and value - arr[i - 1] == 1:
            up_count += 1  # every older block grows by this value, plus the new [value]
            up_sum += up_count * value
        else:
            up_count, up_sum = 1, value
        if i > 0 and value - arr[i - 1] == -1:
            down_count += 1
            down_sum += down_count * value
        else:
            down_count, down_sum = 1, value
        total += up_sum + down_sum - value  # [value] is in both groups
    return total


def count_good_subarrays(arr: Sequence[int]) -> int:
    """Return the number of good subarrays."""
    total = 0
    up_count = down_count = 0
    for i, value in enumerate(arr):
        step = value - arr[i - 1] if i > 0 else 0
        up_count = up_count + 1 if step == 1 else 1
        down_count = down_count + 1 if step == -1 else 1
        total += up_count + down_count - 1
    return total


def _sum_one_direction(arr: Sequence[int], step: int) -> int:
    """Total over the subarrays, single elements included, whose steps all equal step."""
    total = count = block_sum = 0
    for i, value in enumerate(arr):
        if i > 0 and value - arr[i - 1] == step:
            count += 1
            block_sum += count * value
        else:
            count, block_sum = 1, value
        total += block_sum
    return total


def sum_step_subarrays(arr: Sequence[int], step: int) -> int:
    """Return the total when every step must be +step, or every step must be -step.

    Raise ValueError when step is negative.
    """
    if step < 0:
        raise ValueError("step must not be negative")
    total = _sum_one_direction(arr, step)
    if step > 0:  # for step 0 the two directions are the same rule
        total += _sum_one_direction(arr, -step) - sum(arr)
    return total


def running_totals(values: Iterable[int]) -> Iterator[int]:
    """Yield the base answer for the values seen so far, after each value."""
    total = 0
    previous = None
    up_count = up_sum = down_count = down_sum = 0
    for value in values:
        step = 0 if previous is None else value - previous
        up_count, up_sum = (up_count + 1, up_sum) if step == 1 else (1, 0)
        up_sum += up_count * value
        down_count, down_sum = (down_count + 1, down_sum) if step == -1 else (1, 0)
        down_sum += down_count * value
        total += up_sum + down_sum - value
        previous = value
        yield total


class GoodSubarrayRanges:
    """Answer the base question for any slice of a fixed array."""

    def __init__(self, arr: Sequence[int]) -> None:
        self._arr = list(arr)
        # _before[i] is the base answer for the first i values.
        self._before = [0, *running_totals(self._arr)]
        # _reach[i] is the last index of the longest good block that starts at i.
        n = len(self._arr)
        self._reach = list(range(n))
        for i in range(n - 2, -1, -1):
            step = self._arr[i + 1] - self._arr[i]
            if abs(step) == 1:
                last = self._reach[i + 1]
                same = last > i + 1 and self._arr[i + 2] - self._arr[i + 1] == step
                self._reach[i] = last if same else i + 1

    def total(self, left: int, right: int) -> int:
        """Return the base answer for the slice from left to right, both included.

        Raise IndexError unless 0 <= left <= right < len(arr).
        """
        if not 0 <= left <= right < len(self._arr):
            raise IndexError(f"bad slice: {left} to {right}")
        last = min(self._reach[left], right)
        size = last - left + 1
        # Every block inside left..last is good, and its values change evenly.
        ends = self._arr[left] + self._arr[last]
        first_run = ends * size * (size + 1) * (size + 2) // 12
        # A good block that ends after last cannot start before last.
        return first_run + self._before[right + 1] - self._before[last + 1]
