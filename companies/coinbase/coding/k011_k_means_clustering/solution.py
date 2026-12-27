"""k011: K-means from scratch around a distance function that the caller provides.

Base problem: kmeans, built from assign_points and update_centers.
Variant 1: reseed_empty, and empty="farthest" in kmeans.
Variant 2: kmeans_plus_plus.
Variant 3: kmeans_restarts.
Variant 4: mini_batch_step and mini_batch_kmeans.
Variant 5: kmedoids.

Only the Python standard library is used. distance(a, b) takes a point and a center
and returns the plain distance, which is not squared. Coordinates can be int, float or
fractions.Fraction.
"""
from __future__ import annotations

import math
import random
from fractions import Fraction
from typing import Callable, NamedTuple, Optional, Sequence, Union

Number = Union[int, float, Fraction]
Point = Sequence[Number]
Center = tuple[Number, ...]
Distance = Callable[[Point, Point], Number]


class KMeansResult(NamedTuple):
    centers: list[Center]
    labels: list[int]
    cost: Number        # sum of distance(point, its center) squared
    steps: int          # number of (update, reassign) rounds that ran
    converged: bool     # True when the last round changed no label


class KMedoidsResult(NamedTuple):
    medoids: list[int]  # positions in the input, one per cluster
    labels: list[int]
    cost: Number        # sum of distance(point, its medoid), not squared


# ---------------------------------------------------------------- validation

def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _check_int(value: object, low: int, name: str) -> None:
    if not _is_int(value) or value < low:
        raise ValueError(f"{name} must be an integer that is at least {low}")


def _check_rows(rows: Sequence[Point], name: str) -> int:
    """Check a non-empty table of finite numbers and return its dimension."""
    if len(rows) == 0:
        raise ValueError(f"{name} must not be empty")
    dimension = len(rows[0])
    if dimension == 0:
        raise ValueError(f"{name} need at least one coordinate")
    for row in rows:
        if len(row) != dimension:
            raise ValueError(f"all {name} need the same number of coordinates")
        for value in row:
            if isinstance(value, bool) or not isinstance(value, (int, float, Fraction)):
                raise ValueError(f"{name} must hold numbers")
            if isinstance(value, float) and not math.isfinite(value):
                raise ValueError(f"{name} must hold finite numbers")
    return dimension


def _check_pair(points: Sequence[Point], centers: Sequence[Point]) -> None:
    if _check_rows(points, "points") != _check_rows(centers, "centers"):
        raise ValueError("points and centers need the same dimension")


def _check_labels(labels: Sequence[int], n: int, k: int) -> None:
    """Reject bad labels. A label of -1 would silently index the last center."""
    if len(labels) != n:
        raise ValueError("there must be one label per point")
    for label in labels:
        if not _is_int(label) or not 0 <= label < k:
            raise ValueError("each label must be an integer from 0 to k - 1")


def _check_distance(distance: object) -> None:
    if not callable(distance):
        raise ValueError("distance must be a function of two points")


def _check_k(points: Sequence[Point], k: int) -> None:
    _check_rows(points, "points")
    _check_int(k, 1, "k")
    if k > len(points):
        raise ValueError("k must not be larger than the number of points")


# --------------------------------------------------------------- base problem

def _measure(distance: Distance, a: Point, b: Point) -> Number:
    """Call the provided function and reject a result that is not a finite number >= 0."""
    value = distance(a, b)
    # A NaN would lose every comparison, so it would give a wrong label without an error.
    if isinstance(value, bool) or not isinstance(value, (int, float, Fraction)) \
            or not 0 <= value < math.inf:
        raise ValueError("distance must return a finite number that is at least 0")
    return value


def _nearest(point: Point, centers: Sequence[Point], distance: Distance) -> int:
    """Return the index of the nearest center. The strict < keeps the lowest index on a tie."""
    best_index = 0
    best_distance = _measure(distance, point, centers[0])
    for index in range(1, len(centers)):
        gap = _measure(distance, point, centers[index])
        if gap < best_distance:
            best_index, best_distance = index, gap
    return best_index


def assign_points(points: Sequence[Point], centers: Sequence[Point],
                  distance: Distance) -> list[int]:
    """Return the label of the nearest center for each point."""
    _check_distance(distance)
    _check_pair(points, centers)
    return [_nearest(point, centers, distance) for point in points]


def update_centers(points: Sequence[Point], labels: Sequence[int],
                   centers: Sequence[Point]) -> list[Center]:
    """Return the new centers: the mean of each cluster, or the old center if it has no points."""
    _check_pair(points, centers)
    k, dimension = len(centers), len(centers[0])
    _check_labels(labels, len(points), k)

    sums: list[list[Number]] = [[0] * dimension for _ in range(k)]
    counts = [0] * k
    for point, label in zip(points, labels):
        counts[label] += 1
        row = sums[label]
        for axis, value in enumerate(point):
            row[axis] += value

    return [
        tuple(total / counts[j] for total in sums[j]) if counts[j] else tuple(centers[j])
        for j in range(k)
    ]


