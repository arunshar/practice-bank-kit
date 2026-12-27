"""Linear regression fitted by a direct formula, written with NumPy alone.

Shapes used in the comments: n rows, d features.
Every fit returns (weights, intercept), with weights of shape (d,) and a float intercept.
"""
from __future__ import annotations

from typing import Iterable

import numpy as np

# Two scaled feature directions count as dependent when the smallest eigenvalue of the
# scaled Gram matrix is at most this fraction of the largest one. An eigenvalue ratio is a
# squared singular value ratio, so this equals a condition number of about 1e6.
_EIGENVALUE_CUTOFF = 1e-12

_NOT_UNIQUE = "the best weights are not unique for this data"


# ---------------------------------------------------------------- input checks


def _as_matrix(X) -> np.ndarray:
    """Return X as a finite, non-empty (n, d) float array."""
    matrix = np.asarray(X, dtype=np.float64)
    if matrix.ndim != 2 or matrix.shape[0] == 0 or matrix.shape[1] == 0:
        raise ValueError(f"X must be a non-empty 2-D array, got shape {matrix.shape}")
    if not np.isfinite(matrix).all():
        raise ValueError("X must not hold NaN or infinity")
    return matrix


def _as_vector(values, length: int, name: str) -> np.ndarray:
    """Return values as a finite (length,) float array.

    The strict shape check matters. A (n, 1) target would broadcast against a (n,) one
    into an (n, n) array without any error.
    """
    vector = np.asarray(values, dtype=np.float64)
    if vector.shape != (length,):
        raise ValueError(f"{name} must have shape ({length},), got {vector.shape}")
    if not np.isfinite(vector).all():
        raise ValueError(f"{name} must not hold NaN or infinity")
    return vector


# ---------------------------------------------------------------- shared steps


def _center(
    X: np.ndarray, y: np.ndarray, fit_intercept: bool
) -> tuple[np.ndarray, np.ndarray, np.ndarray, float]:
    """Return centered X, centered y, the feature means and the target mean.

    Without an intercept nothing moves and both means are zero.
    """
    if not fit_intercept:
        return X, y, np.zeros(X.shape[1]), 0.0
    # Subtract the first row before taking means. A constant column then becomes exactly
    # zero, and a large common offset does not eat the digits of the mean.
    shifted_X, shifted_y = X - X[0], y - y[0]
    step_X, step_y = shifted_X.mean(axis=0), shifted_y.mean()
    return shifted_X - step_X, shifted_y - step_y, X[0] + step_X, float(y[0] + step_y)


def _solve_scaled(gram: np.ndarray, cross: np.ndarray) -> np.ndarray:
    """Solve gram @ w = cross for a symmetric (d, d) gram, or raise ValueError."""
    if not (np.isfinite(gram).all() and np.isfinite(cross).all()):
        raise ValueError("the values are too large for double precision")
    # Give every feature unit length, so that units (metres or kilometres) do not decide
    # whether the matrix looks singular.
    scale = np.sqrt(np.diag(gram))
    scale = np.where(scale > 0, scale, 1.0)
    scaled = gram / scale[:, None] / scale[None, :]
    eigenvalues = np.linalg.eigvalsh(scaled)  # ascending order
    if eigenvalues[0] <= _EIGENVALUE_CUTOFF * eigenvalues[-1]:
        raise ValueError(_NOT_UNIQUE)
    return np.linalg.solve(scaled, cross / scale) / scale


# ---------------------------------------------------------------- base problem


def fit_linear_regression(X, y, fit_intercept: bool = True) -> tuple[np.ndarray, float]:
    """Return (weights, intercept) with the smallest sum of squared errors.

    X has shape (n, d) and y has shape (n,). The intercept is 0.0 when fit_intercept is
    False. Raise ValueError for bad input, or when more than one answer is best.
    """
    return fit_ridge(X, y, 0.0, fit_intercept)


def predict(X, weights, intercept: float = 0.0) -> np.ndarray:
    """Return the (n,) predictions of the linear model for the rows of X."""
    matrix = _as_matrix(X)
    intercept = float(intercept)
    if not np.isfinite(intercept):
        raise ValueError("intercept must not be NaN or infinity")
    return matrix @ _as_vector(weights, matrix.shape[1], "weights") + intercept


# ---------------------------------------------------------------- variants


