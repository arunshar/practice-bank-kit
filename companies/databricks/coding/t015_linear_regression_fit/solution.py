"""Linear regression trained with hand-written gradient descent, standard library only.

The model for one feature is: prediction = slope * x + intercept. The loss is the mean of the
squared errors. In the comments, n is the number of rows and error means prediction - target.
"""
from __future__ import annotations

import math
from numbers import Real
from typing import Iterable, NamedTuple, Sequence

Vector = list[float]


class EarlyStopResult(NamedTuple):
    """The parameters after step best_step, and the validation losses from step 0 on."""

    slope: float
    intercept: float
    best_step: int
    val_losses: list[float]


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


def _numbers(values: Iterable[object], name: str, allow_empty: bool = False) -> Vector:
    try:
        items = list(values)
    except TypeError as exc:
        raise ValueError(f"{name} must be a sequence of numbers") from exc
    if not items and not allow_empty:
        raise ValueError(f"{name} must not be empty")
    return [_number(item, name) for item in items]


def _pairs(xs: Iterable[object], ys: Iterable[object], allow_empty: bool = False
           ) -> tuple[Vector, Vector]:
    x, y = _numbers(xs, "xs", allow_empty), _numbers(ys, "ys", allow_empty)
    if len(x) != len(y):  # zip would drop the extra rows without a word
        raise ValueError(f"there are {len(x)} inputs but {len(y)} targets")
    return x, y


def _positive(value: object, name: str) -> float:
    number = _number(value, name)
    if number <= 0:
        raise ValueError(f"{name} must be positive")
    return number


def _nonnegative(value: object, name: str) -> float:
    number = _number(value, name)
    if number < 0:
        raise ValueError(f"{name} must be zero or positive")
    return number


