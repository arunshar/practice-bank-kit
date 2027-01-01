"""Sort the results of a quadratic function over an ascending integer sequence."""

from bisect import bisect_left
from collections.abc import Sequence


def _require_int(value: object, name: str) -> None:
    """Raise ValueError unless value is an integer. A Boolean is rejected."""
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"{name} must be an integer, got {value!r}")


def _check_coefficients(a: int, b: int, c: int) -> None:
    _require_int(a, "a")
    _require_int(b, "b")
    _require_int(c, "c")


def sort_transformed(nums: Sequence[int], a: int, b: int, c: int) -> list[int]:
    """Return a*x*x + b*x + c for every x in nums, as a new ascending list.

    nums must be ascending, and equal neighbors are allowed. The input is not
    changed. Raise ValueError if nums is not ascending, or if any value or
    coefficient is not an integer (a Boolean is not accepted).
    """
    _check_coefficients(a, b, c)
    for index, value in enumerate(nums):
        _require_int(value, f"nums[{index}]")
        if index > 0 and nums[index - 1] > value:
            raise ValueError("nums must be in ascending order")

    # Horner's form of the quadratic. Each element is evaluated once.
    values = [(a * x + b) * x + c for x in nums]
    result = [0] * len(values)
    left, right = 0, len(values) - 1

    if a >= 0:
        # The largest remaining value is at one of the two ends, so fill the
        # output from the back. This also covers the straight line a == 0.
        for slot in range(len(values) - 1, -1, -1):
            if values[left] >= values[right]:
                result[slot] = values[left]
                left += 1
            else:
                result[slot] = values[right]
                right -= 1
    else:
        # The smallest remaining value is at one of the two ends, so fill the
        # output from the front.
        for slot in range(len(values)):
            if values[left] <= values[right]:
                result[slot] = values[left]
                left += 1
            else:
                result[slot] = values[right]
                right -= 1
    return result


def smallest_transformed(
    nums: Sequence[int], a: int, b: int, c: int, k: int
) -> list[int]:
    """Return the k smallest values of a*x*x + b*x + c over nums, ascending.

    nums is an ascending sequence with a length and indexing, and its order is
    trusted. Return every result when k exceeds the length. nums may be too
    long to read in full. Raise ValueError if k is negative, or if k, a
    coefficient or an element that is read is not an integer (a Boolean is not
    accepted).
    """
    _check_coefficients(a, b, c)
    _require_int(k, "k")
    if k < 0:
        raise ValueError("k must not be negative")

    size = len(nums)
    count = min(k, size)
    if count == 0:
        return []

    def element(index: int) -> int:
        x = nums[index]
        _require_int(x, f"nums[{index}]")
        return x

    def transformed(index: int) -> int:
        x = element(index)
        return (a * x + b) * x + c

    result: list[int] = []
    if a > 0:
        # The curve falls until x = -b / (2a) and rises after it. Find the
        # first element on the rising side, and compare 2*a*x with -b so that
        # no division or rounding is needed.
        right = bisect_left(
            range(size), -b, key=lambda index: 2 * a * element(index)
        )
        left = right - 1
        # Walk outward. Each side is ascending when read away from the split.
        left_value = transformed(left) if left >= 0 else None
        right_value = transformed(right) if right < size else None
        while len(result) < count:
            if right_value is None or (
                left_value is not None and left_value <= right_value
            ):
                result.append(left_value)
                left -= 1
                left_value = transformed(left) if left >= 0 else None
            else:
                result.append(right_value)
                right += 1
                right_value = transformed(right) if right < size else None
        return result

    # For a <= 0 the smallest remaining value is at one of the two ends.
    left, right = 0, size - 1
    left_value, right_value = transformed(left), transformed(right)
    while len(result) < count:
        if left_value <= right_value:
            result.append(left_value)
            left += 1
            if left <= right:
                left_value = transformed(left)
        else:
            result.append(right_value)
            right -= 1
            if left <= right:
                right_value = transformed(right)
    return result
