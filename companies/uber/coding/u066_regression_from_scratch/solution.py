"""u066: linear and logistic regression from scratch.

The first part is the reported NumPy form. The second part is the practice form in plain Python.
Shapes used in the comments: n rows, d features, X is (n, d), y is (n,), w is (d,), b is one number.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from numbers import Real
from typing import Callable, Iterable, Optional, Sequence

import numpy as np

# ================================================================ reported form, with NumPy


def _features(X: np.ndarray) -> np.ndarray:
    """Return X as a float array of shape (n, d), or raise ValueError."""
    try:
        array = np.asarray(X, dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError("X must be a numeric array") from exc
    if array.ndim != 2 or array.size == 0:
        raise ValueError(f"X must have shape (n, d) with n, d >= 1, got {array.shape}")
    if not np.isfinite(array).all():
        raise ValueError("X must not hold NaN or infinity")
    return array


def _pairs(X: np.ndarray, y: np.ndarray, binary: bool) -> tuple[np.ndarray, np.ndarray]:
    """Return X and y as float arrays of shapes (n, d) and (n,), or raise ValueError."""
    rows = _features(X)
    try:
        targets = np.asarray(y, dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError("y must be a numeric array") from exc
    # A y of shape (n, 1) would turn the error X @ w + b - y into an (n, n) matrix.
    if targets.shape != (len(rows),):
        raise ValueError(f"y must have shape ({len(rows)},), got {targets.shape}")
    if not np.isfinite(targets).all():
        raise ValueError("y must not hold NaN or infinity")
    if binary and not np.isin(targets, (0.0, 1.0)).all():
        raise ValueError("every label must be 0 or 1")
    return rows, targets


@dataclass(frozen=True)
class _Settings:
    lr: float
    epochs: int
    batch_size: Optional[int]
    l2: float
    tol: Optional[float]
    seed: int

    def __post_init__(self) -> None:
        if not (math.isfinite(self.lr) and self.lr > 0):
            raise ValueError("lr must be positive and finite")
        if not _is_int(self.epochs, 0):
            raise ValueError("epochs must be an integer that is at least 0")
        if self.batch_size is not None and not _is_int(self.batch_size, 1):
            raise ValueError("batch_size must be None or an integer that is at least 1")
        if not (math.isfinite(self.l2) and self.l2 >= 0):
            raise ValueError("l2 must be finite and at least 0")
        if self.tol is not None and not (math.isfinite(self.tol) and self.tol >= 0):
            raise ValueError("tol must be None, or finite and at least 0")


def _is_int(value: object, least: int) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= least


def _train(
    X: np.ndarray,
    y: np.ndarray,
    cfg: _Settings,
    row_loss: Callable[[np.ndarray, np.ndarray], np.ndarray],
    row_slope: Callable[[np.ndarray, np.ndarray], np.ndarray],
) -> tuple[np.ndarray, float, list[float]]:
    """Run gradient descent from zero. Return w, b and the objective after each epoch.

    row_slope is the derivative of row_loss with respect to the score X @ w + b. These two
    functions are the only difference between linear and logistic regression.
    """
    n, d = X.shape
    size = n if cfg.batch_size is None else min(cfg.batch_size, n)
    rng = np.random.default_rng(cfg.seed)
    w, b = np.zeros(d), 0.0

    def objective() -> float:
        value = float(np.mean(row_loss(X @ w + b, y))) + 0.5 * cfg.l2 * float(w @ w)
        if not (math.isfinite(value) and math.isfinite(b) and np.isfinite(w).all()):
            raise FloatingPointError("training diverged, so use a smaller lr")
        return value

    with np.errstate(over="ignore", invalid="ignore"):  # objective() reports divergence
        history = [objective()]
        for _ in range(cfg.epochs):
            # A fresh order each epoch makes every batch a random sample of the rows.
            order = np.arange(n) if size == n else rng.permutation(n)
            for start in range(0, n, size):
                batch = order[start:start + size]  # the last batch can be smaller
                error = row_slope(X[batch] @ w + b, y[batch])
                # Both gradients come from the old w and b.
                grad_w = X[batch].T @ error / len(batch) + cfg.l2 * w
                grad_b = float(error.sum()) / len(batch)
                w = w - cfg.lr * grad_w
                b -= cfg.lr * grad_b
            history.append(objective())
            if cfg.tol is not None and abs(history[-2] - history[-1]) <= cfg.tol:
                break
    return w, b, history


def _apply(X: np.ndarray, w: Optional[np.ndarray], b: float) -> np.ndarray:
    """Return X @ w + b for checked features, or raise when the model does not fit them."""
    if w is None:
        raise RuntimeError("call fit first")
    rows = _features(X)
    if rows.shape[1] != len(w):
        raise ValueError(f"the model has {len(w)} features, but X has {rows.shape[1]}")
    return rows @ w + b


class LinearRegressionGD:
    """Predicts a number as X @ w + b, trained on the mean squared error.

    After fit, w has shape (d,), b is a number, and history holds the objective before training
    and after each epoch. The objective is loss plus (l2 / 2) times the sum of squared weights.
    """

    def __init__(
        self,
        lr: float = 0.01,
        epochs: int = 1000,
        batch_size: Optional[int] = None,
        l2: float = 0.0,
        tol: Optional[float] = None,
        seed: int = 0,
    ) -> None:
        self._settings = _Settings(lr, epochs, batch_size, l2, tol, seed)
        self.w: Optional[np.ndarray] = None
        self.b = 0.0
        self.history: list[float] = []

    @staticmethod
    def _row_loss(score: np.ndarray, target: np.ndarray) -> np.ndarray:
        return (score - target) ** 2

    def fit(self, X: np.ndarray, y: np.ndarray) -> None:
        """Learn w and b from rows X and targets y, starting from zero.

        One epoch uses every row once. Each update uses batch_size rows, or all rows when it is
        None. Training stops after epochs, or earlier when tol is set and one epoch changed the
        objective by at most tol. Raise ValueError for bad input, and FloatingPointError when
        training diverges.
        """
        X, y = _pairs(X, y, binary=False)
        self.w, self.b, self.history = _train(
            X, y, self._settings, self._row_loss,
            row_slope=lambda score, target: 2.0 * (score - target),
        )

    def predict(self, X: np.ndarray) -> np.ndarray:
        """Return X @ w + b, one number per row."""
        return _apply(X, self.w, self.b)

    def loss(self, X: np.ndarray, y: np.ndarray) -> float:
        """Return the mean of (prediction - target) squared, without any penalty."""
        X, y = _pairs(X, y, binary=False)
        return float(np.mean(self._row_loss(_apply(X, self.w, self.b), y)))


class LogisticRegressionGD:
    """Predicts the probability of label 1, trained on the mean log loss.

    The settings, w, b and history mean the same as in LinearRegressionGD.
    """

    def __init__(
        self,
        lr: float = 0.01,
        epochs: int = 1000,
        batch_size: Optional[int] = None,
        l2: float = 0.0,
        tol: Optional[float] = None,
        seed: int = 0,
    ) -> None:
        self._settings = _Settings(lr, epochs, batch_size, l2, tol, seed)
        self.w: Optional[np.ndarray] = None
        self.b = 0.0
        self.history: list[float] = []

    @staticmethod
    def sigmoid(z: np.ndarray) -> np.ndarray:
        """Return 1 / (1 + exp(-z)) for each entry. The result is finite for every finite z."""
        # exp(-z) overflows below about z = -709, so z is limited first.
        return 1.0 / (1.0 + np.exp(-np.clip(z, -500, 500)))

    @staticmethod
    def _row_loss(score: np.ndarray, label: np.ndarray) -> np.ndarray:
        # A probability of exactly 0 or 1 would put log(0) into the loss.
        p = np.clip(LogisticRegressionGD.sigmoid(score), 1e-12, 1 - 1e-12)
        return -(label * np.log(p) + (1 - label) * np.log(1 - p))

    def fit(self, X: np.ndarray, y: np.ndarray) -> None:
        """Learn w and b from rows X and labels y, which must be 0 or 1.

        The training rules and the errors are the same as in LinearRegressionGD.fit.
        """
        X, y = _pairs(X, y, binary=True)
        self.w, self.b, self.history = _train(
            X, y, self._settings, self._row_loss,
            row_slope=lambda score, label: self.sigmoid(score) - label,
        )

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Return the modeled probability of label 1, one number per row."""
        return self.sigmoid(_apply(X, self.w, self.b))

    def loss(self, X: np.ndarray, y: np.ndarray) -> float:
        """Return the mean log loss, without any penalty.

        Each probability is limited to [1e-12, 1 - 1e-12] before the logarithm.
        """
        X, y = _pairs(X, y, binary=True)
        return float(np.mean(self._row_loss(_apply(X, self.w, self.b), y)))

    def predict(self, X: np.ndarray, threshold: float = 0.5) -> np.ndarray:
        """Return 1 for each row whose probability is at least threshold, else 0."""
        if not 0 <= threshold <= 1:
            raise ValueError("threshold must lie in [0, 1]")
        return (self.predict_proba(X) >= threshold).astype(int)


