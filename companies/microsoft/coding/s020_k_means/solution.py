"""s020: K-means from scratch, in NumPy and in plain Python.

The NumPy version has no Python loop over points or clusters inside an iteration.
Shapes are written beside each array step: N points, D features, k clusters.
kmeans_plain follows the same rules with the standard library only.
"""
from __future__ import annotations

import math
import random
import sys
from collections.abc import Sequence

import numpy as np


# ---------------------------------------------------------------- validation

def _as_points(X, name: str = "X") -> np.ndarray:
    """Return X as a finite, non-empty 2-D float64 array. The input itself is never changed."""
    points = np.asarray(X, dtype=np.float64)  # integer input would truncate the means
    if points.ndim != 2 or points.shape[0] == 0 or points.shape[1] == 0:
        raise ValueError(f"{name} must be a non-empty 2-D array")
    if not np.isfinite(points).all():
        raise ValueError(f"{name} must not contain NaN or infinity")
    return points


def _as_int(value, name: str, low: int, high: int | None = None) -> int:
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, np.integer)):
        raise ValueError(f"{name} must be an integer")
    if value < low or (high is not None and value > high):
        raise ValueError(f"{name} is out of range")
    return int(value)


def _as_labels(labels, n: int, k: int | None = None) -> np.ndarray:
    """Check labels. A negative label would silently index from the end."""
    lab = np.asarray(labels)
    if lab.shape != (n,) or not np.issubdtype(lab.dtype, np.integer):
        raise ValueError("labels must be N integers")
    if lab.min() < 0 or (k is not None and lab.max() >= k):
        raise ValueError("a label is outside the range 0 to k - 1")
    return lab.astype(np.int64)


def _as_centroids(centroids, d: int) -> np.ndarray:
    c = _as_points(centroids, "centroids")
    if c.shape[1] != d:
        raise ValueError("centroids and X must have the same number of features")
    return c


# ------------------------------------------------------- the two Lloyd steps

