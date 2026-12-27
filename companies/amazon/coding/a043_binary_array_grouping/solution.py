"""a043: minimum adjacent swaps to group a binary array."""

from typing import Sequence


def _check_bits(arr: Sequence[int]) -> None:
    """Raise ValueError unless every element equals 0 or 1."""
    for i, value in enumerate(arr):
        if value not in (0, 1):
            raise ValueError(f"arr[{i}] must be 0 or 1, got {value!r}")


def _order_costs(arr: Sequence[int]) -> tuple[int, int]:
    """Return (cost with the 0s first, cost with the 1s first)."""
    ones = 0
    zeros = 0
    zeros_first = 0  # pairs with a 1 somewhere before a 0
    for value in arr:
        if value == 1:
            ones += 1
        else:
            zeros += 1
            zeros_first += ones  # this 0 must pass every earlier 1
    # Each (0, 1) pair is in the wrong order for exactly one of the targets.
    return zeros_first, zeros * ones - zeros_first


def min_moves(arr: Sequence[int]) -> int:
    """Return the fewest adjacent swaps that group arr, in either order.

    Raise ValueError when an element is not 0 or 1.
    """
    _check_bits(arr)
    return min(_order_costs(arr))


def min_moves_fixed_order(arr: Sequence[int], first: int) -> int:
    """Return the fewest adjacent swaps that put every copy of first in front.

    Raise ValueError when first or an element is not 0 or 1.
    """
    _check_bits(arr)
    if first not in (0, 1):
        raise ValueError(f"first must be 0 or 1, got {first!r}")
    zeros_first, ones_first = _order_costs(arr)
    return zeros_first if first == 0 else ones_first


def move_plan(arr: Sequence[int]) -> list[int]:
    """Return a shortest list of moves that groups arr.

    Entry i means that positions i and i + 1 are exchanged. The moves are in
    the order in which they happen. The 0s go first when both orders tie.
    Raise ValueError when an element is not 0 or 1.
    """
    _check_bits(arr)
    zeros_first, ones_first = _order_costs(arr)
    front = 0 if zeros_first <= ones_first else 1
    plan: list[int] = []
    placed = 0  # front values already packed into positions 0..placed-1
    for i, value in enumerate(arr):
        if value == front:
            # Positions placed..i-1 now hold only the other value.
            plan.extend(range(i - 1, placed - 1, -1))
            placed += 1
    return plan


def min_moves_to_gather_ones(arr: Sequence[int]) -> int:
    """Return the fewest adjacent swaps that make the 1s one unbroken block.

    The block may end up anywhere. Raise ValueError when an element is not
    0 or 1.
    """
    _check_bits(arr)
    ones_right = sum(1 for value in arr if value == 1)
    ones_left = 0
    moves = 0
    for value in arr:
        if value == 1:
            ones_left += 1
            ones_right -= 1
        else:
            moves += min(ones_left, ones_right)  # leave by the nearer side
    return moves


def running_min_moves(arr: Sequence[int]) -> list[int]:
    """Return a list whose entry i is the answer for arr[0..i].

    The answer is the fewest adjacent swaps that group the prefix, in either
    order. Raise ValueError when an element is not 0 or 1.
    """
    _check_bits(arr)
    ones = zeros = zeros_first = 0
    answers: list[int] = []
    for value in arr:
        if value == 1:
            ones += 1
        else:
            zeros += 1
            zeros_first += ones
        answers.append(min(zeros_first, zeros * ones - zeros_first))
    return answers


def min_any_distance_swaps(arr: Sequence[int]) -> int:
    """Return the fewest swaps that group arr when any two positions may swap.

    Either final order is allowed. Raise ValueError when an element is not
    0 or 1.
    """
    _check_bits(arr)
    ones = sum(1 for value in arr if value == 1)
    zeros = len(arr) - ones
    # Count the wrong values inside the front region of each target.
    ones_in_front = sum(1 for i in range(zeros) if arr[i] == 1)
    zeros_in_front = sum(1 for i in range(ones) if arr[i] == 0)
    return min(ones_in_front, zeros_in_front)
