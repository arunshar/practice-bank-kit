"""Vectorized K-means in NumPy.

The module provides the two K-means steps (assign_labels and update_centroids), the full
algorithm with a random start, a version that takes a given start and a movement threshold,
a second implementation built on einsum, and k-means++ seeding.

Shapes: X is (n, d), centroids is (k, d), labels is (n,).
"""
from __future__ import annotations

import operator
from typing import Callable

import numpy as np

DistanceFn = Callable[[np.ndarray, np.ndarray], np.ndarray]
TotalsFn = Callable[[np.ndarray, np.ndarray, int], "tuple[np.ndarray, np.ndarray]"]


# ---------- validation ----------


def _validate_matrix(values, name: str) -> np.ndarray:
    """Convert values to a finite, non-empty, 2-D float64 array."""
    matrix = np.asarray(values, dtype=np.float64)
    if matrix.ndim != 2 or 0 in matrix.shape:
        raise ValueError(f"{name} must be a non-empty 2-D array, got shape {matrix.shape}")
    if not np.all(np.isfinite(matrix)):
        raise ValueError(f"{name} must contain only finite values")
    return matrix


def _validate_int(value, name: str, minimum: int) -> int:
    """Convert value to an int that is at least minimum. Bools and floats are rejected."""
    if isinstance(value, (bool, np.bool_)):
        raise ValueError(f"{name} must be an integer")
    try:
        number = operator.index(value)
    except TypeError as exc:
        raise ValueError(f"{name} must be an integer") from exc
    if number < minimum:
        raise ValueError(f"{name} must be >= {minimum}, got {number}")
    return number


def _validate_k(k, n: int) -> int:
    k = _validate_int(k, "k", 1)
    if k > n:
        raise ValueError(f"k must be <= the number of points ({n}), got {k}")
    return k


def _validate_centroids(centroids, d: int) -> np.ndarray:
    centers = _validate_matrix(centroids, "centroids")
    if centers.shape[1] != d:
        raise ValueError(f"expected centroids with {d} columns, got {centers.shape[1]}")
    return centers


# ---------- broadcasting implementation ----------


def _pairwise_sq_dists(X: np.ndarray, centers: np.ndarray) -> np.ndarray:
    """Return the (n, k) matrix of squared Euclidean distances."""
    diff = X[:, np.newaxis, :] - centers[np.newaxis, :, :]  # (n, k, d)
    return np.sum(diff ** 2, axis=2)