def squared_distances(X, centroids) -> np.ndarray:
    """Return an (N, k) array whose entry (i, j) is the squared L2 gap between row i and centroid j."""
    points = _as_points(X)
    c = _as_centroids(centroids, points.shape[1])
    # Distances do not change under a shift. Moving the origin onto the data keeps
    # |x|^2 and |c|^2 small, so the subtraction below loses fewer digits. The median
    # of about a thousand rows is cheap, and a few extreme rows cannot drag it away.
    origin = np.median(points[::1 + points.shape[0] // 1000], axis=0)  # (D,)
    points = points - origin                               # (N, D)
    c = c - origin                                         # (k, D)
    x_sq = (points ** 2).sum(axis=1, keepdims=True)        # (N, 1)
    c_sq = (c ** 2).sum(axis=1)                            # (k,), broadcasts as (1, k)
    out = x_sq - 2.0 * (points @ c.T) + c_sq               # (N, k)
    return np.maximum(out, 0.0, out=out)                   # rounding can give -1e-16


def assign_labels(X, centroids) -> np.ndarray:
    """Return N labels, where each label is the index of the nearest centroid."""
    return squared_distances(X, centroids).argmin(axis=1)  # argmin keeps the lowest index on a tie


def cluster_means(X, labels, k: int) -> tuple[np.ndarray, np.ndarray]:
    """Return the (k, D) means and the k member counts, with a NaN row for a cluster that has no members."""
    points = _as_points(X)
    n, d = points.shape
    k = _as_int(k, "k", 1)
    lab = _as_labels(labels, n, k)
    counts = np.bincount(lab, minlength=k)                 # (k,)
    # Give each (cluster, feature) pair its own bin, then add every value once: O(N * D).
    bins = lab[:, None] * d + np.arange(d)                 # (N, D)
    sums = np.bincount(bins.ravel(), weights=points.ravel(), minlength=k * d).reshape(k, d)
    means = np.full((k, d), np.nan)
    used = counts > 0
    means[used] = sums[used] / counts[used, None]          # (used, D) / (used, 1)
    return means, counts


def update_centroids(X, labels, centroids) -> np.ndarray:
    """Return the new (k, D) centroids after the empty-cluster rule in question.md is applied."""
    points = _as_points(X)
    old = _as_centroids(centroids, points.shape[1])
    n, d = points.shape
    k = old.shape[0]
    lab = _as_labels(labels, n, k)
    new, counts = cluster_means(points, lab, k)
    empty = np.flatnonzero(counts == 0)
    if empty.size:
        new[empty] = old[empty]                            # fallback when no point is left to use
        gap = ((points - new[lab]) ** 2).sum(axis=1)       # (N,), measured to the new means
        # A mean of equal values can be off by a few ulps. Such a gap is noise, not distance.
        noise = d * (n * np.finfo(np.float64).eps * np.abs(points).max()) ** 2
        far = np.argsort(-gap, kind="stable")[:empty.size]  # stable keeps the lowest row on a tie
        far = far[gap[far] > noise]
        new[empty[:far.size]] = points[far]
    return new


def _start_centroids(points: np.ndarray, k: int, init, rng: np.random.Generator) -> np.ndarray:
    if init is None:
        return points[rng.choice(points.shape[0], size=k, replace=False)]
    start = _as_centroids(init, points.shape[1])
    if start.shape[0] != k:
        raise ValueError("init must have k rows")
    return start.copy()


def kmeans(X, k: int, *, max_iter: int = 100, tol: float = 1e-4, seed: int = 0,
           init=None) -> tuple[np.ndarray, np.ndarray]:
    """Return the final (k, D) centroids and the N labels."""
    points = _as_points(X)
    k = _as_int(k, "k", 1, points.shape[0])
    max_iter = _as_int(max_iter, "max_iter", 1)
    if not tol >= 0:                                       # this form also rejects NaN
        raise ValueError("tol must not be negative")
    centroids = _start_centroids(points, k, init, np.random.default_rng(seed))
    labels = assign_labels(points, centroids)
    for _ in range(max_iter):
        new_centroids = update_centroids(points, labels, centroids)
        shift = np.linalg.norm(new_centroids - centroids)
        centroids = new_centroids
        # Assign after the update, so the returned labels match the returned centroids.
        new_labels = assign_labels(points, centroids)
        unchanged = np.array_equal(new_labels, labels)
        labels = new_labels
        if unchanged or shift <= tol:
            break
    return centroids, labels


def inertia(X, centroids, labels) -> float:
    """Return the sum of squared L2 gaps between each row and the centroid that its label names."""
    points = _as_points(X)
    c = _as_centroids(centroids, points.shape[1])
    lab = _as_labels(labels, points.shape[0], c.shape[0])
    return float(((points - c[lab]) ** 2).sum())


# ----------------------------------------------------- variant 1: plain Python

def _plain_rows(rows: Sequence[Sequence[float]], name: str) -> list[list[float]]:
    """Return a private float copy of a non-empty rectangular table of finite numbers."""
    copy: list[list[float]] = []
    for row in rows:
        if not isinstance(row, (list, tuple)):
            raise ValueError(f"{name} must be a table of rows")
        for value in row:
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError(f"{name} must hold finite numbers")
        copy.append([float(value) for value in row])
    if not copy or not copy[0] or any(len(row) != len(copy[0]) for row in copy):
        raise ValueError(f"{name} must be a non-empty table with rows of equal length")
    return copy


def _plain_int(value: int, name: str, low: int, high: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    if value < low or (high is not None and value > high):
        raise ValueError(f"{name} is out of range")
    return value


def _plain_gap(a: list[float], b: list[float]) -> float:
    return sum((x - y) * (x - y) for x, y in zip(a, b))


def _plain_assign(points: list[list[float]], centers: list[list[float]]) -> list[int]:
    labels = []
    for p in points:
        best, best_gap = 0, _plain_gap(p, centers[0])
        for j in range(1, len(centers)):
            gap = _plain_gap(p, centers[j])
            if gap < best_gap:                             # strict, so the lowest index wins a tie
                best, best_gap = j, gap
        labels.append(best)
    return labels


def _plain_mean(values: Sequence[float]) -> float:
    # Equal values give back exactly that value.
    low, high = min(values), max(values)
    return low if low == high else math.fsum(values) / len(values)


def _plain_update(points: list[list[float]], labels: list[int],
                  centers: list[list[float]]) -> list[list[float]]:
    groups: list[list[list[float]]] = [[] for _ in centers]
    for p, label in zip(points, labels):
        groups[label].append(p)
    new = [[_plain_mean(column) for column in zip(*group)] if group else list(old)
           for group, old in zip(groups, centers)]
    empty = [j for j, group in enumerate(groups) if not group]
    if empty:
        gaps = [_plain_gap(p, new[label]) for p, label in zip(points, labels)]
        ranked = sorted(range(len(points)), key=lambda i: (-gaps[i], i))
        # The same noise limit as in update_centroids: a mean can be off by a few ulps.
        biggest = max(abs(x) for p in points for x in p)
        noise = len(points[0]) * (len(points) * sys.float_info.epsilon * biggest) ** 2
        for j, i in zip(empty, ranked):
            if gaps[i] > noise:
                new[j] = list(points[i])
    return new


def kmeans_plain(points: Sequence[Sequence[float]], k: int, *, max_iter: int = 100,
                 tol: float = 1e-4, seed: int = 0,
                 init: Sequence[Sequence[float]] | None = None) -> tuple[list[list[float]], list[int]]:
    """Return the final k centroids as lists of floats, and the N labels as a list of ints."""
    rows = _plain_rows(points, "points")
    k = _plain_int(k, "k", 1, len(rows))
    max_iter = _plain_int(max_iter, "max_iter", 1)
    if not tol >= 0:
        raise ValueError("tol must not be negative")
    if init is None:
        centers = [list(row) for row in random.Random(seed).sample(rows, k)]
    else:
        centers = _plain_rows(init, "init")
        if len(centers) != k or len(centers[0]) != len(rows[0]):
            raise ValueError("init must have k rows with one value per feature")
    labels = _plain_assign(rows, centers)
    for _ in range(max_iter):
        new_centers = _plain_update(rows, labels, centers)
        shift = math.sqrt(sum(_plain_gap(a, b) for a, b in zip(new_centers, centers)))
        centers = new_centers
        new_labels = _plain_assign(rows, centers)
        unchanged = new_labels == labels
        labels = new_labels
        if unchanged or shift <= tol:
            break
    return centers, labels


# ---------------------------------------------------------------- follow-ups

def kmeans_plus_plus_init(X, k: int, seed: int = 0) -> np.ndarray:
    """Return k starting centroids, each one a different row of X."""
    points = _as_points(X)
    n = points.shape[0]
    k = _as_int(k, "k", 1, n)
    rng = np.random.default_rng(seed)
    chosen = np.empty(k, dtype=np.int64)
    chosen[0] = rng.integers(n)
    # nearest[i] is the squared distance from row i to its nearest chosen center.
    # The direct formula gives exactly 0 for a chosen row, so it is never drawn again.
    nearest = ((points - points[chosen[0]]) ** 2).sum(axis=1)
    for j in range(1, k):                                  # each draw depends on the earlier ones
        total = nearest.sum()
        if total > 0:
            chosen[j] = rng.choice(n, p=nearest / total)
        else:                                              # every row equals a chosen center
            chosen[j] = rng.choice(np.setdiff1d(np.arange(n), chosen[:j]))
        gap = ((points - points[chosen[j]]) ** 2).sum(axis=1)
        nearest = np.minimum(nearest, gap)
    return points[chosen]


def kmeans_restarts(X, k: int, n_init: int = 10, *, max_iter: int = 100, tol: float = 1e-4,
                    seed: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """Return the centroids and labels of the run with the smallest inertia among n_init runs."""
    n_init = _as_int(n_init, "n_init", 1)
    rng = np.random.default_rng(seed)
    best: tuple[np.ndarray, np.ndarray] | None = None
    best_value = np.inf
    for run_seed in rng.integers(2 ** 32, size=n_init):
        start = kmeans_plus_plus_init(X, k, int(run_seed))
        centroids, labels = kmeans(X, k, max_iter=max_iter, tol=tol, init=start)
        value = inertia(X, centroids, labels)
        if best is None or value < best_value:             # strict, so the first run wins a tie
            best, best_value = (centroids, labels), value
    assert best is not None
    return best


def mini_batch_kmeans(X, k: int, *, batch_size: int = 256, n_steps: int = 100, seed: int = 0,
                      init=None) -> tuple[np.ndarray, np.ndarray]:
    """Return centroids learned from n_steps random batches, and the N labels for those centroids."""
    points = _as_points(X)
    n = points.shape[0]
    k = _as_int(k, "k", 1, n)
    batch_size = _as_int(batch_size, "batch_size", 1)
    n_steps = _as_int(n_steps, "n_steps", 1)
    rng = np.random.default_rng(seed)
    centroids = _start_centroids(points, k, init, rng)
    seen = np.zeros(k, dtype=np.int64)                     # points each centroid has absorbed so far
    for _ in range(n_steps):
        batch = points[rng.integers(n, size=batch_size)]   # (B, D), drawn with replacement
        means, counts = cluster_means(batch, assign_labels(batch, centroids), k)
        hit = counts > 0
        seen[hit] += counts[hit]
        # Running average: the step size counts / seen shrinks as a centroid absorbs points.
        rate = (counts[hit] / seen[hit])[:, None]          # (hit, 1)
        centroids[hit] += rate * (means[hit] - centroids[hit])
    return centroids, assign_labels(points, centroids)


def soft_assign(X, centroids, temperature: float = 1.0) -> np.ndarray:
    """Return an (N, k) array of membership weights, where each row sums to 1."""
    if not (temperature > 0 and np.isfinite(temperature)):
        raise ValueError("temperature must be positive and finite")
    logits = -squared_distances(X, centroids) / temperature
    logits -= logits.max(axis=1, keepdims=True)            # the largest exponent becomes 0
    weights = np.exp(logits)
    return weights / weights.sum(axis=1, keepdims=True)


def silhouette_score(X, labels) -> float:
    """Return the mean silhouette value over all rows, which lies between -1 and 1."""
    points = _as_points(X)
    n = points.shape[0]
    lab = _as_labels(labels, n)
    names, own = np.unique(lab, return_inverse=True)       # allows gaps in the label values
    if names.size < 2:
        raise ValueError("the silhouette needs at least two clusters")
    dist = np.sqrt(squared_distances(points, points))      # (N, N)
    # Equal rows must be exactly 0 apart, or rounding noise would decide their score.
    row_id = np.unique(points, axis=0, return_inverse=True)[1].reshape(n)
    dist[row_id[:, None] == row_id] = 0.0
    member = np.eye(names.size)[own]                       # (N, C), one 1 in each row
    sizes = member.sum(axis=0)                             # (C,)
    sums = dist @ member                                   # (N, C)
    rows = np.arange(n)
    own_size = sizes[own]                                  # (N,)
    a = sums[rows, own] / np.maximum(own_size - 1, 1)      # leave the row itself out
    others = sums / sizes
    others[rows, own] = np.inf
    b = others.min(axis=1)
    top = np.maximum(a, b)
    score = np.divide(b - a, top, out=np.zeros(n), where=top > 0)
    score[own_size == 1] = 0.0                             # a singleton scores 0 by definition
    return float(score.mean())


if __name__ == "__main__":
    demo = np.array([[0, 0], [0, 2], [10, 0], [10, 2]])
    print(kmeans(demo, 2, init=[[0, 0], [10, 0]]))
