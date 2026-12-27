"""l013: a corrected binary logistic regression.

Shapes used in every function:
    X  (m, d)  one row per sample
    y  (m,)    labels, each 0 or 1
    w  (d,)    weights
    b  scalar  bias, 0.0 when the model has none
"""

from __future__ import annotations

import math

import numpy as np

# Probabilities are limited to [PROBABILITY_FLOOR, 1 - PROBABILITY_FLOOR]
# before a logarithm is taken. The question gives this value.
PROBABILITY_FLOOR = 1e-15


# --------------------------------------------------------------------------
# Input checks
# --------------------------------------------------------------------------

def _finite_array(name: str, values) -> np.ndarray:
    """Convert to float64 and reject NaN and infinity."""
    array = np.asarray(values, dtype=np.float64)
    if not np.all(np.isfinite(array)):
        raise ValueError(f"{name} must hold finite numbers")
    return array


def _check_labels(y) -> np.ndarray:
    labels = _finite_array("y", y)
    if labels.ndim != 1 or labels.size == 0:
        raise ValueError("y must be a non-empty one-dimensional array")
    if not np.all((labels == 0.0) | (labels == 1.0)):
        raise ValueError("every label must be 0 or 1")
    return labels


def _check_data(X, y) -> tuple[np.ndarray, np.ndarray]:
    features = _finite_array("X", X)
    if features.ndim != 2 or 0 in features.shape:
        raise ValueError("X must have shape (m, d) with m >= 1 and d >= 1")
    labels = _check_labels(y)
    # A (m, 1) label column would broadcast h - y into an (m, m) matrix,
    # so the shapes must match exactly.
    if labels.shape[0] != features.shape[0]:
        raise ValueError("X and y must describe the same number of samples")
    return features, labels


def _check_parameters(w, b, d: int) -> tuple[np.ndarray, float]:
    weights = _finite_array("w", w)
    if weights.shape != (d,):
        raise ValueError("w must have shape (d,)")
    bias = _finite_array("b", b)
    if bias.ndim != 0:
        raise ValueError("b must be a single number")
    return weights, float(bias)


def _logits(X: np.ndarray, w: np.ndarray, b: float) -> np.ndarray:
    # Some BLAS builds raise false floating point warnings inside matmul,
    # so they are silenced here and the result is checked instead.
    with np.errstate(all="ignore"):
        z = X @ w + b
    if not np.all(np.isfinite(z)):
        raise ValueError("Xw + b is too large for a float")
    return z


# --------------------------------------------------------------------------
# Sigmoid and its derivative
# --------------------------------------------------------------------------

def sigmoid(z) -> np.ndarray:
    """Return 1 / (1 + e^(-z)) for each element of z.

    Every finite z must give a value in [0, 1] without an overflow.
    """
    z = _finite_array("z", z)
    result = np.empty_like(z)
    positive = z >= 0
    # Each branch only ever evaluates exp of a number that is <= 0.
    result[positive] = 1.0 / (1.0 + np.exp(-z[positive]))
    small = np.exp(z[~positive])
    result[~positive] = small / (1.0 + small)
    return result


def sigmoid_derivative(z) -> np.ndarray:
    """Return d sigmoid / dz for each element, given the pre-activation z."""
    # 1 - sigmoid(z) equals sigmoid(-z), and the second form keeps its
    # precision when sigmoid(z) rounds to 1.
    z = _finite_array("z", z)
    return sigmoid(z) * sigmoid(-z)


def sigmoid_derivative_from_activation(h) -> np.ndarray:
    """Return d sigmoid / dz for each element, given h = sigmoid(z).

    Raise ValueError when a value lies outside [0, 1].
    """
    h = _finite_array("h", h)
    if np.any((h < 0.0) | (h > 1.0)):
        raise ValueError("h must lie in [0, 1], so it cannot be a logit")
    return h * (1.0 - h)


# --------------------------------------------------------------------------
# Loss
# --------------------------------------------------------------------------

def binary_cross_entropy(h, y) -> float:
    """Return the mean binary cross-entropy of probabilities h and labels y.

    Limit h to [PROBABILITY_FLOOR, 1 - PROBABILITY_FLOOR] before any log.
    """
    labels = _check_labels(y)
    h = _finite_array("h", h)
    if h.shape != labels.shape:
        raise ValueError("h and y must have the same shape")
    if np.any((h < 0.0) | (h > 1.0)):
        raise ValueError("h must lie in [0, 1]")
    p = np.clip(h, PROBABILITY_FLOOR, 1.0 - PROBABILITY_FLOOR)
    # Bug 3 was here: the second term was missing.
    return float(-np.mean(labels * np.log(p) + (1.0 - labels) * np.log(1.0 - p)))


def binary_cross_entropy_from_logits(z, y) -> float:
    """Return the mean binary cross-entropy of logits z and labels y.

    Do not limit the probabilities. The result must stay finite and accurate
    for logits of large absolute value.
    """
    labels = _check_labels(y)
    z = _finite_array("z", z)
    if z.shape != labels.shape:
        raise ValueError("z and y must have the same shape")
    # log(1 + e^z) - y z, rewritten so that exp never sees a positive number.
    per_sample = np.maximum(z, 0.0) - z * labels + np.log1p(np.exp(-np.abs(z)))
    return float(np.mean(per_sample))


# --------------------------------------------------------------------------
# Model
# --------------------------------------------------------------------------

