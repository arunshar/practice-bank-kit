"""a120: the InfoNCE loss and its common versions, standard library only.

A matrix is a list of equal-length rows, and each row is one embedding.
"""

from __future__ import annotations

import math
from typing import Sequence

Vector = Sequence[float]
Matrix = Sequence[Sequence[float]]

DEFAULT_TEMPERATURE = 0.07


# ---------------------------------------------------------------- helpers


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _checked_matrix(matrix: Matrix, name: str) -> list[list[float]]:
    """Return a float copy, or raise ValueError for a malformed matrix."""
    if len(matrix) == 0 or len(matrix[0]) == 0:
        raise ValueError(f"{name} needs at least one row and one column")
    width = len(matrix[0])
    result: list[list[float]] = []
    for row in matrix:
        if len(row) != width:
            raise ValueError(f"{name} has rows of different widths")
        if not all(_is_number(value) for value in row):
            raise ValueError(f"{name} holds an entry that is not a number")
        try:
            converted = [float(value) for value in row]
        except OverflowError as error:
            raise ValueError(f"{name} holds an int too large for a float") from error
        if not all(math.isfinite(value) for value in converted):
            raise ValueError(f"{name} holds NaN or infinity")
        result.append(converted)
    return result


def _check_temperature(temperature: float) -> None:
    try:
        finite = _is_number(temperature) and math.isfinite(temperature)
    except OverflowError:  # An int can be too large for a float.
        finite = False
    if not finite:
        raise ValueError("temperature must be a finite number")
    if temperature <= 0:
        raise ValueError("temperature must be greater than zero")


def _unit(row: list[float]) -> list[float]:
    """Scale a row to length 1."""
    largest = max(abs(value) for value in row)
    if largest == 0:
        raise ValueError("a row of zeros has no direction to normalize")
    # Dividing by the largest entry first stops the squares from overflowing.
    scaled = [value / largest for value in row]
    length = math.hypot(*scaled)
    return [value / length for value in scaled]


def _dot(left: list[float], right: list[float]) -> float:
    try:
        return math.fsum(a * b for a, b in zip(left, right))
    except OverflowError as error:
        raise ValueError("a score is too large for a float") from error


def _logits(
    queries: Matrix, keys: Matrix, temperature: float, normalize: bool
) -> list[list[float]]:
    """Return the matrix s[i][j] = similarity(query i, key j) / temperature."""
    _check_temperature(temperature)
    left = _checked_matrix(queries, "queries")
    right = _checked_matrix(keys, "keys")
    if len(left[0]) != len(right[0]):
        raise ValueError("queries and keys must have the same width")
    if normalize:
        left = [_unit(row) for row in left]
        right = [_unit(row) for row in right]
    scores = [[_dot(q, k) / temperature for k in right] for q in left]
    if not all(math.isfinite(score) for row in scores for score in row):
        raise ValueError("a score is too large for a float")
    return scores


def _row_loss(scores: list[float], positive: int) -> float:
    """Return -log softmax(scores)[positive] without overflow.

    The loss equals log(1 + sum of e^gap), where gap = other - positive.
    """
    gaps = [s - scores[positive] for j, s in enumerate(scores) if j != positive]
    top = max(gaps, default=0.0)
    if top == math.inf:
        raise ValueError("the loss is too large for a float")
    if top <= 0:
        # The positive wins. log1p keeps a tiny loss that log would round to 0.
        return math.log1p(math.fsum(math.exp(gap) for gap in gaps))
    # A negative wins. Factor out e^top so that every exponent is <= 0.
    return top + math.log(
        math.exp(-top) + math.fsum(math.exp(gap - top) for gap in gaps)
    )


def _mean(losses: list[float]) -> float:
    return math.fsum(loss / len(losses) for loss in losses)


def _mean_diagonal_loss(scores: list[list[float]]) -> float:
    return _mean([_row_loss(row, i) for i, row in enumerate(scores)])


# ------------------------------------------------------------ base problem


def info_nce_loss(
    queries: Matrix,
    keys: Matrix,
    temperature: float = DEFAULT_TEMPERATURE,
    normalize: bool = True,
) -> float:
    """Return the mean InfoNCE loss, where key i is the positive of query i.

    Every other key in the batch is a negative of query i. When normalize is
    true, each row is scaled to length 1 before the dot products.
    Raise ValueError for malformed input or a different number of rows.
    """
    if len(queries) != len(keys):
        raise ValueError("queries and keys must have the same number of rows")
    return _mean_diagonal_loss(_logits(queries, keys, temperature, normalize))


# ---------------------------------------------------------------- variants


