"""Arrange digit weights so that every two neighbors sum to at most 9.

The main solver counts the ten possible weights and always places the heaviest
package that fits, which takes linear time. The module also has a yes or no check
that works on a stream, a digit string wrapper, and a sort-based version that
accepts any integers and any limit.
"""
from __future__ import annotations

from typing import Iterable, Optional

MAX_WEIGHT = 9
MAX_NEIGHBOR_SUM = 9
DIGITS = "0123456789"


def _require_int(name: str, value: object) -> None:
    """Raise ValueError unless value is a plain int."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")


def _require_weight(weight: object) -> None:
    """Raise ValueError unless weight is an int from 0 to 9."""
    _require_int("weight", weight)
    if not 0 <= weight <= MAX_WEIGHT:
        raise ValueError(f"weight must be from 0 to {MAX_WEIGHT}, got {weight}")


def arrange_weights(weights: Iterable[int]) -> Optional[list[int]]:
    """Return a valid order of all the weights, or None if there is none. O(n) time."""
    for weight in weights:
        _require_weight(weight)

    counts = [0] * (MAX_WEIGHT + 1)
    for weight in weights:
        counts[weight] += 1

    order: list[int] = []
    limit = MAX_WEIGHT
    for _ in range(sum(counts)):
        # Place the heaviest remaining package that fits next to the previous one.
        for candidate in range(limit, -1, -1):
            if counts[candidate]:
                break
        else:
            return None
        counts[candidate] -= 1
        order.append(candidate)
        limit = MAX_NEIGHBOR_SUM - candidate
    return order


def can_arrange(weights: Iterable[int]) -> bool:
    """Return whether a valid order exists, using one pass and ten counters."""
    counts = [0] * (MAX_WEIGHT + 1)
    for weight in weights:
        _require_weight(weight)
        counts[weight] += 1

    # Packages of weight >= heavy cannot touch each other, so each gap between
    # two of them needs a package of weight <= 9 - heavy.
    for heavy in range(MAX_NEIGHBOR_SUM // 2 + 1, MAX_WEIGHT + 1):
        blockers = sum(counts[heavy:])
        separators = sum(counts[: MAX_NEIGHBOR_SUM - heavy + 1])
        if blockers > separators + 1:
            return False
    return True


def arrange_digit_string(digits: str) -> Optional[str]:
    """Return the digits in a valid order, or None if there is none."""
    if not isinstance(digits, str):
        raise ValueError(f"digits must be a string, got {digits!r}")
    if any(char not in DIGITS for char in digits):
        raise ValueError(f"expected only the digits 0 to 9, got {digits!r}")
    order = arrange_weights([int(char) for char in digits])
    if order is None:
        return None
    return "".join(str(weight) for weight in order)


def arrange_with_limit(weights: Iterable[int], limit: int) -> Optional[list[int]]:
    """Return an order where every neighbor sum is at most limit, or None. O(n log n) time."""
    _require_int("limit", limit)
    items = list(weights)
    for weight in items:
        _require_int("weight", weight)
    items.sort()

    # Any two light weights fit together, and no two heavy weights do.
    light = [w for w in items if 2 * w < limit]
    heavy = items[len(light):][::-1]
    if len(heavy) > len(light) + 1:
        return None

    # Alternate the heaviest remaining weight with the lightest remaining one.
    order: list[int] = []
    for i, big in enumerate(heavy):
        order.append(big)
        if i < len(light):
            small = light[i]
            if big + small > limit:
                return None
            order.append(small)
    order.extend(light[len(heavy):])
    return order


def arrange_weights_baseline(weights: Iterable[int]) -> Optional[list[int]]:
    """Solve the same problem as arrange_weights by sorting. O(n log n) time."""
    items = list(weights)
    for weight in items:
        _require_weight(weight)
    return arrange_with_limit(items, MAX_NEIGHBOR_SUM)
