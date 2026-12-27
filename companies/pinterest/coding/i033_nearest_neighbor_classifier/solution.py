"""Label new points from labeled examples, in plain Python (question i033)."""

import heapq
import math
from collections import Counter
from collections.abc import Hashable, Sequence

Point = Sequence[float]
_METRICS = ("euclidean", "manhattan", "cosine")


# ---------- private helpers ----------

def _check_k(k: int, largest: int | None = None) -> None:
    """Raise ValueError unless k is an int from 1 to largest."""
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError("k must be an integer of at least 1")
    if largest is not None and k > largest:
        raise ValueError(f"k must be at most {largest}")


def _check_points(points: Sequence[Point], width: int) -> None:
    """Raise ValueError unless each point has `width` finite coordinates."""
    for point in points:
        if len(point) != width:
            raise ValueError("all points must have the same number of features")
        if not all(math.isfinite(value) for value in point):
            raise ValueError("coordinates must be finite")


def _check_training(points: Sequence[Point], answers: Sequence) -> int:
    """Validate the training data and return the number of features."""
    if len(points) == 0:
        raise ValueError("training data must not be empty")
    if len(points) != len(answers):
        raise ValueError("each training point needs exactly one label or target")
    width = len(points[0])
    if width == 0:
        raise ValueError("points need at least one feature")
    _check_points(points, width)
    return width


def _rank_value(a: Point, b: Point, metric: str) -> float:
    """Return a number that orders pairs of points as the metric does."""
    if metric == "euclidean":
        # The square root never changes the order, so it is left out here.
        return sum((x - y) * (x - y) for x, y in zip(a, b))
    if metric == "manhattan":
        return sum(abs(x - y) for x, y in zip(a, b))
    norm_a, norm_b = math.hypot(*a), math.hypot(*b)
    if norm_a == 0 or norm_b == 0:
        raise ValueError("cosine distance is undefined for a zero vector")
    cosine = sum((x / norm_a) * (y / norm_b) for x, y in zip(a, b))
    # Rounding makes parallel vectors tie at zero despite float error.
    return round(1.0 - cosine, 12)


def _nearest(
    points: Sequence[Point], query: Point, k: int, metric: str, skip: int = -1
) -> list[tuple[float, int]]:
    """Return the k smallest (rank value, index) pairs, nearest first."""
    pairs = (
        (_rank_value(point, query, metric), index)
        for index, point in enumerate(points)
        if index != skip
    )
    # Tuples compare by distance and then by index, which is the tie rule.
    return heapq.nsmallest(k, pairs)


def _vote(labels_nearest_first: Sequence[Hashable]) -> Hashable:
    """Return the most common label. A tie goes to the nearest tied label."""
    counts = Counter(labels_nearest_first)
    best = max(counts.values())
    return next(lab for lab in labels_nearest_first if counts[lab] == best)


def _prepare(
    points: Sequence[Point], answers: Sequence, queries: Sequence[Point],
    k: int, metric: str,
) -> None:
    """Run every input check that the prediction functions share."""
    width = _check_training(points, answers)
    _check_k(k, len(points))
    if metric not in _METRICS:
        raise ValueError(f"metric must be one of {_METRICS}")
    _check_points(queries, width)


# ---------- base problem ----------

def knn_predict(
    train_points: Sequence[Point],
    train_labels: Sequence[Hashable],
    queries: Sequence[Point],
    k: int,
    metric: str = "euclidean",
) -> list[Hashable]:
    """Return one label per query, in query order.

    The label is the most common one among the k training points nearest to
    the query. Equal distances rank by smaller training index. A tied vote
    goes to the tied label that owns the nearest of the k points. `metric` is
    "euclidean", "manhattan" or "cosine". Invalid input raises ValueError.
    """
    _prepare(train_points, train_labels, queries, k, metric)
    return [
        _vote([train_labels[i] for _, i in _nearest(train_points, q, k, metric)])
        for q in queries
    ]


# ---------- variants ----------

class KNNClassifier:
    """A classifier with fit and predict, under the rules of knn_predict."""

    def __init__(self, k: int, metric: str = "euclidean") -> None:
        """Store the settings. Raise ValueError when one is invalid."""
        _check_k(k)
        if metric not in _METRICS:
            raise ValueError(f"metric must be one of {_METRICS}")
        self.k = k
        self.metric = metric
        self._points: list[tuple[float, ...]] | None = None
        self._labels: list[Hashable] = []

    def fit(
        self, points: Sequence[Point], labels: Sequence[Hashable]
    ) -> "KNNClassifier":
        """Replace the training data with a copy of the input. Return self.

        Raise ValueError on invalid data or when k exceeds its size.
        """
        _check_training(points, labels)
        _check_k(self.k, len(points))
        self._points = [tuple(point) for point in points]
        self._labels = list(labels)
        return self

    def predict(self, queries: Sequence[Point]) -> list[Hashable]:
        """Return one label per query. Raise RuntimeError before fit."""
        if self._points is None:
            raise RuntimeError("call fit before predict")
        return knn_predict(
            self._points, self._labels, queries, self.k, self.metric
        )


