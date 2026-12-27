"""Regression from scratch, in plain Python with the standard library only.

Shapes used in the comments: n rows, d features. X is a list of n rows, and each row is a list
of d numbers. A fitted model is a list of d weights and one intercept.
"""
from __future__ import annotations

import math
from numbers import Real
from typing import Callable, Iterable, Sequence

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


# ---------------------------------------------------------------- base problem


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


# ---------------------------------------------------------------- variant 1: logistic regression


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


# ---------------------------------------------------------------- variant 2: a penalty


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


# ---------------------------------------------------------------- variant 3: streaming rows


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


# ---------------------------------------------------------------- follow-up 1


def safe_learning_rate(X: Sequence[Sequence[float]]) -> float:
    """Return 1 / (2 * (1 + s)), where s is the mean over the rows of the sum of squared entries."""
    rows = _matrix(X)
    mean_square = sum(_dot(row, row) for row in rows) / len(rows)
    if not math.isfinite(mean_square):
        raise ValueError("the values are too large for double precision")
    return 1.0 / (2.0 * (1.0 + mean_square))


if __name__ == "__main__":
    print(fit_linear([[0], [1], [2]], [1, 3, 5]))
    print(fit_linear_gd([[0], [1], [2]], [1, 3, 5], n_iter=1))
    print(fit_logistic([[0], [2]], [0, 1], lr=1.0, n_iter=1))
