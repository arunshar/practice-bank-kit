"""Sort the values of a quadratic over an ascending integer sequence.

A quadratic changes direction at most once, so its values over sorted input can
be put in order with two pointers. A comparison sort is not needed.
"""

from bisect import bisect_left
from collections.abc import Sequence


def _require_int(value: object, name: str) -> None:
    """Raise ValueError unless value is an integer. A Boolean is rejected."""
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"{name} must be an integer, got {value!r}")


def _check_coefficients(a: int, b: int, c: int) -> None:
    for name, value in (("a", a), ("b", b), ("c", c)):
        _require_int(value, name)


def sort_transformed(nums: Sequence[int], a: int, b: int, c: int) -> list[int]:
    """Return a*x*x + b*x + c for every x in nums, as a new ascending list.

    Raise ValueError if nums is not ascending, or if any value or coefficient
    is not an integer.
    """
    _check_coefficients(a, b, c)
    for index, value in enumerate(nums):
        _require_int(value, f"nums[{index}]")
        if index > 0 and value <= nums[index - 1]:
            raise ValueError("nums must be in ascending order")

    values = [(a * x + b) * x + c for x in nums]
    result: list[int] = []
    if a < 0:
        # Opens downward: the smallest remaining value is at one of the ends.
        while values:
            if values[0] <= values[-1]:
                result.append(values.pop(0))
            else:
                result.append(values.pop())
        return result

    # Opens upward, or is a line: the largest remaining value is at an end.
    while values:
        if values[0] >= values[-1]:
            result.append(values.pop(0))
        else:
            result.append(values.pop())
    result.reverse()
    return result


def smallest_transformed(
    nums: Sequence[int], a: int, b: int, c: int, k: int
) -> list[int]:
    """Return the k smallest values of a*x*x + b*x + c over nums, ascending.

    nums is trusted to be ascending and is not read in full. Return every
    result when k exceeds the length. Raise ValueError if k is negative, or if
    k, a coefficient or an element that is read is not an integer.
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
        # Start at the vertex and walk outward, taking the smaller side.
        vertex = -b / (2 * a)
        right = bisect_left(range(size), vertex, key=element)
        left = right - 1
        while len(result) < count:
            if right >= size:
                take_left = True
            elif left < 0:
                take_left = False
            else:
                take_left = transformed(left) <= transformed(right)
            if take_left:
                result.append(transformed(left))
                left -= 1
            else:
                result.append(transformed(right))
                right += 1
        return result

    # Opens downward, or is a line: walk inward from both ends.
    left, right = 0, size - 1
    while len(result) < count:
        left_value, right_value = transformed(left), transformed(right)
        if left_value <= right_value:
            result.append(left_value)
            left += 1
        else:
            result.append(right_value)
            right -= 1
    return result
