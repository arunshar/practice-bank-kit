"""u114: choose K shuttle pickup points for N riders under the L1 distance."""

import random
from collections.abc import Callable, Sequence

Point = tuple[int, int]


def _check_int(value: object, low: int, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < low:
        raise ValueError(f"{name} must be an integer of at least {low}")


def _check_points(points: Sequence[Point], name: str) -> list[Point]:
    """Return the points as tuples, or raise ValueError for a bad one."""
    checked = []
    for point in points:
        if (
            not isinstance(point, (tuple, list))
            or len(point) != 2
            or any(isinstance(c, bool) or not isinstance(c, int) for c in point)
        ):
            raise ValueError(f"{name} must hold pairs of integers, got {point!r}")
        checked.append((point[0], point[1]))
    if not checked:
        raise ValueError(f"{name} must not be empty")
    return checked


def _check_k(k: int, available: int) -> None:
    _check_int(k, 1, "k")
    if k > available:
        raise ValueError(f"k must be at most {available}")


def _distance(a: Point, b: Point) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _cost(riders: Sequence[Point], spot: Point) -> int:
    return sum(_distance(rider, spot) for rider in riders)


def total_distance(points: Sequence[Point], pickups: Sequence[Point]) -> int:
    """Return the sum over all riders of the L1 distance to the nearest pickup."""
    riders = _check_points(points, "points")
    spots = _check_points(pickups, "pickups")
    return sum(min(_distance(rider, spot) for spot in spots) for rider in riders)


def _middle(values: list[int]) -> int:
    """Return the upper median."""
    return sorted(values)[len(values) // 2]


def _median_spot(riders: list[Point], current: Point) -> Point:
    return _middle([x for x, _ in riders]), _middle([y for _, y in riders])


def _improve(
    riders: list[Point],
    pickups: list[Point],
    best_spot: Callable[[list[Point], Point], Point],
    max_iters: int,
) -> list[Point]:
    """Repeat: group the riders by nearest pickup, then move each pickup."""
    for _ in range(max_iters):
        groups: list[list[Point]] = [[] for _ in pickups]
        for rider in riders:
            # min() keeps the first index on a tie, so groups are well defined.
            nearest = min(
                range(len(pickups)), key=lambda i: _distance(rider, pickups[i])
            )
            groups[nearest].append(rider)
        # A pickup without riders stays where it is.
        moved = [
            best_spot(group, spot) if group else spot
            for group, spot in zip(groups, pickups)
        ]
        if moved == pickups:
            break
        pickups = moved
    return pickups


def k_shuttle_pickups(
    points: Sequence[Point], k: int, max_iters: int = 50
) -> list[Point]:
    """Return k pickup locations for the riders at points.

    For k = 1 the total distance is the smallest possible. For larger k the result
    is stable, unless max_iters rounds of improvement were not enough. Raise
    ValueError for bad points, k or max_iters.
    """
    riders = _check_points(points, "points")
    _check_k(k, len(riders))
    _check_int(max_iters, 1, "max_iters")
    return _improve(riders, riders[:k], _median_spot, max_iters)


def better_pickups(
    points: Sequence[Point],
    k: int,
    effort: int = 20,
    max_iters: int = 50,
    seed: int = 0,
) -> list[Point]:
    """Variant 1: Return the best of several results, chosen by total distance.

    The total is never larger than that of k_shuttle_pickups with the same
    max_iters, and it is equal for effort = 0. Equal arguments give equal results.
    Raise ValueError for bad arguments.
    """
    _check_int(effort, 0, "effort")
    best = k_shuttle_pickups(points, k, max_iters)
    best_total = total_distance(points, best)
    riders = _check_points(points, "points")
    different = list(dict.fromkeys(riders))
    pool = different if len(different) >= k else riders
    rng = random.Random(seed)
    for _ in range(effort):  # each one is a random start
        found = _improve(riders, rng.sample(pool, k), _median_spot, max_iters)
        total = total_distance(riders, found)
        if total < best_total:
            best, best_total = found, total
    return best


def pickups_on_a_line(positions: Sequence[int], k: int) -> tuple[int, list[int]]:
    """Variant 2: Return (smallest total distance, k pickup positions in order).

    All riders stand on one street, and every position is an integer.
    """
    for position in positions:
        if isinstance(position, bool) or not isinstance(position, int):
            raise ValueError(f"every position must be an integer, got {position!r}")
    _check_k(k, len(positions))
    xs = sorted(positions)
    n = len(xs)
    prefix = [0]
    for x in xs:
        prefix.append(prefix[-1] + x)

    def group_cost(i: int, j: int) -> int:
        """Cost of serving riders i to j - 1 from the middle one."""
        m = (i + j) // 2
        left = xs[m] * (m - i) - (prefix[m] - prefix[i])
        right = (prefix[j] - prefix[m]) - xs[m] * (j - m)
        return left + right

    # best[j] is the smallest cost of the first j riders with the groups so far.
    best = [0] + [group_cost(0, j) for j in range(1, n + 1)]
    cuts: list[list[int]] = []  # cuts[g][j] is where the last of g + 2 groups starts
    for groups in range(2, k + 1):
        row, cut = [0] * (n + 1), [0] * (n + 1)
        for j in range(groups, n + 1):
            # The first groups - 1 groups need at least one rider each.
            row[j], cut[j] = min(
                (best[i] + group_cost(i, j), i) for i in range(groups - 1, j)
            )
        best = row
        cuts.append(cut)

    pickups, j = [], n
    for cut in reversed(cuts):
        i = cut[j]
        pickups.append(xs[(i + j) // 2])
        j = i
    pickups.append(xs[j // 2])
    return best[n], pickups[::-1]


def pickups_from_allowed(
    points: Sequence[Point],
    k: int,
    allowed: Sequence[Point],
    max_iters: int = 50,
) -> list[Point]:
    """Variant 3: Return k pickup locations that all come from allowed.

    For k = 1 the total distance is the smallest possible over allowed. For larger
    k no pickup can serve its own riders better from another allowed location,
    unless max_iters rounds of improvement were not enough.
    """
    riders = _check_points(points, "points")
    spots = _check_points(allowed, "allowed")
    _check_k(k, len(spots))
    _check_int(max_iters, 1, "max_iters")

    def best_allowed(group: list[Point], current: Point) -> Point:
        # Putting the current spot first keeps it on a tie, so rounds must end.
        return min([current, *spots], key=lambda spot: _cost(group, spot))

    return _improve(riders, spots[:k], best_allowed, max_iters)