def fit_normal_equations(
    X: np.ndarray, y: np.ndarray, l2: float = 0.0
) -> tuple[np.ndarray, float]:
    """Return the (w, b) with the smallest mean squared error plus (l2 / 2) * sum(w ** 2).

    The answer comes from one direct solve. b is not penalized. Raise ValueError for bad input,
    or when l2 is 0 and more than one (w, b) is best.
    """
    X, y = _pairs(X, y, binary=False)
    if not (math.isfinite(l2) and l2 >= 0):
        raise ValueError("l2 must be finite and at least 0")
    n, d = X.shape
    # Subtract the first row before the mean, so that a constant column becomes exactly zero.
    centered = X - X[0]
    centered = centered - centered.mean(axis=0)
    if l2 == 0:
        spread = np.sqrt((centered ** 2).sum(axis=0))
        if (spread == 0).any() or np.linalg.matrix_rank(centered / spread, tol=1e-5) < d:
            raise ValueError("the best weights are not unique for this data")
    gram = centered.T @ centered + 0.5 * n * l2 * np.eye(d)
    w = np.linalg.solve(gram, centered.T @ (y - y.mean()))
    return w, float(y.mean() - X.mean(axis=0) @ w)


# ================================================================ practice form, plain Python

Vector = list[float]
Matrix = list[list[float]]

