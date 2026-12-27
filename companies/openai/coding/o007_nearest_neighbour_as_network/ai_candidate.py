"""1-nearest-neighbour classification in vectorized NumPy.

The module holds the direct classifier, its rewrite as an affine layer with a softmax
activation, and the variants: a single query, class scores, L1 distance, cosine
similarity and block-wise prediction. Every batch stores one point per row.

Shape letters: n training points, m queries, d features, c classes.
"""
from __future__ import annotations

import numpy as np


def _as_points(X: np.ndarray, name: str) -> np.ndarray:
    """Return X as a finite floating-point matrix, or raise ValueError."""
    points = np.asarray(X)
    if not np.issubdtype(points.dtype, np.floating):
        points = points.astype(np.float64)
    if points.ndim != 2 or points.shape[1] == 0:
        raise ValueError(f"{name} must be a (rows, features) matrix with features >= 1")
    if not np.isfinite(points).all():
        raise ValueError(f"{name} must not contain NaN or infinity")
    return points


def _as_pair(X_train: np.ndarray, X_query: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Validate the training set and the queries together."""
    train = _as_points(X_train, "X_train")
    query = _as_points(X_query, "X_query")
    if len(train) == 0:
        raise ValueError("X_train must contain at least one point")
    if train.shape[1] != query.shape[1]:
        raise ValueError("X_train and X_query must have the same number of features")
    return train, query


def _as_labels(y_train: np.ndarray, n: int) -> np.ndarray:
    """Return the labels as an array of shape (n,), or raise ValueError."""
    labels = np.asarray(y_train)
    if labels.shape != (n,):
        raise ValueError("y_train must have shape (n,)")
    return labels


def one_nn_predict(
    X_train: np.ndarray, y_train: np.ndarray, X_query: np.ndarray
) -> np.ndarray:
    """Return the label of the nearest training point for each query, shape (m,)."""
    nearest = one_nn_indices(X_train, X_query)
    return _as_labels(y_train, len(X_train))[nearest]


def one_nn_indices(X_train: np.ndarray, X_query: np.ndarray) -> np.ndarray:
    """Return the index of the nearest training point for each query, shape (m,).

    Uses ||q - x||^2 = ||q||^2 - 2 q.x + ||x||^2, so the only large step is one matrix
    product. np.argmin returns the first minimum, so ties go to the smallest index.
    """
    train, query = _as_pair(X_train, X_query)
    train_sq = np.sum(train ** 2, axis=1)                    # (n,)
    query_sq = np.sum(query ** 2, axis=1, keepdims=True)     # (m, 1)
    dist2 = query_sq - 2.0 * (query @ train.T) + train_sq    # (m, n)
    return np.argmin(dist2, axis=1)


def network_parameters(X_train: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return (W, b) with shapes (d, n) and (n,) for the layer z = X_query @ W + b.

    Each training point is one output unit with weights 2x and bias -||x||^2. The term
    ||q||^2 is the same for every unit, so the layer leaves it out.
    """
    train = _as_points(X_train, "X_train")
    if len(train) == 0:
        raise ValueError("X_train must contain at least one point")
    return 2.0 * train.T, -np.sum(train ** 2, axis=1)


def softmax(x: np.ndarray, axis: int = -1) -> np.ndarray:
    """Return the softmax of x along axis, shifted by the maximum for stability."""
    x = np.asarray(x, dtype=np.float64)
    exp_x = np.exp(x - np.max(x, axis=axis, keepdims=True))
    return exp_x / np.sum(exp_x, axis=axis, keepdims=True)


def one_nn_network_forward(
    X_train: np.ndarray, X_query: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Run the affine layer and the softmax activation.

    Return (probs, nn_idx) with shapes (m, n) and (m,). Softmax is strictly increasing
    in each logit, so the most probable training point is the nearest one.
    """
    train, query = _as_pair(X_train, X_query)
    W, b = network_parameters(train)
    probs = softmax(query @ W + b, axis=1)                   # (m, n)
    nn_idx = np.argmax(probs, axis=1)                        # (m,)
    return probs, nn_idx


def single_query_network(X_train: np.ndarray, q: np.ndarray) -> tuple[np.ndarray, int]:
    """Run the layer z = W1 q + b1 on one column vector q of shape (d,).

    W1 has shape (n, d), the transpose of the batched weights. Return (z, index).
    """
    q = np.asarray(q)
    if q.ndim != 1:
        raise ValueError("q must have shape (d,)")
    train, query = _as_pair(X_train, q[None, :])
    W, b1 = network_parameters(train)
    z = W.T @ query[0] + b1                                  # (n, d) @ (d,) + (n,)
    return z, int(np.argmax(z))


def class_scores(
    X_train: np.ndarray, y_train: np.ndarray, X_query: np.ndarray, num_classes: int
) -> np.ndarray:
    """Return an (m, num_classes) matrix of class scores whose rows sum to 1.

    A second linear layer with one-hot label weights adds up the probabilities of the
    training points in each class. Invalid labels raise ValueError.
    """
    train, query = _as_pair(X_train, X_query)
    labels = _as_labels(y_train, len(train))
    if labels.dtype.kind not in "iu":
        raise ValueError("y_train must hold integer class labels")
    if labels.max() >= num_classes:
        raise ValueError("y_train holds a label outside the range of num_classes")
    one_hot = np.zeros((len(train), num_classes))            # (n, c)
    one_hot[np.arange(len(train)), labels] = 1.0
    probs, _ = one_nn_network_forward(train, query)          # (m, n)
    return probs @ one_hot                                   # (m, c)


def l1_network_forward(
    X_train: np.ndarray, X_query: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Run a Linear, ReLU, Linear network for 1-NN under L1 distance.

    Uses |u| = 2 relu(u) - u with one hidden unit per training value. The sum of the
    query's features is the same for every training point, so it is left out.
    Return (scores, nn_idx) with shapes (m, n) and (m,).
    """
    train, query = _as_pair(X_train, X_query)
    n, d = train.shape
    W1 = np.tile(np.eye(d), (1, n))                          # (d, n * d)
    b1 = -train.reshape(n * d)                               # (n * d,)
    W2 = -2.0 * np.repeat(np.eye(n), d, axis=0)              # (n * d, n)
    b2 = -np.sum(train, axis=1)                              # (n,)
    hidden = np.maximum(query @ W1 + b1, 0.0)                # (m, n * d)
    scores = hidden @ W2 + b2                                # (m, n)
    return scores, np.argmax(scores, axis=1)


def _unit_rows(points: np.ndarray) -> np.ndarray:
    """Scale each row to length 1. A zero row raises ValueError."""
    largest = np.max(np.abs(points), axis=1, keepdims=True)  # (rows, 1)
    if np.any(largest == 0.0):
        raise ValueError("cosine similarity is undefined for a zero vector")
    scaled = points / largest
    return scaled / np.linalg.norm(scaled, axis=1, keepdims=True)


def cosine_one_nn_indices(X_train: np.ndarray, X_query: np.ndarray) -> np.ndarray:
    """Return, for each query, the index of the training row with the largest cosine."""
    train, query = _as_pair(X_train, X_query)
    cosines = _unit_rows(query) @ _unit_rows(train).T        # (m, n)
    return np.argmax(cosines, axis=1)


def one_nn_predict_chunked(
    X_train: np.ndarray, y_train: np.ndarray, X_query: np.ndarray, block_size: int
) -> np.ndarray:
    """Return the labels of one_nn_predict while holding one block of distances."""
    if block_size < 1:
        raise ValueError("block_size must be at least 1")
    train, query = _as_pair(X_train, X_query)
    labels = _as_labels(y_train, len(train))
    nearest = np.empty(len(query), dtype=np.intp)
    for start in range(0, len(query), block_size):
        stop = start + block_size
        nearest[start:stop] = one_nn_indices(train, query[start:stop])
    return labels[nearest]