def _cluster_totals(X: np.ndarray, labels: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
    """Return the (k, d) per-cluster sums and the (k,) member counts."""
    sums = np.zeros((k, X.shape[1]), dtype=np.float64)
    np.add.at(sums, labels, X)
    counts = np.bincount(labels, minlength=k)
    return sums, counts


# ---------- einsum implementation ----------


def _pairwise_sq_dists_einsum(X: np.ndarray, centers: np.ndarray) -> np.ndarray:
    """Return the (n, k) squared distances from |x|^2 - 2 x.c + |c|^2."""
    origin = X[0]  # work relative to one point to keep the squared norms small
    P, Q = X - origin, centers - origin
    p_norms = np.einsum("ij,ij->i", P, P)
    q_norms = np.einsum("ij,ij->i", Q, Q)
    cross = np.einsum("ij,kj->ik", P, Q)
    return np.maximum(p_norms[:, np.newaxis] - 2.0 * cross + q_norms[np.newaxis, :], 0.0)


def _cluster_totals_einsum(X: np.ndarray, labels: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
    """Return the per-cluster sums and counts from a one-hot membership matrix."""
    one_hot = (labels[:, np.newaxis] == np.arange(k)).astype(np.float64)  # (n, k)
    return np.einsum("ik,ij->kj", one_hot, X), one_hot.sum(axis=0)


# ---------- shared algorithm ----------


def _compute_centroids(X: np.ndarray, labels: np.ndarray, k: int,
                       distances: DistanceFn, totals: TotalsFn) -> np.ndarray:
    """Return cluster means, and re-seed empty clusters at the points farthest from any mean."""
    sums, counts = totals(X, labels, k)
    occupied = counts > 0
    centers = np.empty_like(sums)
    centers[occupied] = sums[occupied] / counts[occupied, np.newaxis]

    num_empty = int(np.count_nonzero(~occupied))
    if num_empty > 0:
        nearest = distances(X, centers[occupied]).min(axis=1)
        farthest = np.argsort(nearest)[::-1][:num_empty]
        centers[~occupied] = X[farthest]
    return centers


def _lloyd(X: np.ndarray, centers: np.ndarray, n_iter: int, eps: float,
           distances: DistanceFn, totals: TotalsFn) -> tuple[np.ndarray, np.ndarray]:
    """Alternate the assignment and update steps until convergence or n_iter rounds."""
    k = centers.shape[0]
    if n_iter == 0:
        return centers, distances(X, centers).argmin(axis=1)

    for _ in range(n_iter):
        labels = distances(X, centers).argmin(axis=1)
        new_centers = _compute_centroids(X, labels, k, distances, totals)
        movement = float(np.linalg.norm(new_centers - centers))
        converged = np.allclose(new_centers, centers)
        centers = new_centers
        if converged or movement < eps:
            break
    return centers, labels


def _run_from_start(X, start, n_iter, eps, distances: DistanceFn,
                    totals: TotalsFn) -> tuple[np.ndarray, np.ndarray]:
    X = _validate_matrix(X, "X")
    centers = _validate_centroids(start, X.shape[1]).copy()
    _validate_k(centers.shape[0], X.shape[0])
    n_iter = _validate_int(n_iter, "n_iter", 0)
    if not eps >= 0:
        raise ValueError("eps must be a non-negative number")
    return _lloyd(X, centers, n_iter, eps, distances, totals)


# ---------- public API ----------


def assign_labels(X: np.ndarray, centroids: np.ndarray) -> np.ndarray:
    """Return the (n,) index of the nearest centroid for every row of X."""
    X = _validate_matrix(X, "X")
    centers = _validate_centroids(centroids, X.shape[1])
    return _pairwise_sq_dists(X, centers).argmin(axis=1)


def update_centroids(X: np.ndarray, labels: np.ndarray, k: int) -> np.ndarray:
    """Return the (k, d) centroids for the given labels, including re-seeded empty clusters."""
    X = _validate_matrix(X, "X")
    k = _validate_k(k, X.shape[0])
    labels = np.asarray(labels)
    if labels.shape != (X.shape[0],) or not np.issubdtype(labels.dtype, np.integer):
        raise ValueError("labels must be a 1-D integer array with one label per point")
    if labels.min() < 0 or labels.max() >= k:
        raise ValueError(f"labels must be between 0 and {k - 1}")
    return _compute_centroids(X, labels.astype(np.intp), k, _pairwise_sq_dists, _cluster_totals)


def kmeans(X: np.ndarray, k: int, n_iter: int, seed: int | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Cluster X into k groups from k random rows and return (centroids, labels)."""
    X = _validate_matrix(X, "X")
    k = _validate_k(k, X.shape[0])
    n_iter = _validate_int(n_iter, "n_iter", 0)
    rng = np.random.default_rng(seed)
    start = X[rng.choice(X.shape[0], size=k, replace=False)]
    return _lloyd(X, start, n_iter, 0.0, _pairwise_sq_dists, _cluster_totals)


def kmeans_from(X: np.ndarray, start: np.ndarray, n_iter: int, eps: float = 0.0) -> tuple[np.ndarray, np.ndarray]:
    """Run K-means from the given (k, d) start, and also stop when the movement is below eps."""
    return _run_from_start(X, start, n_iter, eps, _pairwise_sq_dists, _cluster_totals)


def kmeans_second_way(X: np.ndarray, start: np.ndarray, n_iter: int,
                      eps: float = 0.0) -> tuple[np.ndarray, np.ndarray]:
    """Same contract as kmeans_from, implemented with einsum and a one-hot membership matrix."""
    return _run_from_start(X, start, n_iter, eps, _pairwise_sq_dists_einsum, _cluster_totals_einsum)


def kmeans_plus_plus_start(X: np.ndarray, k: int, seed: int | None = None) -> np.ndarray:
    """Return k starting centroids chosen from the rows of X by k-means++ sampling."""
    X = _validate_matrix(X, "X")
    n = X.shape[0]
    k = _validate_k(k, n)
    rng = np.random.default_rng(seed)

    centers = np.empty((k, X.shape[1]), dtype=np.float64)
    centers[0] = X[rng.integers(n)]
    closest = _pairwise_sq_dists(X, centers[:1])[:, 0]
    for j in range(1, k):
        total = closest.sum()
        index = rng.choice(n, p=closest / total) if total > 0 else rng.integers(n)
        centers[j] = X[index]
        closest = np.minimum(closest, _pairwise_sq_dists(X, centers[j:j + 1])[:, 0])
    return centers


def kmeans_plus_plus(X: np.ndarray, k: int, n_iter: int, seed: int | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Run K-means from a k-means++ start and return (centroids, labels)."""
    return kmeans_from(X, kmeans_plus_plus_start(X, k, seed), n_iter)