# After every feature is scaled to unit length, a pivot is the share of a feature's spread that
# the earlier features do not explain. A share at or below this limit counts as zero.
_PIVOT_LIMIT = 1e-10


# ---------------------------------------------------------------- input checks


def _number(value: object, name: str) -> float:
    """Return value as a finite float. A bool, a string or a nested list is refused."""
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"{name} must hold real numbers, got {value!r}")
    try:
        number = float(value)
    except OverflowError as exc:
        raise ValueError(f"{name} holds a number that is too large") from exc
    if not math.isfinite(number):
        raise ValueError(f"{name} must not hold NaN or infinity")
    return number


def _vector(values: Iterable[object], name: str) -> Vector:
    try:
        items = list(values)
    except TypeError as exc:
        raise ValueError(f"{name} must be a sequence of numbers") from exc
    if not items:
        raise ValueError(f"{name} must not be empty")
    return [_number(item, name) for item in items]


def _matrix(X: Iterable[Iterable[object]]) -> Matrix:
    try:
        rows = [_vector(row, "a row of X") for row in X]
    except TypeError as exc:
        raise ValueError("X must be a sequence of rows") from exc
    if not rows:
        raise ValueError("X must have at least one row")
    if any(len(row) != len(rows[0]) for row in rows):
        raise ValueError("every row of X must have the same number of features")
    return rows


def _training_data(X: Sequence[Sequence[float]], y: Sequence[float]) -> tuple[Matrix, Vector]:
    rows, targets = _matrix(X), _vector(y, "y")
    if len(rows) != len(targets):
        raise ValueError(f"X has {len(rows)} rows, but y has {len(targets)} values")
    return rows, targets


