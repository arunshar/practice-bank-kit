"""h010: buy every wanted food from a menu of bundles for the least money."""
from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence

# One menu line: (price in cents, food names in the bundle).
MenuItem = tuple[int, Sequence[str]]
# An answer: (total price in cents, positions of the bought bundles, ascending).
Order = tuple[int, list[int]]


def _is_count(value: object) -> bool:
    """True for an int that is 0 or more. bool is a subclass of int, so rule it out."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _check_foods(foods: Collection[str]) -> None:
    # A bare string would silently be read as a list of one-letter foods.
    if isinstance(foods, str):
        raise ValueError("expected a collection of food names, not one string")
    for food in foods:
        if not isinstance(food, str) or not food:
            raise ValueError(f"bad food name: {food!r}")


def _check_menu(menu: Sequence[MenuItem]) -> None:
    for position, (price, foods) in enumerate(menu):
        if not _is_count(price):
            raise ValueError(f"bad price at position {position}: {price!r}")
        _check_foods(foods)


def cheapest_order(menu: Sequence[MenuItem], wanted: Collection[str]) -> Order | None:
    """Return (total, positions) for the cheapest order that has every wanted food.

    Positions count from 0 and are ascending. Ties go to the fewest bundles, then
    to the list of positions that comes first in list order. Return None when some
    wanted food cannot be bought. Raise ValueError for bad input.
    """
    _check_menu(menu)
    _check_foods(wanted)

    # Give each distinct wanted food one bit.
    bit_of = {food: 1 << i for i, food in enumerate(dict.fromkeys(wanted))}
    everything = (1 << len(bit_of)) - 1

    # Two bundles with the same wanted foods are interchangeable, so keep the
    # cheaper one. The strict "<" keeps the earlier position on equal prices.
    cheapest_for: dict[int, tuple[int, int]] = {}  # wanted foods -> (price, position)
    for position, (price, foods) in enumerate(menu):
        gives = 0
        for food in foods:
            gives |= bit_of.get(food, 0)
        if gives and (gives not in cheapest_for or price < cheapest_for[gives][0]):
            cheapest_for[gives] = (price, position)

    # best[have] is the smallest (total, bundle count, positions) whose wanted
    # foods are exactly the set `have`. Tuple order is the tie-break rule.
    best: dict[int, tuple[int, int, tuple[int, ...]]] = {0: (0, 0, ())}
    # Go through the bundles in menu order, so each positions tuple stays sorted.
    in_menu_order = sorted(cheapest_for.items(), key=lambda entry: entry[1][1])
    for gives, (price, position) in in_menu_order:
        for have, (total, count, picks) in list(best.items()):
            after = have | gives
            if after == have:
                continue  # this bundle adds nothing new here
            candidate = (total + price, count + 1, picks + (position,))
            if after not in best or candidate < best[after]:
                best[after] = candidate

    if everything not in best:
        return None
    total, _, picks = best[everything]
    return total, list(picks)


def cheapest_order_with_counts(
    menu: Sequence[MenuItem], wanted_counts: Mapping[str, int]
) -> Order | None:
    """Return (total, positions) for the cheapest order with enough portions.

    A food listed twice in a bundle supplies two portions. A position appears once
    for each time its bundle is bought. Ties follow the same rule as in
    cheapest_order. Return None when some food cannot be bought. Raise ValueError
    for bad input.
    """
    _check_menu(menu)
    _check_foods(wanted_counts)
    for food, portions in wanted_counts.items():
        if not _is_count(portions):
            raise ValueError(f"bad portion count for {food!r}: {portions!r}")

    foods_needed = [food for food, portions in wanted_counts.items() if portions]
    goal = tuple(wanted_counts[food] for food in foods_needed)
    nothing = (0,) * len(goal)

    # A state holds the portions so far for each food, capped at the goal.
    best: dict[tuple[int, ...], tuple[int, int, tuple[int, ...]]] = {nothing: (0, 0, ())}
    for position, (price, foods) in enumerate(menu):
        gives = tuple(list(foods).count(food) for food in foods_needed)
        if not any(gives):
            continue
        for have, (total, count, picks) in list(best.items()):
            # Buy this bundle once, twice, and so on until it adds nothing new.
            while True:
                after = tuple(min(h + g, n) for h, g, n in zip(have, gives, goal))
                if after == have:
                    break
                total, count, picks = total + price, count + 1, picks + (position,)
                if after not in best or (total, count, picks) < best[after]:
                    best[after] = (total, count, picks)
                have = after

    if goal not in best:
        return None
    total, _, picks = best[goal]
    return total, list(picks)
