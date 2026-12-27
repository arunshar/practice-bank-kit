"""h033: pick properties for a group with the least spare capacity."""

from typing import Dict, List, NamedTuple, Optional, Sequence, Set, Tuple


class Property(NamedTuple):
    """One bookable property and the number of guests it can host."""

    property_id: str
    neighborhood: str
    capacity: int


# A chosen set is stored as a chain (position, rest of the chain).
# Extending a chain is O(1), and different sets can share their common part.
_Chain = Optional[tuple]


def _is_positive_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


def _candidates(
    properties: Sequence[Property], group_size: int, neighborhood: Optional[str]
) -> List[Property]:
    """Validate all input, then keep the properties that may be used."""
    if not _is_positive_int(group_size):
        raise ValueError("group_size must be an integer of at least 1")
    seen: Set[str] = set()
    for item in properties:
        if not isinstance(item.property_id, str) or not item.property_id:
            raise ValueError("property_id must be a non-empty string")
        if item.property_id in seen:
            raise ValueError(f"repeated property_id: {item.property_id}")
        seen.add(item.property_id)
        if not _is_positive_int(item.capacity):
            raise ValueError("capacity must be an integer of at least 1")
    return [
        item
        for item in properties
        if neighborhood is None or item.neighborhood == neighborhood
    ]


def _ids_in_input_order(items: Sequence[Property], chain: _Chain) -> List[str]:
    positions = []
    while chain is not None:
        position, chain = chain
        positions.append(position)
    return [items[position].property_id for position in sorted(positions)]


