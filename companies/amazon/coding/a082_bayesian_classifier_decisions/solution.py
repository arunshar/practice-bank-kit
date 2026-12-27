"""a082: a Bayesian classifier that makes decisions under several scenarios."""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Hashable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import NamedTuple

Label = Hashable
Action = Hashable

# Two expected costs (or two label probabilities) this close count as tied.
TIE_TOLERANCE = 1e-9
# Numeric features beyond this absolute value are rejected.
MAX_MAGNITUDE = 1e100


@dataclass(frozen=True)
class Scenario:
    """One situation in which an action must be chosen.

    costs[action][label] is the cost of taking that action when the true label is that label.
    priors replaces the class shares seen in training, or is None to keep them.
    """

    costs: Mapping[Action, Mapping[Label, float]]
    priors: Mapping[Label, float] | None = None


class Decision(NamedTuple):
    """The chosen action and its expected cost."""

    action: Action
    expected_cost: float


# ---------- shared private helpers ----------


def _is_number(value: object) -> bool:
    """True for a finite int or float. Booleans do not count as numbers here."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:  # an int too large for a float
        return False


def _check_training(rows, labels, width: int | None) -> tuple[list, list, int | None]:
    """Validate the shape of a batch and return it as lists, with the row width."""
    rows, labels = list(rows), list(labels)
    if len(rows) != len(labels):
        raise ValueError("rows and labels must have the same length")
    for row in rows:
        width = _check_row_shape(row, width)
    for label in labels:
        _check_hashable(label)
        if label is None or label != label:
            raise ValueError("a label cannot be None or NaN")
    return rows, labels, width


def _check_row_shape(row, width: int | None) -> int:
    if isinstance(row, (str, bytes)) or not isinstance(row, Sequence):
        raise ValueError("a row must be a list or tuple of feature values")
    if width is not None and len(row) != width:
        raise ValueError(f"expected {width} features, got {len(row)}")
    return len(row)


def _check_hashable(value) -> None:
    try:
        hash(value)
    except TypeError as exc:
        raise ValueError(f"unhashable value: {value!r}") from exc


def _check_categories(row) -> None:
    for value in row:
        _check_hashable(value)
        if value != value:  # NaN never equals itself, so it cannot be counted
            raise ValueError("use None for a missing value, not NaN")


def _check_priors(priors: Mapping[Label, float], labels: Iterable[Label]) -> None:
    if set(priors) != set(labels):
        raise ValueError("priors must cover exactly the training labels")
    if any(not _is_number(p) or p < 0 for p in priors.values()):
        raise ValueError("each prior must be a finite number that is at least 0")
    if abs(math.fsum(priors.values()) - 1.0) > 1e-9:
        raise ValueError("priors must sum to 1")


def _normalize(log_likelihood: dict, priors: Mapping[Label, float]) -> dict:
    """Combine log likelihoods with priors, then turn the scores into probabilities."""
    scores = {
        label: value + math.log(priors[label]) if priors[label] > 0 else -math.inf
        for label, value in log_likelihood.items()
    }
    best = max(scores.values())
    if best == -math.inf:
        raise ValueError("every class with a positive prior has zero density here")
    # Subtracting the best score first keeps the largest term at exp(0) = 1.
    weights = {label: math.exp(score - best) for label, score in scores.items()}
    total = math.fsum(weights.values())
    return {label: weight / total for label, weight in weights.items()}


def _posterior(
    log_likelihood: dict, label_counts: Mapping[Label, int], priors: Mapping[Label, float] | None
) -> dict:
    """Combine the evidence of one row with the given priors, or with the training shares."""
    if priors is None:
        total = sum(label_counts.values())
        priors = {label: count / total for label, count in label_counts.items()}
    else:
        _check_priors(priors, log_likelihood)
    return _normalize(log_likelihood, priors)


def _most_probable_label(posterior: Mapping[Label, float]) -> Label:
    """Return the label with the largest probability. The first label listed wins a tie."""
    best = max(posterior.values())
    return next(label for label, p in posterior.items() if p >= best - TIE_TOLERANCE)


# ---------- base problem ----------


class BayesClassifier:
    """Classifier for rows of categorical features."""

    def __init__(self, alpha: float = 1.0) -> None:
        if not _is_number(alpha) or alpha <= 0:
            raise ValueError("alpha must be a finite number above 0")
        self._alpha = alpha
        self._reset()

    def _reset(self) -> None:
        self._width: int | None = None
        self._label_counts: dict[Label, int] = {}
        # _value_counts[label][j][value] and _filled[label][j] skip missing values.
        self._value_counts: dict[Label, list[Counter]] = {}
        self._filled: dict[Label, list[int]] = {}
        self._vocabulary: list[set] = []

    def fit(self, rows: Sequence[Sequence], labels: Sequence[Label]) -> "BayesClassifier":
        """Return this classifier after training it on these rows only."""
        rows, labels, width = _check_training(rows, labels, None)
        if not rows:
            raise ValueError("training needs at least one row")
        for row in rows:
            _check_categories(row)
        self._reset()  # nothing above changed the model, so a bad call leaves it intact
        self._add(rows, labels, width)
        return self

    def update(self, rows: Sequence[Sequence], labels: Sequence[Label]) -> "BayesClassifier":
        """Return this classifier after adding these rows to the ones it already has."""
        rows, labels, width = _check_training(rows, labels, self._width)
        for row in rows:
            _check_categories(row)
        self._add(rows, labels, width)
        return self

    def _add(self, rows: list, labels: list, width: int | None) -> None:
        if not rows:
            return
        if self._width is None:
            self._width = width
            self._vocabulary = [set() for _ in range(width)]
        for row, label in zip(rows, labels):
            if label not in self._label_counts:
                self._label_counts[label] = 0
                self._value_counts[label] = [Counter() for _ in range(width)]
                self._filled[label] = [0] * width
            self._label_counts[label] += 1
            for j, value in enumerate(row):
                if value is None:
                    continue
                self._value_counts[label][j][value] += 1
                self._filled[label][j] += 1
                self._vocabulary[j].add(value)

    def _log_likelihood(self, row) -> dict:
        if not self._label_counts:
            raise ValueError("train the classifier first")
        _check_row_shape(row, self._width)
        _check_categories(row)
        result = {}
        for label in self._label_counts:
            total = 0.0
            for j, value in enumerate(row):
                if value is None:
                    continue
                # One extra slot stands for every value that training never showed.
                slots = len(self._vocabulary[j]) + 1
                seen = self._value_counts[label][j][value]  # a Counter gives 0 if absent
                total += math.log(seen + self._alpha)
                # The denominator is filled + alpha * slots. Taking slots out as a
                # factor keeps a very large alpha from overflowing.
                total -= math.log(slots)
                total -= math.log(self._filled[label][j] / slots + self._alpha)
            result[label] = total
        return result

    def posterior(
        self, row: Sequence, priors: Mapping[Label, float] | None = None
    ) -> dict[Label, float]:
        """Return the probability of each label for this row, in first-seen label order."""
        return _posterior(self._log_likelihood(row), self._label_counts, priors)

    def predict(self, row: Sequence, priors: Mapping[Label, float] | None = None) -> Label:
        """Return the most probable label. The label seen first in training wins a tie."""
        return _most_probable_label(self.posterior(row, priors))


def choose_action(
    posterior: Mapping[Label, float], costs: Mapping[Action, Mapping[Label, float]]
) -> Decision:
    """Return the action with the smallest expected cost, and that cost.

    The first action listed in costs wins a tie.
    """
    _check_priors(posterior, posterior)
    if not costs:
        raise ValueError("at least one action is required")
    expected = {}
    for action, by_label in costs.items():
        if set(by_label) != set(posterior):
            raise ValueError(f"action {action!r} must have one cost for each label")
        if not all(_is_number(cost) for cost in by_label.values()):
            raise ValueError("each cost must be a finite number")
        expected[action] = math.fsum(p * by_label[label] for label, p in posterior.items())
    best = min(expected.values())
    limit = best + TIE_TOLERANCE * max(1.0, abs(best))
    return next(Decision(a, cost) for a, cost in expected.items() if cost <= limit)


def decide_scenarios(
    model: "BayesClassifier | GaussianBayesClassifier",
    row: Sequence,
    scenarios: Mapping[str, Scenario],
) -> dict[str, Decision]:
    """Return the decision for this row in each named scenario, in the given order."""
    # The feature evidence does not depend on the scenario, so compute it once.
    evidence = model._log_likelihood(row)
    return {
        name: choose_action(
            _posterior(evidence, model._label_counts, scenario.priors), scenario.costs
        )
        for name, scenario in scenarios.items()
    }


# ---------- variants ----------


def flag_threshold(false_alarm_cost: float, miss_cost: float) -> float:
    """Return the probability of the positive label at which flagging and ignoring cost the same.

    A flag on a negative case costs false_alarm_cost. An ignored positive case costs miss_cost.
    A correct action costs 0.
    """
    if not (_is_number(false_alarm_cost) and _is_number(miss_cost)):
        raise ValueError("each cost must be a finite number")
    if false_alarm_cost < 0 or miss_cost < 0 or false_alarm_cost == miss_cost == 0:
        raise ValueError("costs must be at least 0, and one of them must be above 0")
    largest = max(false_alarm_cost, miss_cost)  # scaling avoids overflow in the sum
    false_alarm, miss = false_alarm_cost / largest, miss_cost / largest
    return false_alarm / (false_alarm + miss)


class GaussianBayesClassifier:
    """Classifier for rows of numeric features."""

    def __init__(self, min_variance: float = 1e-9) -> None:
        if not _is_number(min_variance) or min_variance <= 0:
            raise ValueError("min_variance must be a finite number above 0")
        self._min_variance = min_variance
        self._width: int | None = None
        self._label_counts: dict[Label, int] = {}
        self._parameters: dict[Label, list[tuple[float, float]]] = {}

    @staticmethod
    def _check_numbers(row) -> None:
        for value in row:
            if value is None:
                continue
            if not _is_number(value) or abs(value) > MAX_MAGNITUDE:
                raise ValueError(f"not a usable number: {value!r}")

    def fit(
        self, rows: Sequence[Sequence[float | None]], labels: Sequence[Label]
    ) -> "GaussianBayesClassifier":
        """Return this classifier after training it on these rows only."""
        rows, labels, width = _check_training(rows, labels, None)
        if not rows:
            raise ValueError("training needs at least one row")
        columns: dict[Label, list[list[float]]] = {}
        for row, label in zip(rows, labels):
            self._check_numbers(row)
            by_feature = columns.setdefault(label, [[] for _ in range(width)])
            for j, value in enumerate(row):
                if value is not None:
                    by_feature[j].append(float(value))
        parameters = {}
        for label, by_feature in columns.items():
            parameters[label] = []
            for values in by_feature:
                if not values:
                    raise ValueError(f"label {label!r} has a feature with no values")
                mean = math.fsum(values) / len(values)
                variance = math.fsum((x - mean) * (x - mean) for x in values) / len(values)
                parameters[label].append((mean, max(variance, self._min_variance)))
        self._width = width
        self._label_counts = dict(Counter(labels))  # keeps first-seen order
        self._parameters = parameters
        return self

    def _log_likelihood(self, row) -> dict:
        if not self._label_counts:
            raise ValueError("train the classifier first")
        _check_row_shape(row, self._width)
        self._check_numbers(row)
        result = {}
        for label, parameters in self._parameters.items():
            total = 0.0
            for value, (mean, variance) in zip(row, parameters):
                if value is None:
                    continue
                gap = value - mean
                total -= 0.5 * (math.log(2 * math.pi) + math.log(variance))
                total -= gap * gap / variance / 2
            result[label] = total
        return result

    def posterior(
        self, row: Sequence[float | None], priors: Mapping[Label, float] | None = None
    ) -> dict[Label, float]:
        """Return the probability of each label for this row, in first-seen label order."""
        return _posterior(self._log_likelihood(row), self._label_counts, priors)

    def predict(
        self, row: Sequence[float | None], priors: Mapping[Label, float] | None = None
    ) -> Label:
        """Return the most probable label. The label seen first in training wins a tie."""
        return _most_probable_label(self.posterior(row, priors))