def predict_probabilities(X, w, b: float = 0.0) -> np.ndarray:
    """Return h = sigmoid(Xw + b) with shape (m,)."""
    features = _finite_array("X", X)
    if features.ndim != 2 or 0 in features.shape:
        raise ValueError("X must have shape (m, d) with m >= 1 and d >= 1")
    weights, bias = _check_parameters(w, b, features.shape[1])
    return sigmoid(_logits(features, weights, bias))


def compute_cost(X, y, w, b: float = 0.0) -> float:
    """Return the mean binary cross-entropy of the model on (X, y).

    Limit the probabilities as binary_cross_entropy does.
    """
    features, labels = _check_data(X, y)
    return binary_cross_entropy(predict_probabilities(features, w, b), labels)


def compute_gradient(X, y, w, b: float = 0.0) -> np.ndarray:
    """Return dL/dw with shape (d,) for the mean binary cross-entropy L."""
    return compute_gradient_with_bias(X, y, w, b)[0]


def compute_gradient_with_bias(X, y, w, b: float = 0.0) -> tuple[np.ndarray, float]:
    """Return (dL/dw, dL/db) for the mean binary cross-entropy L.

    dL/dw has shape (d,) and dL/db is a float.
    """
    features, labels = _check_data(X, y)
    # Bug 1 was here: the code used h where it needs h - y. The raw h is used,
    # because the probability limits belong to the logarithm only.
    residual = predict_probabilities(features, w, b) - labels
    with np.errstate(all="ignore"):
        grad_w = features.T @ residual / labels.shape[0]
    return grad_w, float(np.mean(residual))


def numerical_gradient(X, y, w, b: float = 0.0, step: float = 1e-5) -> np.ndarray:
    """Return an estimate of dL/dw that uses loss values only.

    Use it to check compute_gradient. step is the size of the weight change.
    """
    features, labels = _check_data(X, y)
    weights, bias = _check_parameters(w, b, features.shape[1])
    if not (math.isfinite(step) and step > 0):
        raise ValueError("step must be a positive finite number")

    def loss_at(candidate: np.ndarray) -> float:
        # The loss on logits has no flat clipped region, so its slope is right
        # for saturated samples too.
        return binary_cross_entropy_from_logits(
            _logits(features, candidate, bias), labels
        )

    estimate = np.empty_like(weights)
    for j in range(weights.shape[0]):
        up, down = weights.copy(), weights.copy()
        up[j] += step
        down[j] -= step
        # Divide by the change that the floats really made.
        estimate[j] = (loss_at(up) - loss_at(down)) / (up[j] - down[j])
    return estimate


def fit(
    X, y, learning_rate: float, steps: int, use_bias: bool = True
) -> tuple[np.ndarray, float, list[float]]:
    """Train from zero parameters and return (w, b, costs).

    Each step moves the parameters by -learning_rate times the full-data
    gradient. costs holds the cost before the first step and after every step,
    so it has steps + 1 values. b stays 0.0 when use_bias is False.
    """
    features, labels = _check_data(X, y)
    if not (math.isfinite(learning_rate) and learning_rate > 0):
        raise ValueError("learning_rate must be a positive finite number")
    if isinstance(steps, bool) or not isinstance(steps, int) or steps < 0:
        raise ValueError("steps must be an integer that is at least 0")
    w, b = np.zeros(features.shape[1]), 0.0
    costs = [compute_cost(features, labels, w, b)]
    for _ in range(steps):
        grad_w, grad_b = compute_gradient_with_bias(features, labels, w, b)
        w = w - learning_rate * grad_w
        if use_bias:
            b -= learning_rate * grad_b
        costs.append(compute_cost(features, labels, w, b))
    return w, b, costs


# --------------------------------------------------------------------------
# Program version
# --------------------------------------------------------------------------

def _fixed(value: float) -> str:
    """Format with 6 decimals and never print a negative zero."""
    text = f"{value:.6f}"
    return "0.000000" if text == "-0.000000" else text


def _count(token: str) -> int:
    # The whole text is ASCII at this point, so isdigit means 0 to 9.
    if not token.isdigit() or int(token) < 1:
        raise ValueError("m and d must be positive integers")
    return int(token)


def solve(text: str) -> str:
    """Read "m d", m feature rows, one label line and one weight line.

    Return two lines: the cost, then the gradient values separated by single
    spaces. Every number has 6 decimals. Raise ValueError for malformed text.
    """
    # float() also accepts underscores and non-ASCII digits, so reject both.
    if not text.isascii() or "_" in text:
        raise ValueError("the input must hold plain ASCII numbers")
    lines = [line for line in text.splitlines() if line.strip()]
    header = lines[0].split() if lines else []
    if len(header) != 2:
        raise ValueError("the first line must hold m and d")
    m, d = _count(header[0]), _count(header[1])
    if len(lines) != m + 3:
        raise ValueError("expected m feature rows, a label line and a weight line")

    rows = []
    for line in lines[1 : m + 1]:
        row = [float(token) for token in line.split()]
        if len(row) != d:
            raise ValueError("every feature row must hold d numbers")
        rows.append(np.array(row))  # far smaller than a list of Python floats
    label_tokens = lines[m + 1].split()
    if any(token not in ("0", "1") for token in label_tokens):
        raise ValueError("every label must be 0 or 1")
    y = [int(token) for token in label_tokens]
    w = [float(token) for token in lines[m + 2].split()]

    cost = compute_cost(rows, y, w)
    gradient = compute_gradient(rows, y, w)
    return _fixed(cost) + "\n" + " ".join(_fixed(value) for value in gradient)