def _model(weights: Sequence[float], intercept: float, d: int) -> tuple[Vector, float]:
    checked = _vector(weights, "weights")
    if len(checked) != d:
        raise ValueError(f"there are {len(checked)} weights, but X has {d} features")
    return checked, _number(intercept, "intercept")


def _nonnegative(value: float, name: str) -> float:
    number = _number(value, name)
    if number < 0:
        raise ValueError(f"{name} must be zero or positive")
    return number


def _check_labels(labels: Vector) -> None:
    if any(label not in (0.0, 1.0) for label in labels):
        raise ValueError("every label must be 0 or 1")


# ---------------------------------------------------------------- small linear algebra


def _dot(a: Vector, b: Vector) -> float:
    return sum(p * q for p, q in zip(a, b))


def _solve(gram: Matrix, cross: Vector) -> Vector:
    """Solve gram * w = cross for a symmetric d by d gram, or raise ValueError."""
    d = len(cross)
    if not all(math.isfinite(v) for v in [*cross, *(v for row in gram for v in row)]):
        raise ValueError("the values are too large for double precision")
    # Scale every feature to unit length, so that units (metres or kilometres) do not decide
    # whether the system looks singular. A feature with no spread keeps the scale 1.
    scale = [math.sqrt(gram[j][j]) or 1.0 for j in range(d)]
    # Augmented matrix [scaled gram | scaled cross].
    a = [[gram[i][j] / scale[i] / scale[j] for j in range(d)] + [cross[i] / scale[i]]
         for i in range(d)]
    # Elimination without row swaps is stable here, because the matrix is symmetric and has no
    # negative eigenvalue. A pivot that is nearly zero shows a dependent feature.
    for k in range(d):
        if a[k][k] <= _PIVOT_LIMIT:
            raise ValueError("the best weights are not unique for this data")
        for i in range(k + 1, d):
            factor = a[i][k] / a[k][k]
            for j in range(k, d + 1):
                a[i][j] -= factor * a[k][j]
    solution = [0.0] * d
    for k in reversed(range(d)):  # back substitution
        known = sum(a[k][j] * solution[j] for j in range(k + 1, d))
        solution[k] = (a[k][d] - known) / a[k][k]
    return [value / s for value, s in zip(solution, scale)]


# ---------------------------------------------------------------- the shared training loop


def _descend(
    rows: Matrix,
    targets: Vector,
    row_loss: Callable[[float, float], float],
    row_slope: Callable[[float, float], float],
    lr: float,
    n_iter: int,
    l2: float,
    tol: float,
) -> tuple[Vector, float, list[float]]:
    """Minimize mean(row_loss(score, target)) + l2/2 * |w|^2 from zero parameters.

    row_slope is the derivative of row_loss with respect to the score. It is the only part
    of the gradient that differs between linear and logistic regression.
    """
    lr = _number(lr, "lr")
    if lr <= 0:
        raise ValueError("lr must be positive")
    l2, tol = _nonnegative(l2, "l2"), _nonnegative(tol, "tol")
    if isinstance(n_iter, bool) or not isinstance(n_iter, int) or n_iter < 0:
        raise ValueError("n_iter must be an integer that is at least 0")

    n, d = len(rows), len(rows[0])
    w, b = [0.0] * d, 0.0

    def forward() -> tuple[Vector, float]:
        scores = [_dot(row, w) + b for row in rows]
        loss = sum(row_loss(s, t) for s, t in zip(scores, targets)) / n
        if l2:
            loss += 0.5 * l2 * _dot(w, w)
        if not all(math.isfinite(v) for v in (loss, b, *w)):
            raise FloatingPointError("training diverged, so use a smaller lr")
        return scores, loss

    scores, loss = forward()
    losses = [loss]
    for _ in range(n_iter):
        slopes = [row_slope(s, t) for s, t in zip(scores, targets)]
        grad_w = [sum(g * row[j] for g, row in zip(slopes, rows)) / n + l2 * w[j]
                  for j in range(d)]
        grad_b = sum(slopes) / n
        if max(abs(grad_b), *(abs(g) for g in grad_w)) <= tol:
            break
        # Both gradients come from the old parameters.
        w = [weight - lr * g for weight, g in zip(w, grad_w)]
        b -= lr * grad_b
        scores, loss = forward()
        losses.append(loss)
    return w, b, losses


