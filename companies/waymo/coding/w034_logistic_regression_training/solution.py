"""Binary and multiclass logistic regression trained with gradient descent, in NumPy.

No function loops over rows, features or classes. The only Python loops run over training
steps, because each step depends on the one before it.

Shapes used in the comments: n rows, d features, K classes.
"""
from __future__ import annotations

import operator

import numpy as np

# ---------------------------------------------------------------- input checks


def _as_array(values, name: str, ndim: int) -> np.ndarray:
    """Return values as a finite, non-empty float64 array with ndim axes."""
    array = np.asarray(values, dtype=np.float64)
    if array.ndim != ndim or array.size == 0:
        raise ValueError(f"{name} must be a non-empty {ndim}-D array, got shape {array.shape}")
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


def _check_rates(lr: float, l2: float, tol: float = 0.0) -> None:
    # The comparisons are written so that NaN fails them as well.
    if not 0 < lr < np.inf:
        raise ValueError("lr must be positive and finite")
    _check_nonnegative(l2, "l2")
    _check_nonnegative(tol, "tol")


def _check_nonnegative(value: float, name: str) -> None:
    if not 0 <= value < np.inf:
        raise ValueError(f"{name} must be zero or positive, and finite")


def _check_binary(X, y) -> tuple[np.ndarray, np.ndarray]:
    X = _as_array(X, "X", 2)
    y = _as_array(y, "y", 1)  # an (n, 1) column would broadcast to (n, n) later
    if y.shape[0] != X.shape[0]:
        raise ValueError(f"X has {X.shape[0]} rows, but y has {y.shape[0]} labels")
    if not ((y == 0) | (y == 1)).all():
        raise ValueError("every label must be 0 or 1")
    return X, y


def _check_params(w, b, d: int) -> tuple[np.ndarray, float]:
    w = _as_array(w, "w", 1)
    if w.shape[0] != d:
        raise ValueError(f"w has {w.shape[0]} entries, but X has {d} columns")
    return w, float(_as_array(b, "b", 0))


# ---------------------------------------------------------------- binary core


def _penalty(w: np.ndarray, l2: float) -> float:
    # Skip the sum when l2 is 0, because an overflowing sum would give 0 * inf = NaN.
    return 0.5 * l2 * float((w * w).sum()) if l2 else 0.0


def _loss(z: np.ndarray, y: np.ndarray, w: np.ndarray, l2: float) -> float:
    """Mean loss from the raw scores z, plus the penalty."""
    margin = np.where(y == 1, z, -z)  # positive when the score has the right sign
    # logaddexp(0, -m) is log(1 + exp(-m)). It never forms a probability that rounds to 0.
    return float(np.logaddexp(0.0, -margin).mean() + _penalty(w, l2))


def _gradient(X: np.ndarray, z: np.ndarray, y: np.ndarray, w: np.ndarray, l2: float) -> tuple[np.ndarray, float]:
    residual = sigmoid(z) - y  # (n,)
    return residual @ X / X.shape[0] + l2 * w, float(residual.mean())


def _require_finite(loss: float) -> float:
    if not np.isfinite(loss):
        raise FloatingPointError("training diverged, so use a smaller lr")
    return loss


# ---------------------------------------------------------------- public API


def sigmoid(z: np.ndarray) -> np.ndarray:
    """Return 1 / (1 + exp(-z)) for each entry of z, with no overflow for any finite z."""
    z = np.asarray(z, dtype=np.float64)
    small = np.exp(-np.abs(z))  # in [0, 1], so it cannot overflow
    return np.where(z >= 0, 1.0, small) / (1.0 + small)


def logistic_loss(X: np.ndarray, y: np.ndarray, w: np.ndarray, b: float, l2: float = 0.0) -> float:
    """Return the mean negative log-likelihood plus (l2 / 2) times the sum of squares of w."""
    X, y = _check_binary(X, y)
    w, b = _check_params(w, b, X.shape[1])
    _check_nonnegative(l2, "l2")
    return _loss(X @ w + b, y, w, l2)


def logistic_gradient(X: np.ndarray, y: np.ndarray, w: np.ndarray, b: float,
                      l2: float = 0.0) -> tuple[np.ndarray, float]:
    """Return (dw, db), the derivatives of logistic_loss, where dw has shape (d,)."""
    X, y = _check_binary(X, y)
    w, b = _check_params(w, b, X.shape[1])
    _check_nonnegative(l2, "l2")
    return _gradient(X, X @ w + b, y, w, l2)


def fit_logistic(X: np.ndarray, y: np.ndarray, lr: float = 0.1, n_iter: int = 1000,
                 l2: float = 0.0, tol: float = 0.0) -> tuple[np.ndarray, float, list[float]]:
    """Return (w, b, losses) after at most n_iter full-data steps from zero parameters.

    losses holds the loss at the start and after every step taken. No further step is taken
    once every entry of the gradient has absolute value at most tol.
    """
    X, y = _check_binary(X, y)
    _check_rates(lr, l2, tol)
    n_iter = _as_count(n_iter, "n_iter", 0)
    w, b = np.zeros(X.shape[1]), 0.0
    with np.errstate(over="ignore", invalid="ignore"):  # _require_finite reports overflow
        z = X @ w + b
        losses = [_require_finite(_loss(z, y, w, l2))]
        for _ in range(n_iter):
            dw, db = _gradient(X, z, y, w, l2)
            if max(np.abs(dw).max(), abs(db)) <= tol:
                break
            w, b = w - lr * dw, b - lr * db  # both derivatives come from the old parameters
            z = X @ w + b  # one forward pass serves this loss and the next gradient
            losses.append(_require_finite(_loss(z, y, w, l2)))
    return w, b, losses


