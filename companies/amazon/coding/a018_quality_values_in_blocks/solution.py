"""a018: minimum replacement cost so each quality value is one block."""

from typing import Sequence


def _groups(quality: Sequence[int]) -> list[list[int]]:
    """Group distinct values whose spans overlap, directly or through a chain.

    Groups run left to right, and values inside a group are listed by first
    position. Every group must end up holding a single value.
    """
    last = {value: i for i, value in enumerate(quality)}
    groups: list[list[int]] = []
    seen: set[int] = set()
    reach = -1  # last index covered by the current group
    for i, value in enumerate(quality):
        if value in seen:
            continue
        seen.add(value)
        # Spans of different values never share an index, so i == reach cannot
        # happen for a new value. Only i > reach starts a new group.
        if i > reach:
            groups.append([])
        groups[-1].append(value)
        reach = max(reach, last[value])
    return groups


def get_min_amount(quality: Sequence[int]) -> int:
    """Return the minimum total cost to make each remaining value one run."""
    return get_min_weighted_amount(quality, [1] * len(quality))


def replacement_plan(quality: Sequence[int]) -> list[tuple[int, int]]:
    """Return a cheapest list of (x, y) edits, in the order they are applied.

    On a cost tie, keep the value that appears first in the row. Edits are
    listed by the first position of x, and each value changes at most once.
    """
    count: dict[int, int] = {}
    for value in quality:
        count[value] = count.get(value, 0) + 1
    plan: list[tuple[int, int]] = []
    for group in _groups(quality):
        keep = max(group, key=count.__getitem__)  # max returns the first on a tie
        plan.extend((value, keep) for value in group if value != keep)
    return plan


def get_min_weighted_amount(quality: Sequence[int], weights: Sequence[int]) -> int:
    """Return the minimum total cost when changing product i costs weights[i].

    Raise ValueError when the lengths differ or a weight is negative.
    """
    if len(quality) != len(weights):
        raise ValueError("quality and weights must have the same length")
    if any(weight < 0 for weight in weights):
        raise ValueError("weights must be 0 or more")
    amount: dict[int, int] = {}  # value -> total weight of its products
    for value, weight in zip(quality, weights):
        amount[value] = amount.get(value, 0) + weight
    # Total weight minus what each group keeps.
    kept = sum(max(amount[v] for v in group) for group in _groups(quality))
    return sum(amount.values()) - kept


def running_min_amounts(quality: Sequence[int]) -> list[int]:
    """Return the minimum cost for each prefix of quality, shortest first."""
    first: dict[int, int] = {}
    count: dict[int, int] = {}
    stack: list[list[int]] = []  # [start index, largest count] for each group
    cost = 0
    answers: list[int] = []
    for i, value in enumerate(quality):
        count[value] = count.get(value, 0) + 1
        if value not in first:
            first[value] = i
            stack.append([i, 1])
        else:
            # The value now spans every group after its own, so join them all.
            best = 0
            while stack[-1][0] > first[value]:
                other = stack.pop()[1]
                cost += min(best, other)  # the smaller winner is now replaced
                best = max(best, other)
            top = stack[-1]
            cost += min(best, top[1])
            best = max(best, top[1])
            # The new product is free only when it raises the largest count.
            top[1] = max(best, count[value])
            cost += 1 - (top[1] - best)
        answers.append(cost)
    return answers