def clustering_cost(points: Sequence[Point], labels: Sequence[int],
                    centers: Sequence[Point], distance: Distance) -> Number:
    """Return the sum over all points of distance(point, its own center) squared."""
    _check_distance(distance)
    _check_pair(points, centers)
    _check_labels(labels, len(points), len(centers))
    return sum(_measure(distance, p, centers[label]) ** 2 for p, label in zip(points, labels))


def kmeans(points: Sequence[Point], k: int, distance: Distance,
           initial_centers: Optional[Sequence[Point]] = None,
           max_steps: int = 100, seed: int = 0, empty: str = "keep") -> KMeansResult:
    """Return the clustering after no label changes or after max_steps rounds."""
    _check_distance(distance)
    _check_k(points, k)
    _check_int(max_steps, 0, "max_steps")
    if empty not in ("keep", "farthest"):
        raise ValueError('empty must be "keep" or "farthest"')
    if initial_centers is None:
        # Pick k different positions of the input at random.
        initial_centers = random.Random(seed).sample(list(points), k)
    if len(initial_centers) != k:
        raise ValueError("initial_centers must hold exactly k centers")

    centers: list[Center] = [tuple(center) for center in initial_centers]
    labels = assign_points(points, centers, distance)
    steps, converged = 0, False
    while steps < max_steps and not converged:
        centers = update_centers(points, labels, centers)
        if empty == "farthest":
            centers = reseed_empty(points, labels, centers, distance)
        new_labels = assign_points(points, centers, distance)
        steps += 1
        converged = new_labels == labels
        labels = new_labels  # labels always match the current centers
    return KMeansResult(centers, labels, clustering_cost(points, labels, centers, distance),
                        steps, converged)


# --------------------------------------------------- variant 1: empty clusters

def reseed_empty(points: Sequence[Point], labels: Sequence[int], centers: Sequence[Point],
                 distance: Distance) -> list[Center]:
    """Return the centers after each one that no label names has moved to a far point.

    Points are ranked by the distance to their own center, with the largest first and
    the lowest point index first on a tie. The empty centers take them in index order.
    A center stays where it is when its point has distance 0.
    """
    _check_distance(distance)
    _check_pair(points, centers)
    _check_labels(labels, len(points), len(centers))
    new_centers: list[Center] = [tuple(center) for center in centers]
    used = set(labels)
    empty_clusters = [j for j in range(len(centers)) if j not in used]
    if empty_clusters:
        gaps = [_measure(distance, p, new_centers[label]) for p, label in zip(points, labels)]
        ranked = sorted(range(len(points)), key=lambda i: (-gaps[i], i))
        for j, i in zip(empty_clusters, ranked):
            if gaps[i] > 0:  # at distance 0 a move cannot lower the cost
                new_centers[j] = tuple(points[i])
    return new_centers


# ------------------------------------------------------- variant 2: k-means++

def _weighted_index(weights: Sequence[Number], rng: random.Random) -> int:
    """Pick index i with probability weights[i] / sum(weights). The sum must be positive."""
    target = rng.random() * float(sum(weights))
    running = 0.0
    last_positive = 0
    for index, weight in enumerate(weights):
        if weight > 0:
            running += float(weight)
            last_positive = index
            if target < running:
                return index
    return last_positive  # reached only through rounding at the very end


def _spread_centers(points: Sequence[Point], k: int, distance: Distance,
                    rng: random.Random) -> list[Center]:
    first = rng.randrange(len(points))
    chosen = [first]
    # nearest[i] is the squared distance from point i to its closest chosen center.
    nearest = [_measure(distance, p, points[first]) ** 2 for p in points]
    while len(chosen) < k:
        if any(weight > 0 for weight in nearest):
            index = _weighted_index(nearest, rng)
        else:
            # Every point sits on a chosen center, so only repeated values are left.
            used = set(chosen)
            index = rng.choice([i for i in range(len(points)) if i not in used])
        chosen.append(index)
        nearest = [min(old, _measure(distance, p, points[index]) ** 2)
                   for old, p in zip(nearest, points)]
    return [tuple(points[i]) for i in chosen]


def kmeans_plus_plus(points: Sequence[Point], k: int, distance: Distance,
                     seed: int = 0) -> list[Center]:
    """Return k starting centers, each drawn in proportion to its squared distance."""
    _check_distance(distance)
    _check_k(points, k)
    return _spread_centers(points, k, distance, random.Random(seed))


# --------------------------------------------------------- variant 3: restarts

