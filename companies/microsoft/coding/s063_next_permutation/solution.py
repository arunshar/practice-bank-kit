"""s063: next permutation in place, with six variants.

Every function is iterative, so no input can reach Python's recursion limit.
"""

from collections import Counter
from math import factorial
from typing import Iterator, List


def _reverse_from(nums: List[int], start: int) -> None:
    """Reverse nums[start:] in place with constant extra memory."""
    left, right = start, len(nums) - 1
    while left < right:
        nums[left], nums[right] = nums[right], nums[left]
        left += 1
        right -= 1


def next_permutation(nums: List[int]) -> None:
    """Base problem: change nums into the next arrangement, or wrap to the first."""
    next_permutation_with_flag(nums)


def previous_permutation(nums: List[int]) -> None:
    """Variant 1: change nums into the previous arrangement, or wrap to the last."""
    # This is the base method with every comparison turned around.
    pivot = len(nums) - 2
    while pivot >= 0 and nums[pivot] <= nums[pivot + 1]:
        pivot -= 1

    if pivot >= 0:
        partner = len(nums) - 1
        while nums[partner] >= nums[pivot]:
            partner -= 1
        nums[pivot], nums[partner] = nums[partner], nums[pivot]

    # With no pivot, this reverses the whole ascending list.
    _reverse_from(nums, pivot + 1)


def next_permutation_with_flag(nums: List[int]) -> bool:
    """Variant 2: change nums as in the base problem and report the wrap.

    Return True when the result is later in the order, and False when the
    list wrapped around.
    """
    # Find the pivot: the last index whose value is below its right neighbor.
    # Everything to the right of the pivot is non-increasing.
    pivot = len(nums) - 2
    while pivot >= 0 and nums[pivot] >= nums[pivot + 1]:
        pivot -= 1

    if pivot < 0:
        # The whole list is non-increasing, so it is the last arrangement.
        _reverse_from(nums, 0)
        return False

    # The tail is non-increasing, so the first value above the pivot that we
    # meet from the right is the smallest one that is large enough.
    # nums[pivot + 1] is larger than the pivot, so this loop must stop.
    partner = len(nums) - 1
    while nums[partner] <= nums[pivot]:
        partner -= 1

    nums[pivot], nums[partner] = nums[partner], nums[pivot]
    # The tail is still non-increasing, so reversing it sorts it.
    _reverse_from(nums, pivot + 1)
    return True


def distinct_arrangements(values: List[int]) -> Iterator[List[int]]:
    """Variant 3: yield each different arrangement once, in dictionary order."""
    current = sorted(values)
    while True:
        yield current[:]  # A copy, so the caller can keep or change it.
        if not next_permutation_with_flag(current):
            return


def next_larger_number(number: int) -> int:
    """Variant 4: smallest larger integer with the same digits, or -1.

    Python 3.11 and later limit int-to-string conversion to 4300 digits by
    default, so longer numbers raise ValueError there.
    """
    if number < 0:
        raise ValueError("number must be non-negative")
    digits = [int(char) for char in str(number)]
    if not next_permutation_with_flag(digits):
        return -1
    # The new first digit is at least the old one, so no leading zero appears.
    return int("".join(map(str, digits)))


def advance_permutation(nums: List[int], steps: int) -> None:
    """Variant 5: change nums into the result of `steps` base steps.

    The steps wrap around. A negative `steps` raises ValueError.
    """
    # Find the rank of nums among its distinct arrangements, add `steps`
    # modulo the number of arrangements, and build the arrangement there.
    if steps < 0:
        raise ValueError("steps must be non-negative")

    counts = Counter(nums)
    ordered_values = sorted(counts)
    total = factorial(len(nums))
    for count in counts.values():
        total //= factorial(count)

    # Rank: count the arrangements that share a prefix with nums and then
    # place a smaller value. If `ways` arrangements use the remaining values,
    # then ways * counts[v] / remaining of them start with v.
    rank = 0
    ways = total
    remaining = len(nums)
    left = counts.copy()
    for value in nums:
        for smaller in ordered_values:
            if smaller == value:
                break
            rank += ways * left[smaller] // remaining
        ways = ways * left[value] // remaining
        left[value] -= 1
        remaining -= 1

    # Unrank: choose each value by skipping whole blocks of arrangements.
    target = (rank + steps) % total
    ways = total
    remaining = len(nums)
    for index in range(len(nums)):
        for value in ordered_values:
            block = ways * counts[value] // remaining
            if target < block:
                break
            target -= block
        nums[index] = value
        ways = block
        counts[value] -= 1
        remaining -= 1


def previous_with_one_swap(nums: List[int]) -> None:
    """Variant 6: exchange two positions to get the latest earlier order.

    Leave nums unchanged when no exchange of two positions gives an earlier
    order.
    """
    pivot = len(nums) - 2
    while pivot >= 0 and nums[pivot] <= nums[pivot + 1]:
        pivot -= 1
    if pivot < 0:
        return

    # The tail is non-decreasing, so the first value below the pivot that we
    # meet from the right is the largest one that is small enough.
    partner = len(nums) - 1
    while nums[partner] >= nums[pivot]:
        partner -= 1
    # Among equal copies, the leftmost one puts the pivot value further left.
    while nums[partner - 1] == nums[partner]:
        partner -= 1
    nums[pivot], nums[partner] = nums[partner], nums[pivot]
