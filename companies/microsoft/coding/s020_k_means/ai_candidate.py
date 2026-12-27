"""K-means clustering from scratch, with a NumPy version and a plain-Python version.

The NumPy code is vectorized over points and clusters. The module also covers
k-means++ seeding, random restarts, mini-batch updates, soft assignment and the
silhouette score. Shapes use N points, D features and k clusters.
"""
from __future__ import annotations

import math
import random
import sys
from collections.abc import Sequence

import numpy as np


# --------------------------------------------------------------------------
# Input checks
# --------------------------------------------------------------------------

def _check_matrix(values, name: str) -> np.ndarray:
    """Return values as a finite, non-empty 2-D float64 array."""
    arr = np.asarray(values, dtype=np.float64)
    if arr.ndim != 2 or 0 in arr.shape:
        raise ValueError(f"{name} must be a non-empty 2-D array")
    if not np.isfinite(arr).all():
        raise ValueError(f"{name} must contain only finite values")
    return arr


def _check_centroids(centroids, d: int) -> np.ndarray:
    arr = _check_matrix(centroids, "centroids")
    if arr.shape[1] != d:
        raise ValueError(f"centroids must have {d} features")
    return arr


def _check_int(value, name: str, low: int, high: int | None = None) -> int:
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, np.integer)):
        raise ValueError(f"{name} must be an integer")
    if value < low or (high is not None and value > high):
        raise ValueError(f"{name}={value} is out of range")
    return int(value)


def _check_labels(labels, n: int, k: int | None = None) -> np.ndarray:
    arr = np.asarray(labels)
    if arr.shape != (n,) or not np.issubdtype(arr.dtype, np.integer):
        raise ValueError("labels must be a 1-D array of N integers")
    if arr.min() < 0 or (k is not None and arr.max() >= k):
        raise ValueError("labels must lie in the range 0 to k - 1")
    return arr.astype(np.int64)


def _check_tol(tol: float) -> None:
    if not tol >= 0:
        raise ValueError("tol must be a non-negative number")


# --------------------------------------------------------------------------
# Core steps
# --------------------------------------------------------------------------

def squared_distances(X, centroids) -> np.ndarray:
    """Return the (N, k) matrix of squared Euclidean distances.

    Uses |x - c|^2 = |x|^2 - 2 x.c + |c|^2, so no (N, k, D) array is built.
    The data is centered first to keep the expansion accurate.
    """
    points = _check_matrix(X, "X")
    centers = _check_centroids(centroids, points.shape[1])
    stride = 1 + points.shape[0] // 1000
    origin = np.median(points[::stride], axis=0)
    points = points - origin
    centers = centers - origin
    point_norms = np.einsum("ij,ij->i", points, points)[:, None]  # (N, 1)
    center_norms = np.einsum("ij,ij->i", centers, centers)        # (k,)
    dist = point_norms - 2.0 * (points @ centers.T) + center_norms
    return np.maximum(dist, 0.0, out=dist)


def assign_labels(X, centroids) -> np.ndarray:
    """Return the index of the nearest centroid for every row, lowest index first on ties."""
    return np.argmin(squared_distances(X, centroids), axis=1)


def cluster_means(X, labels, k: int) -> tuple[np.ndarray, np.ndarray]:
    """Return the (k, D) cluster means and the k cluster sizes. Empty clusters get NaN means."""
    points = _check_matrix(X, "X")
    n, d = points.shape
    k = _check_int(k, "k", 1)
    lab = _check_labels(labels, n, k)
    counts = np.bincount(lab, minlength=k)
    flat = (lab[:, None] * d + np.arange(d)).ravel()
    sums = np.bincount(flat, weights=points.ravel(), minlength=k * d).reshape(k, d)
    means = np.full((k, d), np.nan)
    filled = counts > 0
    means[filled] = sums[filled] / counts[filled, None]
    return means, counts


def update_centroids(X, labels, centroids) -> np.ndarray:
    """Move each centroid to the mean of its points and re-seed empty clusters.

    Empty clusters, in index order, take the points that are farthest from their
    centroid. An empty cluster stays in place when no such point is left.
    """
    points = _check_matrix(X, "X")
    n, d = points.shape
    current = _check_centroids(centroids, d)
    k = current.shape[0]
    lab = _check_labels(labels, n, k)
    updated, counts = cluster_means(points, lab, k)
    empty = np.flatnonzero(counts == 0)
    if empty.size:
        updated[empty] = current[empty]
        dist = ((points - current[lab]) ** 2).sum(axis=1)
        # Distances at the level of float64 rounding are treated as zero.
        eps = np.finfo(np.float64).eps
        threshold = d * (n * eps * np.abs(points).max()) ** 2
        order = np.argsort(-dist, kind="stable")[:empty.size]
        order = order[dist[order] > threshold]
        updated[empty[:order.size]] = points[order]
    return updated


