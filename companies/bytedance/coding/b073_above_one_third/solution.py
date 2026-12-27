"""b073: values that fill more than one third of a sorted list."""
from typing import Dict, List, Sequence, Tuple


def _first_index_of(nums: Sequence[int], value: int, lo: int, hi: int) -> int:
    """Return the first index in [lo, hi] that holds value.

    The caller guarantees that nums[hi] == value, so the answer exists.
    """
    while lo < hi:
        mid = (lo + hi) // 2
        if nums[mid] < value:
            lo = mid + 1  # value starts to the right of mid
        else:
            hi = mid  # nums[mid] == value, so the start is mid or earlier
    return lo


def _values_with_run(nums: Sequence[int], run: int) -> List[int]:
    """Return, in ascending order, the values that occur at least run times.

    Equal values are neighbours in a sorted list. A block of run or more
    neighbours must cover one of the indices run-1, 2*run-1, 3*run-1, ...
    Only the values at those probe indices can qualify.
    """
    n = len(nums)
    result: List[int] = []
    for probe in range(run - 1, n, run):
        value = nums[probe]
        if result and result[-1] == value:
            continue  # an earlier probe already reported this value
        # The block needs run cells, so looking further left adds nothing.
        start = _first_index_of(nums, value, probe - run + 1, probe)
        end = start + run - 1
        if end < n and nums[end] == value:
            result.append(value)
    return result


def _lower_bound(nums: Sequence[int], value: int) -> int:
    """Return the first index whose element is >= value, or len(nums)."""
    lo, hi = 0, len(nums)
    while lo < hi:
        mid = (lo + hi) // 2
        if nums[mid] < value:
            lo = mid + 1
        else:
            hi = mid
    return lo


def _upper_bound(nums: Sequence[int], value: int) -> int:
    """Return the first index whose element is > value, or len(nums)."""
    lo, hi = 0, len(nums)
    while lo < hi:
        mid = (lo + hi) // 2
        if nums[mid] <= value:
            lo = mid + 1
        else:
            hi = mid
    return lo


def _check_k(k: int) -> None:
    """Reject anything that is not a whole number of at least 1."""
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError("k must be an integer that is at least 1")


def above_one_third(nums: Sequence[int]) -> List[int]:
    """Base problem: Return each value of nums that occurs more than len(nums) / 3 times."""
    return _values_with_run(nums, len(nums) // 3 + 1)


def above_one_third_baseline(nums: Sequence[int]) -> List[int]:
    """Warm-up: Return each value of nums that occurs more than len(nums) / 3 times.

    This is the linear first answer: it measures each block of equal values.
    """
    n = len(nums)
    result: List[int] = []
    start = 0
    for i in range(1, n + 1):
        # A block closes at the end of the list or where the value changes.
        if i == n or nums[i] != nums[start]:
            if 3 * (i - start) > n:  # integer form of count > n / 3
                result.append(nums[start])
            start = i
    return result


def more_than_fraction(nums: Sequence[int], k: int) -> List[int]:
    """Variant 1: Return each value of nums that occurs more than len(nums) / k times."""
    _check_k(k)
    return _values_with_run(nums, len(nums) // k + 1)


def at_least_fraction(nums: Sequence[int], k: int) -> List[int]:
    """Variant 2: Return each value of nums that occurs at least len(nums) / k times."""
    _check_k(k)
    if len(nums) == 0:
        return []  # the rounded-up threshold would be 0, which is no run
    return _values_with_run(nums, (len(nums) + k - 1) // k)


def above_one_third_unsorted(nums: Sequence[int]) -> List[int]:
    """Variant 3: Return, ascending, each value that occurs more than len(nums) / 3 times.

    No order is given. The method uses two passes and at most two counters.
    """
    counters: Dict[int, int] = {}
    for value in nums:
        if value in counters:
            counters[value] += 1
        elif len(counters) < 2:
            counters[value] = 1
        else:
            # Cancel three different values: this one and one of each counter.
            for candidate in list(counters):
                counters[candidate] -= 1
                if counters[candidate] == 0:
                    del counters[candidate]

    # A survivor is only a candidate, so count the survivors exactly.
    exact = dict.fromkeys(counters, 0)
    for value in nums:
        if value in exact:
            exact[value] += 1
    return sorted(v for v, count in exact.items() if 3 * count > len(nums))


def occurrences(nums: Sequence[int], value: int) -> int:
    """Variant 4: Return how many elements of nums are equal to value."""
    return _upper_bound(nums, value) - _lower_bound(nums, value)


def above_one_third_with_counts(nums: Sequence[int]) -> List[Tuple[int, int]]:
    """Variant 5: Return (value, count) for each value with count above len(nums) / 3."""
    n = len(nums)
    result: List[Tuple[int, int]] = []
    if n == 0:
        return result  # there is no index to probe
    # A block longer than n / 3 covers index n // 3 or index 2 * n // 3.
    for probe in (n // 3, 2 * n // 3):
        value = nums[probe]
        if result and result[-1][0] == value:
            continue  # both probes hit the same block
        count = occurrences(nums, value)
        if 3 * count > n:
            result.append((value, count))
    return result
