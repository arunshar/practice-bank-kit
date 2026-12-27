"""b087: bagging (bootstrap aggregating) from scratch, standard library only.

Read the file in this order:

1. bootstrap_indices, majority_vote and mean_vote are the core of bagging.
2. BaggingClassifier and BaggingRegressor train the learners and combine them.
3. DecisionTree is the default base learner.

Variants in this file: regression, soft voting, out-of-bag estimates, random
feature subsets (random forest), sample size, sampling without replacement,
a base learner that the caller supplies, and the two functions that complete
a template around a given classifier.
"""

from __future__ import annotations

import math
import random
from collections import Counter
from fractions import Fraction
from numbers import Real
from typing import Any, Callable, Iterable, Protocol, Sequence

Row = Sequence[float]


class Learner(Protocol):
    """The two methods that bagging needs from a base learner."""

    def fit(self, rows: Sequence[Row], targets: Sequence[Any]) -> Any: ...

    def predict_one(self, row: Row) -> Any: ...


# A factory builds one untrained learner. It gets that learner's own generator.
LearnerFactory = Callable[[random.Random], Learner]


# ---------------------------------------------------------------------------
# Input checks
# ---------------------------------------------------------------------------

def _positive_int(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be an integer of at least 1")
    return value


def _is_finite_number(value: Any) -> bool:
    if isinstance(value, bool) or not isinstance(value, Real):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:  # an int too large for a float
        return False


def _clean_rows(rows: Iterable[Row], width: int | None = None) -> list[list[float]]:
    """Copy the rows as floats. All rows need the same width, at least 1."""
    cleaned: list[list[float]] = []
    for row in rows:
        values = list(row)
        if width is None:
            width = len(values)
        if len(values) != width or width == 0:
            raise ValueError("every row needs the same number of features, at least 1")
        if not all(_is_finite_number(value) for value in values):
            raise ValueError("every feature must be a finite number")
        cleaned.append([float(value) for value in values])
    return cleaned


def _clean_labels(labels: Iterable[Any]) -> list[Any]:
    """Labels can be negative, zero or strings, but they must sort together."""
    cleaned = list(labels)
    try:
        sorted(set(cleaned))
    except TypeError as error:
        raise ValueError("labels must be hashable and comparable") from error
    if any(label != label for label in cleaned):  # only NaN differs from itself
        raise ValueError("a label cannot be NaN")
    return cleaned


def _clean_numbers(values: Iterable[Any]) -> list[float]:
    cleaned = list(values)
    if not all(_is_finite_number(value) for value in cleaned):
        raise ValueError("every regression target must be a finite number")
    return cleaned


# ---------------------------------------------------------------------------
# The core of bagging
# ---------------------------------------------------------------------------

def bootstrap_indices(
    n_rows: int, size: int, rng: random.Random, replace: bool = True
) -> list[int]:
    """Draw `size` row indices from 0 to n_rows - 1.

    With replacement this is a bootstrap sample. Without replacement every
    index is distinct, and the method is called pasting.
    """
    _positive_int(n_rows, "n_rows")
    _positive_int(size, "size")
    if replace:
        return [rng.randrange(n_rows) for _ in range(size)]
    if size > n_rows:
        raise ValueError("without replacement, size cannot exceed n_rows")
    return rng.sample(range(n_rows), size)


def majority_vote(votes: Iterable[Any]) -> Any:
    """Return the most common label. The smallest label wins a tie."""
    counts = Counter(_clean_labels(votes))
    if not counts:
        raise ValueError("a vote needs at least one label")
    most = max(counts.values())
    return min(label for label, count in counts.items() if count == most)


def mean_vote(values: Iterable[float]) -> float:
    """Return the mean. fsum makes the result independent of the order."""
    numbers = _clean_numbers(values)
    if not numbers:
        raise ValueError("a mean needs at least one value")
    return math.fsum(numbers) / len(numbers)


# ---------------------------------------------------------------------------
# Default base learner: a binary decision tree
# ---------------------------------------------------------------------------

class DecisionTree:
    """A tree of tests `row[feature] <= threshold`, where true goes left.

    Classification minimizes the weighted Gini impurity, and regression
    minimizes the squared error. Both goals turn into the same rule: maximize
    S_left / n_left + S_right / n_right. For classification S is the sum of
    squared class counts. For regression S is the squared sum of the targets.

    The nodes sit in flat lists and the build uses its own stack, so a deep
    tree does not reach Python's recursion limit.
    """

    def __init__(
        self,
        task: str = "classification",
        max_depth: int | None = None,
        max_features: int | None = None,
        rng: random.Random | None = None,
    ) -> None:
        if task not in ("classification", "regression"):
            raise ValueError("task must be 'classification' or 'regression'")
        if max_depth is not None and (
            isinstance(max_depth, bool) or not isinstance(max_depth, int) or max_depth < 0
        ):
            raise ValueError("max_depth must be None or an integer of at least 0")
        if max_features is not None:
            _positive_int(max_features, "max_features")
        self.task = task
        self.max_depth = max_depth
        self.max_features = max_features
        self.rng = rng if rng is not None else random.Random(0)
        self.width = 0
        # Node i is a leaf when feature[i] is None.
        self.feature: list[int | None] = []
        self.threshold: list[float] = []
        self.left: list[int] = []
        self.right: list[int] = []
        self.value: list[Any] = []
        self.counts: list[Counter | None] = []

    def fit(self, rows: Sequence[Row], targets: Sequence[Any]) -> "DecisionTree":
        data = _clean_rows(rows)
        if self.task == "classification":
            goals = _clean_labels(targets)
        else:
            goals = _clean_numbers(targets)
        if not data or len(data) != len(goals):
            raise ValueError("rows and targets must have the same length, at least 1")
        self.width = len(data[0])
        if self.max_features is not None and self.max_features > self.width:
            raise ValueError("max_features cannot exceed the number of features")

        self.feature, self.threshold = [], []
        self.left, self.right = [], []
        self.value, self.counts = [], []

        root = self._add_leaf([goals[i] for i in range(len(data))])
        stack = [(root, list(range(len(data))), 0)]
        while stack:
            node, members, depth = stack.pop()
            if self.max_depth is not None and depth >= self.max_depth:
                continue
            first = goals[members[0]]
            if all(goals[i] == first for i in members):
                continue  # the node is pure
            split = self._best_split(data, goals, members)
            if split is None:
                continue  # every row in the node has the same features
            feature, threshold = split
            go_left = [i for i in members if data[i][feature] <= threshold]
            go_right = [i for i in members if data[i][feature] > threshold]
            self.feature[node] = feature
            self.threshold[node] = threshold
            self.left[node] = self._add_leaf([goals[i] for i in go_left])
            self.right[node] = self._add_leaf([goals[i] for i in go_right])
            stack.append((self.right[node], go_right, depth + 1))
            stack.append((self.left[node], go_left, depth + 1))
        return self

    def predict_one(self, row: Row) -> Any:
        """Predict one clean row. The ensembles check the values beforehand."""
        return self.value[self._leaf(row)]

    def proba_one(self, row: Row) -> dict[Any, Fraction]:
        """Return the exact class shares in the leaf that the row reaches."""
        counts = self.counts[self._leaf(row)]
        if counts is None:
            raise ValueError("a regression tree has no class shares")
        total = sum(counts.values())
        return {label: Fraction(count, total) for label, count in counts.items()}

    def _leaf(self, row: Row) -> int:
        if not self.value:
            raise RuntimeError("call fit before predict")
        if len(row) != self.width:
            raise ValueError("the row has the wrong number of features")
        node = 0
        while (feature := self.feature[node]) is not None:
            goes_left = row[feature] <= self.threshold[node]
            node = self.left[node] if goes_left else self.right[node]
        return node

    def _add_leaf(self, goals: list[Any]) -> int:
        self.feature.append(None)
        self.threshold.append(0.0)
        self.left.append(-1)
        self.right.append(-1)
        if self.task == "classification":
            self.counts.append(Counter(goals))
            self.value.append(majority_vote(goals))
        else:
            self.counts.append(None)
            self.value.append(mean_vote(goals))
        return len(self.feature) - 1

    def _features_to_try(self, data: list[list[float]], members: list[int]) -> list[int]:
        """Return all features, or max_features random ones that can split."""
        if self.max_features is None:
            return list(range(self.width))
        order = list(range(self.width))
        self.rng.shuffle(order)
        chosen: list[int] = []
        for feature in order:
            first = data[members[0]][feature]
            if any(data[i][feature] != first for i in members):
                chosen.append(feature)
                if len(chosen) == self.max_features:
                    break
        return sorted(chosen)  # the tie rule needs increasing feature numbers

    def _best_split(
        self, data: list[list[float]], goals: list[Any], members: list[int]
    ) -> tuple[int, float] | None:
        """Sort each feature once, then move the rows from right to left.

        A score is a fraction, and two scores are compared by cross
        multiplication. Integer targets and class counts therefore stay exact.
        A strict comparison keeps the lowest feature, then the lowest threshold.
        """
        total = len(members)
        best: tuple[int, float] | None = None
        best_top: float = 0
        best_bottom: int = 1
        origin = goals[members[0]]  # one shift for the whole node, see _square_scores
        for feature in self._features_to_try(data, members):
            order = sorted(members, key=lambda i: data[i][feature])
            if self.task == "classification":
                scores = self._gini_scores([goals[i] for i in order])
            else:
                scores = self._square_scores([goals[i] - origin for i in order])
            for n_left, score_top in enumerate(scores, start=1):
                low = data[order[n_left - 1]][feature]
                high = data[order[n_left]][feature]
                if low == high:
                    continue  # equal values cannot be separated
                bottom = n_left * (total - n_left)
                if best is None or score_top * best_bottom > best_top * bottom:
                    middle = low / 2 + high / 2
                    if not low <= middle < high:  # rounding between close floats
                        middle = low
                    best = (feature, middle)
                    best_top, best_bottom = score_top, bottom
        return best

    @staticmethod
    def _gini_scores(labels: list[Any]) -> Iterable[int]:
        """Yield S_left * n_right + S_right * n_left for each cut position."""
        left: Counter = Counter()
        right = Counter(labels)
        left_squares = 0
        right_squares = sum(count * count for count in right.values())
        for n_left, label in enumerate(labels[:-1], start=1):
            left_squares += 2 * left[label] + 1  # (c + 1)^2 - c^2
            right_squares -= 2 * right[label] - 1  # c^2 - (c - 1)^2
            left[label] += 1
            right[label] -= 1
            yield left_squares * (len(labels) - n_left) + right_squares * n_left

    @staticmethod
    def _square_scores(shifted: list[float]) -> Iterable[float]:
        """The same score for regression, where S is a squared sum.

        The caller subtracts one target of the node from all targets. This does
        not change which split is best, it keeps the squares small, and integer
        targets stay exact. Every feature must use the same shift, because the
        scores of different features are compared with each other.
        """
        total_sum = sum(shifted)
        left_sum: float = 0
        for n_left, value in enumerate(shifted[:-1], start=1):
            left_sum += value
            right_sum = total_sum - left_sum
            yield left_sum * left_sum * (len(shifted) - n_left) + right_sum * right_sum * n_left


# ---------------------------------------------------------------------------
# The ensembles
# ---------------------------------------------------------------------------

class _Bagging:
    """Shared training code. The two subclasses decide how to combine votes."""

    task = ""

    def __init__(
        self,
        n_estimators: int = 25,
        max_samples: int | None = None,
        replace: bool = True,
        max_depth: int | None = None,
        max_features: int | None = None,
        make_learner: LearnerFactory | None = None,
        seed: int = 0,
    ) -> None:
        self.n_estimators = _positive_int(n_estimators, "n_estimators")
        if max_samples is not None:
            _positive_int(max_samples, "max_samples")
        self.max_samples = max_samples
        self.replace = replace
        self.seed = seed
        if make_learner is None:
            DecisionTree(self.task, max_depth, max_features)  # check the settings now

            def make_learner(rng: random.Random) -> Learner:
                return DecisionTree(self.task, max_depth, max_features, rng)

        elif max_depth is not None or max_features is not None:
            raise ValueError("max_depth and max_features belong to the default tree")
        self.make_learner = make_learner
        self.learners: list[Learner] = []
        self.samples: list[list[int]] = []
        self._rows: list[list[float]] = []
        self._targets: list[Any] = []

    def _clean_targets(self, targets: Iterable[Any]) -> list[Any]:
        raise NotImplementedError

    def _combine(self, votes: Iterable[Any]) -> Any:
        raise NotImplementedError

    def fit(
        self,
        rows: Iterable[Row],
        targets: Iterable[Any],
        samples: Sequence[Sequence[int]] | None = None,
    ) -> Any:
        """Train every learner on its own sample.

        `samples` is optional. It fixes the drawn row indices, so an example
        can be worked out by hand.
        """
        data = _clean_rows(rows)
        goals = self._clean_targets(targets)
        n_rows = len(data)
        if n_rows == 0 or n_rows != len(goals):
            raise ValueError("rows and targets must have the same length, at least 1")
        fixed = None if samples is None else self._check_samples(samples, n_rows)

        # One generator per learner. The learners could then train in parallel,
        # and adding learners does not change the earlier ones.
        master = random.Random(self.seed)
        learners: list[Learner] = []
        used: list[list[int]] = []
        for number in range(self.n_estimators):
            rng = random.Random(master.getrandbits(64))
            if fixed is None:
                size = n_rows if self.max_samples is None else self.max_samples
                indices = bootstrap_indices(n_rows, size, rng, self.replace)
            else:
                indices = fixed[number]
            learner = self.make_learner(rng)  # a new learner every time
            learner.fit([data[i] for i in indices], [goals[i] for i in indices])
            learners.append(learner)
            used.append(indices)
        self.learners, self.samples = learners, used
        self._rows, self._targets = data, goals
        return self

    def _check_samples(self, samples: Sequence[Sequence[int]], n_rows: int) -> list[list[int]]:
        fixed = [list(sample) for sample in samples]
        if len(fixed) != self.n_estimators:
            raise ValueError("samples must hold one index list per learner")
        for sample in fixed:
            if not sample:
                raise ValueError("a sample cannot be empty")
            for index in sample:
                # A negative index would silently read from the end of the list.
                if isinstance(index, bool) or not isinstance(index, int):
                    raise ValueError("a row index must be an integer")
                if not 0 <= index < n_rows:
                    raise ValueError("a row index must be from 0 to n_rows - 1")
        return fixed

    def _queries(self, rows: Iterable[Row]) -> list[list[float]]:
        if not self.learners:
            raise RuntimeError("call fit before predict")
        return _clean_rows(rows, len(self._rows[0]))

    def predict(self, rows: Iterable[Row]) -> list[Any]:
        """Ask every learner about every row and combine the answers."""
        return [
            self._combine(learner.predict_one(row) for learner in self.learners)
            for row in self._queries(rows)
        ]

    def oob_predictions(self) -> list[Any]:
        """Predict each training row with the learners that never saw it.

        The entry is None when every learner saw the row.
        """
        if not self.learners:
            raise RuntimeError("call fit before asking for out-of-bag results")
        votes: list[list[Any]] = [[] for _ in self._rows]
        for learner, sample in zip(self.learners, self.samples):
            seen = set(sample)
            for i, row in enumerate(self._rows):
                if i not in seen:
                    votes[i].append(learner.predict_one(row))
        return [self._combine(answers) if answers else None for answers in votes]

    def _oob_pairs(self) -> list[tuple[Any, Any]]:
        """Pair each out-of-bag prediction with its target."""
        predictions = self.oob_predictions()
        in_every_sample = set.intersection(*(set(sample) for sample in self.samples))
        pairs = [
            (predictions[i], self._targets[i])
            for i in range(len(predictions))
            if i not in in_every_sample
        ]
        if not pairs:
            raise ValueError("no row is out of bag, so there is no estimate")
        return pairs


class BaggingClassifier(_Bagging):
    """Bagging with a majority vote."""

    task = "classification"

    def _clean_targets(self, targets: Iterable[Any]) -> list[Any]:
        return _clean_labels(targets)

    def _combine(self, votes: Iterable[Any]) -> Any:
        return majority_vote(votes)

    def _mean_shares(self, row: Row) -> dict[Any, Fraction]:
        totals: dict[Any, Fraction] = {}
        for learner in self.learners:
            proba_one = getattr(learner, "proba_one", None)
            if proba_one is None:
                raise ValueError("soft voting needs base learners with proba_one")
            for label, share in proba_one(row).items():
                totals[label] = totals.get(label, Fraction(0)) + Fraction(share)
        return {label: total / len(self.learners) for label, total in totals.items()}

    def predict_proba(self, rows: Iterable[Row]) -> list[dict[Any, float]]:
        """Average the class shares. Every training label gets an entry."""
        queries = self._queries(rows)
        labels = sorted(set(self._targets))
        result = []
        for row in queries:
            shares = self._mean_shares(row)
            result.append({label: float(shares.get(label, 0)) for label in labels})
        return result

    def predict_soft(self, rows: Iterable[Row]) -> list[Any]:
        """Return the label with the largest mean share, smallest label on a tie."""
        answers = []
        for row in self._queries(rows):
            shares = self._mean_shares(row)
            most = max(shares.values())
            answers.append(min(label for label, share in shares.items() if share == most))
        return answers

    def oob_error(self) -> float:
        """Return the share of out-of-bag predictions that are wrong."""
        pairs = self._oob_pairs()
        return sum(guess != truth for guess, truth in pairs) / len(pairs)


class BaggingRegressor(_Bagging):
    """Bagging with a mean."""

    task = "regression"

    def _clean_targets(self, targets: Iterable[Any]) -> list[Any]:
        return _clean_numbers(targets)

    def _combine(self, votes: Iterable[Any]) -> float:
        return mean_vote(votes)

    def oob_error(self) -> float:
        """Return the mean squared error of the out-of-bag predictions."""
        pairs = self._oob_pairs()
        return math.fsum((guess - truth) ** 2 for guess, truth in pairs) / len(pairs)


# ---------------------------------------------------------------------------
# The template form: the classifier is given, you write the two loops
# ---------------------------------------------------------------------------

class BatchClassifier(Protocol):
    """A supplied classifier that predicts many rows at once."""

    def fit(self, rows: Sequence[Row], labels: Sequence[Any]) -> Any: ...

    def predict(self, rows: Sequence[Row]) -> Sequence[Any]: ...


def fit_template_ensemble(
    rows: Sequence[Row],
    labels: Sequence[Any],
    make_classifier: Callable[[], BatchClassifier],
    n_estimators: int,
    seed: int = 0,
) -> list[BatchClassifier]:
    """Return n_estimators new classifiers, each trained on its own random sample.

    A sample holds len(rows) rows, drawn with replacement.
    """
    _positive_int(n_estimators, "n_estimators")
    n_rows = len(rows)
    if n_rows == 0 or n_rows != len(labels):
        raise ValueError("rows and labels must have the same length, at least 1")
    rng = random.Random(seed)
    models: list[BatchClassifier] = []
    for _ in range(n_estimators):
        picked = bootstrap_indices(n_rows, n_rows, rng)
        model = make_classifier()  # a new classifier every time
        model.fit([rows[i] for i in picked], [labels[i] for i in picked])
        models.append(model)
    return models


def predict_template_ensemble(
    models: Sequence[BatchClassifier], rows: Sequence[Row]
) -> list[Any]:
    """Return one label per row: the most common answer of the classifiers.

    The smallest label wins a tie.
    """
    if not models:
        raise ValueError("there is no trained classifier")
    queries = list(rows)
    if not queries:
        return []
    answers = [list(model.predict(queries)) for model in models]
    if any(len(answer) != len(queries) for answer in answers):
        raise ValueError("a classifier must return one label per row")  # zip would cut
    return [majority_vote(votes) for votes in zip(*answers)]
