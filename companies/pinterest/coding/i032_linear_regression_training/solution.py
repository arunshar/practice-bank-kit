"""Train a linear regression model step by step, without an ML library."""

from __future__ import annotations

import math
import random
from collections.abc import Sequence
from typing import NamedTuple

Rows = Sequence[Sequence[float]]


class FitResult(NamedTuple):
    """Trained weights, trained bias, and the loss measured before each epoch."""

    weights: list[float]
    bias: float
    losses: list[float]


# ---------------------------------------------------------------- validation


def _number(name: str, value: object) -> float:
    """Return value as a finite float, or raise ValueError."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    try:
        result = float(value)
    except OverflowError as error:
        raise ValueError(f"{name} is too large") from error
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def _positive(name: str, value: object) -> float:
    result = _number(name, value)
    if result <= 0:
        raise ValueError(f"{name} must be above 0")
    return result


def _integer(name: str, value: object, minimum: int | None = None) -> int:
    """Return value if it is a plain int of at least minimum."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be at least {minimum}")
    return value


def _vector(name: str, values: Sequence[float], width: int) -> list[float]:
    if len(values) != width:
        raise ValueError(f"need one {name} per feature")
    return [_number(name, value) for value in values]


def _clean_data(
    rows: Rows, targets: Sequence[float]
) -> tuple[list[list[float]], list[float]]:
    """Validate the data and return float copies."""
    if len(rows) == 0 or len(rows) != len(targets):
        raise ValueError("need at least one row and one target per row")
    width = len(rows[0])
    if width == 0 or any(len(row) != width for row in rows):
        raise ValueError("rows must share one positive length")
    clean_rows = [[_number("feature", value) for value in row] for row in rows]
    return clean_rows, [_number("target", value) for value in targets]


# ------------------------------------------------- core steps, on clean data


def _predict(row: Sequence[float], weights: Sequence[float], bias: float) -> float:
    return sum(w * x for w, x in zip(weights, row)) + bias


def _loss(
    rows: Rows, targets: Sequence[float], weights: Sequence[float], bias: float
) -> float:
    total = 0.0
    for row, target in zip(rows, targets):
        error = _predict(row, weights, bias) - target
        total += error * error  # error ** 2 would raise OverflowError when huge
    return total / len(rows)


def _gradients(
    rows: Rows,
    targets: Sequence[float],
    weights: Sequence[float],
    bias: float,
    loss_factor: float,
) -> tuple[list[float], float]:
    weight_sums = [0.0] * len(weights)
    bias_sum = 0.0
    for row, target in zip(rows, targets):
        error = _predict(row, weights, bias) - target  # shared by all features
        for j, value in enumerate(row):
            weight_sums[j] += error * value
        bias_sum += error
    scale = 2.0 * loss_factor / len(rows)
    return [scale * total for total in weight_sums], scale * bias_sum


def _step(
    weights: Sequence[float],
    bias: float,
    weight_grads: Sequence[float],
    bias_grad: float,
    learning_rate: float,
) -> tuple[list[float], float]:
    moved = [w - learning_rate * g for w, g in zip(weights, weight_grads)]
    return moved, bias - learning_rate * bias_grad


def _require_finite(*values: float) -> None:
    if not all(map(math.isfinite, values)):
        raise ValueError("training diverged, so lower the learning rate")


# ---------------------------------------------------------------- public API


def mean_squared_error(
    rows: Rows, targets: Sequence[float], weights: Sequence[float], bias: float
) -> float:
    """Return the mean squared difference between predictions and targets.

    Raise ValueError for empty, uneven, mismatched or non-finite input.
    """
    data, wanted = _clean_data(rows, targets)
    params = _vector("weight", weights, len(data[0]))
    return _loss(data, wanted, params, _number("bias", bias))


def compute_gradients(
    rows: Rows,
    targets: Sequence[float],
    weights: Sequence[float],
    bias: float,
    loss_factor: float = 1.0,
) -> tuple[list[float], float]:
    """Return the derivatives of loss_factor times the mean squared error.

    The result is (one derivative per weight, derivative for the bias).
    Raise ValueError for empty, uneven, mismatched or non-finite input, or when
    loss_factor is not above 0.
    """
    data, wanted = _clean_data(rows, targets)
    params = _vector("weight", weights, len(data[0]))
    factor = _positive("loss_factor", loss_factor)
    return _gradients(data, wanted, params, _number("bias", bias), factor)