def fit_ridge(
    X, y, penalty: float, fit_intercept: bool = True
) -> tuple[np.ndarray, float]:
    """Return (weights, intercept) with the smallest penalized error.

    The penalized error is the sum of squared errors plus penalty times the sum of squared
    weights. The intercept is not penalized. Raise ValueError for bad input, for a
    negative penalty, or when the best answer is not unique in double precision.
    """
    matrix = _as_matrix(X)
    target = _as_vector(y, matrix.shape[0], "y")
    penalty = float(penalty)
    if not (np.isfinite(penalty) and penalty >= 0):
        raise ValueError(f"penalty must be a finite number >= 0, got {penalty}")

    centered_X, centered_y, mean_X, mean_y = _center(matrix, target, fit_intercept)
    gram = centered_X.T @ centered_X + penalty * np.eye(matrix.shape[1])
    weights = _solve_scaled(gram, centered_X.T @ centered_y)
    return weights, float(mean_y - mean_X @ weights)


def fit_second_way(X, y, fit_intercept: bool = True) -> tuple[np.ndarray, float]:
    """Return the same result as fit_linear_regression, computed by a different route."""
    matrix = _as_matrix(X)
    n, d = matrix.shape
    target = _as_vector(y, n, "y")
    if n < d:
        raise ValueError(_NOT_UNIQUE)
    centered_X, centered_y, mean_X, mean_y = _center(matrix, target, fit_intercept)
    scale = np.linalg.norm(centered_X, axis=0)
    scale = np.where(scale > 0, scale, 1.0)
    # X = QR turns the normal equations into R w = Q^T y. X^T X is never formed, so the
    # condition number is not squared.
    q, r = np.linalg.qr(centered_X / scale)
    singular = np.linalg.svd(r, compute_uv=False)  # descending order
    if singular[-1] <= np.sqrt(_EIGENVALUE_CUTOFF) * singular[0]:
        raise ValueError(_NOT_UNIQUE)
    # NumPy has no triangular solver. SciPy's solve_triangular would use that R is
    # triangular. The general solver returns the same answer.
    weights = np.linalg.solve(r, q.T @ centered_y) / scale
    return weights, float(mean_y - mean_X @ weights)


def fit_smallest_weights(X, y, fit_intercept: bool = True) -> tuple[np.ndarray, float]:
    """Return the best (weights, intercept), and break ties by the smallest weights.

    Among all answers with the smallest sum of squared errors, return the one with the
    smallest sum of squared weights. The intercept does not count in that second sum.
    """
    matrix = _as_matrix(X)
    target = _as_vector(y, matrix.shape[0], "y")
    centered_X, centered_y, mean_X, mean_y = _center(matrix, target, fit_intercept)
    u, singular, vt = np.linalg.svd(centered_X, full_matrices=False)
    # Drop the directions that the data does not cover. The features are not rescaled
    # here, because rescaling would change which weights are smallest.
    keep = singular > max(matrix.shape) * np.finfo(np.float64).eps * singular[0]
    weights = vt[keep].T @ ((u[:, keep].T @ centered_y) / singular[keep])
    return weights, float(mean_y - mean_X @ weights)


def fit_in_batches(batches: Iterable[tuple]) -> tuple[np.ndarray, float]:
    """Return fit_linear_regression of all rows, given as an iterable of (X, y) batches.

    Every batch has at least one row and the same number of features. The iterable is read
    once and only one batch is held at a time. Raise ValueError when there is no batch.
    """
    count = 0
    for batch_X, batch_y in batches:
        matrix = _as_matrix(batch_X)
        target = _as_vector(batch_y, matrix.shape[0], "y")
        if count == 0:
            d = matrix.shape[1]
            origin_X, origin_y = matrix[0].copy(), target[0]
            mean_X, mean_y = np.zeros(d), 0.0  # both relative to the origin row
            gram, cross = np.zeros((d, d)), np.zeros(d)
        elif matrix.shape[1] != d:
            raise ValueError(f"every batch must have {d} features")

        rows = matrix.shape[0]
        shifted_X, shifted_y = matrix - origin_X, target - origin_y
        batch_mean_X, batch_mean_y = shifted_X.mean(axis=0), shifted_y.mean()
        centered_X, centered_y = shifted_X - batch_mean_X, shifted_y - batch_mean_y
        # Merge two centered sums: add both, then add the spread between the two means.
        total = count + rows
        gap_X, gap_y = batch_mean_X - mean_X, batch_mean_y - mean_y
        between = count * rows / total
        gram += centered_X.T @ centered_X + between * np.outer(gap_X, gap_X)
        cross += centered_X.T @ centered_y + between * gap_X * gap_y
        mean_X = mean_X + gap_X * rows / total
        mean_y = mean_y + gap_y * rows / total
        count = total
    if count == 0:
        raise ValueError("at least one batch is required")
    weights = _solve_scaled(gram, cross)
    return weights, float(origin_y + mean_y - (origin_X + mean_X) @ weights)