# ---------------------------------------------------------------- the two linear fits


def fit_linear(X: Sequence[Sequence[float]], y: Sequence[float]) -> tuple[Vector, float]:
    """Return (weights, intercept) with the smallest sum of squared errors.

    Raise ValueError for bad input, or when more than one answer is best.
    """
    return fit_ridge(X, y, 0.0)


def fit_linear_gd(
    X: Sequence[Sequence[float]],
    y: Sequence[float],
    lr: float = 0.1,
    n_iter: int = 1000,
    tol: float = 0.0,
) -> tuple[Vector, float, list[float]]:
    """Return (weights, intercept, losses) after at most n_iter full-data steps from zero.

    The loss is the mean squared error. losses holds the loss at the start and after every step
    taken. No further step is taken once every entry of the gradient has absolute value at most
    tol. Raise ValueError for bad input and FloatingPointError when training diverges.
    """
    rows, targets = _training_data(X, y)
    return _descend(
        rows, targets,
        row_loss=lambda score, target: (score - target) * (score - target),
        row_slope=lambda score, target: 2.0 * (score - target),
        lr=lr, n_iter=n_iter, l2=0.0, tol=tol,
    )


def predict(X: Sequence[Sequence[float]], weights: Sequence[float], intercept: float) -> Vector:
    """Return one number per row of X: the row times the weights, plus the intercept."""
    rows = _matrix(X)
    w, b = _model(weights, intercept, len(rows[0]))
    return [_dot(row, w) + b for row in rows]


# ---------------------------------------------------------------- logistic regression


def sigmoid(z: float) -> float:
    """Return 1 / (1 + exp(-z)), with no overflow for any finite z."""
    small = math.exp(-abs(z))  # in [0, 1], so it cannot overflow
    return (1.0 if z >= 0 else small) / (1.0 + small)


def _log_loss(score: float, label: float) -> float:
    """Return -log(probability of the true label), computed from the score."""
    t = -score if label == 1.0 else score
    return max(t, 0.0) + math.log1p(math.exp(-abs(t)))  # log(1 + exp(t))


def logistic_loss(
    X: Sequence[Sequence[float]],
    y: Sequence[int],
    weights: Sequence[float],
    intercept: float,
    l2: float = 0.0,
) -> float:
    """Return the mean negative log-probability of the true labels plus the penalty.

    The penalty is (l2 / 2) times the sum of squared weights.
    """
    rows, labels = _training_data(X, y)
    _check_labels(labels)
    w, b = _model(weights, intercept, len(rows[0]))
    l2 = _nonnegative(l2, "l2")
    data_loss = sum(_log_loss(_dot(row, w) + b, label) for row, label in zip(rows, labels))
    return data_loss / len(rows) + (0.5 * l2 * _dot(w, w) if l2 else 0.0)


def fit_logistic(
    X: Sequence[Sequence[float]],
    y: Sequence[int],
    lr: float = 0.1,
    n_iter: int = 1000,
    l2: float = 0.0,
    tol: float = 0.0,
) -> tuple[Vector, float, list[float]]:
    """Return (weights, intercept, losses) after at most n_iter full-data steps from zero.

    The loss is logistic_loss. The other rules are the rules of fit_linear_gd.
    """
    rows, labels = _training_data(X, y)
    _check_labels(labels)
    return _descend(
        rows, labels,
        row_loss=_log_loss,
        row_slope=lambda score, label: sigmoid(score) - label,
        lr=lr, n_iter=n_iter, l2=l2, tol=tol,
    )


def predict_proba(
    X: Sequence[Sequence[float]], weights: Sequence[float], intercept: float
) -> Vector:
    """Return the modeled probability of label 1 for each row of X."""
    return [sigmoid(score) for score in predict(X, weights, intercept)]


