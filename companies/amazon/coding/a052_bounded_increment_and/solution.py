"""a052: maximize the bitwise AND of k elements under an increment budget."""

from __future__ import annotations

from typing import Callable, Sequence


def _check(values: Sequence[int], k: int, amount: int, name: str) -> None:
    """Reject input that the question rules out."""
    if not 1 <= k <= len(values):
        raise ValueError("k must be between 1 and the number of values")
    if amount < 0:
        raise ValueError(f"{name} must not be negative")
    if any(value < 0 for value in values):
        raise ValueError("values must not be negative")


def _lift_cost(value: int, mask: int) -> int:
    """Smallest addition that makes value contain every bit of mask."""
    missing = mask & ~value
    if missing == 0:
        return 0
    # Bits below the highest missing bit can be reset for free once that bit
    # turns on, so below it we need exactly the bits of the mask.
    # Bits above it stay as they are, and they cancel in the subtraction.
    below_or_at = (1 << missing.bit_length()) - 1
    return (mask & below_or_at) - (value & below_or_at)


def _cheapest_any(costs: list[int], k: int) -> int:
    """Smallest sum of k costs at any positions."""
    return sum(sorted(costs)[:k])


def _cheapest_window(costs: list[int], k: int) -> int:
    """Smallest sum of k costs at neighboring positions."""
    window = sum(costs[:k])
    best = window
    for right in range(k, len(costs)):
        window += costs[right] - costs[right - k]
        best = min(best, window)
    return best


def _best_mask(
    values: Sequence[int],
    k: int,
    budget: int,
    cheapest: Callable[[list[int], int], int],
) -> int:
    """Build the answer from the highest bit down."""
    # The AND is at most the average of the k final values, and those sum to
    # at most the k largest inputs plus the budget.
    ceiling = (sum(sorted(values)[-k:]) + budget) // k
    mask = 0
    for bit in reversed(range(ceiling.bit_length())):
        candidate = mask | (1 << bit)
        costs = [_lift_cost(value, candidate) for value in values]
        if cheapest(costs, k) <= budget:
            mask = candidate
    return mask


def max_and(values: Sequence[int], k: int, budget: int) -> int:
    """Return the largest AND of k elements after adding at most budget in total.

    Raise ValueError for a negative value, a negative budget, or a k outside
    1 to len(values).
    """
    _check(values, k, budget, "budget")
    return _best_mask(values, k, budget, _cheapest_any)


def max_and_plan(
    values: Sequence[int], k: int, budget: int
) -> tuple[int, list[int], list[int]]:
    """Return (best, chosen, additions) for a plan that reaches the largest AND.

    chosen holds k positions in increasing order. additions holds the amount
    added at every position, with 0 at positions that are not chosen. The total
    added is the smallest that reaches best, and equal costs go to the smaller
    position. Raise ValueError for the same input as max_and.
    """
    best = max_and(values, k, budget)
    costs = [_lift_cost(value, best) for value in values]
    # sorted is stable, so equal costs keep the smaller position first.
    chosen = sorted(sorted(range(len(values)), key=costs.__getitem__)[:k])
    additions = [0] * len(values)
    for position in chosen:
        additions[position] = costs[position]
    return best, chosen, additions


def max_and_consecutive(values: Sequence[int], k: int, budget: int) -> int:
    """Return the largest AND when the k chosen elements must be neighbors.

    Raise ValueError for the same input as max_and.
    """
    _check(values, k, budget, "budget")
    return _best_mask(values, k, budget, _cheapest_window)


def smallest_budget(values: Sequence[int], k: int, target: int) -> int:
    """Return the smallest budget that lets the AND of k elements reach target.

    An AND above target also counts. Raise ValueError for a negative value, a
    negative target, or a k outside 1 to len(values).
    """
    _check(values, k, target, "target")
    # A number is at least target when it contains all bits of target, or when
    # it agrees with target above some 0 bit of target and has a 1 there.
    # Bits above every input and the target never help: setting all the lower
    # bits instead is cheaper and still reaches target.
    masks = [target]
    for bit in range(max(max(values), target).bit_length()):
        if not (target >> bit) & 1:
            masks.append(((target >> bit) | 1) << bit)
    return min(
        _cheapest_any([_lift_cost(value, mask) for value in values], k)
        for mask in masks
    )
