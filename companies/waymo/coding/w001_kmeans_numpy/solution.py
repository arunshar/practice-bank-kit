"""K-means clustering written with NumPy alone.

No function loops over samples or clusters in the assignment and update steps. The only
Python loops are the loop over rounds and the k picks of k-means++, because each round and
each pick depends on the one before it.

Shapes used in the comments: n points, d features, k clusters.
"""
from __future__ import annotations

import operator
from typing import Callable

import numpy as np

# ---------------------------------------------------------------- input checks


def _as_matrix(values, name: str) -> np.ndarray:
    """Return values as a finite, non-empty, 2-D float64 array."""
    array = np.asarray(values, dtype=np.float64)
    if array.ndim != 2 or array.shape[0] == 0 or array.shape[1] == 0:
        raise ValueError(f"{name} must be a non-empty 2-D array, got shape {array.shape}")
    if not np.isfinite(array).all():
        raise ValueError(f"{name} must not hold NaN or infinity")
    return array


def _as_count(value, name: str, low: int) -> int:
    """Return value as an int that is at least low. A bool or a float is refused."""
    if isinstance(value, (bool, np.bool_)):
        raise ValueError(f"{name} must be an integer")
    try:
        number = operator.index(value)
    except TypeError as exc:
        raise ValueError(f"{name} must be an integer") from exc
    if number < low:
        raise ValueError(f"{name} must be at least {low}, got {number}")
    return number


def _check_k(k, n: int) -> int:
    k = _as_count(k, "k", 1)
    if k > n:
        raise ValueError(f"k={k} is larger than the number of points {n}")
    return k


def _check_centroids(centroids, d: int) -> np.ndarray:
    centers = _as_matrix(centroids, "centroids")
    if centers.shape[1] != d:
        raise ValueError(f"centroids have {centers.shape[1]} columns, but X has {d}")
    return centers


# ---------------------------------------------------------------- first way


def _sq_dists(X: np.ndarray, C: np.ndarray) -> np.ndarray:
    """(n, k) squared distances by direct subtraction."""
    diff = X[:, None, :] - C[None, :, :]  # (n, 1, d) - (1, k, d) -> (n, k, d)
    return (diff * diff).sum(axis=-1)