def predict_proba(X: np.ndarray, w: np.ndarray, b: float) -> np.ndarray:
    """Return the (n,) modeled probabilities that each label is 1."""
    X = _as_array(X, "X", 2)
    w, b = _check_params(w, b, X.shape[1])
    return sigmoid(X @ w + b)


def predict_label(X: np.ndarray, w: np.ndarray, b: float, threshold: float = 0.5) -> np.ndarray:
    """Return (n,) integer labels, with 1 where the probability is at least threshold."""
    if not 0 <= threshold <= 1:
        raise ValueError("threshold must lie in [0, 1]")
    return (predict_proba(X, w, b) >= threshold).astype(np.int64)


def fit_minibatch(X: np.ndarray, y: np.ndarray, lr: float, n_epochs: int, batch_size: int,
                  l2: float = 0.0, seed: int | None = None) -> tuple[np.ndarray, float, list[float]]:
    """Variant 1: Return (w, b, losses) after n_epochs passes that take one step per batch.

    losses holds the full-data loss at the start and after every pass.
    """
    X, y = _check_binary(X, y)
    _check_rates(lr, l2)
    n_epochs = _as_count(n_epochs, "n_epochs", 0)
    batch_size = _as_count(batch_size, "batch_size", 1)
    rng = np.random.default_rng(seed)
    n = X.shape[0]
    w, b = np.zeros(X.shape[1]), 0.0
    with np.errstate(over="ignore", invalid="ignore"):
        losses = [_require_finite(_loss(X @ w + b, y, w, l2))]
        for _ in range(n_epochs):
            order = rng.permutation(n)  # every row is used exactly once per pass
            for start in range(0, n, batch_size):
                rows = order[start:start + batch_size]  # the last batch may be short
                dw, db = _gradient(X[rows], X[rows] @ w + b, y[rows], w, l2)
                w, b = w - lr * dw, b - lr * db
            losses.append(_require_finite(_loss(X @ w + b, y, w, l2)))
    return w, b, losses


def fit_softmax(X: np.ndarray, y: np.ndarray, n_classes: int, lr: float = 0.1, n_iter: int = 1000,
                l2: float = 0.0) -> tuple[np.ndarray, np.ndarray, list[float]]:
    """Variant 2: Return (W, b, losses) for labels 0 to n_classes - 1, after n_iter full-data steps.

    W has shape (d, n_classes) and b has shape (n_classes,). Both start at zero. losses holds
    the loss at the start and after every step.
    """
    X = _as_array(X, "X", 2)
    K = _as_count(n_classes, "n_classes", 2)
    y = np.asarray(y)
    if y.shape != (X.shape[0],) or y.dtype.kind not in "iu":
        raise ValueError("y must be a 1-D integer array with one label per row of X")
    if y.min() < 0 or y.max() >= K:  # a negative label would index from the end
        raise ValueError(f"labels must lie in 0..{K - 1}")
    _check_rates(lr, l2)
    n_iter = _as_count(n_iter, "n_iter", 0)

    n = X.shape[0]
    rows = np.arange(n)
    W, b = np.zeros((X.shape[1], K)), np.zeros(K)

    def forward() -> tuple[np.ndarray, float]:
        """Return the (n, K) probabilities and the penalized loss."""
        Z = X @ W + b
        gap = Z - Z[rows, y][:, None]  # score minus the true class score
        top = gap.max(axis=1, keepdims=True)
        scaled = np.exp(gap - top)  # the largest entry of each row is 1
        total = scaled.sum(axis=1, keepdims=True)
        loss = (top + np.log(total)).mean() + _penalty(W, l2)
        return scaled / total, _require_finite(float(loss))

    with np.errstate(over="ignore", invalid="ignore"):
        P, loss = forward()
        losses = [loss]
        for _ in range(n_iter):
            P[rows, y] -= 1.0  # P is now the (n, K) residual
            W, b = W - lr * (X.T @ P / n + l2 * W), b - lr * P.mean(axis=0)
            P, loss = forward()
            losses.append(loss)
    return W, b, losses


def predict_class(X: np.ndarray, W: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Variant 2: Return the (n,) index of the most probable class. The lower index wins a tie."""
    X, W, b = _as_array(X, "X", 2), _as_array(W, "W", 2), _as_array(b, "b", 1)
    if W.shape != (X.shape[1], b.shape[0]):
        raise ValueError("the shapes of X, W and b do not match")
    return (X @ W + b).argmax(axis=1)


def safe_learning_rate(X: np.ndarray, l2: float = 0.0) -> float:
    """Follow-up 1: Return 1 / (m / 4 + l2).

    m is the largest eigenvalue of A^T A / n, where A is X with an extra column of ones.
    """
    X = _as_array(X, "X", 2)
    _check_nonnegative(l2, "l2")
    A = np.column_stack([X, np.ones(X.shape[0])])
    # The largest squared singular value of A is the largest eigenvalue of A^T A.
    m = np.linalg.norm(A, 2) ** 2 / X.shape[0]
    return float(1.0 / (m / 4.0 + l2))


if __name__ == "__main__":
    print(fit_logistic([[0.0], [2.0]], [0, 1], lr=1.0, n_iter=1))
