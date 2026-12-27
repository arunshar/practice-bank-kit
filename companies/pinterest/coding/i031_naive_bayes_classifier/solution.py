"""Gaussian and categorical Naive Bayes in plain Python."""

from __future__ import annotations

import math
from collections import Counter
from typing import Sequence, Union

Label = Union[int, str]

_MAX_MAGNITUDE = 1e100  # squares stay finite, even after division by 1e-12
_SMALLEST_FLOOR = 1e-12


# ---------------------------------------------------------------- validation


def _check_token(token: object, what: str) -> None:
    """Accept int and str only. bool is refused because True == 1 as a key."""
    if isinstance(token, bool) or not isinstance(token, (int, str)):
        raise ValueError(f"{what} must be an int or a str, got {token!r}")


def _check_number(value: object) -> None:
    # The comparison is False for NaN, so NaN is refused as well.
    if not isinstance(value, (int, float)) or not abs(value) <= _MAX_MAGNITUDE:
        raise ValueError(f"feature must be a number within 1e100, got {value!r}")


def _check_table(rows: Sequence[Sequence[object]], labels: Sequence[Label]) -> int:
    """Check the shape and the labels, and return the number of features."""
    if len(rows) == 0:
        raise ValueError("training data is empty")
    if len(rows) != len(labels):
        raise ValueError("rows and labels differ in length")
    width = len(rows[0])
    if width == 0:
        raise ValueError("a row needs at least one feature")
    if any(len(row) != width for row in rows):
        raise ValueError("rows differ in length")
    for label in labels:
        _check_token(label, "label")
    return width


# ------------------------------------------------------------ shared scoring


def _normalize(log_scores: dict[Label, float]) -> dict[Label, float]:
    """Turn log scores into probabilities. Subtracting the maximum first makes
    the largest weight exactly 1, so the total cannot underflow to zero."""
    top = max(log_scores.values())
    weights = {label: math.exp(s - top) for label, s in log_scores.items()}
    total = math.fsum(weights.values())
    return {label: weight / total for label, weight in weights.items()}


def _best(log_scores: dict[Label, float]) -> Label:
    """max() keeps the first of equal keys, which is the first-seen class."""
    return max(log_scores, key=log_scores.__getitem__)


# ---------------------------------------------------------- the given formulas


def class_priors(labels: Sequence[Label]) -> dict[Label, float]:
    """Return each class mapped to its share of the labels.

    Classes appear in the order in which they are first seen.
    Raise ValueError for an empty input or an invalid label.
    """
    if len(labels) == 0:
        raise ValueError("labels are empty")
    for label in labels:
        _check_token(label, "label")
    return {label: count / len(labels) for label, count in Counter(labels).items()}


def feature_statistics(
    rows: Sequence[Sequence[float]], labels: Sequence[Label]
) -> dict[Label, list[tuple[float, float]]]:
    """Return each class mapped to one (mean, variance) pair per feature.

    The variance divides by the number of rows in the class.
    Raise ValueError for an invalid table.
    """
    _check_table(rows, labels)
    groups: dict[Label, list[Sequence[float]]] = {}
    for row, label in zip(rows, labels):
        for value in row:
            _check_number(value)
        groups.setdefault(label, []).append(row)

    statistics: dict[Label, list[tuple[float, float]]] = {}
    for label, members in groups.items():
        pairs = []
        for column in zip(*members):
            if min(column) == max(column):
                # A rounded mean would leave a false spread for large values.
                pairs.append((column[0], 0.0))
                continue
            mean = math.fsum(column) / len(column)
            variance = math.fsum((x - mean) ** 2 for x in column) / len(column)
            pairs.append((mean, variance))
        statistics[label] = pairs
    return statistics


def gaussian_density(value: float, mean: float, variance: float) -> float:
    """Return the normal density at value for the given mean and variance.

    Raise ValueError when the variance is not positive.
    """
    if not variance > 0:
        raise ValueError("variance must be positive")
    exponent = -((value - mean) ** 2) / (2 * variance)
    return math.exp(exponent) / math.sqrt(2 * math.pi * variance)


# ------------------------------------------------------------- the classifiers


