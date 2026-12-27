"""o035: count the paths that visit exactly one shop of each type."""

from __future__ import annotations

from collections.abc import Sequence

SHOP_TYPE_COUNT = 4


def count_shop_paths(shops: Sequence[int], roads: Sequence[Sequence[int]]) -> int:
    """Return how many paths visit exactly one shop of each of the four types.

    A path and its reverse count separately. Raise ValueError on bad input.
    """
    neighbours = _build_neighbours(shops, roads, SHOP_TYPE_COUNT)

    # type_counts[s][t] is the number of neighbours of shop s that have type t.
    type_counts = [[0] * SHOP_TYPE_COUNT for _ in shops]
    for shop, adjacent in enumerate(neighbours):
        for other in adjacent:
            type_counts[shop][shops[other]] += 1

    one_direction = 0
    for left, right in roads:  # Treat each road as the middle of the path.
        if shops[left] == shops[right]:
            continue
        x, y = _other_two_types(shops[left], shops[right])
        one_direction += type_counts[left][x] * type_counts[right][y]
        one_direction += type_counts[left][y] * type_counts[right][x]
    return 2 * one_direction  # Each path also exists in reverse.


def list_shop_paths(
    shops: Sequence[int], roads: Sequence[Sequence[int]]
) -> list[list[int]]:
    """Return every valid path as a list of four shop indices, in sorted order.

    A path and its reverse are both listed. Raise ValueError on bad input.
    """
    neighbours = [sorted(a) for a in _build_neighbours(shops, roads, SHOP_TYPE_COUNT)]
    found: list[list[int]] = []
    path: list[int] = []

    def extend(shop: int, seen_types: int) -> None:
        type_bit = 1 << shops[shop]
        if seen_types & type_bit:
            return  # This type is already on the path.
        path.append(shop)
        if len(path) == SHOP_TYPE_COUNT:
            found.append(path.copy())
        else:
            for other in neighbours[shop]:
                extend(other, seen_types | type_bit)
        path.pop()

    # The recursion is at most four calls deep, so the stack is not a concern.
    for start in range(len(shops)):
        extend(start, 0)
    return found


def count_paths_for_types(
    shops: Sequence[int], roads: Sequence[Sequence[int]], type_count: int
) -> int:
    """Return how many paths visit exactly one shop of each type 0..type_count-1.

    A path and its reverse count separately, but a path of one shop counts once.
    Raise ValueError on bad input, including a type_count below 1.
    """
    if not _is_int(type_count) or type_count < 1:
        raise ValueError("type_count must be an integer of 1 or more")
    neighbours = _build_neighbours(shops, roads, type_count)

    # ways[(s, mask)] counts paths that end at shop s and used the types in mask.
    ways = {(shop, 1 << kind): 1 for shop, kind in enumerate(shops)}
    for _ in range(type_count - 1):
        longer: dict[tuple[int, int], int] = {}
        for (shop, mask), count in ways.items():
            for other in neighbours[shop]:
                type_bit = 1 << shops[other]
                if not mask & type_bit:
                    state = (other, mask | type_bit)
                    longer[state] = longer.get(state, 0) + count
        ways = longer
    return sum(ways.values())


def shortest_shop_path(
    shops: Sequence[int],
    roads: Sequence[Sequence[int]],
    road_lengths: Sequence[int],
) -> int | None:
    """Return the smallest total road length of a valid path, or None if none exists.

    road_lengths[i] is the length of roads[i]. Raise ValueError on bad input.
    """
    _build_neighbours(shops, roads, SHOP_TYPE_COUNT)  # Validates shops and roads.
    if len(road_lengths) != len(roads):
        raise ValueError("road_lengths needs one entry per road")
    if any(not _is_int(length) or length < 0 for length in road_lengths):
        raise ValueError("road lengths must be integers of 0 or more")

    # nearest[s][t] is the shortest road from shop s to a neighbour of type t.
    # A path uses three different roads, so a real total is always below no_road.
    no_road = sum(road_lengths) + 1
    nearest = [[no_road] * SHOP_TYPE_COUNT for _ in shops]
    for (a, b), length in zip(roads, road_lengths):
        nearest[a][shops[b]] = min(nearest[a][shops[b]], length)
        nearest[b][shops[a]] = min(nearest[b][shops[a]], length)

    best = no_road
    for (left, right), length in zip(roads, road_lengths):
        if shops[left] == shops[right]:
            continue
        x, y = _other_two_types(shops[left], shops[right])
        ends = min(
            nearest[left][x] + nearest[right][y],
            nearest[left][y] + nearest[right][x],
        )
        best = min(best, length + ends)
    return None if best >= no_road else best


def _other_two_types(first: int, second: int) -> tuple[int, int]:
    """Return the two shop types that are neither first nor second."""
    x, y = (t for t in range(SHOP_TYPE_COUNT) if t not in (first, second))
    return x, y


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _build_neighbours(
    shops: Sequence[int], roads: Sequence[Sequence[int]], type_count: int
) -> list[set[int]]:
    """Validate the input and return the set of adjacent shops for each shop."""
    for kind in shops:
        if not _is_int(kind) or not 0 <= kind < type_count:
            raise ValueError(f"shop type {kind!r} is not in 0..{type_count - 1}")
    neighbours: list[set[int]] = [set() for _ in shops]
    for road in roads:
        if len(road) != 2:
            raise ValueError(f"road {road!r} must have two ends")
        a, b = road
        for end in (a, b):
            if not _is_int(end) or not 0 <= end < len(shops):
                raise ValueError(f"road end {end!r} is not a shop index")
        if a == b:
            raise ValueError(f"road {road!r} joins a shop to itself")
        if b in neighbours[a]:
            raise ValueError(f"road {road!r} appears twice")
        neighbours[a].add(b)
        neighbours[b].add(a)
    return neighbours