def _sum_and_count(X: np.ndarray, labels: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
    """(k, d) sums and (k,) counts by scattering each row into its cluster."""
    sums = np.zeros((k, X.shape[1]))
    # sums[labels] += X would keep only one row per repeated label, so use add.at.
    np.add.at(sums, labels, X)
    return sums, np.bincount(labels, minlength=k)


# ---------------------------------------------------------------- second way


def _sq_dists_expanded(X: np.ndarray, C: np.ndarray) -> np.ndarray:
    """(n, k) squared distances from |x|^2 - 2 x.c + |c|^2, with no (n, k, d) array."""
    # A shared offset makes the three terms huge and cancels the digits that matter.
    # Moving the origin to the first row removes that offset and keeps small integers exact.
    origin = X[0]
    Y, B = X - origin, C - origin
    x2 = np.einsum("nd,nd->n", Y, Y)
    c2 = np.einsum("kd,kd->k", B, B)
    cross = np.einsum("nd,kd->nk", Y, B)
    # Rounding can leave a tiny negative value, which would break a later sqrt.
    return np.maximum(x2[:, None] - 2.0 * cross + c2[None, :], 0.0)


def _sum_and_count_one_hot(X: np.ndarray, labels: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
    """(k, d) sums and (k,) counts from an (n, k) membership matrix."""
    member = (labels[:, None] == np.arange(k)[None, :]).astype(np.float64)
    return np.einsum("nk,nd->kd", member, X), member.sum(axis=0)


# ---------------------------------------------------------------- shared steps

DistFn = Callable[[np.ndarray, np.ndarray], np.ndarray]
SumFn = Callable[[np.ndarray, np.ndarray, int], "tuple[np.ndarray, np.ndarray]"]


def _new_centroids(X: np.ndarray, labels: np.ndarray, k: int, dists: DistFn, sums_of: SumFn) -> np.ndarray:
    """Means of the non-empty clusters. Empty clusters move to the farthest points."""
    sums, counts = sums_of(X, labels, k)
    full = counts > 0
    centers = np.empty_like(sums)
    centers[full] = sums[full] / counts[full, None]
    n_empty = k - int(full.sum())
    if n_empty:
        # Measure against the real means only, because the empty rows hold no value yet.
        nearest = dists(X, centers[full]).min(axis=1)
        # A stable sort of the negated values puts the lower row first on a tie.
        centers[~full] = X[np.argsort(-nearest, kind="stable")[:n_empty]]
    return centers


def _run(X: np.ndarray, centers: np.ndarray, n_iter: int, eps: float,
         dists: DistFn, sums_of: SumFn) -> tuple[np.ndarray, np.ndarray]:
    """Run rounds. Invariant: labels is the nearest-centroid assignment for centers."""
    k = centers.shape[0]
    labels = dists(X, centers).argmin(axis=1)  # argmin takes the lower index on a tie
    for _ in range(n_iter):
        moved = _new_centroids(X, labels, k, dists, sums_of)
        drift = float(np.linalg.norm(moved - centers))  # Frobenius norm
        new_labels = dists(X, moved).argmin(axis=1)
        same = np.array_equal(new_labels, labels)
        centers, labels = moved, new_labels
        # The new centroids depend on the labels alone, so equal labels mean a fixed point.
        if same or drift < eps:
            break
    return centers, labels


def _run_from(X, start, n_iter, eps, dists: DistFn, sums_of: SumFn) -> tuple[np.ndarray, np.ndarray]:
    X = _as_matrix(X, "X")
    centers = _check_centroids(start, X.shape[1]).copy()  # never hand the caller's array back
    _check_k(centers.shape[0], X.shape[0])
    n_iter = _as_count(n_iter, "n_iter", 0)
    if not eps >= 0:  # this form also refuses NaN
        raise ValueError("eps must be zero or positive")
    return _run(X, centers, n_iter, eps, dists, sums_of)


# ---------------------------------------------------------------- public API


def assign_labels(X: np.ndarray, centroids: np.ndarray) -> np.ndarray:
    """Return the (n,) integer index of the nearest centroid for each row of X.

    The lower index wins a tie.
    """
    X = _as_matrix(X, "X")
    return _sq_dists(X, _check_centroids(centroids, X.shape[1])).argmin(axis=1)


def update_centroids(X: np.ndarray, labels: np.ndarray, k: int) -> np.ndarray:
    """Return the (k, d) centroids for the given labels, with the empty-cluster rule applied."""
    X = _as_matrix(X, "X")
    k = _check_k(k, X.shape[0])
    labels = np.asarray(labels)
    if labels.shape != (X.shape[0],) or labels.dtype.kind not in "iu":
        raise ValueError("labels must be a 1-D integer array with one entry per row of X")
    if labels.min() < 0 or labels.max() >= k:  # a negative label would index from the end
        raise ValueError(f"labels must lie in 0..{k - 1}")
    return _new_centroids(X, labels.astype(np.intp), k, _sq_dists, _sum_and_count)


def kmeans(X: np.ndarray, k: int, n_iter: int, seed: int | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Return (centroids, labels) with shapes (k, d) and (n,), starting from k random rows of X."""
    X = _as_matrix(X, "X")
    k = _check_k(k, X.shape[0])
    n_iter = _as_count(n_iter, "n_iter", 0)
    rng = np.random.default_rng(seed)
    start = X[rng.choice(X.shape[0], size=k, replace=False)]  # k different rows, copied
    return _run(X, start, n_iter, 0.0, _sq_dists, _sum_and_count)


def kmeans_from(X: np.ndarray, start: np.ndarray, n_iter: int, eps: float = 0.0) -> tuple[np.ndarray, np.ndarray]:
    """Variant 1: Return (centroids, labels) for a run that begins at the given (k, d) start.

    The run also stops after a round whose total centroid movement is below eps.
    """
    return _run_from(X, start, n_iter, eps, _sq_dists, _sum_and_count)


def kmeans_second_way(X: np.ndarray, start: np.ndarray, n_iter: int,
                      eps: float = 0.0) -> tuple[np.ndarray, np.ndarray]:
    """Variant 2: Return the same result as kmeans_from, written with different array operations."""
    return _run_from(X, start, n_iter, eps, _sq_dists_expanded, _sum_and_count_one_hot)


def kmeans_plus_plus_start(X: np.ndarray, k: int, seed: int | None = None) -> np.ndarray:
    """Follow-up 1: Return a (k, d) array of k-means++ starting centroids, each one a row of X."""
    X = _as_matrix(X, "X")
    n = X.shape[0]
    k = _check_k(k, n)
    rng = np.random.default_rng(seed)
    centers = np.empty((k, X.shape[1]))
    centers[0] = X[rng.integers(n)]
    nearest = _sq_dists(X, centers[:1])[:, 0]  # squared distance to the closest pick so far
    for j in range(1, k):
        total = nearest.sum()
        # A zero total means that every row already equals a pick, so any row will do.
        pick = rng.choice(n, p=nearest / total) if total > 0 else rng.integers(n)
        centers[j] = X[pick]
        nearest = np.minimum(nearest, _sq_dists(X, centers[j:j + 1])[:, 0])
    return centers


def kmeans_plus_plus(X: np.ndarray, k: int, n_iter: int, seed: int | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Follow-up 1: Return (centroids, labels) for a run that begins at k-means++ centroids."""
    return kmeans_from(X, kmeans_plus_plus_start(X, k, seed), n_iter)


if __name__ == "__main__":
    print(kmeans([[0.0], [2.0], [10.0], [12.0]], k=2, n_iter=10, seed=0))
