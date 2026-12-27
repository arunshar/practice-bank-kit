"""Squares of a sorted integer array: all of them, the k smallest, or one."""

from bisect import bisect_left
from collections.abc import MutableSequence, Sequence


def _require_int(value: object, name: str) -> int:
    """Return value, or raise ValueError unless it is a non-Boolean integer."""
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    return value


def _check_sorted_integers(nums: Sequence[int]) -> None:
    for index, value in enumerate(nums):
        _require_int(value, f"nums[{index}]")
        if index > 0 and nums[index - 1] > value:
            raise ValueError("nums must be in non-decreasing order")


def _check_k(k: int, size: int) -> None:
    _require_int(k, "k")
    if not 1 <= k <= size:
        raise ValueError(f"k must be between 1 and {size}, got {k}")


def _first_non_negative(nums: Sequence[int]) -> int:
    """Return the index of the first value >= 0, or len(nums) if none exists."""
    # Searching over indices lets us check the type of each element we read.
    return bisect_left(
        range(len(nums)), 0, key=lambda i: _require_int(nums[i], f"nums[{i}]")
    )


def sorted_squares(nums: Sequence[int]) -> list[int]:
    """Return a new list with the square of every element, non-decreasing.

    nums must be non-decreasing, and it is not changed. An empty input gives
    an empty list. Raise ValueError if nums is out of order or if an element
    is not an integer (a Boolean is not accepted).
    """
    result = [0] * len(nums)
    write_sorted_squares(nums, result)
    return result


def k_smallest_squares(nums: Sequence[int], k: int) -> list[int]:
    """Return the k smallest squares of the elements, in non-decreasing order.

    nums is non-decreasing, and its order is trusted. Raise ValueError unless
    1 <= k <= len(nums), or if k or an element that is read is not an integer
    (a Boolean is not accepted).
    """
    size = len(nums)
    _check_k(k, size)

    # Squares grow when we walk away from the sign boundary on either side.
    right = _first_non_negative(nums)
    left = right - 1
    result: list[int] = []
    while len(result) < k:
        # k <= size guarantees that at least one side still has an element.
        if right == size:
            take_left = True
        elif left < 0:
            take_left = False
        else:
            left_value = _require_int(nums[left], f"nums[{left}]")
            right_value = _require_int(nums[right], f"nums[{right}]")
            take_left = -left_value <= right_value

        index = left if take_left else right
        value = _require_int(nums[index], f"nums[{index}]")
        result.append(value * value)
        if take_left:
            left -= 1
        else:
            right += 1
    return result


def kth_smallest_square(nums: Sequence[int], k: int) -> int:
    """Return the k-th smallest square, where k = 1 means the smallest.

    Repeated squares are counted separately. nums is non-decreasing, and its
    order is trusted. Raise ValueError unless 1 <= k <= len(nums), or if k or
    an element that is read is not an integer (a Boolean is not accepted).
    """
    size = len(nums)
    _check_k(k, size)
    split = _first_non_negative(nums)

    # Two ascending lists of absolute values, both read outward from the split.
    def negative_side(i: int) -> int:
        index = split - 1 - i
        return -_require_int(nums[index], f"nums[{index}]")

    def other_side(j: int) -> int:
        index = split + j
        return _require_int(nums[index], f"nums[{index}]")

    # Choose how many of the k smallest come from the negative side. The rest,
    # k - taken, come from the other side, so both counts must fit.
    low = max(0, k - (size - split))
    high = min(k, split)
    while low < high:
        taken = (low + high) // 2
        if negative_side(taken) < other_side(k - taken - 1):
            low = taken + 1  # The next negative element belongs in the prefix.
        else:
            high = taken

    # The k-th smallest is the larger of the last elements taken on each side.
    largest = 0
    if low > 0:
        largest = negative_side(low - 1)
    if k - low > 0:
        largest = max(largest, other_side(k - low - 1))
    return largest * largest


def write_sorted_squares(nums: Sequence[int], out: MutableSequence[int]) -> None:
    """Fill out with the squares of nums in non-decreasing order.

    nums must be non-decreasing, and it is not changed. Raise ValueError if
    nums is out of order, if an element is not an integer (a Boolean is not
    accepted), if the lengths differ, or if out is the same object as nums.
    out is unchanged when an error is raised.
    """
    if out is nums:
        raise ValueError("out must be a different object from nums")
    if len(out) != len(nums):
        raise ValueError("out must have the same length as nums")
    _check_sorted_integers(nums)

    # The largest remaining square is at one of the two ends, so fill the
    # buffer from the back.
    left, right = 0, len(nums) - 1
    for slot in range(len(nums) - 1, -1, -1):
        if abs(nums[left]) > abs(nums[right]):
            out[slot] = nums[left] * nums[left]
            left += 1
        else:
            out[slot] = nums[right] * nums[right]
            right -= 1
