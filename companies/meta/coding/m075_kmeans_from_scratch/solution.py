"""m075: k-means clustering from scratch, with the standard library only."""

from __future__ import annotations

import math
import random
from bisect import bisect_right
from itertools import accumulate
from typing import NamedTuple, Optional, Sequence

Point = tuple[float, ...]
Vector = Sequence[float]

# Larger coordinates are rejected so that squared distances stay finite.
MAX_COORDINATE = 1e150


class KMeansResult(NamedTuple):
    """The outcome of one clustering.

    centers:    k points, each a tuple of floats.
    labels:     labels[i] is the index of the center nearest to point i.
    cost:       the sum of squared distances from each point to its center.
    iterations: how many times the centers were recomputed.
    converged:  True when the last recomputation met the tolerance rule.
    """

    centers: list[Point]
    labels: list[int]
    cost: float
    iterations: int
    converged: bool


def _checked_int(value: int, name: str, low: int) -> int:
    """Return value, or raise ValueError unless it is an int of at least low."""
    if isinstance(value, bool) or not isinstance(value, int) or value < low:
        raise ValueError(f"{name} must be an integer of at least {low}: {value!r}")
    return value


def _checked_points(rows: Sequence[Vector], name: str) -> list[Point]:
    """Return a private float copy of rows, or raise ValueError."""
    copied: list[Point] = []
    for row in rows:
        for value in row:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{name} must hold real numbers: {value!r}")
            # This form also rejects NaN, because every NaN comparison is False.
            if not abs(value) <= MAX_COORDINATE:
                raise ValueError(f"{name} has a value out of range: {value!r}")
        copied.append(tuple(float(value) for value in row))
    if not copied:
        raise ValueError(f"{name} must not be empty")
    width = len(copied[0])
    if width == 0 or any(len(row) != width for row in copied):
        raise ValueError(f"{name} must share one dimension of at least 1")
    return copied


def _checked_pair(
    points: Sequence[Vector], centers: Sequence[Vector]
) -> tuple[list[Point], list[Point]]:
    """Validate points and centers together."""
    pts = _checked_points(points, "points")
    ctrs = _checked_points(centers, "centers")
    if len(pts[0]) != len(ctrs[0]):
        raise ValueError("points and centers must have the same dimension")
    return pts, ctrs


def _checked_labels(labels: Sequence[int], n: int, k: int) -> list[int]:
    """Return a copy of labels, or raise ValueError on a bad length or value."""
    copied = list(labels)
    if len(copied) != n:
        raise ValueError("there must be exactly one label for each point")
    for label in copied:
        # A negative label would silently index from the end of a list.
        if _checked_int(label, "label", 0) >= k:
            raise ValueError(f"label {label} is outside [0, {k})")
    return copied


def _squared_distance(a: Point, b: Point) -> float:
    return sum((x - y) * (x - y) for x, y in zip(a, b))


def _mean(values: Sequence[float]) -> float:
    """Average the values. Equal values give exactly that value back."""
    if min(values) == max(values):
        return values[0]
    return math.fsum(values) / len(values)


def _assign(points: list[Point], centers: list[Point]) -> list[int]:
    # min keeps the first minimum, so a tie goes to the lowest center index.
    return [
        min(range(len(centers)), key=lambda j: _squared_distance(point, centers[j]))
        for point in points
    ]


def _cost(points: list[Point], centers: list[Point], labels: list[int]) -> float:
    return math.fsum(
        _squared_distance(point, centers[label])
        for point, label in zip(points, labels)
    )


def _update(
    points: list[Point], labels: list[int], centers: list[Point]
) -> list[Point]:
    k = len(centers)
    labels = list(labels)  # The repair below edits this private copy.
    sizes = [0] * k
    for label in labels:
        sizes[label] += 1

    empty = [j for j in range(k) if sizes[j] == 0]
    if empty:
        distance = [
            _squared_distance(point, centers[label])
            for point, label in zip(points, labels)
        ]
        # Farthest point first, and the lowest index first on a tie.
        donors = iter(sorted(range(len(points)), key=lambda i: (-distance[i], i)))
        for j in empty:
            for i in donors:
                # Taking the only member would just create another empty cluster.
                if distance[i] > 0 and sizes[labels[i]] >= 2:
                    sizes[labels[i]] -= 1
                    labels[i] = j
                    sizes[j] = 1
                    break

    groups: list[list[Point]] = [[] for _ in range(k)]
    for point, label in zip(points, labels):
        groups[label].append(point)
    return [
        tuple(_mean(column) for column in zip(*group)) if group else centers[j]
        for j, group in enumerate(groups)
    ]


def assign_points(points: Sequence[Vector], centers: Sequence[Vector]) -> list[int]:
    """Return, for each point, the index of its nearest center.

    Distance is Euclidean, and a tie goes to the lowest center index.
    Raise ValueError on empty, ragged, non-numeric or mismatched input.
    """
    pts, ctrs = _checked_pair(points, centers)
    return _assign(pts, ctrs)


def update_centers(
    points: Sequence[Vector], labels: Sequence[int], centers: Sequence[Vector]
) -> list[Point]:
    """Return the new centers for the given labels and current centers.

    A center with points becomes their mean. question.md gives the rule for a
    center with no points. The inputs stay unchanged. Raise ValueError on
    invalid points or centers, or when a label is outside [0, len(centers)).
    """
    pts, ctrs = _checked_pair(points, centers)
    return _update(pts, _checked_labels(labels, len(pts), len(ctrs)), ctrs)