def update_parameters(
    weights: Sequence[float],
    bias: float,
    weight_grads: Sequence[float],
    bias_grad: float,
    learning_rate: float,
) -> tuple[list[float], float]:
    """Return (new weights, new bias) after one step.

    Each new value is the old one minus learning_rate times its derivative. The
    inputs stay unchanged. Raise ValueError when the lengths differ or are
    zero, a number is not finite, or learning_rate is not above 0.
    """
    if len(weights) == 0:
        raise ValueError("need at least one weight")
    params = _vector("weight", weights, len(weights))
    slopes = _vector("weight derivative", weight_grads, len(weights))
    return _step(
        params,
        _number("bias", bias),
        slopes,
        _number("bias derivative", bias_grad),
        _positive("learning_rate", learning_rate),
    )


def train_linear(
    rows: Rows,
    targets: Sequence[float],
    learning_rate: float,
    epochs: int,
    loss_factor: float = 1.0,
    l2: float = 0.0,
    fit_bias: bool = True,
) -> FitResult:
    """Return the model after the given number of updates, starting from zeros.

    Every update uses all rows. losses[k] is loss_factor times the mean squared
    error before update k, without the l2 penalty. With fit_bias=False the bias
    stays 0. Raise ValueError for invalid input, or when a loss or a parameter
    stops being finite.
    """
    data, wanted = _clean_data(rows, targets)
    rate = _positive("learning_rate", learning_rate)
    factor = _positive("loss_factor", loss_factor)
    penalty = _number("l2", l2)
    if penalty < 0:
        raise ValueError("l2 must be at least 0")
    _integer("epochs", epochs, 0)

    weights, bias = [0.0] * len(data[0]), 0.0
    losses: list[float] = []
    for _ in range(epochs):
        loss = factor * _loss(data, wanted, weights, bias)
        _require_finite(loss)
        losses.append(loss)
        weight_grads, bias_grad = _gradients(data, wanted, weights, bias, factor)
        if penalty:
            weight_grads = [
                g + 2.0 * penalty * w for g, w in zip(weight_grads, weights)
            ]
        if not fit_bias:
            bias_grad = 0.0
        weights, bias = _step(weights, bias, weight_grads, bias_grad, rate)
        _require_finite(*weights, bias)
    return FitResult(weights, bias, losses)


def train_linear_batches(
    rows: Rows,
    targets: Sequence[float],
    learning_rate: float,
    epochs: int,
    batch_size: int,
    shuffle: bool = True,
    seed: int = 0,
) -> FitResult:
    """Return the model after one update per group of batch_size rows.

    The last group of an epoch can be shorter. With shuffle=True, every epoch
    uses a new random order of the rows. losses[k] is the mean squared error on
    all rows before epoch k. Raise ValueError for invalid input, or when a loss
    or a parameter stops being finite.
    """
    data, wanted = _clean_data(rows, targets)
    rate = _positive("learning_rate", learning_rate)
    _integer("epochs", epochs, 0)
    _integer("batch_size", batch_size, 1)

    rng = random.Random(_integer("seed", seed))  # one generator for all epochs
    order = list(range(len(data)))
    weights, bias = [0.0] * len(data[0]), 0.0
    losses: list[float] = []
    for _ in range(epochs):
        loss = _loss(data, wanted, weights, bias)
        _require_finite(loss)
        losses.append(loss)
        if shuffle:
            rng.shuffle(order)  # move indices, so rows and targets stay paired
        for start in range(0, len(order), batch_size):
            batch = order[start : start + batch_size]
            weight_grads, bias_grad = _gradients(
                [data[i] for i in batch], [wanted[i] for i in batch], weights, bias, 1.0
            )
            weights, bias = _step(weights, bias, weight_grads, bias_grad, rate)
        _require_finite(*weights, bias)
    return FitResult(weights, bias, losses)