def kmeans_restarts(points: Sequence[Point], k: int, distance: Distance,
                    restarts: int = 10, max_steps: int = 100, seed: int = 0) -> KMeansResult:
    """Return the cheapest of several k-means runs that start from k-means++ centers."""
    _check_distance(distance)
    _check_k(points, k)
    _check_int(restarts, 1, "restarts")
    rng = random.Random(seed)
    best: Optional[KMeansResult] = None
    for _ in range(restarts):
        start = _spread_centers(points, k, distance, rng)
        result = kmeans(points, k, distance, start, max_steps)
        if best is None or result.cost < best.cost:
            best = result
    assert best is not None  # restarts is at least 1
    return best


# ------------------------------------------------------- variant 4: mini-batch

def mini_batch_step(batch: Sequence[Point], centers: Sequence[Point],
                    counts: Sequence[int], distance: Distance) -> tuple[list[Center], list[int]]:
    """Return the centers and counts after one batch.

    All labels are fixed first, using the centers from before the batch. Each point
    then pulls its center by 1 / count, so a center is the running mean of the points
    it has received since its count was 0.
    """
    labels = assign_points(batch, centers, distance)
    if len(counts) != len(centers):
        raise ValueError("there must be one count per center")
    for count in counts:
        _check_int(count, 0, "each count")
    new_centers = [list(center) for center in centers]
    new_counts = list(counts)
    for point, label in zip(batch, labels):
        new_counts[label] += 1
        center = new_centers[label]
        for axis, value in enumerate(point):
            center[axis] += (value - center[axis]) / new_counts[label]
    return [tuple(center) for center in new_centers], new_counts


def mini_batch_kmeans(points: Sequence[Point], k: int, distance: Distance,
                      batch_size: int, steps: int,
                      initial_centers: Optional[Sequence[Point]] = None,
                      seed: int = 0) -> tuple[list[Center], list[int]]:
    """Return centers and labels after a fixed number of random batches."""
    _check_distance(distance)
    _check_k(points, k)
    _check_int(batch_size, 1, "batch_size")
    _check_int(steps, 0, "steps")
    rng = random.Random(seed)
    if initial_centers is None:
        initial_centers = _spread_centers(points, k, distance, rng)
    if len(initial_centers) != k:
        raise ValueError("initial_centers must hold exactly k centers")
    centers: list[Center] = [tuple(center) for center in initial_centers]
    counts = [0] * k
    rows = list(points)
    for _ in range(steps):
        batch = rng.sample(rows, min(batch_size, len(rows)))
        centers, counts = mini_batch_step(batch, centers, counts, distance)
    return centers, assign_points(points, centers, distance)


# -------------------------------------------------------- variant 5: k-medoids

def kmedoids(points: Sequence[Point], k: int, distance: Distance,
             initial_medoids: Optional[Sequence[int]] = None,
             max_steps: int = 100, seed: int = 0) -> KMedoidsResult:
    """Return a clustering in which every center is an input point, given by its position."""
    _check_distance(distance)
    _check_k(points, k)
    _check_int(max_steps, 0, "max_steps")
    n = len(points)
    if initial_medoids is None:
        initial_medoids = random.Random(seed).sample(range(n), k)
    medoids = list(initial_medoids)
    if len(medoids) != k:
        raise ValueError("initial_medoids must hold exactly k positions")
    for position in medoids:
        # A position of -1 would silently select the last point.
        if not _is_int(position) or not 0 <= position < n:
            raise ValueError("each medoid must be a position from 0 to n - 1")
    if len(set(medoids)) != k:
        raise ValueError("initial_medoids must be different positions")

    def label_all() -> list[int]:
        rows = [points[m] for m in medoids]
        return [_nearest(p, rows, distance) for p in points]

    def total(candidate: int, members: list[int]) -> Number:
        return sum(_measure(distance, points[i], points[candidate]) for i in members)

    labels = label_all()
    for _ in range(max_steps):
        members: list[list[int]] = [[] for _ in range(k)]
        for i, label in enumerate(labels):
            members[label].append(i)
        changed = False
        for j in range(k):
            best_total = total(medoids[j], members[j])
            for candidate in members[j]:
                value = total(candidate, members[j])
                if value < best_total:  # strict, so the current medoid survives a tie
                    medoids[j], best_total, changed = candidate, value, True
        if not changed:
            break
        labels = label_all()
    cost = sum(_measure(distance, p, points[medoids[label]]) for p, label in zip(points, labels))
    return KMedoidsResult(medoids, labels, cost)


if __name__ == "__main__":
    square = [(0, 0), (0, 2), (10, 0), (10, 2)]
    print(kmeans(square, 2, math.dist, [(0, 0), (10, 0)]))
    print(kmeans(square, 2, math.dist, [(0, 0), (0, 2)]))
