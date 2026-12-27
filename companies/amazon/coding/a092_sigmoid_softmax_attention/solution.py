"""a092: sigmoid, softmax and attention, using only the standard library.

A vector is a list of numbers and a matrix is a list of equal-length rows.
"""

from __future__ import annotations

import math
from typing import Optional, Sequence

Vector = Sequence[float]
Matrix = Sequence[Sequence[float]]
Mask = Sequence[Sequence[bool]]


def sigmoid(x: float) -> float:
    """Return 1 / (1 + e^(-x)) as a float between 0 and 1.

    Positive infinity gives 1.0 and negative infinity gives 0.0.
    Raise ValueError when x is NaN.
    """
    if math.isnan(x):
        raise ValueError("x must not be NaN")
    if x >= 0:
        # exp gets a non-positive argument, so it cannot overflow.
        return 1.0 / (1.0 + math.exp(-x))
    # Multiply the top and bottom by e^x. exp again gets a negative argument.
    z = math.exp(x)
    return z / (1.0 + z)


def _shifted(values: Vector) -> list[float]:
    """Validate the logits and subtract the largest one from each."""
    if len(values) == 0:
        raise ValueError("values must not be empty")
    if any(math.isnan(v) or v == math.inf for v in values):
        raise ValueError("values must not contain NaN or positive infinity")
    top = max(values)
    if top == -math.inf:
        raise ValueError("at least one value must be finite")
    # Every result is <= 0, and the largest logit becomes exactly 0.
    return [float(v) - top for v in values]


def softmax(values: Vector) -> list[float]:
    """Return e^(values[i]) divided by the sum of e^(values[j]), for every i.

    A value of negative infinity gets exactly 0.0.
    Raise ValueError when values is empty, holds NaN or positive infinity,
    or holds no finite value.
    """
    return softmax_with_temperature(values, 1.0)


def _width(matrix: Matrix, name: str) -> int:
    """Check a non-empty finite rectangular matrix and return its row width."""
    if len(matrix) == 0 or len(matrix[0]) == 0:
        raise ValueError(f"{name} must have at least one row and one column")
    width = len(matrix[0])
    for row in matrix:
        if len(row) != width:
            raise ValueError(f"{name} has rows of different lengths")
        if not all(math.isfinite(v) for v in row):
            raise ValueError(f"{name} must hold finite numbers")
    return width


def attention(
    queries: Matrix,
    keys: Matrix,
    values: Matrix,
    mask: Optional[Mask] = None,
) -> tuple[list[list[float]], list[list[float]]]:
    """Return (outputs, weights) of scaled dot-product attention.

    queries is m by d, keys is n by d and values is n by v.
    outputs is m by v and weights is m by n.
    mask is None or an m by n matrix of booleans. True means that the query
    may see the key. A hidden key gets weight exactly 0.0. A query that may
    see no key gets a row of zeros in both results.
    Raise ValueError when a matrix is empty or ragged, holds a number that is
    not finite, or does not match the shapes above, when a mask entry is not
    a bool, or when a product or a running sum in the score of a visible pair
    is too large for a float.
    """
    d = _width(queries, "queries")
    if _width(keys, "keys") != d:
        raise ValueError("queries and keys must have the same width")
    v_width = _width(values, "values")
    m, n = len(queries), len(keys)
    if len(values) != n:
        raise ValueError("keys and values must have the same number of rows")
    if mask is not None:
        if len(mask) != m or any(len(row) != n for row in mask):
            raise ValueError("mask must have one row per query, one column per key")
        if any(not isinstance(cell, bool) for row in mask for cell in row):
            raise ValueError("mask entries must be booleans")

    scale = math.sqrt(d)
    outputs: list[list[float]] = []
    weights: list[list[float]] = []
    for i, query in enumerate(queries):
        visible = [j for j in range(n) if mask is None or mask[i][j]]
        row = [0.0] * n
        if visible:
            scores = [
                # float() stops two huge ints from making an int past the float range.
                sum(float(q) * float(k) for q, k in zip(query, keys[j])) / scale
                for j in visible
            ]
            if not all(math.isfinite(s) for s in scores):
                raise ValueError("a score overflows a float")
            for j, w in zip(visible, softmax(scores)):
                row[j] = w
        weights.append(row)
        outputs.append(
            [sum(row[j] * values[j][c] for j in visible) for c in range(v_width)]
        )
    return outputs, weights


def softmax_with_temperature(values: Vector, temperature: float) -> list[float]:
    """Return the softmax of values[i] / temperature.

    The rules for values are those of softmax. Raise ValueError when
    temperature is not a finite number greater than zero.
    """
    if not (math.isfinite(temperature) and temperature > 0):
        raise ValueError("temperature must be finite and positive")
    # Shift before dividing, so a tiny temperature can only push scores to -inf.
    exps = [math.exp(v / temperature) for v in _shifted(values)]
    total = sum(exps)  # at least 1, because the largest term is e^0
    return [e / total for e in exps]


def log_softmax(values: Vector) -> list[float]:
    """Return the natural logarithm of each softmax probability.

    The result must stay correct when a probability is too small for a float.
    A value of negative infinity gives negative infinity. The errors are those
    of softmax.
    """
    shifted = _shifted(values)
    log_total = math.log(sum(math.exp(v) for v in shifted))
    return [v - log_total for v in shifted]


def sigmoid_derivative(x: float) -> float:
    """Return the derivative of sigmoid at x.

    Both infinities give 0.0. Raise ValueError when x is NaN.
    """
    # 1 - sigmoid(x) equals sigmoid(-x). The second form keeps its digits
    # when sigmoid(x) rounds to 1.
    return sigmoid(x) * sigmoid(-x)


def softmax_jacobian(values: Vector) -> list[list[float]]:
    """Return J, where J[i][j] is the derivative of output i by input j.

    The errors are those of softmax.
    """
    p = softmax(values)
    n = len(p)
    return [
        [p[i] * ((1.0 if i == j else 0.0) - p[j]) for j in range(n)]
        for i in range(n)
    ]


def causal_mask(length: int) -> list[list[bool]]:
    """Return a length by length mask where position i may see j only if j <= i.

    True means visible. Raise ValueError when length is less than 1.
    """
    if length < 1:
        raise ValueError("length must be at least 1")
    return [[j <= i for j in range(length)] for i in range(length)]