def knn_predict_weighted(
    train_points: Sequence[Point],
    train_labels: Sequence[Hashable],
    queries: Sequence[Point],
    k: int,
    metric: str = "euclidean",
) -> list[Hashable]:
    """Return one label per query, where each neighbor votes 1 / distance.

    When some of the k neighbors are at distance zero, only those vote, with
    equal weight. Other rules and errors are those of knn_predict.
    """
    _prepare(train_points, train_labels, queries, k, metric)
    results = []
    for query in queries:
        nearest = _nearest(train_points, query, k, metric)
        exact = [train_labels[i] for value, i in nearest if value == 0]
        if exact:
            results.append(_vote(exact))
            continue
        weights: dict[Hashable, list[float]] = {}  # keys are nearest first
        for value, i in nearest:
            distance = math.sqrt(value) if metric == "euclidean" else value
            weights.setdefault(train_labels[i], []).append(1.0 / distance)
        # max keeps the first of equal totals, which is the nearest label.
        results.append(max(weights, key=lambda lab: math.fsum(weights[lab])))
    return results


def knn_class_shares(
    train_points: Sequence[Point],
    train_labels: Sequence[Hashable],
    queries: Sequence[Point],
    k: int,
    metric: str = "euclidean",
) -> list[dict[Hashable, float]]:
    """Return, per query, the fraction of the k neighbors with each label.

    Every training label is a key, and its value may be 0.0. The rules for
    choosing neighbors and the errors are those of knn_predict.
    """
    _prepare(train_points, train_labels, queries, k, metric)
    results = []
    for query in queries:
        counts = Counter(
            train_labels[i] for _, i in _nearest(train_points, query, k, metric)
        )
        results.append({lab: counts[lab] / k for lab in train_labels})
    return results


def knn_regress(
    train_points: Sequence[Point],
    train_targets: Sequence[float],
    queries: Sequence[Point],
    k: int,
    metric: str = "euclidean",
) -> list[float]:
    """Return, per query, the mean target of the k nearest training points.

    Targets must be finite numbers. The rules for choosing neighbors and the
    errors are those of knn_predict.
    """
    _prepare(train_points, train_targets, queries, k, metric)
    if not all(math.isfinite(target) for target in train_targets):
        raise ValueError("targets must be finite")
    return [
        math.fsum(
            train_targets[i] for _, i in _nearest(train_points, q, k, metric)
        ) / k
        for q in queries
    ]


def standardize(
    train_points: Sequence[Point], queries: Sequence[Point]
) -> tuple[list[tuple[float, ...]], list[tuple[float, ...]]]:
    """Return rescaled copies of (train_points, queries).

    Each feature has its training mean subtracted and is divided by its
    training population standard deviation. A feature that is constant in
    training is only shifted. Invalid points raise ValueError.
    """
    width = _check_training(train_points, train_points)
    _check_points(queries, width)
    n = len(train_points)
    shifts, scales = [], []
    for column in zip(*train_points):
        if min(column) == max(column):  # avoid a zero or rounding-noise scale
            shifts.append(column[0])
            scales.append(1.0)
            continue
        mean = math.fsum(column) / n
        shifts.append(mean)
        # math.dist scales its terms, so tiny or huge spreads stay correct.
        scales.append(math.dist(column, [mean] * n) / math.sqrt(n))

    def rescale(points: Sequence[Point]) -> list[tuple[float, ...]]:
        return [
            tuple((v - m) / s for v, m, s in zip(point, shifts, scales))
            for point in points
        ]

    return rescale(train_points), rescale(queries)


def choose_k(
    points: Sequence[Point],
    labels: Sequence[Hashable],
    candidates: Sequence[int],
    metric: str = "euclidean",
) -> int:
    """Return the candidate k that labels the most points correctly.

    Each point is labeled from all the other points under the rules of
    knn_predict. Equal scores go to the smallest k. Raise ValueError when
    there are no candidates or one is not an int from 1 to len(points) - 1.
    """
    _prepare(points, labels, [], 1, metric)
    if len(candidates) == 0:
        raise ValueError("candidates must not be empty")
    for k in candidates:
        _check_k(k, len(points) - 1)
    ordered = sorted(set(candidates))
    correct = dict.fromkeys(ordered, 0)
    for index, point in enumerate(points):
        # One ranked list serves every candidate, because each uses a prefix.
        nearest = _nearest(points, point, ordered[-1], metric, skip=index)
        near_labels = [labels[i] for _, i in nearest]
        for k in ordered:
            correct[k] += _vote(near_labels[:k]) == labels[index]
    return max(ordered, key=lambda k: correct[k])  # first maximum: smallest k