def _initial_centroids(points: np.ndarray, k: int, init, rng: np.random.Generator) -> np.ndarray:
    """Return the (k, D) start: the given init, or k distinct random rows."""
    if init is not None:
        start = _check_centroids(init, points.shape[1])
        if start.shape[0] != k:
            raise ValueError("init must have k rows")
        return start
    rows = rng.choice(points.shape[0], size=k, replace=False)
    return points[rows]


def kmeans(X, k: int, *, max_iter: int = 100, tol: float = 1e-4, seed: int = 0,
           init=None) -> tuple[np.ndarray, np.ndarray]:
    """Run Lloyd's algorithm and return the (k, D) centroids and the N labels."""
    points = _check_matrix(X, "X")
    k = _check_int(k, "k", 1, points.shape[0])
    max_iter = _check_int(max_iter, "max_iter", 1)
    _check_tol(tol)
    centroids = _initial_centroids(points, k, init, np.random.default_rng(seed))
    labels = assign_labels(points, centroids)
    for _ in range(max_iter):
        previous_centroids, previous_labels = centroids, labels
        centroids = update_centroids(points, labels, centroids)
        labels = assign_labels(points, centroids)
        shift = np.linalg.norm(centroids - previous_centroids)
        if shift <= tol or np.array_equal(labels, previous_labels):
            break
    return centroids, labels


def inertia(X, centroids, labels) -> float:
    """Return the within-cluster sum of squared distances."""
    points = _check_matrix(X, "X")
    centers = _check_centroids(centroids, points.shape[1])
    lab = _check_labels(labels, points.shape[0], centers.shape[0])
    return float(((points - centers[lab]) ** 2).sum())


# --------------------------------------------------------------------------
# Plain Python
# --------------------------------------------------------------------------

def _table(rows: Sequence[Sequence[float]], name: str) -> list[list[float]]:
    """Return a float copy of a non-empty rectangular table of finite numbers."""
    table: list[list[float]] = []
    for row in rows:
        if not isinstance(row, (list, tuple)):
            raise ValueError(f"{name} must be a list of rows")
        for value in row:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{name} must contain only numbers")
            if not math.isfinite(value):
                raise ValueError(f"{name} must contain only finite values")
        table.append([float(value) for value in row])
    if not table or not table[0] or any(len(row) != len(table[0]) for row in table):
        raise ValueError(f"{name} must be non-empty with rows of equal length")
    return table


def _sq_dist(a: Sequence[float], b: Sequence[float]) -> float:
    return sum((x - y) * (x - y) for x, y in zip(a, b))


def _nearest(point: list[float], centers: list[list[float]]) -> int:
    dists = [_sq_dist(point, center) for center in centers]
    return dists.index(min(dists))


def _mean(column: Sequence[float]) -> float:
    low, high = min(column), max(column)
    return low if low == high else math.fsum(column) / len(column)


def _update_plain(rows: list[list[float]], labels: list[int],
                  centers: list[list[float]]) -> list[list[float]]:
    members: list[list[list[float]]] = [[] for _ in centers]
    for row, label in zip(rows, labels):
        members[label].append(row)
    updated = [[_mean(column) for column in zip(*group)] if group else list(center)
               for group, center in zip(members, centers)]
    empty = [j for j, group in enumerate(members) if not group]
    if empty:
        dist = [_sq_dist(row, updated[label]) for row, label in zip(rows, labels)]
        largest = max(abs(value) for row in rows for value in row)
        threshold = len(rows[0]) * (len(rows) * sys.float_info.epsilon * largest) ** 2
        order = sorted(range(len(rows)), key=lambda i: (-dist[i], i))
        for j, i in zip(empty, order):
            if dist[i] > threshold:
                updated[j] = list(rows[i])
    return updated


def kmeans_plain(points: Sequence[Sequence[float]], k: int, *, max_iter: int = 100,
                 tol: float = 1e-4, seed: int = 0,
                 init: Sequence[Sequence[float]] | None = None) -> tuple[list[list[float]], list[int]]:
    """Run Lloyd's algorithm with the standard library only."""
    rows = _table(points, "points")
    k = _check_int(k, "k", 1, len(rows))
    max_iter = _check_int(max_iter, "max_iter", 1)
    _check_tol(tol)
    if init is None:
        centers = [list(row) for row in random.Random(seed).sample(rows, k)]
    else:
        centers = _table(init, "init")
        if len(centers) != k or len(centers[0]) != len(rows[0]):
            raise ValueError("init must have k rows with one value per feature")
    labels = [_nearest(row, centers) for row in rows]
    for _ in range(max_iter):
        previous_centers, previous_labels = centers, labels
        centers = _update_plain(rows, labels, centers)
        labels = [_nearest(row, centers) for row in rows]
        shift = math.sqrt(sum(_sq_dist(a, b) for a, b in zip(centers, previous_centers)))
        if shift <= tol or labels == previous_labels:
            break
    return centers, labels


