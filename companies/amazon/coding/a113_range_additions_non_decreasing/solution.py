"""Cheapest range additions that make an integer array non-decreasing."""

from typing import List, Sequence, Tuple

Operation = Tuple[int, int, int]  # (left, right, x), both ends included


def _require_int(value: object, name: str) -> None:
    # bool is a subclass of int, so it needs its own check.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")


def _check_values(values: Sequence[int]) -> None:
    for value in values:
        _require_int(value, "every value")


def min_total_addition(values: Sequence[int]) -> int:
    """Return the smallest sum of x that makes values non-decreasing."""
    _check_values(values)
    # One operation can repair only one neighboring pair, so the drops add up.
    return sum(max(0, values[i - 1] - values[i]) for i in range(1, len(values)))


def addition_plan(values: Sequence[int]) -> List[Operation]:
    """Return (left, right, x) operations with the smallest sum of x.

    Among such plans, the returned one has as few operations as possible.
    """
    _check_values(values)
    last = len(values) - 1
    # Lifting the whole suffix repairs one drop and leaves later gaps alone.
    return [
        (i, last, values[i - 1] - values[i])
        for i in range(1, len(values))
        if values[i] < values[i - 1]
    ]


def fewest_operations(values: Sequence[int]) -> int:
    """Return the smallest number of operations, where any x >= 1 is allowed."""
    _check_values(values)
    return sum(values[i] < values[i - 1] for i in range(1, len(values)))


def lowest_final_plan(values: Sequence[int]) -> List[Operation]:
    """Return the plan with the smallest sum of x and the lowest final array.

    It returns (left, right, x) operations with the smallest sum of x.
    Every final element is also as small as any non-decreasing result allows.
    """
    _check_values(values)
    plan: List[Operation] = []
    open_blocks: List[List[int]] = []  # [left, x] for lifts still in force
    for i in range(1, len(values)):
        change = values[i] - values[i - 1]
        if change < 0:
            open_blocks.append([i, -change])
        # A rise means that later elements need less lift, so close blocks here.
        while change > 0 and open_blocks:
            left, amount = open_blocks[-1]
            closed = min(amount, change)
            plan.append((left, i - 1, closed))
            change -= closed
            if closed == amount:
                open_blocks.pop()
            else:
                open_blocks[-1][1] = amount - closed
    # Lifts that no rise cancelled run to the end of the array.
    plan.extend((left, len(values) - 1, amount) for left, amount in open_blocks)
    return plan


def min_total_addition_strict(values: Sequence[int]) -> int:
    """Return the smallest sum of x that makes values strictly increasing."""
    _check_values(values)
    return sum(
        max(0, values[i - 1] - values[i] + 1) for i in range(1, len(values))
    )


def min_total_lift(values: Sequence[int]) -> int:
    """Return the smallest cost when an operation costs x times its length."""
    _check_values(values)
    total = 0
    highest = values[0] if values else 0
    for value in values:
        highest = max(highest, value)
        total += highest - value
    return total


def min_total_subtraction(values: Sequence[int]) -> int:
    """Return the smallest sum of x that makes values non-increasing by subtraction."""
    _check_values(values)
    # Mirror of the base problem: only the rises between neighbors must be paid.
    return sum(max(0, values[i] - values[i - 1]) for i in range(1, len(values)))


def min_total_to_build(target: Sequence[int]) -> int:
    """Return the smallest sum of x that turns an all-zero array into target."""
    _check_values(target)
    if any(value < 0 for value in target):
        raise ValueError("target values must be at least 0")
    total, previous = 0, 0
    for value in target:
        # A rise needs new additions that start here. A fall only ends old ones.
        total += max(0, value - previous)
        previous = value
    return total


def min_total_addition_fixed_step(values: Sequence[int], step: int) -> int:
    """Return the smallest sum of x when every operation uses x equal to step."""
    _check_values(values)
    _require_int(step, "step")
    if step < 1:
        raise ValueError(f"step must be at least 1, got {step}")
    operations = 0
    for i in range(1, len(values)):
        drop = values[i - 1] - values[i]
        if drop > 0:
            # Integer ceiling of drop / step, which stays exact for huge values.
            operations += (drop + step - 1) // step
    return operations * step


class AdditionCostTracker:
    """Hold an array that changes, and report its current base-problem answer."""

    def __init__(self, values: Sequence[int]) -> None:
        """Store a private copy of values."""
        _check_values(values)
        self._size = len(values)
        # _gaps[i] = values[i] - values[i - 1]. Index 0 is an unused placeholder.
        self._gaps = [0] + [
            values[i] - values[i - 1] for i in range(1, len(values))
        ]
        self._cost = sum(max(0, -gap) for gap in self._gaps)

    def add(self, left: int, right: int, delta: int) -> None:
        """Add delta (any integer) to positions left to right, both included.

        Raise ValueError for a bad position, left > right or a non-integer.
        """
        _require_int(left, "left")
        _require_int(right, "right")
        _require_int(delta, "delta")
        if not 0 <= left <= right < self._size:
            raise ValueError(f"bad block [{left}, {right}] for size {self._size}")
        # Gaps strictly inside the block do not move.
        if left > 0:
            self._shift_gap(left, delta)
        if right + 1 < self._size:
            self._shift_gap(right + 1, -delta)

    def cost(self) -> int:
        """Return the smallest sum of x for the current array."""
        return self._cost

    def _shift_gap(self, index: int, change: int) -> None:
        self._cost -= max(0, -self._gaps[index])
        self._gaps[index] += change
        self._cost += max(0, -self._gaps[index])
