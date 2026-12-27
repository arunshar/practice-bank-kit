"""q029: find the largest number of balls that share one digit-sum box."""

# Main idea: moving from ball x to ball x + 1 adds 1 to the digit sum and turns
# each trailing 9 into a 0, which takes 9 away. A scan can therefore update the
# box number cheaply. For a very wide range, count the numbers below a limit by
# digit sum, one digit position at a time, and subtract two such counts.

from __future__ import annotations


def _check_range(low: object, high: object) -> None:
    """Raise ValueError unless low and high are integers with 0 <= low <= high."""
    for value in (low, high):
        # bool is a subclass of int, so it needs its own check.
        if not isinstance(value, int) or isinstance(value, bool):
            raise ValueError(f"expected an integer, got {value!r}")
    if low < 0:
        raise ValueError("ball numbers must not be negative")
    if low > high:
        raise ValueError("low must not be greater than high")


def _digit_sum(number: int, base: int) -> int:
    """Return the sum of the digits of number in the given base."""
    total = 0
    while number:
        number, digit = divmod(number, base)
        total += digit
    return total


def _tally(low: int, high: int, base: int) -> dict[int, int]:
    """Return {box: ball count} for the balls low to high, both included."""
    counts: dict[int, int] = {}
    box = _digit_sum(low, base)
    for ball in range(low, high + 1):
        counts[box] = counts.get(box, 0) + 1
        # Move box from this ball to the next one.
        following = ball + 1
        box += 1
        while following % base == 0:  # one round per trailing zero
            box -= base - 1
            following //= base
    return counts


def count_balls(low: int, high: int) -> int:
    """Return the largest number of balls in any one box.

    Balls low to high go into boxes, both ends included. Ball x goes into the
    box whose number is the sum of the decimal digits of x. Raise ValueError
    unless both arguments are integers with 0 <= low <= high.
    """
    _check_range(low, high)
    return max(_tally(low, high, 10).values())


def fullest_box(low: int, high: int) -> tuple[int, int]:
    """Return (box number, ball count) for the box with the most balls.

    If several boxes tie, return the smallest box number. The input rules are
    the same as for count_balls.
    """
    _check_range(low, high)
    counts = _tally(low, high, 10)
    return min(counts.items(), key=lambda item: (-item[1], item[0]))


def count_balls_in_base(low: int, high: int, base: int) -> int:
    """Return the answer of count_balls when digits are read in another base.

    Raise ValueError for a bad range, or unless base is an integer >= 2.
    """
    _check_range(low, high)
    if not isinstance(base, int) or isinstance(base, bool) or base < 2:
        raise ValueError("base must be an integer of at least 2")
    return max(_tally(low, high, base).values())


def _free_digit_table(width: int) -> list[list[int]]:
    """Return rows where rows[k][s] counts k-digit strings with digit sum s.

    Leading zeros are allowed, and k runs from 0 to width - 1.
    """
    rows = [[1]]
    for _ in range(width - 1):
        previous = rows[-1]
        row = [0] * (len(previous) + 9)
        for total, ways in enumerate(previous):
            for digit in range(10):
                row[total + digit] += ways
        rows.append(row)
    return rows


def _add_counts_below(
    limit: int, sign: int, rows: list[list[int]], boxes: list[int]
) -> None:
    """Add sign * (count of numbers in 0 .. limit - 1 per digit sum) to boxes."""
    prefix_sum = _digit_sum(limit, 10)
    # Fix all digits of limit left of one position and put a smaller digit
    # there. The positions to its right are then free. Go from right to left.
    for free, row in enumerate(rows):
        limit, here = divmod(limit, 10)
        prefix_sum -= here
        for digit in range(here):
            for total, ways in enumerate(row):
                boxes[prefix_sum + digit + total] += sign * ways


def count_balls_wide_range(low: int, high: int) -> int:
    """Return the answer of count_balls for a range that may be huge.

    The range may hold 10**18 balls or more. The input rules are the same as
    for count_balls.
    """
    _check_range(low, high)
    width = 1
    while 10**width <= high + 1:
        width += 1
    rows = _free_digit_table(width)
    boxes = [0] * (9 * width + 1)
    _add_counts_below(high + 1, 1, rows, boxes)
    _add_counts_below(low, -1, rows, boxes)
    return max(boxes)