class GaussianNaiveBayes:
    """Classifier for numeric features with one normal curve per class and feature."""

    def __init__(self, min_variance: float = 1e-9) -> None:
        """Store the smallest variance that the model may use.

        Raise ValueError when it is outside 1e-12 to 1e100.
        """
        if not _SMALLEST_FLOOR <= min_variance <= _MAX_MAGNITUDE:
            raise ValueError("min_variance must be between 1e-12 and 1e100")
        self._min_variance = min_variance
        self._width = 0
        # label -> (constant part of the score, [(mean, 1 / (2 * variance))])
        self._model: dict[Label, tuple[float, list[tuple[float, float]]]] = {}

    def fit(
        self, rows: Sequence[Sequence[float]], labels: Sequence[Label]
    ) -> GaussianNaiveBayes:
        """Learn from the training table and return this model.

        Raise ValueError for an invalid table and keep the earlier model.
        """
        statistics = feature_statistics(rows, labels)
        priors = class_priors(labels)
        model = {}
        for label, pairs in statistics.items():
            # Everything that does not depend on the query is computed once.
            floored = [(mean, max(var, self._min_variance)) for mean, var in pairs]
            constant = math.log(priors[label]) - 0.5 * math.fsum(
                math.log(2 * math.pi * var) for _, var in floored
            )
            model[label] = (constant, [(mean, 0.5 / var) for mean, var in floored])
        self._model = model
        self._width = len(rows[0])
        return self

    def _log_scores(self, row: Sequence[float]) -> dict[Label, float]:
        if not self._model:
            raise ValueError("call fit first")
        if len(row) != self._width:
            raise ValueError("wrong number of features")
        for value in row:
            _check_number(value)
        return {
            label: constant
            - math.fsum((x - mean) ** 2 * scale for x, (mean, scale) in zip(row, pairs))
            for label, (constant, pairs) in self._model.items()
        }

    def posterior(self, row: Sequence[float]) -> dict[Label, float]:
        """Return each class mapped to its probability given the row.

        Raise ValueError before fit or for an invalid row.
        """
        return _normalize(self._log_scores(row))

    def predict(self, rows: Sequence[Sequence[float]]) -> list[Label]:
        """Return the most probable class for each row.

        On an exact tie, return the class seen first in training.
        Raise ValueError before fit or for an invalid row.
        """
        if not self._model:
            raise ValueError("call fit first")
        return [_best(self._log_scores(row)) for row in rows]


class CategoricalNaiveBayes:
    """Classifier for features that are categories, given as int or str values."""

    def __init__(self, alpha: float = 1.0) -> None:
        """Store the amount added to every count.

        Raise ValueError when it is not positive or is above 1e100.
        """
        if not 0 < alpha <= _MAX_MAGNITUDE:
            raise ValueError("alpha must be positive and at most 1e100")
        self._alpha = alpha
        self._log_priors: dict[Label, float] = {}
        self._class_sizes: dict[Label, int] = {}
        self._known: list[set[Label]] = []
        self._counts: Counter[tuple[Label, int, Label]] = Counter()

    def fit(
        self, rows: Sequence[Sequence[Label]], labels: Sequence[Label]
    ) -> CategoricalNaiveBayes:
        """Learn from the training table and return this model.

        Raise ValueError for an invalid table and keep the earlier model.
        """
        width = _check_table(rows, labels)
        known: list[set[Label]] = [set() for _ in range(width)]
        counts: Counter[tuple[Label, int, Label]] = Counter()
        for row, label in zip(rows, labels):
            for j, value in enumerate(row):
                _check_token(value, "category")
                known[j].add(value)
                counts[label, j, value] += 1
        self._log_priors = {c: math.log(p) for c, p in class_priors(labels).items()}
        self._class_sizes = dict(Counter(labels))
        self._known, self._counts = known, counts
        return self

    def _log_scores(self, row: Sequence[Label]) -> dict[Label, float]:
        if not self._log_priors:
            raise ValueError("call fit first")
        if len(row) != len(self._known):
            raise ValueError("wrong number of features")
        for value in row:
            _check_token(value, "category")
        scores = {}
        for label, log_prior in self._log_priors.items():
            terms = [log_prior]
            for j, value in enumerate(row):
                if value not in self._known[j]:
                    continue  # nothing was learned about this value
                count = self._counts[label, j, value]  # a Counter gives 0 if absent
                size = self._class_sizes[label] + self._alpha * len(self._known[j])
                terms.append(math.log(count + self._alpha) - math.log(size))
            scores[label] = math.fsum(terms)
        return scores

    def posterior(self, row: Sequence[Label]) -> dict[Label, float]:
        """Return each class mapped to its probability given the row.

        Raise ValueError before fit or for an invalid row.
        """
        return _normalize(self._log_scores(row))

    def predict(self, rows: Sequence[Sequence[Label]]) -> list[Label]:
        """Return the most probable class for each row.

        On an exact tie, return the class seen first in training.
        Raise ValueError before fit or for an invalid row.
        """
        if not self._log_priors:
            raise ValueError("call fit first")
        return [_best(self._log_scores(row)) for row in rows]
