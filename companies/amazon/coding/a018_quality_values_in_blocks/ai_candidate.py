"""Minimum replacement cost so that each quality value forms one block.

Values whose spans overlap must end up equal, so the row splits into
independent groups. Each group keeps its heaviest value and replaces the rest.
Every function runs in linear time in the length of the row.
"""

from collections import Counter
from typing import Sequence


def _build_groups(quality: Sequence[int]) -> list[list[int]]:
    """Return groups of values that must merge, ordered by first position."""
    last_index = {value: i for i, value in enumerate(quality)}
    groups: list[list[int]] = []
    seen: set[int] = set()
    group_end = -1
    for i, value in enumerate(quality):
        if value in seen:
            continue
        seen.add(value)
        if i > group_end:
            groups.append([value])
        else:
            groups[-1].append(value)
        group_end = last_index[value]
    return groups


def get_min_amount(quality: Sequence[int]) -> int:
    """Return the minimum number of product changes that makes the row acceptable."""
    counts = Counter(quality)
    kept = sum(max(counts[value] for value in group) for group in _build_groups(quality))
    return len(quality) - kept


def replacement_plan(quality: Sequence[int]) -> list[tuple[int, int]]:
    """Return a cheapest list of (x, y) edits in the order they are applied.

    Ties keep the value that appears first, and edits follow the first
    position of x.
    """
    plan: list[tuple[int, int]] = []
    for group in _build_groups(quality):
        keep = max(group, key=quality.count)
        plan.extend((value, keep) for value in group if value != keep)
    return plan


def get_min_weighted_amount(quality: Sequence[int], weights: Sequence[int]) -> int:
    """Return the minimum total cost when changing product i costs weights[i].

    Raises ValueError if the lengths differ or any weight is negative.
    """
    if len(quality) != len(weights):
        raise ValueError("quality and weights must have the same length")
    if any(weight < 0 for weight in weights):
        raise ValueError("weights must be non-negative")
    totals: Counter[int] = Counter()
    for value, weight in zip(quality, weights):
        totals[value] += weight
    kept = sum(max(totals[value] for value in group) for group in _build_groups(quality))
    return sum(weights) - kept


def running_min_amounts(quality: Sequence[int]) -> list[int]:
    """Return the minimum cost after each product arrives, shortest prefix first."""
    first_index: dict[int, int] = {}
    counts: Counter[int] = Counter()
    group_starts: list[int] = []
    group_best: list[int] = []
    cost = 0
    answers: list[int] = []
    for i, value in enumerate(quality):
        counts[value] += 1
        if value not in first_index:
            first_index[value] = i
            group_starts.append(i)
            group_best.append(1)
        else:
            # Merge every group that starts after the first copy of this value.
            while group_starts[-1] > first_index[value]:
                group_starts.pop()
                absorbed = group_best.pop()
                cost += min(absorbed, group_best[-1])
                group_best[-1] = max(absorbed, group_best[-1])
            if counts[value] < group_best[-1]:
                cost += 1
            else:
                group_best[-1] = counts[value]
        answers.append(cost)
    return answers
