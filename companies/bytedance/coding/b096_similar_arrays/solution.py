"""b096: fewest operations that make two arrays similar.

One operation adds `step` (2 in the base problem) to one element of nums and
subtracts `step` from a different element of nums. Two lists are similar when
every value occurs equally often in both.
"""

from collections import Counter
from typing import List, Sequence, Tuple

BASE_STEP = 2


def _check_input(nums: Sequence[int], target: Sequence[int], step: int) -> None:
    """Raise ValueError for a bad step or for a value that is not an integer."""
    if not isinstance(step, int) or isinstance(step, bool) or step < 1:
        raise ValueError("step must be an integer of at least 1")
    for values in (nums, target):
        for value in values:
            # bool is a subclass of int, so it needs its own check.
            if not isinstance(value, int) or isinstance(value, bool):
                raise ValueError("every value must be an integer")


def can_be_similar(nums: Sequence[int], target: Sequence[int], step: int = BASE_STEP) -> bool:
    """Return True when some sequence of operations makes nums similar to target.

    An operation keeps the length, the sum, and each element's remainder modulo
    step. These three conditions are also enough, because the sorted pairing
    in min_operations_with_step then gives a working sequence.
    """
    _check_input(nums, target, step)
    if len(nums) != len(target) or sum(nums) != sum(target):
        return False
    # Python's % returns a value in [0, step) for negative numbers too.
    return Counter(x % step for x in nums) == Counter(x % step for x in target)


def _require_solution(nums: Sequence[int], target: Sequence[int], step: int) -> None:
    if not can_be_similar(nums, target, step):
        raise ValueError("no sequence of operations makes the lists similar")


def min_operations(nums: Sequence[int], target: Sequence[int]) -> int:
    """Base problem: the step is 2, so the remainder is the parity."""
    return min_operations_with_step(nums, target, BASE_STEP)


def min_operations_with_step(nums: Sequence[int], target: Sequence[int], step: int) -> int:
    """Pair the sorted values inside each remainder class. O(n log n) time."""
    _require_solution(nums, target, step)

    def class_then_value(x: int) -> Tuple[int, int]:
        return (x % step, x)

    total_increase = 0
    for start, end in zip(sorted(nums, key=class_then_value),
                          sorted(target, key=class_then_value)):
        if end > start:
            total_increase += end - start
    # Each operation supplies exactly one increase of size step. The sums are
    # equal, so the decreases need the same number of operations.
    return total_increase // step


def min_operations_or_minus_one(
    nums: Sequence[int], target: Sequence[int], step: int = BASE_STEP
) -> int:
    """Same answer, but return -1 when no sequence of operations works."""
    if not can_be_similar(nums, target, step):
        return -1
    return min_operations_with_step(nums, target, step)


def operation_plan(
    nums: Sequence[int], target: Sequence[int], step: int = BASE_STEP
) -> List[Tuple[int, int, int]]:
    """Return (up_index, down_index, times) entries with the smallest total.

    Each entry finishes at least one index and the last one finishes two, so a
    nonempty plan has at most n - 1 entries.
    """
    _require_solution(nums, target, step)
    order = sorted(range(len(nums)), key=lambda p: (nums[p] % step, nums[p], p))
    goals = sorted(target, key=lambda x: (x % step, x))

    ups: List[Tuple[int, int]] = []    # (index, number of increases needed)
    downs: List[Tuple[int, int]] = []  # (index, number of decreases needed)
    for index, goal in zip(order, goals):
        moves = (goal - nums[index]) // step  # exact, the remainders agree
        if moves > 0:
            ups.append((index, moves))
        elif moves < 0:
            downs.append((index, -moves))

    plan: List[Tuple[int, int, int]] = []
    u = d = 0
    up_left = ups[0][1] if ups else 0
    down_left = downs[0][1] if downs else 0
    while u < len(ups) and d < len(downs):
        times = min(up_left, down_left)
        plan.append((ups[u][0], downs[d][0], times))
        up_left -= times
        down_left -= times
        if up_left == 0:
            u += 1
            up_left = ups[u][1] if u < len(ups) else 0
        if down_left == 0:
            d += 1
            down_left = downs[d][1] if d < len(downs) else 0
    return plan


def min_operations_counting(
    nums: Sequence[int], target: Sequence[int], step: int = BASE_STEP
) -> int:
    """No sort: O(n + R) time and O(R) memory, where R = max - min + 1.

    balance[v] first holds (count of v in nums) - (count of v in target).
    Moving the surplus of v on to v + step costs |surplus| element moves, and
    the running surplus is what every solution must carry past that point.
    """
    _require_solution(nums, target, step)
    if not nums:
        return 0
    low = min(min(nums), min(target))
    high = max(max(nums), max(target))
    balance = [0] * (high - low + 1)
    for x in nums:
        balance[x - low] += 1
    for x in target:
        balance[x - low] -= 1

    element_moves = 0
    for v in range(len(balance)):
        if v >= step:
            balance[v] += balance[v - step]
        element_moves += abs(balance[v])
    # Half of the element moves are increases and half are decreases.
    return element_moves // 2


def min_operations_fixed_positions(
    nums: Sequence[int], target: Sequence[int], step: int = BASE_STEP
) -> int:
    """nums[p] must become target[p] at every position p. O(n) time."""
    _check_input(nums, target, step)
    if len(nums) != len(target) or sum(nums) != sum(target):
        raise ValueError("no sequence of operations reaches the target")
    total_increase = 0
    for start, end in zip(nums, target):
        if (end - start) % step != 0:
            raise ValueError("no sequence of operations reaches the target")
        total_increase += max(0, end - start)
    return total_increase // step


def min_single_moves(
    nums: Sequence[int], target: Sequence[int], step: int = BASE_STEP
) -> int:
    """One operation changes one element by +step or by -step.

    The sums may differ here, so every increase and every decrease is counted.
    """
    _check_input(nums, target, step)
    if Counter(x % step for x in nums) != Counter(x % step for x in target):
        raise ValueError("no sequence of moves makes the lists similar")

    def class_then_value(x: int) -> Tuple[int, int]:
        return (x % step, x)

    distance = sum(
        abs(end - start)
        for start, end in zip(sorted(nums, key=class_then_value),
                              sorted(target, key=class_then_value))
    )
    return distance // step


if __name__ == "__main__":
    print(min_operations([3, 10, 7, 4], [8, 5, 6, 5]))    # 2
    print(operation_plan([1, 1, 9, 20], [20, 5, 1, 5]))   # [(1, 2, 2)]