def clustering_cost(
    points: Sequence[Vector], centers: Sequence[Vector], labels: Sequence[int]
) -> float:
    """Return the sum of squared distances from each point to its labeled center.

    Raise ValueError on the same invalid inputs as update_centers.
    """
    pts, ctrs = _checked_pair(points, centers)
    return _cost(pts, ctrs, _checked_labels(labels, len(pts), len(ctrs)))


def _run(
    points: list[Point], centers: list[Point], max_iterations: int, tolerance: float
) -> KMeansResult:
    converged = False
    iterations = 0
    while iterations < max_iterations and not converged:
        moved = _update(points, _assign(points, centers), centers)
        largest_move = max(math.dist(old, new) for old, new in zip(centers, moved))
        centers = moved
        iterations += 1
        converged = largest_move <= tolerance
    # Label again so that the labels and the cost match the returned centers.
    labels = _assign(points, centers)
    return KMeansResult(
        centers, labels, _cost(points, centers, labels), iterations, converged
    )


def _check_stopping(max_iterations: int, tolerance: float) -> None:
    _checked_int(max_iterations, "max_iterations", 1)
    if isinstance(tolerance, bool) or not isinstance(tolerance, (int, float)):
        raise ValueError(f"tolerance must be a number: {tolerance!r}")
    if not 0 <= tolerance < math.inf:
        raise ValueError(f"tolerance must be finite and not negative: {tolerance!r}")


def kmeans_from_centers(
    points: Sequence[Vector],
    centers: Sequence[Vector],
    max_iterations: int = 100,
    tolerance: float = 0.0,
) -> KMeansResult:
    """Cluster the points, starting from the given centers.

    Stop once no center moves farther than tolerance, or after max_iterations
    recomputations. Raise ValueError on invalid input, or when there are more
    centers than points.
    """
    pts, ctrs = _checked_pair(points, centers)
    if len(ctrs) > len(pts):
        raise ValueError("there cannot be more centers than points")
    _check_stopping(max_iterations, tolerance)
    return _run(pts, ctrs, max_iterations, tolerance)


def _uniform_start(points: list[Point], k: int, rng: random.Random) -> list[Point]:
    return [points[i] for i in rng.sample(range(len(points)), k)]


def _spread_start(points: list[Point], k: int, rng: random.Random) -> list[Point]:
    chosen = [rng.randrange(len(points))]
    # nearest[i] is the squared distance from point i to its closest chosen center.
    nearest = [_squared_distance(point, points[chosen[0]]) for point in points]
    while len(chosen) < k:
        cumulative = list(accumulate(nearest))
        if cumulative[-1] > 0:
            ticket = rng.random() * cumulative[-1]
            # bisect_right skips points of weight zero, which are already covered.
            index = bisect_right(cumulative, ticket)
            if index == len(points):  # The product rounded up to the total.
                index = max(i for i, weight in enumerate(nearest) if weight > 0)
        else:
            # Every point coincides with a chosen center, so take any unused index.
            used = set(chosen)
            index = rng.choice([i for i in range(len(points)) if i not in used])
        chosen.append(index)
        nearest = [
            min(old, _squared_distance(point, points[index]))
            for old, point in zip(nearest, points)
        ]
    return [points[i] for i in chosen]


_STARTS = {"uniform": _uniform_start, "spread": _spread_start}


def choose_centers(
    points: Sequence[Vector], k: int, seed: int = 0, method: str = "uniform"
) -> list[Point]:
    """Return k starting centers, taken from k different positions in points.

    The methods "uniform" and "spread" are defined in question.md. The same
    arguments return the same centers. Raise ValueError on invalid points, on an
    unknown method, on a seed that is not an int, or unless 1 <= k <= len(points).
    """
    pts, start = _checked_start(points, k, seed, method)
    return start(pts, k, random.Random(seed))


def _checked_start(points: Sequence[Vector], k: int, seed: int, method: str):
    pts = _checked_points(points, "points")
    if _checked_int(k, "k", 1) > len(pts):
        raise ValueError("k cannot be larger than the number of points")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError(f"seed must be an integer: {seed!r}")
    start = _STARTS.get(method) if isinstance(method, str) else None
    if start is None:
        raise ValueError(f"unknown method: {method!r}")
    return pts, start


def kmeans(
    points: Sequence[Vector],
    k: int,
    seed: int = 0,
    method: str = "uniform",
    restarts: int = 1,
    max_iterations: int = 100,
    tolerance: float = 0.0,
) -> KMeansResult:
    """Cluster the points into k groups and return the cheapest run.

    Make restarts independent runs, each from its own starting centers, and
    return the one with the lowest cost. The earliest run wins a tie. The first
    run starts from choose_centers(points, k, seed, method). The same arguments
    return the same result. Raise ValueError on invalid input.
    """
    pts, start = _checked_start(points, k, seed, method)
    _checked_int(restarts, "restarts", 1)
    _check_stopping(max_iterations, tolerance)
    rng = random.Random(seed)
    best: Optional[KMeansResult] = None
    for _ in range(restarts):
        result = _run(pts, start(pts, k, rng), max_iterations, tolerance)
        if best is None or result.cost < best.cost:
            best = result
    assert best is not None  # restarts is at least 1.
    return best
