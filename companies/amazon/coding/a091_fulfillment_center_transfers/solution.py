"""a091: Fulfillment centers that can transfer inventory.

Centers are the integers 0 to n - 1, where n is len(inventory).
"""

from collections import deque
from heapq import heappop, heappush
from typing import Dict, List, Optional, Sequence, Tuple

Route = Tuple[int, int]
CostRoute = Tuple[int, int, int]


def _is_int(value: object) -> bool:
    """Return True for a real integer. Python's bool is a subclass of int."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check_center(center: int, n: int) -> None:
    # A negative label would silently index from the end of a list.
    if not _is_int(center) or not 0 <= center < n:
        raise ValueError(f"center {center!r} is outside 0..{n - 1}")


def _check_non_negative(value: int, name: str) -> None:
    if not _is_int(value) or value < 0:
        raise ValueError(f"{name} must be an integer of at least 0")


def _hops_to_destination(
    routes: Sequence[Route],
    destination: int,
    max_hops: int,
    n: int,
    two_way: bool,
) -> Dict[int, int]:
    """Map each center within max_hops of the destination to its hop count.

    The keys appear in order of hop count. The destination is included at 0.
    """
    _check_center(destination, n)
    _check_non_negative(max_hops, "max_hops")

    # senders[c] lists the centers that can ship directly to c. The search
    # runs backward from the destination, so it follows this table.
    senders: List[List[int]] = [[] for _ in range(n)]
    for a, b in routes:
        _check_center(a, n)
        _check_center(b, n)
        senders[b].append(a)
        if two_way:
            senders[a].append(b)

    hops = {destination: 0}
    queue = deque([destination])
    while queue:
        center = queue.popleft()
        if hops[center] == max_hops:
            break  # Every center left in the queue is also at the limit.
        for sender in senders[center]:
            if sender not in hops:
                hops[sender] = hops[center] + 1
                queue.append(sender)
    return hops


def _stocked(
    in_range: Dict[int, int], destination: int, inventory: Sequence[int]
) -> List[int]:
    """Return the in-range centers with stock, without the destination."""
    return [c for c in in_range if c != destination and inventory[c] > 0]


def eligible_centers(
    routes: Sequence[Route],
    destination: int,
    max_hops: int,
    inventory: Sequence[int],
) -> List[int]:
    """Return the centers that can send stock to the destination.

    A center qualifies if it is not the destination, has positive inventory
    and is at most max_hops two-way routes away by a shortest path. The result
    is in ascending order. Raise ValueError for a bad center or limit.
    """
    hops = _hops_to_destination(
        routes, destination, max_hops, len(inventory), two_way=True
    )
    return sorted(_stocked(hops, destination, inventory))


def eligible_centers_by_distance(
    routes: Sequence[Route],
    destination: int,
    max_hops: int,
    inventory: Sequence[int],
) -> List[Tuple[int, int]]:
    """Return (center, hops) for each center that can send stock.

    The rules match eligible_centers. Pairs with fewer hops come first, and
    equal hop counts are in ascending center order.
    """
    hops = _hops_to_destination(
        routes, destination, max_hops, len(inventory), two_way=True
    )
    pairs = [(c, hops[c]) for c in _stocked(hops, destination, inventory)]
    return sorted(pairs, key=lambda pair: (pair[1], pair[0]))


def eligible_centers_one_way(
    routes: Sequence[Route],
    destination: int,
    max_hops: int,
    inventory: Sequence[int],
) -> List[int]:
    """Return the centers that can send stock when routes are one-way.

    A route (a, b) carries goods only from a to b. The other rules and the
    ascending order match eligible_centers.
    """
    hops = _hops_to_destination(
        routes, destination, max_hops, len(inventory), two_way=False
    )
    return sorted(_stocked(hops, destination, inventory))


def eligible_centers_within_cost(
    routes: Sequence[CostRoute],
    destination: int,
    max_cost: int,
    inventory: Sequence[int],
) -> List[int]:
    """Return the stocked centers whose cheapest path costs at most max_cost.

    Each two-way route is (a, b, cost) with an integer cost of at least 0. The
    destination is left out, and the result is in ascending order. Raise
    ValueError for a bad center, cost or limit.
    """
    n = len(inventory)
    _check_center(destination, n)
    _check_non_negative(max_cost, "max_cost")
    neighbors: List[List[Tuple[int, int]]] = [[] for _ in range(n)]
    for a, b, cost in routes:
        _check_center(a, n)
        _check_center(b, n)
        _check_non_negative(cost, "cost")
        neighbors[a].append((b, cost))
        neighbors[b].append((a, cost))

    best = {destination: 0}
    heap = [(0, destination)]
    while heap:
        so_far, center = heappop(heap)
        if so_far > best[center]:
            continue  # A cheaper path to this center was found later.
        for other, cost in neighbors[center]:
            total = so_far + cost
            if total <= max_cost and (other not in best or total < best[other]):
                best[other] = total
                heappush(heap, (total, other))
    return sorted(_stocked(best, destination, inventory))


def transfer_plan(
    routes: Sequence[Route],
    destination: int,
    max_hops: int,
    inventory: Sequence[int],
    needed: int,
) -> Optional[List[Tuple[int, int]]]:
    """Return (center, units) pairs that bring needed units to the destination.

    Only centers from eligible_centers may send stock, and none sends more
    than it has. The plan minimizes the sum of units times hops. Pairs with
    fewer hops come first, equal hop counts are in ascending center order, and
    earlier pairs send as much as they can. Return None if the eligible stock
    is too small, and [] if needed is 0. Raise ValueError if needed is
    negative.
    """
    _check_non_negative(needed, "needed")
    plan: List[Tuple[int, int]] = []
    for center, _ in eligible_centers_by_distance(
        routes, destination, max_hops, inventory
    ):
        if needed == 0:
            break
        units = min(needed, inventory[center])
        plan.append((center, units))
        needed -= units
    return plan if needed == 0 else None
