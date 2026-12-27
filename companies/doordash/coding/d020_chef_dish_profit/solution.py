"""Reference solution for d020: assign chefs to dishes for the most profit."""
from __future__ import annotations

import heapq
from bisect import bisect_right
from collections.abc import Sequence


def _check_whole(name: str, value: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be a whole number, got {value!r}")


def _check_level(name: str, value: int) -> None:
    # A negative level would silently read from the end of a list.
    _check_whole(name, value)
    if value < 0:
        raise ValueError(f"{name} must be at least 0, got {value}")


def _check_chefs(chefs: Sequence[int]) -> None:
    for skill in chefs:
        _check_level("skill", skill)


def _check_dishes(difficulties: Sequence[int], profits: Sequence[int]) -> None:
    if len(difficulties) != len(profits):
        raise ValueError("difficulties and profits must have the same length")
    for difficulty in difficulties:
        _check_level("difficulty", difficulty)
    for profit in profits:
        _check_whole("profit", profit)


def max_total_profit(
    chefs: Sequence[int], difficulties: Sequence[int], profits: Sequence[int]
) -> int:
    """Return the largest total profit when any number of chefs may cook the same dish."""
    _check_chefs(chefs)
    _check_dishes(difficulties, profits)

    dishes = sorted(zip(difficulties, profits))
    total = 0
    best = 0  # Starting at 0 lets a chef stay idle.
    next_dish = 0
    for skill in sorted(chefs):
        # Everything a weaker chef could cook stays reachable, so next_dish never moves back.
        while next_dish < len(dishes) and dishes[next_dish][0] <= skill:
            best = max(best, dishes[next_dish][1])
            next_dish += 1
        total += best
    return total


def max_total_profit_by_level(
    chefs: Sequence[int], difficulties: Sequence[int], level_profits: Sequence[int]
) -> int:
    """Return the largest total profit when dish j earns level_profits[difficulties[j]].

    Raise ValueError when a difficulty is not a valid index of level_profits.
    """
    for profit in level_profits:
        _check_whole("profit", profit)
    for difficulty in difficulties:
        _check_level("difficulty", difficulty)
        if difficulty >= len(level_profits):
            raise ValueError(f"no profit is listed for difficulty {difficulty}")
    return max_total_profit(chefs, difficulties, [level_profits[d] for d in difficulties])


def max_total_profit_from_table(chefs: Sequence[int], table: Sequence[int]) -> int:
    """Return the largest total profit when table[d] is the most a chef of skill d can earn.

    A skill beyond the end of the table earns the last entry. An empty table earns 0.
    Raise ValueError when an entry is negative or smaller than the entry before it.
    """
    _check_chefs(chefs)
    previous = 0
    for value in table:
        _check_whole("table entry", value)
        if value < previous:
            raise ValueError("table entries must be at least 0 and must never fall")
        previous = value
    if not table:
        return 0
    last = len(table) - 1
    return sum(table[min(skill, last)] for skill in chefs)


def assign_dishes(
    chefs: Sequence[int], difficulties: Sequence[int], profits: Sequence[int]
) -> list[int | None]:
    """Return the dish index for each chef, in the original order of the chefs.

    An entry is None when no reachable dish earns more than 0. When reachable dishes tie on the
    best profit, the entry is the lowest dish index among them.
    """
    _check_chefs(chefs)
    _check_dishes(difficulties, profits)

    dish_order = sorted(range(len(difficulties)), key=lambda dish: difficulties[dish])
    chef_order = sorted(range(len(chefs)), key=lambda chef: chefs[chef])
    result: list[int | None] = [None] * len(chefs)
    best_profit = 0
    best_dish: int | None = None
    position = 0
    for chef in chef_order:
        while position < len(dish_order) and difficulties[dish_order[position]] <= chefs[chef]:
            dish = dish_order[position]
            better = profits[dish] > best_profit
            tied = best_dish is not None and profits[dish] == best_profit and dish < best_dish
            if better or tied:
                best_profit, best_dish = profits[dish], dish
            position += 1
        result[chef] = best_dish
    return result


def max_total_profit_one_chef_per_dish(
    chefs: Sequence[int], difficulties: Sequence[int], profits: Sequence[int]
) -> int:
    """Return the largest total profit when at most one chef may cook each dish."""
    _check_chefs(chefs)
    _check_dishes(difficulties, profits)

    dishes = sorted(zip(difficulties, profits))
    available: list[int] = []  # Negated profits, because heapq keeps the smallest on top.
    next_dish = 0
    total = 0
    for skill in sorted(chefs):
        while next_dish < len(dishes) and dishes[next_dish][0] <= skill:
            if dishes[next_dish][1] > 0:  # A dish that earns nothing is never worth a chef.
                heapq.heappush(available, -dishes[next_dish][1])
            next_dish += 1
        if available:
            total -= heapq.heappop(available)
    return total


def build_profit_table(difficulties: Sequence[int], profits: Sequence[int]) -> list[int]:
    """Return a list whose entry d is the most that a chef of skill d can earn.

    The list runs from level 0 to the highest difficulty. It is empty when there are no dishes.
    """
    _check_dishes(difficulties, profits)
    if not difficulties:
        return []
    table = [0] * (max(difficulties) + 1)
    # First keep the best dish at each exact level, then carry the best value forward.
    for difficulty, profit in zip(difficulties, profits):
        table[difficulty] = max(table[difficulty], profit)
    for level in range(1, len(table)):
        table[level] = max(table[level], table[level - 1])
    return table


class ProfitLookup:
    """Answers, for a fixed menu, how much a single chef can earn."""

    def __init__(self, difficulties: Sequence[int], profits: Sequence[int]) -> None:
        """Store the menu. Raise ValueError when the menu is not valid."""
        _check_dishes(difficulties, profits)
        self._levels: list[int] = []
        self._best: list[int] = []
        best = 0
        for difficulty, profit in sorted(zip(difficulties, profits)):
            if profit <= best:
                continue  # This dish does not improve on an easier one.
            best = profit
            if self._levels and self._levels[-1] == difficulty:
                self._best[-1] = best
            else:
                self._levels.append(difficulty)
                self._best.append(best)

    def best_for(self, skill: int) -> int:
        """Return the most that one chef of this skill can earn, or 0 if nothing helps."""
        _check_level("skill", skill)
        # Count the stored levels that are at most skill. An equal level is reachable.
        reachable = bisect_right(self._levels, skill)
        return self._best[reachable - 1] if reachable else 0
