"""l087: tallest tower from blocks with load limits and weights."""

import heapq
from typing import List, Sequence


def _check(*columns: Sequence[int]) -> None:
    """Reject columns of different lengths and negative values."""
    if len({len(column) for column in columns}) > 1:
        raise ValueError("all lists must have the same length")
    if any(value < 0 for column in columns for value in column):
        raise ValueError("values must be non-negative")


def _pick(limits: Sequence[int], weight: Sequence[int]) -> List[int]:
    """Choose a largest set of blocks, returned from top to bottom.

    limits[i] is the most that block i and everything above it may weigh.
    Blocks are visited in order of that limit, so each new block goes below the
    ones already chosen. When the tower gets too heavy, the heaviest chosen
    block is dropped. That keeps the count and does not raise the total weight.
    """
    order = sorted(range(len(limits)), key=limits.__getitem__)
    heap: List[tuple] = []  # (-weight, index) of the chosen blocks
    total = 0
    for i in order:
        heapq.heappush(heap, (-weight[i], i))
        total += weight[i]
        if total > limits[i]:
            negated, _ = heapq.heappop(heap)
            total += negated
    chosen = {i for _, i in heap}
    return [i for i in order if i in chosen]


def max_levels(capacity: Sequence[int], weight: Sequence[int]) -> int:
    """Return the largest number of levels of a valid tower.

    capacity[i] is the most weight that may rest on top of block i.
    """
    return len(tallest_tower(capacity, weight))


def tallest_tower(capacity: Sequence[int], weight: Sequence[int]) -> List[int]:
    """Return the block indices of one tallest valid tower, bottom to top."""
    _check(capacity, weight)
    limits = [c + w for c, w in zip(capacity, weight)]
    return _pick(limits, weight)[::-1]


def max_levels_own_weight_counts(strength: Sequence[int], weight: Sequence[int]) -> int:
    """Return the largest number of levels when a limit includes the own weight.

    Block i and everything above it must weigh at most strength[i].
    """
    _check(strength, weight)
    return len(_pick(strength, weight))


def max_total_height(
    capacity: Sequence[int], weight: Sequence[int], height: Sequence[int]
) -> int:
    """Return the largest total height of a valid tower.

    capacity[i] is the most weight that may rest on top of block i, and
    height[i] is how much block i adds to the tower's height.
    """
    _check(capacity, weight, height)
    # Each state is (total weight, total height). A state is kept only when no
    # lighter or equally light state is at least as tall.
    states = [(0, 0)]
    for i in sorted(range(len(weight)), key=lambda j: capacity[j] + weight[j]):
        grown = [
            (w + weight[i], h + height[i]) for w, h in states if w <= capacity[i]
        ]
        merged = sorted(states + grown, key=lambda s: (s[0], -s[1]))
        states = [merged[0]]
        for w, h in merged[1:]:
            if h > states[-1][1]:
                states.append((w, h))
    return states[-1][1]
