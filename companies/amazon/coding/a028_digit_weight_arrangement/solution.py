"""Reference solution for a028: Rearrange digit weights so neighbors sum to at most 9."""
from __future__ import annotations

from typing import Iterable, Optional

MAX_WEIGHT = 9
MAX_NEIGHBOR_SUM = 9

_ASCII_DIGITS = "0123456789"


def _check_int(name: str, value: object) -> None:
    """Reject anything that is not an int. A bool is rejected too."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")


def _count_weights(weights: Iterable[int]) -> list[int]:
    """Return ten counters, where slot w says how many packages weigh w."""
    counts = [0] * (MAX_WEIGHT + 1)
    for weight in weights:
        _check_int("weight", weight)
        # Without this check, a negative weight would index from the end.
        if not 0 <= weight <= MAX_WEIGHT:
            raise ValueError(f"weight must be from 0 to {MAX_WEIGHT}, got {weight}")
        counts[weight] += 1
    return counts


def arrange_weights(weights: Iterable[int]) -> Optional[list[int]]:
    """Return all weights in an order where every neighbor sum is at most 9, or None if there is no such order."""
    counts = _count_weights(weights)
    order: list[int] = []
    largest_allowed = MAX_WEIGHT  # the first package may have any weight
    for _ in range(sum(counts)):
        # Take the largest remaining weight that fits next to the previous one.
        weight = largest_allowed
        while weight >= 0 and counts[weight] == 0:
            weight -= 1
        if weight < 0:
            return None  # packages remain, but none of them fits
        counts[weight] -= 1
        order.append(weight)
        largest_allowed = MAX_NEIGHBOR_SUM - weight
    return order


def can_arrange(weights: Iterable[int]) -> bool:
    """Return whether some order of all the weights has every neighbor sum at most 9."""
    counts = _count_weights(weights)
    total = sum(counts)
    for heavy in range(5, MAX_WEIGHT + 1):
        # Two weights >= heavy never touch, and each needs neighbors <= 9 - heavy.
        blocked = sum(counts[heavy:])
        separators = sum(counts[: MAX_NEIGHBOR_SUM - heavy + 1])
        others = total - blocked - separators
        # The extra blocked package is possible only when nothing else remains.
        allowed = separators if others else separators + 1
        if blocked > allowed:
            return False
    return True


def arrange_digit_string(digits: str) -> Optional[str]:
    """Return the digits in an order where every neighbor sum is at most 9, or None if there is no such order."""
    if not isinstance(digits, str):
        raise ValueError(f"digits must be a string, got {digits!r}")
    for char in digits:
        if char not in _ASCII_DIGITS:  # str.isdigit would accept other scripts
            raise ValueError(f"expected only the digits 0 to 9, got {char!r}")
    order = arrange_weights([int(char) for char in digits])
    return None if order is None else "".join(map(str, order))


def arrange_with_limit(weights: Iterable[int], limit: int) -> Optional[list[int]]:
    """Return all weights in an order where every neighbor sum is at most limit, or None if there is no such order."""
    _check_int("limit", limit)
    ordered = list(weights)
    for weight in ordered:
        _check_int("weight", weight)
    ordered.sort()

    # Two light weights always fit together, and two heavy weights never do.
    light = [w for w in ordered if 2 * w <= limit]
    heavy = [w for w in reversed(ordered) if 2 * w > limit]
    if len(heavy) > len(light) + 1:
        return None

    # Alternate: heaviest, lightest, second heaviest, second lightest, ...
    order: list[int] = []
    for i, heavy_weight in enumerate(heavy):
        order.append(heavy_weight)
        if i < len(light):
            if heavy_weight + light[i] > limit:
                return None
            order.append(light[i])
    order.extend(light[len(heavy):])
    return order


def arrange_weights_baseline(weights: Iterable[int]) -> Optional[list[int]]:
    """Return the same kind of answer as arrange_weights. This is the first version to describe aloud."""
    items = list(weights)
    _count_weights(items)  # only for the range and type checks
    return arrange_with_limit(items, MAX_NEIGHBOR_SUM)
