"""o007: 1-nearest-neighbour in NumPy, then as a Wx + b network.

Shape letters: n training points, m queries, d features, c classes.
Batches are row-major, so one row is one point.
"""
from __future__ import annotations

import numpy as np


# ---------------------------------------------------------------- validation
def _as_points(X: np.ndarray, name: str) -> np.ndarray:
    """Return X as a finite float64 matrix, or raise ValueError."""
    # float64 first: uint8 or int8 pixels would overflow in X * X.
    points = np.asarray(X, dtype=np.float64)
    if points.ndim != 2 or points.shape[1] == 0:
        raise ValueError(f"{name} must have shape (rows, d) with d >= 1")
    if not np.all(np.isfinite(points)):
        raise ValueError(f"{name} holds NaN or infinity")
    return points


def _as_pair(X_train: np.ndarray, X_query: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    train = _as_points(X_train, "X_train")
    query = _as_points(X_query, "X_query")
    if train.shape[0] == 0:
        raise ValueError("X_train needs at least one point")
    if train.shape[1] != query.shape[1]:
        raise ValueError("X_train and X_query need the same number of features")
    return train, query


def _as_labels(y_train: np.ndarray, n: int) -> np.ndarray:
    labels = np.asarray(y_train)
    if labels.shape != (n,):
        raise ValueError("y_train must have shape (n,)")
    return labels


# ------------------------------------------------------------------- Part 1


def one_nn_predict(
    X_train: np.ndarray, y_train: np.ndarray, X_query: np.ndarray
) -> np.ndarray:
    """Return the label of the nearest training row for each query, shape (m,).

    X_train is (n, d), y_train is (n,) and X_query is (m, d). The metric is squared
    Euclidean distance, and a tie goes to the smallest training index. The result
    keeps the dtype of y_train. Raise ValueError on invalid input.
    """
    nearest = one_nn_indices(X_train, X_query)
    return _as_labels(y_train, len(X_train))[nearest]


def one_nn_indices(X_train: np.ndarray, X_query: np.ndarray) -> np.ndarray:
    """Return, for each query row, the index of its nearest training row.

    The metric is squared Euclidean distance. The result has shape (m,), and a tie
    goes to the smallest training index. Raise ValueError on invalid input.
    """
    train, query = _as_pair(X_train, X_query)
    train_sq = np.sum(train * train, axis=1)                  # (n,)
    query_sq = np.sum(query * query, axis=1, keepdims=True)   # (m, 1)
    cross = query @ train.T                                   # (m, n)
    dist2 = query_sq + train_sq - 2.0 * cross                 # (m, n)
    return np.argmin(dist2, axis=1)                           # (m,)


# ------------------------------------------------------------------- Part 2


def network_parameters(X_train: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return (W, b) with shapes (d, n) and (n,) for the layer z = X_query @ W + b.

    For every query, z[i] - z[k] must equal the squared distance to training point k
    minus the squared distance to training point i.
    """
    train = _as_points(X_train, "X_train")
    if train.shape[0] == 0:
        raise ValueError("X_train needs at least one point")
    W = 2.0 * train.T                      # (d, n), column i is 2 * x_i
    b = -np.sum(train * train, axis=1)     # (n,),   entry i is -||x_i||^2
    return W, b


def one_nn_network_forward(
    X_train: np.ndarray, X_query: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Run the network and return (probs, nn_idx) with shapes (m, n) and (m,).

    probs is the softmax of the affine layer's output over the training points.
    nn_idx is the index of the nearest training point, with the tie rule of Part 1.
    """
    train, query = _as_pair(X_train, X_query)
    W, b = network_parameters(train)
    logits = query @ W + b                 # (m, d) @ (d, n) + (n,) -> (m, n)
    # Take the argmax of the logits. exp rounds, so two different logits can
    # become the same probability, and argmax(probs) could pick the wrong one.
    return softmax(logits, axis=1), np.argmax(logits, axis=1)


def softmax(x: np.ndarray, axis: int = -1) -> np.ndarray:
    """Return exp(x) divided by its sum along axis, without overflow for large x."""
    x = np.asarray(x, dtype=np.float64)
    exp_x = np.exp(x - np.max(x, axis=axis, keepdims=True))   # largest exponent is 0
    return exp_x / np.sum(exp_x, axis=axis, keepdims=True)


def single_query_network(X_train: np.ndarray, q: np.ndarray) -> tuple[np.ndarray, int]:
    """Run the network on one query q of shape (d,), treated as a column vector.

    Return (z, index). z = W1 q + b1 has shape (n,) with W1 of shape (n, d), and it
    follows the difference rule of network_parameters. index is the nearest point.
    """
    q = np.asarray(q, dtype=np.float64)
    if q.ndim != 1:
        raise ValueError("q must have shape (d,)")
    train, query = _as_pair(X_train, q[None, :])
    W1 = 2.0 * train                       # (n, d), row i is 2 * x_i^T
    b1 = -np.sum(train * train, axis=1)    # (n,)
    z = W1 @ query[0] + b1                 # (n, d) @ (d,) + (n,) -> (n,)
    return z, int(np.argmax(z))


def class_scores(
    X_train: np.ndarray, y_train: np.ndarray, X_query: np.ndarray, num_classes: int
) -> np.ndarray:
    """Return an (m, num_classes) matrix of soft class scores whose rows sum to 1.

    Entry (q, k) is the total of the network's probabilities over the training points
    with label k. Labels must be integers from 0 to num_classes - 1, and any other
    label raises ValueError.
    """
    train, query = _as_pair(X_train, X_query)
    labels = _as_labels(y_train, len(train))
    if labels.dtype.kind not in "iu":
        raise ValueError("labels must be integers")
    # A label of -1 would silently select the last class, so check both ends.
    if labels.min() < 0 or labels.max() >= num_classes:
        raise ValueError("labels must lie in 0 .. num_classes - 1")
    one_hot = np.zeros((len(train), num_classes))             # (n, c)
    one_hot[np.arange(len(train)), labels] = 1.0
    probs, _ = one_nn_network_forward(train, query)           # (m, n)
    return probs @ one_hot                                    # (m, c)


# --------------------------------------------------------------- other metrics
def _l1_layers(train: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Weights of Linear -> ReLU -> Linear whose output is -(L1 distance) - sum(q).

    |u| = 2 * relu(u) - u with u = q_j - x_ij gives
    -sum_j |q_j - x_ij| = -2 * sum_j relu(q_j - x_ij) + sum_j q_j - sum_j x_ij.
    The term sum_j q_j is the same for every i, so the network leaves it out.
    """
    n, d = train.shape
    # Hidden unit (i, j) sits at column i * d + j and computes q_j - x_ij.
    W1 = np.tile(np.eye(d), (1, n))                           # (d, n * d)
    b1 = -train.reshape(n * d)                                # (n * d,)
    # Output i adds up the d hidden units that belong to training point i.
    W2 = -2.0 * np.repeat(np.eye(n), d, axis=0)               # (n * d, n)
    b2 = -np.sum(train, axis=1)                               # (n,)
    return W1, b1, W2, b2


def l1_network_forward(
    X_train: np.ndarray, X_query: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Run a network for 1-NN under L1 distance and return (scores, nn_idx).

    scores has shape (m, n). In each row, scores[i] - scores[k] must equal the L1
    distance to training point k minus the L1 distance to training point i. nn_idx
    has shape (m,), and a tie goes to the smallest training index.
    """
    train, query = _as_pair(X_train, X_query)
    W1, b1, W2, b2 = _l1_layers(train)
    hidden = np.maximum(query @ W1 + b1, 0.0)                 # (m, n * d)
    scores = hidden @ W2 + b2                                 # (m, n)
    return scores, np.argmax(scores, axis=1)


def cosine_one_nn_indices(X_train: np.ndarray, X_query: np.ndarray) -> np.ndarray:
    """Return, for each query, the index of the training row with the largest cosine.

    The result has shape (m,). A zero vector has no direction, so a zero row in
    either input raises ValueError. A tie goes to the smallest training index, up to
    float64 rounding. Rows that are exact positive multiples of one another get
    the same unit vector, but rounding in the matrix product can still split the tie.
    """
    train, query = _as_pair(X_train, X_query)
    W = _unit_rows(train).T                                    # (d, n), and b = 0
    return np.argmax(_unit_rows(query) @ W, axis=1)


def _unit_rows(points: np.ndarray) -> np.ndarray:
    """Divide each row by its length. Raise ValueError if a row is zero."""
    # Divide by the largest entry first. Tiny or huge values then survive squaring,
    # and rows such as (11, 10) and (66, 60) become identical unit vectors.
    largest = np.max(np.abs(points), axis=1, keepdims=True)    # (rows, 1)
    if np.any(largest == 0.0):
        raise ValueError("cosine similarity is undefined for a zero vector")
    scaled = points / largest
    return scaled / np.linalg.norm(scaled, axis=1, keepdims=True)


# -------------------------------------------------------------- large batches
def one_nn_predict_chunked(
    X_train: np.ndarray, y_train: np.ndarray, X_query: np.ndarray, block_size: int
) -> np.ndarray:
    """Return the same labels as one_nn_predict, handling block_size queries at a time.

    No temporary array may hold a value for every (query, training point) pair at
    once, unless one block covers all queries. A block_size below 1 raises ValueError.
    """
    if block_size < 1:
        raise ValueError("block_size must be at least 1")
    train, query = _as_pair(X_train, X_query)
    labels = _as_labels(y_train, len(train))
    nearest = np.empty(len(query), dtype=np.intp)
    # This loop runs over blocks of queries. It never visits single points.
    for start in range(0, len(query), block_size):
        block = slice(start, start + block_size)
        nearest[block] = one_nn_indices(train, query[block])
    return labels[nearest]
