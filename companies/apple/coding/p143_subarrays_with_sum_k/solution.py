"""p143: count the subarrays that add up to k, plus the bank's variants."""

from bisect import bisect_left
from typing import Dict, List, Sequence, Tuple


def _check_ints(nums: Sequence[int]) -> None:
    """Raise TypeError unless every value is an integer. A boolean is not one."""
    for value in nums:
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"not an integer: {value!r}")


def count_subarrays(nums: Sequence[int], k: int) -> int:
    """Return how many non-empty contiguous subarrays of nums add up to k.

    Values may be negative or zero. Raise TypeError for a value that is not an
    integer.
    """
    _check_ints(nums)
    _check_ints([k])
    # seen[s] is the number of earlier prefixes whose sum is s.
    # The empty prefix has sum 0, and it stands for subarrays that start at 0.
    seen: Dict[int, int] = {0: 1}
    prefix = 0
    total = 0
    for value in nums:
        prefix += value
        # Look up first and record second, so that an empty subarray never counts.
        total += seen.get(prefix - k, 0)
        seen[prefix] = seen.get(prefix, 0) + 1
    return total


class SubarraySumCounter:
    """Count subarrays with sum k while the values arrive one at a time.

    The attribute total is the count over all values added so far.
    """

    def __init__(self, k: int) -> None:
        """Start with no values."""
        _check_ints([k])
        self._k = k
        self._prefix = 0
        self._seen: Dict[int, int] = {0: 1}
        self.total = 0

    def add(self, value: int) -> int:
        """Add one value and return how many subarrays ending at it sum to k."""
        _check_ints([value])
        self._prefix += value
        ending_here = self._seen.get(self._prefix - self._k, 0)
        self._seen[self._prefix] = self._seen.get(self._prefix, 0) + 1
        self.total += ending_here
        return ending_here


def count_subarrays_nonnegative(nums: Sequence[int], k: int) -> int:
    """Return the same count as count_subarrays when no value is negative.

    Raise ValueError when nums holds a negative value.
    """
    _check_ints(nums)
    _check_ints([k])
    if any(value < 0 for value in nums):
        raise ValueError("this variant needs non-negative values")

    def count_at_most(limit: int) -> int:
        """Count non-empty subarrays whose sum is at most limit."""
        if limit < 0:
            return 0
        left = 0
        window = 0
        count = 0
        for right, value in enumerate(nums):
            window += value
            # limit >= 0, so the loop stops by the time the window is empty.
            while window > limit:
                window -= nums[left]
                left += 1
            # Every start from left to right gives a sum of at most limit.
            count += right - left + 1
        return count

    return count_at_most(k) - count_at_most(k - 1)


def list_subarrays(nums: Sequence[int], k: int) -> List[Tuple[int, int]]:
    """Return every (start, end) pair, both ends included, whose sum is k.

    The pairs are ordered by end and then by start.
    """
    _check_ints(nums)
    _check_ints([k])
    # starts[s] lists each index i where the sum of nums[:i] is s.
    starts: Dict[int, List[int]] = {0: [0]}
    prefix = 0
    found: List[Tuple[int, int]] = []
    for end, value in enumerate(nums):
        prefix += value
        for start in starts.get(prefix - k, ()):
            found.append((start, end))
        starts.setdefault(prefix, []).append(end + 1)
    return found


def longest_subarray(nums: Sequence[int], k: int) -> int:
    """Return the length of the longest subarray with sum k, or 0 if none exists."""
    _check_ints(nums)
    _check_ints([k])
    # Keep only the first index of each prefix sum, because it gives the most length.
    first: Dict[int, int] = {0: 0}
    prefix = 0
    best = 0
    for end, value in enumerate(nums, start=1):
        prefix += value
        start = first.get(prefix - k)
        if start is not None:
            best = max(best, end - start)
        first.setdefault(prefix, end)
    return best


def count_divisible_subarrays(nums: Sequence[int], divisor: int) -> int:
    """Return how many non-empty subarrays have a sum that is a multiple of divisor.

    Raise ValueError when divisor is below 1.
    """
    _check_ints(nums)
    _check_ints([divisor])
    if divisor < 1:
        raise ValueError("divisor must be at least 1")
    seen: Dict[int, int] = {0: 1}
    remainder = 0
    total = 0
    for value in nums:
        # Python's % is never negative here. Other languages may need a fix-up.
        remainder = (remainder + value) % divisor
        earlier = seen.get(remainder, 0)
        total += earlier
        seen[remainder] = earlier + 1
    return total


def count_subarrays_guaranteed(nums: Sequence[int], k: int) -> int:
    """Return the same count as count_subarrays, for follow-up 3."""
    _check_ints(nums)
    _check_ints([k])
    prefixes = [0]
    for value in nums:
        prefixes.append(prefixes[-1] + value)
    ordered = sorted(prefixes)
    # counts[p] belongs to the value ordered[p], where p is its first position.
    counts = [0] * len(ordered)
    counts[bisect_left(ordered, 0)] = 1
    total = 0
    for prefix in prefixes[1:]:
        position = bisect_left(ordered, prefix - k)
        if position < len(ordered) and ordered[position] == prefix - k:
            total += counts[position]
        counts[bisect_left(ordered, prefix)] += 1
    return total


def count_submatrices(matrix: Sequence[Sequence[int]], k: int) -> int:
    """Return how many non-empty rectangles of cells have the sum k.

    Raise ValueError when the rows have different lengths.
    """
    _check_ints([k])
    if not matrix:
        return 0
    width = len(matrix[0])
    for row in matrix:
        if len(row) != width:
            raise ValueError("every row must have the same length")
        _check_ints(row)
    grid = [list(row) for row in matrix]
    if len(grid) > width:
        # Transpose, so that the pairs of rows run over the shorter side.
        grid = [list(column) for column in zip(*grid)]
    if not grid:
        return 0
    total = 0
    for top in range(len(grid)):
        # column_sums[c] is the sum of column c from row top to row bottom.
        column_sums = [0] * len(grid[0])
        for bottom in range(top, len(grid)):
            seen: Dict[int, int] = {0: 1}
            prefix = 0
            for c, value in enumerate(grid[bottom]):
                column_sums[c] += value
                prefix += column_sums[c]
                total += seen.get(prefix - k, 0)
                seen[prefix] = seen.get(prefix, 0) + 1
    return total