def best_combination(
    properties: Sequence[Property],
    group_size: int,
    neighborhood: Optional[str] = None,
) -> Optional[List[str]]:
    """Return the ids of the best set of properties that hosts the group.

    The smallest total capacity wins, and the fewest properties break a tie.
    The ids are in input order. Return None when no set is large enough.
    Raise ValueError for bad input.
    """
    items = _candidates(properties, group_size, neighborhood)
    # Large capacities first: good answers appear early and pruning is stronger.
    order = sorted(range(len(items)), key=lambda p: -items[p].capacity)
    caps = [items[p].capacity for p in order]
    n = len(caps)

    # remaining[i] is the total capacity of caps[i:].
    remaining = [0] * (n + 1)
    # next_smaller[i] is the first index after i with a smaller capacity.
    next_smaller = [n] * n
    for i in range(n - 1, -1, -1):
        remaining[i] = remaining[i + 1] + caps[i]
        if i + 1 < n:
            same = caps[i + 1] == caps[i]
            next_smaller[i] = next_smaller[i + 1] if same else i + 1

    best_key: Optional[Tuple[int, int]] = None  # (total capacity, count)
    best_chain: _Chain = None

    # Every state on the stack has total < group_size.
    stack: List[Tuple[int, int, int, _Chain]] = [(0, 0, 0, None)]
    while stack:
        i, total, count, chain = stack.pop()
        if total + remaining[i] < group_size:
            continue  # Even all the remaining properties are not enough.
        # The final total is at least group_size, and caps[i] is the largest
        # capacity left, so no completion can beat this key.
        need = group_size - total
        bound = (group_size, count + (need + caps[i] - 1) // caps[i])
        if best_key is not None and bound >= best_key:
            continue

        # Skip: leaving out one property of this capacity while taking a later
        # equal one repeats the same totals, so jump over all the equal ones.
        stack.append((next_smaller[i], total, count, chain))

        # Take. This branch is pushed last, so it is explored first.
        new_total = total + caps[i]
        new_chain = (order[i], chain)
        if new_total < group_size:
            stack.append((i + 1, new_total, count + 1, new_chain))
        else:
            # Adding more would only raise the total, so this branch ends here.
            key = (new_total, count + 1)
            if best_key is None or key < best_key:
                best_key, best_chain = key, new_chain

    return None if best_key is None else _ids_in_input_order(items, best_chain)


def best_combination_long_list(
    properties: Sequence[Property],
    group_size: int,
    neighborhood: Optional[str] = None,
) -> Optional[List[str]]:
    """Return the same kind of answer as best_combination, for long lists.

    The smallest total capacity wins, and the fewest properties break a tie.
    The ids are in input order. Return None when no set is large enough.
    Raise ValueError for bad input.
    """
    items = _candidates(properties, group_size, neighborhood)
    # cheapest[t] = (fewest properties with total t, their chain), t < group_size
    cheapest: Dict[int, Tuple[int, _Chain]] = {0: (0, None)}
    best_key: Optional[Tuple[int, int]] = None
    best_chain: _Chain = None

    for position, item in enumerate(items):
        # list() is a snapshot of the sets made without this property, so the
        # property cannot be used twice.
        for total, (count, chain) in list(cheapest.items()):
            new_total = total + item.capacity
            if new_total >= group_size:
                key = (new_total, count + 1)
                if best_key is None or key < best_key:
                    best_key, best_chain = key, (position, chain)
            elif new_total not in cheapest or count + 1 < cheapest[new_total][0]:
                cheapest[new_total] = (count + 1, (position, chain))

    return None if best_key is None else _ids_in_input_order(items, best_chain)


def all_best_combinations(
    properties: Sequence[Property],
    group_size: int,
    neighborhood: Optional[str] = None,
) -> List[List[str]]:
    """Return every set that ties for best on total capacity and on count.

    Each set lists its ids in input order. The sets are ordered by the input
    positions of their members, compared from left to right. Return an empty
    list when no set is large enough. Raise ValueError for bad input.
    """
    winner = best_combination_long_list(properties, group_size, neighborhood)
    if winner is None:
        return []
    items = _candidates(properties, group_size, neighborhood)
    n = len(items)
    capacity_of = {item.property_id: item.capacity for item in items}
    goal = (sum(capacity_of[name] for name in winner), len(winner))

    # finishable[i] holds each (total, count) that some subset of items[i:] has.
    finishable: List[Set[Tuple[int, int]]] = [set() for _ in range(n + 1)]
    finishable[n].add((0, 0))
    for i in range(n - 1, -1, -1):
        finishable[i] |= finishable[i + 1]
        for total, count in finishable[i + 1]:
            new_total = total + items[i].capacity
            if new_total <= goal[0] and count < goal[1]:
                finishable[i].add((new_total, count + 1))

    # Walk only through states that can still be completed exactly.
    results: List[List[str]] = []
    stack: List[Tuple[int, int, int, _Chain]] = [(0, goal[0], goal[1], None)]
    while stack:
        i, total_left, count_left, chain = stack.pop()
        if count_left == 0:
            results.append(_ids_in_input_order(items, chain))
            continue
        if (total_left, count_left) in finishable[i + 1]:
            stack.append((i + 1, total_left, count_left, chain))
        after = (total_left - items[i].capacity, count_left - 1)
        if after in finishable[i + 1]:
            stack.append((i + 1, after[0], after[1], (i, chain)))
    return results


def fewest_properties_combination(
    properties: Sequence[Property],
    group_size: int,
    neighborhood: Optional[str] = None,
) -> Optional[List[str]]:
    """Return the ids of the best set when the two ranking rules are swapped.

    The fewest properties win, and the smallest total capacity breaks a tie.
    The ids are in input order. Return None when no set is large enough.
    Raise ValueError for bad input.
    """
    items = _candidates(properties, group_size, neighborhood)
    # The largest capacities reach group_size with the fewest properties.
    fewest = 0
    reached = 0
    for capacity in sorted((item.capacity for item in items), reverse=True):
        if reached >= group_size:
            break
        reached += capacity
        fewest += 1
    if reached < group_size:
        return None

    # layers[c][t] = chain of c properties with total t, for t < group_size
    layers: List[Dict[int, _Chain]] = [{} for _ in range(fewest)]
    layers[0][0] = None
    best_total: Optional[int] = None
    best_chain: _Chain = None
    for position, item in enumerate(items):
        # Going from large counts to small ones uses each property only once.
        for count in range(fewest - 1, -1, -1):
            for total, chain in layers[count].items():
                new_total = total + item.capacity
                if new_total >= group_size:
                    # Fewer than `fewest` properties can never get here.
                    if best_total is None or new_total < best_total:
                        best_total, best_chain = new_total, (position, chain)
                elif count + 1 < fewest:
                    layers[count + 1].setdefault(new_total, (position, chain))
    return _ids_in_input_order(items, best_chain)
