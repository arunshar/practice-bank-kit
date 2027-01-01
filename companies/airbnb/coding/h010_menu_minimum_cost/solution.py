"""h010: buy every wanted food from a menu of bundles for the least money."""
from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence

# One menu line: (food names in the bundle, whole-number price).
MenuItem = tuple[Sequence[str], int]
# An answer: (total price, positions of the bought bundles, ascending).
Order = tuple[int, list[int]]

# cheapest_order_any_tie makes one table entry for each set of wanted foods.
MOST_FOODS = 20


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
    for position, (foods, price) in enumerate(menu):
        if not _is_count(price):
            raise ValueError(f"bad price at position {position}: {price!r}")
        _check_foods(foods)


def _cheapest_for(menu: Sequence[MenuItem], bit_of: Mapping[str, int]) -> dict[int, tuple[int, int]]:
    """Map each set of wanted foods that a bundle holds to (price, position).

    Two bundles with the same wanted foods are interchangeable, so keep the cheaper
    one. The strict "<" keeps the earlier position on equal prices.
    """
    found: dict[int, tuple[int, int]] = {}
    for position, (foods, price) in enumerate(menu):
        gives = 0
        for food in foods:
            gives |= bit_of.get(food, 0)
        if gives and (gives not in found or price < found[gives][0]):
            found[gives] = (price, position)
    return found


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

    # best[have] is the smallest (total, bundle count, positions) whose wanted
    # foods are exactly the set `have`. Tuple order is the tie-break rule.
    best: dict[int, tuple[int, int, tuple[int, ...]]] = {0: (0, 0, ())}
    # Go through the bundles in menu order, so each positions tuple stays sorted.
    in_menu_order = sorted(_cheapest_for(menu, bit_of).items(), key=lambda entry: entry[1][1])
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


def cheapest_order_any_tie(menu: Sequence[MenuItem], wanted: Collection[str]) -> Order | None:
    """Return (total, positions) for one cheapest order that has every wanted food.

    Any order with the lowest total is acceptable. Positions count from 0, are
    ascending and never repeat. Return None when some wanted food cannot be bought.
    Raise ValueError for bad input or for more than MOST_FOODS distinct wanted foods.
    """
    _check_menu(menu)
    _check_foods(wanted)
    bit_of = {food: 1 << i for i, food in enumerate(dict.fromkeys(wanted))}
    if len(bit_of) > MOST_FOODS:
        raise ValueError(f"at most {MOST_FOODS} distinct wanted foods, got {len(bit_of)}")

    offers = [(gives, *offer) for gives, offer in _cheapest_for(menu, bit_of).items()]

    # cost[need] is the lowest price of the foods in need, or None when one is not sold.
    # parent[need] is the position of the bundle to buy first, and what is still needed then.
    cost: list[int | None] = [0] + [None] * ((1 << len(bit_of)) - 1)
    parent: list[tuple[int, int]] = [(-1, 0)] * len(cost)
    for need in range(1, len(cost)):
        for gives, price, position in offers:
            rest = need & ~gives
            if rest == need:
                continue  # this bundle has none of the needed foods
            rest_cost = cost[rest]  # final already, because rest < need
            if rest_cost is None:
                continue
            total = rest_cost + price
            best_so_far = cost[need]
            if best_so_far is None or total < best_so_far:
                cost[need] = total
                parent[need] = (position, rest)

    total = cost[-1]
    if total is None:
        return None
    picks = []
    need = len(cost) - 1
    while need:
        position, need = parent[need]
        picks.append(position)
    return total, sorted(picks)


def cheapest_order_with_counts(
    menu: Sequence[MenuItem], wanted_counts: Mapping[str, int], each_once: bool = False
) -> Order | None:
    """Return (total, positions) for the cheapest order with enough portions.

    A food listed twice in a bundle supplies two portions. A position appears once
    for each time its bundle is bought. With each_once=True, no bundle may be bought
    twice. Ties follow the same rule as in cheapest_order. Return None when no
    allowed order has enough portions. Raise ValueError for bad input.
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
    for position, (foods, price) in enumerate(menu):
        gives = tuple(list(foods).count(food) for food in foods_needed)
        if not any(gives):
            continue
        for have, (total, count, picks) in list(best.items()):
            # Buy this bundle once, twice, and so on until it adds nothing new.
            # The copy of best keeps a second purchase out of the each_once case.
            while True:
                after = tuple(min(h + g, n) for h, g, n in zip(have, gives, goal))
                if after == have:
                    break
                total, count, picks = total + price, count + 1, picks + (position,)
                if after not in best or (total, count, picks) < best[after]:
                    best[after] = (total, count, picks)
                if each_once:
                    break
                have = after

    if goal not in best:
        return None
    total, _, picks = best[goal]
    return total, list(picks)
