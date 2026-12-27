"""Train a linear model and a logistic model with stochastic gradient descent."""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence
from typing import NamedTuple

Rows = Sequence[Sequence[float]]


class FitResult(NamedTuple):
    """Trained weights, trained bias, and the full-data loss after each epoch."""

    weights: list[float]
    bias: float
    losses: list[float]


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


def _integer(name: str, value: object, minimum: int | None = None) -> int:
    """Return value if it is a plain int of at least minimum."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be at least {minimum}")
    return value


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


def _clean_weights(weights: Sequence[float], width: int) -> list[float]:
    if len(weights) != width:
        raise ValueError("need one weight per feature")
    return [_number("weight", value) for value in weights]


def _score(row: Sequence[float], weights: Sequence[float], bias: float) -> float:
    return sum(w * x for w, x in zip(weights, row)) + bias


# Each loss has two parts: its value on one row, and its slope with respect to
# the model score. The chain rule then gives slope * x for a weight and slope
# for the bias, so the training loop does not depend on the loss.


def _squared_loss(score: float, target: float) -> float:
    error = score - target
    return error * error  # error ** 2 would raise OverflowError when huge


def _squared_slope(score: float, target: float) -> float:
    return 2.0 * (score - target)


def _log_loss(score: float, label: float) -> float:
    # Equals -log(p) for label 1 and -log(1 - p) for label 0. This form never
    # takes the log of zero and never calls exp on a large positive number.
    return max(score, 0.0) - label * score + math.log1p(math.exp(-abs(score)))


def _log_slope(score: float, label: float) -> float:
    if score >= 0:
        probability = 1.0 / (1.0 + math.exp(-score))
    else:
        odds = math.exp(score)
        probability = odds / (1.0 + odds)
    return probability - label


PointFunction = Callable[[float, float], float]


def _mean_loss(
    rows: Rows,
    targets: Sequence[float],
    weights: Sequence[float],
    bias: float,
    loss: PointFunction,
) -> float:
    total = sum(loss(_score(x, weights, bias), y) for x, y in zip(rows, targets))
    return total / len(rows)


def _mean_gradient(
    rows: Rows,
    targets: Sequence[float],
    indices: Sequence[int],
    weights: Sequence[float],
    bias: float,
    slope: PointFunction,
) -> tuple[list[float], float]:
    """Average the per-row gradients over the rows named by indices."""
    weight_sums = [0.0] * len(weights)
    bias_sum = 0.0
    for i in indices:
        row = rows[i]
        row_slope = slope(_score(row, weights, bias), targets[i])
        for j, value in enumerate(row):
            weight_sums[j] += row_slope * value
        bias_sum += row_slope
    size = len(indices)  # the real size, because the last batch can be short
    return [total / size for total in weight_sums], bias_sum / size


def mean_squared_error(
    rows: Rows, targets: Sequence[float], weights: Sequence[float], bias: float
) -> float:
    """Return the mean squared difference between predictions and targets.

    Raise ValueError for empty, uneven, mismatched or non-finite input.
    """
    data, wanted = _clean_data(rows, targets)
    params = _clean_weights(weights, len(data[0]))
    return _mean_loss(data, wanted, params, _number("bias", bias), _squared_loss)


def mse_gradient(
    rows: Rows, targets: Sequence[float], weights: Sequence[float], bias: float
) -> tuple[list[float], float]:
    """Return the derivatives of mean_squared_error at the given parameters.

    The result is (one derivative per weight, derivative for the bias).
    Raise ValueError for empty, uneven, mismatched or non-finite input.
    """
    data, wanted = _clean_data(rows, targets)
    params = _clean_weights(weights, len(data[0]))
    return _mean_gradient(
        data, wanted, range(len(data)), params, _number("bias", bias), _squared_slope
    )


def _fit(
    rows: list[list[float]],
    targets: list[float],
    loss: PointFunction,
    slope: PointFunction,
    learning_rate: float,
    epochs: int,
    batch_size: int,
    shuffle: bool,
    seed: int,
    momentum: float,
    l2: float,
) -> FitResult:
    """Run the shared training loop on data that is already clean."""
    rate = _number("learning_rate", learning_rate)
    decay = _number("momentum", momentum)
    penalty = _number("l2", l2)
    _integer("epochs", epochs, 0)
    _integer("batch_size", batch_size, 1)
    _integer("seed", seed)
    if rate <= 0 or not 0 <= decay < 1 or penalty < 0:
        raise ValueError("learning_rate, momentum or l2 is out of range")

    rng = random.Random(seed)  # one generator, so each epoch gets a new order
    order = list(range(len(rows)))
    weights = [0.0] * len(rows[0])
    bias = 0.0
    weight_velocity = [0.0] * len(weights)
    bias_velocity = 0.0
    losses: list[float] = []

    for _ in range(epochs):
        if shuffle:
            rng.shuffle(order)  # move indices, so rows and targets stay paired
        for start in range(0, len(order), batch_size):
            batch = order[start : start + batch_size]
            # The full gradient is ready before any parameter changes.
            weight_grad, bias_grad = _mean_gradient(
                rows, targets, batch, weights, bias, slope
            )
            for j, grad in enumerate(weight_grad):
                step = grad + 2.0 * penalty * weights[j]
                weight_velocity[j] = decay * weight_velocity[j] + step
                weights[j] -= rate * weight_velocity[j]
            bias_velocity = decay * bias_velocity + bias_grad
            bias -= rate * bias_velocity
        # Check the parameters first, so the loss is never computed from nan.
        if not all(map(math.isfinite, [*weights, bias])):
            raise ValueError("training diverged, so lower the learning rate")
        epoch_loss = _mean_loss(rows, targets, weights, bias, loss)
        if not math.isfinite(epoch_loss):
            raise ValueError("training diverged, so lower the learning rate")
        losses.append(epoch_loss)
    return FitResult(weights, bias, losses)


def train_linear(
    rows: Rows,
    targets: Sequence[float],
    learning_rate: float,
    epochs: int,
    batch_size: int,
    shuffle: bool = True,
    seed: int = 0,
    momentum: float = 0.0,
    l2: float = 0.0,
) -> FitResult:
    """Return a linear model trained on mean squared error, starting from zeros.

    losses holds the mean squared error on all rows after each epoch, without
    the l2 penalty. Raise ValueError for invalid data or settings, or when a
    parameter or the loss is not finite at the end of an epoch.
    """
    data, wanted = _clean_data(rows, targets)
    return _fit(
        data, wanted, _squared_loss, _squared_slope,
        learning_rate, epochs, batch_size, shuffle, seed, momentum, l2,
    )  # fmt: skip


def train_logistic(
    rows: Rows,
    labels: Sequence[int],
    learning_rate: float,
    epochs: int,
    batch_size: int,
    shuffle: bool = True,
    seed: int = 0,
    momentum: float = 0.0,
    l2: float = 0.0,
) -> FitResult:
    """Return a model whose score is the log-odds of label 1, starting from zeros.

    losses holds the mean negative log-likelihood on all rows after each epoch,
    without the l2 penalty. Raise ValueError for a label other than 0 or 1, and
    in every case where train_linear raises it.
    """
    data, wanted = _clean_data(rows, labels)
    if any(label not in (0.0, 1.0) for label in wanted):
        raise ValueError("labels must be 0 or 1")
    return _fit(
        data, wanted, _log_loss, _log_slope,
        learning_rate, epochs, batch_size, shuffle, seed, momentum, l2,
    )  # fmt: skip
