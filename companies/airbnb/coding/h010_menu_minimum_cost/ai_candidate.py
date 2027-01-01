"""Cheapest way to buy a set of foods from a menu of bundles.

Every function runs a dynamic program. The two base functions use a bitmask of wanted
foods. The portions variant uses a tuple of counts.
"""
from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence

# One menu line: (food names in the bundle, whole-number price).
MenuItem = tuple[Sequence[str], int]
# An answer: (total price, positions of the bought bundles, ascending).
Order = tuple[int, list[int]]

# cheapest_order_any_tie builds a table with one entry for each set of wanted foods.
MOST_FOODS = 20


def _is_count(value: object) -> bool:
    """Return True for a non-negative int, excluding booleans."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _validate_foods(foods: Collection[str]) -> None:
    """Raise ValueError unless foods is a collection of non-empty strings."""
    if isinstance(foods, str):
        raise ValueError("expected a collection of food names, not a single string")
    for food in foods:
        if not isinstance(food, str) or not food:
            raise ValueError(f"invalid food name: {food!r}")


def _validate_menu(menu: Sequence[MenuItem]) -> None:
    """Raise ValueError if any bundle has a bad price or a bad food name."""
    for position, (foods, price) in enumerate(menu):
        if not _is_count(price):
            raise ValueError(f"invalid price at position {position}: {price!r}")
        _validate_foods(foods)


def cheapest_order(menu: Sequence[MenuItem], wanted: Collection[str]) -> Order | None:
    """Return (total, positions) for the best order that covers every wanted food.

    Return None when some wanted food is not sold. Raise ValueError for bad input.
    Runs in O(m * 2^k) transitions for m bundles and k distinct wanted foods.
    """
    _validate_menu(menu)
    _validate_foods(wanted)

    bit_of = {food: 1 << i for i, food in enumerate(dict.fromkeys(wanted))}
    full_mask = (1 << len(bit_of)) - 1

    # Keep one bundle for each distinct set of wanted foods.
    offers: dict[int, tuple[int, int]] = {}
    for position, (foods, price) in enumerate(menu):
        mask = 0
        for food in foods:
            mask |= bit_of.get(food, 0)
        if mask and (mask not in offers or price < offers[mask][0]):
            offers[mask] = (price, position)

    # best[mask] = (total price, positions) of the best order that covers mask.
    best: dict[int, tuple[int, tuple[int, ...]]] = {0: (0, ())}
    for mask, (price, position) in sorted(offers.items(), key=lambda item: item[1][1]):
        for covered, (total, picks) in list(best.items()):
            new_mask = covered | mask
            if new_mask == covered:
                continue
            candidate = (total + price, picks + (position,))
            if new_mask not in best or candidate < best[new_mask]:
                best[new_mask] = candidate

    if full_mask not in best:
        return None
    total, picks = best[full_mask]
    return total, list(picks)


def cheapest_order_any_tie(menu: Sequence[MenuItem], wanted: Collection[str]) -> Order | None:
    """Return (total, positions) for any one cheapest order that covers every wanted food.

    Return None when some wanted food is not sold. Raise ValueError for bad input or
    for more than MOST_FOODS distinct wanted foods.
    """
    _validate_menu(menu)
    _validate_foods(wanted)

    bit_of = {food: 1 << i for i, food in enumerate(dict.fromkeys(wanted))}
    if len(bit_of) > MOST_FOODS:
        raise ValueError(f"expected at most {MOST_FOODS} distinct foods, got {len(bit_of)}")
    masks = [sum(bit_of.get(food, 0) for food in set(foods)) for foods, _ in menu]

    # cost[missing] is the lowest price of the foods in missing, or None when they
    # cannot all be bought. last[missing] is the bundle that was chosen for it.
    cost: list[int | None] = [0] + [None] * ((1 << len(bit_of)) - 1)
    last = [-1] * len(cost)
    for missing in range(1, len(cost)):
        for position, (_, price) in enumerate(menu):
            if not missing & masks[position]:
                continue
            rest = cost[missing & ~masks[position]]
            if rest is None:
                continue
            if cost[missing] is None or rest + price < cost[missing]:
                cost[missing] = rest + price
                last[missing] = position

    if cost[-1] is None:
        return None
    picks = []
    missing = len(cost) - 1
    while missing:
        picks.append(last[missing])
        missing &= ~masks[last[missing]]
    return cost[-1], sorted(picks)


def cheapest_order_with_counts(
    menu: Sequence[MenuItem], wanted_counts: Mapping[str, int], each_once: bool = False
) -> Order | None:
    """Return (total, positions) for the best order that supplies enough portions.

    A position is repeated once for each time its bundle is bought, and each_once=True
    allows every bundle only once. Return None when the portions cannot be supplied.
    Raise ValueError for bad input.
    """
    _validate_foods(wanted_counts)
    for food, portions in wanted_counts.items():
        if not _is_count(portions):
            raise ValueError(f"invalid portion count for {food!r}: {portions!r}")

    needed = [food for food, portions in wanted_counts.items() if portions > 0]
    if not needed:
        return 0, []
    _validate_menu(menu)

    goal = tuple(wanted_counts[food] for food in needed)
    start = (0,) * len(goal)

    # best[state] = (total price, bundle count, positions), where a state holds the
    # portions collected for each food, capped at the goal.
    best: dict[tuple[int, ...], tuple[int, int, tuple[int, ...]]] = {start: (0, 0, ())}
    for position, (foods, price) in enumerate(menu):
        supply = tuple(1 if food in foods else 0 for food in needed)
        if not any(supply):
            continue
        for state, (total, count, picks) in list(best.items()):
            # Keep buying this bundle until it adds nothing new.
            while True:
                new_state = tuple(
                    min(have + gain, limit)
                    for have, gain, limit in zip(state, supply, goal)
                )
                if new_state == state:
                    break
                total, count, picks = total + price, count + 1, picks + (position,)
                if new_state not in best or (total, count, picks) < best[new_state]:
                    best[new_state] = (total, count, picks)
                if each_once:
                    break
                state = new_state

    if goal not in best:
        return None
    total, _, picks = best[goal]
    return total, list(picks)