def info_nce_with_labels(
    queries: Matrix,
    keys: Matrix,
    positive_indices: Sequence[int],
    temperature: float = DEFAULT_TEMPERATURE,
    normalize: bool = True,
) -> float:
    """Return the mean loss, where keys[positive_indices[i]] matches query i.

    The number of keys may differ from the number of queries, and two queries
    may share a positive. Raise ValueError unless there is one int label per
    query and every label is from 0 to len(keys) - 1.
    """
    if len(positive_indices) != len(queries):
        raise ValueError("there must be one label per query")
    for label in positive_indices:
        if not isinstance(label, int) or isinstance(label, bool):
            raise ValueError("every label must be an int")
        if not 0 <= label < len(keys):
            raise ValueError("a label is out of range")
    scores = _logits(queries, keys, temperature, normalize)
    return _mean([_row_loss(row, p) for row, p in zip(scores, positive_indices)])


def symmetric_info_nce_loss(
    queries: Matrix,
    keys: Matrix,
    temperature: float = DEFAULT_TEMPERATURE,
    normalize: bool = True,
) -> float:
    """Return the average of the query-to-key and the key-to-query loss.

    Raise ValueError under the same rules as info_nce_loss.
    """
    if len(queries) != len(keys):
        raise ValueError("queries and keys must have the same number of rows")
    scores = _logits(queries, keys, temperature, normalize)
    flipped = [list(column) for column in zip(*scores)]
    return _mean([_mean_diagonal_loss(scores), _mean_diagonal_loss(flipped)])


def info_nce_with_negative_pool(
    queries: Matrix,
    positives: Matrix,
    negatives: Matrix,
    temperature: float = DEFAULT_TEMPERATURE,
    normalize: bool = True,
) -> float:
    """Return the mean loss of query i against positives[i] and all negatives.

    The other rows of positives are not candidates for query i. Raise
    ValueError for malformed input, an empty pool or mismatched shapes.
    """
    if len(queries) != len(positives):
        raise ValueError("queries and positives must have the same number of rows")
    # Validate the whole batch first, because the loop looks at single rows.
    checked_queries = _checked_matrix(queries, "queries")
    checked_positives = _checked_matrix(positives, "positives")
    pool_scores = _logits(checked_queries, negatives, temperature, normalize)
    losses = []
    for query, positive, others in zip(
        checked_queries, checked_positives, pool_scores
    ):
        own = _logits([query], [positive], temperature, normalize)[0]
        losses.append(_row_loss(own + others, 0))
    return _mean(losses)


def nt_xent_loss(
    first_views: Matrix,
    second_views: Matrix,
    temperature: float = DEFAULT_TEMPERATURE,
) -> float:
    """Return the mean loss over all 2N rows of two views of N items.

    The positive of a row is the other view of the same item. Its negatives
    are the remaining 2N - 2 rows. A row is never compared with itself.
    Rows are scaled to length 1. Raise ValueError for malformed input or a
    different number of rows.
    """
    count = len(first_views)
    if count != len(second_views):
        raise ValueError("both views must have the same number of rows")
    rows = list(first_views) + list(second_views)
    scores = _logits(rows, rows, temperature, True)
    losses = []
    for i, row in enumerate(scores):
        partner = (i + count) % (2 * count)
        candidates = row[:i] + row[i + 1 :]
        # Removing entry i moves every later entry one place to the left.
        losses.append(_row_loss(candidates, partner - (partner > i)))
    return _mean(losses)


def info_nce_gradients(
    queries: Matrix,
    keys: Matrix,
    temperature: float = DEFAULT_TEMPERATURE,
) -> tuple[list[list[float]], list[list[float]]]:
    """Return the gradients of info_nce_loss(..., normalize=False).

    The result is (gradient by queries, gradient by keys), and each part has
    the shape of its input. Raise ValueError under the rules of info_nce_loss,
    or when a gradient is too large for a float.
    """
    if len(queries) != len(keys):
        raise ValueError("queries and keys must have the same number of rows")
    scores = _logits(queries, keys, temperature, False)
    count, width = len(queries), len(queries[0])

    # errors[i][j] = probability of key j for query i, minus 1 on the diagonal.
    errors: list[list[float]] = []
    for i, row in enumerate(scores):
        top = max(row)
        weights = [math.exp(score - top) for score in row]
        total = math.fsum(weights)
        error = [weight / total for weight in weights]
        # p - 1 equals minus the sum of the others, and this form loses no digits.
        error[i] = -math.fsum(p for j, p in enumerate(error) if j != i)
        errors.append(error)

    def combine(weights: list[float], rows: Matrix) -> list[float]:
        columns = ([float(row[c]) for row in rows] for c in range(width))
        return [_dot(weights, column) / count / temperature for column in columns]

    by_queries = [combine(error, keys) for error in errors]
    by_keys = [combine(list(column), queries) for column in zip(*errors)]
    if not all(math.isfinite(g) for part in (by_queries, by_keys) for r in part for g in r):
        raise ValueError("a gradient is too large for a float")
    return by_queries, by_keys