def predict_label(
    X: Sequence[Sequence[float]],
    weights: Sequence[float],
    intercept: float,
    threshold: float = 0.5,
) -> list[int]:
    """Return 1 for each row whose probability is at least threshold, and 0 for the others."""
    threshold = _number(threshold, "threshold")
    if not 0 <= threshold <= 1:
        raise ValueError("threshold must lie in [0, 1]")
    return [int(p >= threshold) for p in predict_proba(X, weights, intercept)]


# ---------------------------------------------------------------- a penalty


def fit_ridge(
    X: Sequence[Sequence[float]], y: Sequence[float], penalty: float
) -> tuple[Vector, float]:
    """Return (weights, intercept) with the smallest penalized error.

    The penalized error is the sum of squared errors plus penalty times the sum of squared
    weights. The intercept is not penalized. Raise ValueError for bad input, for a negative
    penalty, or when more than one answer is best.
    """
    rows, targets = _training_data(X, y)
    penalty = _nonnegative(penalty, "penalty")
    n, d = len(rows), len(rows[0])
    # Subtract the first row before taking means. A constant column then becomes exactly zero,
    # and a large common offset does not use up the digits of the mean.
    first, first_y = rows[0], targets[0]
    columns = [[row[j] - first[j] for row in rows] for j in range(d)]
    means = [sum(column) / n for column in columns]
    columns = [[v - m for v in column] for column, m in zip(columns, means)]
    mean_y = sum(t - first_y for t in targets) / n
    centered_y = [t - first_y - mean_y for t in targets]

    gram = [[_dot(p, q) for q in columns] for p in columns]
    for j in range(d):
        gram[j][j] += penalty
    weights = _solve(gram, [_dot(column, centered_y) for column in columns])
    row_mean = [f + m for f, m in zip(first, means)]
    return weights, first_y + mean_y - _dot(row_mean, weights)


# ---------------------------------------------------------------- streaming rows


def fit_linear_stream(pairs: Iterable[tuple[Sequence[float], float]]) -> tuple[Vector, float]:
    """Return fit_linear of all rows, given as an iterable of (row, target) pairs.

    The iterable is read once, and only one row is held at a time. Raise ValueError when it is
    empty, when the rows differ in length, or when more than one answer is best.
    """
    count, d = 0, 0
    mean_x: Vector = []
    mean_y = 0.0
    gram: Matrix = []
    cross: Vector = []
    for raw_row, raw_target in pairs:
        row, target = _vector(raw_row, "a row of X"), _number(raw_target, "y")
        if count == 0:
            d = len(row)
            mean_x, cross = [0.0] * d, [0.0] * d
            gram = [[0.0] * d for _ in range(d)]
        elif len(row) != d:
            raise ValueError("every row must have the same number of features")
        count += 1
        before = [v - m for v, m in zip(row, mean_x)]  # distance to the old mean
        mean_x = [m + gap / count for m, gap in zip(mean_x, before)]
        mean_y += (target - mean_y) / count
        # Old gap times new gap is exactly what one row adds to the centered sums.
        after_y = target - mean_y
        share = (count - 1) / count  # new gap = old gap * share
        for i in range(d):
            cross[i] += before[i] * after_y
            for j in range(d):
                gram[i][j] += before[i] * before[j] * share
    if count == 0:
        raise ValueError("at least one row is required")
    weights = _solve(gram, cross)
    return weights, mean_y - _dot(mean_x, weights)


# ---------------------------------------------------------------- a safe learning rate


def safe_learning_rate(X: Sequence[Sequence[float]]) -> float:
    """Return 1 / (2 * (1 + s)), where s is the mean over the rows of the sum of squared entries."""
    rows = _matrix(X)
    mean_square = sum(_dot(row, row) for row in rows) / len(rows)
    if not math.isfinite(mean_square):
        raise ValueError("the values are too large for double precision")
    return 1.0 / (2.0 * (1.0 + mean_square))


if __name__ == "__main__":
    model = LinearRegressionGD(epochs=5000)
    model.fit(np.array([[1.0], [2.0], [3.0]]), np.array([2.0, 4.0, 6.0]))
    print(model.w, model.b)
    print(fit_linear([[0], [1], [2]], [1, 3, 5]))