def _count(value: object, name: str, least: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < least:
        raise ValueError(f"{name} must be an integer that is at least {least}")
    return value


def _check_finite(*values: float) -> None:
    if not all(math.isfinite(v) for v in values):
        raise FloatingPointError("training diverged, so use a smaller lr")


# ---------------------------------------------------------------- loss and gradient


def _loss_and_gradient(x: Vector, y: Vector, slope: float, intercept: float
                       ) -> tuple[float, float, float]:
    """Return (loss, d loss / d slope, d loss / d intercept) from one pass over the rows."""
    n = len(x)
    errors = [slope * a + intercept - t for a, t in zip(x, y)]
    loss = sum(e * e for e in errors) / n
    d_slope = 2.0 * sum(e * a for e, a in zip(errors, x)) / n
    d_intercept = 2.0 * sum(errors) / n
    return loss, d_slope, d_intercept


def mse(xs: Sequence[float], ys: Sequence[float], slope: float, intercept: float) -> float:
    """Return the mean of (slope * x + intercept - y) squared over the rows."""
    x, y = _pairs(xs, ys)
    return _loss_and_gradient(x, y, _number(slope, "slope"), _number(intercept, "intercept"))[0]


def mse_gradient(
    xs: Sequence[float], ys: Sequence[float], slope: float, intercept: float
) -> tuple[float, float]:
    """Return the derivatives of mse, first for the slope and then for the intercept."""
    x, y = _pairs(xs, ys)
    return _loss_and_gradient(x, y, _number(slope, "slope"), _number(intercept, "intercept"))[1:]


# ---------------------------------------------------------------- base problem


def fit_line(
    xs: Sequence[float],
    ys: Sequence[float],
    lr: float = 0.1,
    n_iter: int = 1000,
    tol: float = 0.0,
) -> tuple[float, float, list[float]]:
    """Return (slope, intercept, losses) after at most n_iter full-data steps from zero.

    losses holds the loss at the start and after every step taken. No further step is taken once
    both derivatives have absolute value at most tol. Raise ValueError for bad input and
    FloatingPointError when the loss or a parameter stops being finite.
    """
    x, y = _pairs(xs, ys)
    lr, tol = _positive(lr, "lr"), _nonnegative(tol, "tol")
    n_iter = _count(n_iter, "n_iter", 0)

    slope = intercept = 0.0
    loss, d_slope, d_intercept = _loss_and_gradient(x, y, slope, intercept)
    _check_finite(loss)
    losses = [loss]
    for _ in range(n_iter):
        if max(abs(d_slope), abs(d_intercept)) <= tol:
            break
        # Both derivatives were computed at the old parameters, so the order does not matter.
        slope -= lr * d_slope
        intercept -= lr * d_intercept
        loss, d_slope, d_intercept = _loss_and_gradient(x, y, slope, intercept)
        _check_finite(loss, slope, intercept)
        losses.append(loss)
    return slope, intercept, losses


# ---------------------------------------------------------------- variant 1: many features


def fit_linear(
    X: Sequence[Sequence[float]],
    y: Sequence[float],
    lr: float = 0.1,
    n_iter: int = 1000,
    tol: float = 0.0,
) -> tuple[list[float], float, list[float]]:
    """Return (weights, intercept, losses) for rows with several features.

    The rules are the rules of fit_line, with one weight per feature.
    """
    try:
        rows = [_numbers(row, "a row of X") for row in X]
    except TypeError as exc:
        raise ValueError("X must be a sequence of rows") from exc
    targets = _numbers(y, "y")
    if len(rows) != len(targets):
        raise ValueError(f"X has {len(rows)} rows, but y has {len(targets)} values")
    d = len(rows[0])
    if any(len(row) != d for row in rows):
        raise ValueError("every row of X must have the same number of features")
    lr, tol = _positive(lr, "lr"), _nonnegative(tol, "tol")
    n_iter = _count(n_iter, "n_iter", 0)

    n = len(rows)
    weights, intercept = [0.0] * d, 0.0
    losses: list[float] = []
    while True:
        errors = [sum(w * v for w, v in zip(weights, row)) + intercept - t
                  for row, t in zip(rows, targets)]
        loss = sum(e * e for e in errors) / n
        _check_finite(loss, intercept, *weights)
        losses.append(loss)
        d_weights = [2.0 * sum(e * row[j] for e, row in zip(errors, rows)) / n for j in range(d)]
        d_intercept = 2.0 * sum(errors) / n
        if len(losses) > n_iter or max(abs(d_intercept), *map(abs, d_weights)) <= tol:
            return weights, intercept, losses
        weights = [w - lr * g for w, g in zip(weights, d_weights)]
        intercept -= lr * d_intercept


# ---------------------------------------------------------------- variant 2: early stopping


def fit_line_early_stopping(
    train_xs: Sequence[float],
    train_ys: Sequence[float],
    val_xs: Sequence[float],
    val_ys: Sequence[float],
    lr: float = 0.1,
    max_iter: int = 1000,
    patience: int = 10,
    min_delta: float = 0.0,
) -> EarlyStopResult:
    """Train as fit_line does on the training rows, and stop on the validation loss.

    A step improves when its validation loss is below the best one so far by more than min_delta.
    Training ends after patience steps in a row without an improvement, or after max_iter steps.
    Return the parameters of the last step that improved, where step 0 is the start.
    """
    x, y = _pairs(train_xs, train_ys)
    val_x, val_y = _pairs(val_xs, val_ys)
    lr, min_delta = _positive(lr, "lr"), _nonnegative(min_delta, "min_delta")
    max_iter, patience = _count(max_iter, "max_iter", 0), _count(patience, "patience", 1)

    slope = intercept = 0.0
    best_loss = _loss_and_gradient(val_x, val_y, slope, intercept)[0]
    _check_finite(best_loss)
    best_slope, best_intercept, best_step = slope, intercept, 0
    val_losses = [best_loss]
    for step in range(1, max_iter + 1):
        _, d_slope, d_intercept = _loss_and_gradient(x, y, slope, intercept)
        slope -= lr * d_slope
        intercept -= lr * d_intercept
        val_loss = _loss_and_gradient(val_x, val_y, slope, intercept)[0]
        _check_finite(val_loss, slope, intercept)
        val_losses.append(val_loss)
        if val_loss < best_loss - min_delta:
            best_loss = val_loss
            best_slope, best_intercept, best_step = slope, intercept, step
        elif step - best_step >= patience:
            break
    return EarlyStopResult(best_slope, best_intercept, best_step, val_losses)


# ---------------------------------------------------------------- variant 3: standardized input


def fit_line_standardized(
    xs: Sequence[float],
    ys: Sequence[float],
    lr: float = 0.1,
    n_iter: int = 1000,
    tol: float = 0.0,
) -> tuple[float, float, list[float]]:
    """Run fit_line on z = (x - mean of xs) / (standard deviation of xs) in place of x.

    The standard deviation divides by n. When it is zero, every z is 0. Return (slope, intercept,
    losses), where slope and intercept apply to the original x. Raise FloatingPointError when
    training diverges or when the slope or intercept for the original x is not finite.
    """
    x, y = _pairs(xs, ys)
    n, first = len(x), x[0]
    # Measure from the first value. Equal inputs then give exactly zero spread, and a large
    # common offset does not use up the digits of the mean.
    shifted = [a - first for a in x]
    shift_mean = sum(shifted) / n
    centered = [a - shift_mean for a in shifted]
    largest = max(abs(c) for c in centered)
    if not math.isfinite(largest):
        raise ValueError("the values are too large for double precision")
    # Divide by the largest value before squaring. The square of a tiny value would become 0,
    # and the square of a huge value would become infinity.
    spread = largest * math.sqrt(sum((c / largest) ** 2 for c in centered) / n) if largest else 0.0
    if spread == 0:
        spread = 1.0  # every centered value is 0, so any positive scale gives z = 0
    slope_z, intercept_z, losses = fit_line([c / spread for c in centered], y, lr, n_iter, tol)
    # slope_z * (x - mean) / spread + intercept_z, rewritten as slope * x + intercept
    slope = slope_z / spread
    intercept = intercept_z - slope * (first + shift_mean)
    if not (math.isfinite(slope) and math.isfinite(intercept)):
        raise FloatingPointError("the line is too steep for double precision")
    return slope, intercept, losses


# ---------------------------------------------------------------- variant 4: data read once


def fit_line_from_chunks(
    chunks: Iterable[tuple[Sequence[float], Sequence[float]]],
    lr: float = 0.1,
    n_iter: int = 1000,
) -> tuple[float, float]:
    """Return the slope and intercept of fit_line over the rows of all chunks together.

    Each chunk is a pair (xs, ys) and may be empty. The chunks are read once and not stored.
    Raise ValueError when there are no rows, and FloatingPointError when training diverges.
    """
    lr, n_iter = _positive(lr, "lr"), _count(n_iter, "n_iter", 0)
    n = 0
    sum_x = sum_y = sum_xx = sum_xy = 0.0
    try:
        chunks = iter(chunks)
    except TypeError as exc:
        raise ValueError("chunks must be a sequence of pairs") from exc
    for chunk in chunks:
        try:
            chunk_xs, chunk_ys = chunk
        except (TypeError, ValueError) as exc:
            raise ValueError("every chunk must be a pair (xs, ys)") from exc
        x, y = _pairs(chunk_xs, chunk_ys, allow_empty=True)
        n += len(x)
        sum_x += sum(x)
        sum_y += sum(y)
        sum_xx += sum(a * a for a in x)
        sum_xy += sum(a * t for a, t in zip(x, y))
    if n == 0:
        raise ValueError("at least one row is required")

    slope = intercept = 0.0
    _check_finite(sum_x, sum_y, sum_xx, sum_xy)
    for _ in range(n_iter):
        # sum(error * x) and sum(error), expanded into the five totals
        d_slope = 2.0 * (slope * sum_xx + intercept * sum_x - sum_xy) / n
        d_intercept = 2.0 * (slope * sum_x + intercept * n - sum_y) / n
        slope -= lr * d_slope
        intercept -= lr * d_intercept
        _check_finite(slope, intercept)
    return slope, intercept


# ---------------------------------------------------------------- follow-ups


def critical_learning_rate(xs: Sequence[float]) -> float:
    """Return the rate r that separates stable training from unstable training on these inputs.

    For every lr below r, fit_line settles for all targets. For every lr above r, there are
    targets for which its loss grows without limit.
    """
    x = _numbers(xs, "xs")
    mean = sum(x) / len(x)
    mean_square = sum(a * a for a in x) / len(x)
    # The second derivatives of the loss form 2 * [[mean_square, mean], [mean, 1]].
    # This is the larger eigenvalue of that matrix.
    largest = mean_square + 1.0 + math.hypot(mean_square - 1.0, 2.0 * mean)
    if not math.isfinite(largest):
        raise ValueError("the values are too large for double precision")
    return 2.0 / largest


def numeric_gradient(
    xs: Sequence[float],
    ys: Sequence[float],
    slope: float,
    intercept: float,
    step: float = 1e-3,
) -> tuple[float, float]:
    """Estimate mse_gradient from values of mse alone.

    Each entry is mse with that parameter raised by step, minus mse with it lowered by step,
    divided by 2 * step.
    """
    step = _positive(step, "step")
    slope, intercept = _number(slope, "slope"), _number(intercept, "intercept")
    d_slope = mse(xs, ys, slope + step, intercept) - mse(xs, ys, slope - step, intercept)
    d_intercept = mse(xs, ys, slope, intercept + step) - mse(xs, ys, slope, intercept - step)
    return d_slope / (2.0 * step), d_intercept / (2.0 * step)


if __name__ == "__main__":
    print(fit_line([0, 1, 2], [1, 3, 5], n_iter=1))
    print(fit_line([0, 1, 2], [1, 3, 5])[:2])
    print(critical_learning_rate([0, 1, 2]))
    print(fit_line_early_stopping([1], [1], [1], [0.5], lr=0.125, patience=2))