# --------------------------------------------------------------------------
# Follow-ups
# --------------------------------------------------------------------------

def kmeans_plus_plus_init(X, k: int, seed: int = 0) -> np.ndarray:
    """Pick k rows of X as starting centroids with D^2 sampling."""
    points = _check_matrix(X, "X")
    n = points.shape[0]
    k = _check_int(k, "k", 1, n)
    rng = np.random.default_rng(seed)
    chosen = [int(rng.integers(n))]
    closest = ((points - points[chosen[0]]) ** 2).sum(axis=1)
    while len(chosen) < k:
        total = closest.sum()
        if total > 0:
            row = int(rng.choice(n, p=closest / total))
        else:
            row = int(rng.choice(np.setdiff1d(np.arange(n), chosen)))
        chosen.append(row)
        closest = np.minimum(closest, ((points - points[row]) ** 2).sum(axis=1))
    return points[chosen]


def kmeans_restarts(X, k: int, n_init: int = 10, *, max_iter: int = 100, tol: float = 1e-4,
                    seed: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """Run k-means from n_init k-means++ starts and return the run with the lowest inertia."""
    n_init = _check_int(n_init, "n_init", 1)
    run_seeds = np.random.default_rng(seed).integers(2 ** 32, size=n_init)
    best_centroids, best_labels, best_inertia = None, None, math.inf
    for run_seed in run_seeds:
        start = kmeans_plus_plus_init(X, k, seed=int(run_seed))
        centroids, labels = kmeans(X, k, max_iter=max_iter, init=start)
        value = inertia(X, centroids, labels)
        if best_centroids is None or value < best_inertia:
            best_centroids, best_labels, best_inertia = centroids, labels, value
    return best_centroids, best_labels


def mini_batch_kmeans(X, k: int, *, batch_size: int = 256, n_steps: int = 100, seed: int = 0,
                      init=None) -> tuple[np.ndarray, np.ndarray]:
    """Learn centroids from random batches with a per-centroid running average."""
    points = _check_matrix(X, "X")
    n = points.shape[0]
    k = _check_int(k, "k", 1, n)
    batch_size = _check_int(batch_size, "batch_size", 1)
    n_steps = _check_int(n_steps, "n_steps", 1)
    rng = np.random.default_rng(seed)
    centroids = _initial_centroids(points, k, init, rng)
    absorbed = np.zeros(k, dtype=np.int64)
    for _ in range(n_steps):
        batch = points[rng.integers(n, size=batch_size)]
        means, counts = cluster_means(batch, assign_labels(batch, centroids), k)
        active = counts > 0
        absorbed[active] += counts[active]
        step = (counts[active] / absorbed[active])[:, None]
        centroids[active] += step * (means[active] - centroids[active])
    return centroids, assign_labels(points, centroids)


def soft_assign(X, centroids, temperature: float = 1.0) -> np.ndarray:
    """Return (N, k) softmax weights over negative squared distances."""
    if not (temperature > 0 and math.isfinite(temperature)):
        raise ValueError("temperature must be positive and finite")
    logits = -squared_distances(X, centroids) / temperature
    logits -= logits.max(axis=1, keepdims=True)
    weights = np.exp(logits)
    return weights / weights.sum(axis=1, keepdims=True)


def silhouette_score(X, labels) -> float:
    """Return the mean silhouette coefficient over all rows, using Euclidean distance."""
    points = _check_matrix(X, "X")
    n = points.shape[0]
    lab = _check_labels(labels, n)
    names, own = np.unique(lab, return_inverse=True)
    if names.size < 2:
        raise ValueError("silhouette_score needs at least two clusters")
    dist = np.sqrt(squared_distances(points, points))
    # Identical rows are exactly zero apart, whatever the rounding above gives.
    row_id = np.unique(points, axis=0, return_inverse=True)[1].reshape(n)
    dist[row_id[:, None] == row_id] = 0.0
    one_hot = np.eye(names.size)[own]
    sizes = one_hot.sum(axis=0)
    sums = dist @ one_hot
    rows = np.arange(n)
    own_size = sizes[own]
    within = sums[rows, own] / np.maximum(own_size - 1, 1)
    between = sums / sizes
    between[rows, own] = np.inf
    nearest_other = between.min(axis=1)
    scale = np.maximum(within, nearest_other)
    score = np.divide(nearest_other - within, scale, out=np.zeros(n), where=scale > 0)
    score[own_size == 1] = 0.0
    return float(score.mean())


if __name__ == "__main__":
    data = np.array([[0, 0], [0, 2], [10, 0], [10, 2]])
    print(kmeans(data, 2, init=[[0, 0], [10, 0]]))
