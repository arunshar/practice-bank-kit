"""w026: House robber on a circle, with three practice variants."""

from __future__ import annotations

from collections.abc import Sequence


def _check_amounts(nums: Sequence[int]) -> None:
    """Raise ValueError unless every amount is an integer of at least 0."""
    for index, amount in enumerate(nums):
        # bool is a subclass of int, so it needs its own test.
        if isinstance(amount, bool) or not isinstance(amount, int):
            raise ValueError(f"amount at house {index} is not an integer")
        if amount < 0:
            raise ValueError(f"amount at house {index} is negative")


def _best_in_range(nums: Sequence[int], start: int, stop: int) -> int:
    """Solve the straight street made of houses start to stop - 1."""
    before_previous = 0  # best total that ends two houses back
    previous = 0  # best total that ends one house back
    for index in range(start, stop):
        # Skip this house, or take it and add the best from two houses back.
        current = max(previous, before_previous + nums[index])
        before_previous, previous = previous, current
    return previous


def max_loot_circle(nums: Sequence[int]) -> int:
    """Return the largest total when the houses stand on a ring.

    No two chosen houses may be next to each other, and the first and last
    houses are neighbors. No houses give 0, and one house gives its amount.
    Raise ValueError for a negative or non-integer amount.
    """
    _check_amounts(nums)
    n = len(nums)
    if n == 0:
        return 0
    if n == 1:
        return nums[0]  # both ranges below would be empty
    # A valid choice leaves out the last house or the first house.
    return max(_best_in_range(nums, 0, n - 1), _best_in_range(nums, 1, n))


def max_loot_row(nums: Sequence[int]) -> int:
    """Return the largest total when the houses stand on a straight street.

    No two chosen houses may be next to each other. An empty street gives 0.
    Raise ValueError for a negative or non-integer amount.
    """
    _check_amounts(nums)
    return _best_in_range(nums, 0, len(nums))


def _choose_in_range(
    nums: Sequence[int], start: int, stop: int
) -> tuple[int, list[int]]:
    """Return the best total and one best choice for houses start to stop - 1."""
    size = stop - start
    # best[k] is the best total for the first k houses of the range.
    best = [0] * (size + 1)
    for k in range(1, size + 1):
        two_back = best[k - 2] if k >= 2 else 0
        best[k] = max(best[k - 1], two_back + nums[start + k - 1])

    chosen: list[int] = []
    k = size
    while k > 0:
        if best[k] == best[k - 1]:
            k -= 1  # the total does not need this house
        else:
            chosen.append(start + k - 1)
            k -= 2  # the house before a taken house must be skipped
    chosen.reverse()
    return best[size], chosen


def choose_houses_circle(nums: Sequence[int]) -> list[int]:
    """Return the indices of one best choice on the ring, in increasing order.

    The amounts at these indices add up to the largest possible total, and no
    two of the houses are next to each other on the ring. Any best choice is
    accepted. No houses give an empty list.
    Raise ValueError for a negative or non-integer amount.
    """
    _check_amounts(nums)
    n = len(nums)
    if n == 0:
        return []
    if n == 1:
        return [0]
    without_last = _choose_in_range(nums, 0, n - 1)
    without_first = _choose_in_range(nums, 1, n)
    return max(without_last, without_first, key=lambda result: result[0])[1]


def _best_in_range_with_gap(
    nums: Sequence[int], start: int, stop: int, gap: int
) -> int:
    """Solve a straight range where chosen indices differ by more than gap."""
    size = max(0, stop - start)
    best = [0] * (size + 1)
    for k in range(1, size + 1):
        # Taking house k rules out the gap houses before it.
        earlier = best[max(0, k - gap - 1)]
        best[k] = max(best[k - 1], earlier + nums[start + k - 1])
    return best[size]


def max_loot_circle_with_gap(nums: Sequence[int], gap: int) -> int:
    """Return the largest total when chosen houses are more than gap apart.

    The distance between two houses is the number of steps along the shorter
    way around the ring. No houses give 0, and one house may always be chosen.
    Raise ValueError for a negative or non-integer amount or gap.
    """
    _check_amounts(nums)
    if isinstance(gap, bool) or not isinstance(gap, int) or gap < 0:
        raise ValueError("gap must be an integer of at least 0")
    n = len(nums)
    if n == 0:
        return 0
    if gap >= n // 2:
        # No two houses are more than n // 2 apart, so one house is the limit.
        return max(nums)

    # Case 1: none of the first gap houses is chosen.
    best = _best_in_range_with_gap(nums, gap, n, gap)
    # Case 2: exactly one of them is chosen. It blocks gap houses on each side.
    for first in range(gap):
        rest = _best_in_range_with_gap(
            nums, first + gap + 1, n - gap + first, gap
        )
        best = max(best, nums[first] + rest)
    return best
