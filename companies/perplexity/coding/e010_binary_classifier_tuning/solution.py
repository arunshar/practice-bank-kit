"""e010: train a binary classifier, then improve its first score without fooling yourself.

The real round allows scikit-learn. This file uses only the standard library, so it runs
anywhere and shows what the library calls do. solution.md has the scikit-learn version.
"""
from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from fractions import Fraction
from typing import Any

Row = Sequence[float]
ModelFactory = Callable[[], Any]
METRICS = ("accuracy", "f1", "roc_auc")


@dataclass
class ExperimentReport:
    """The result of one experiment."""

    metric: str
    train_indices: list[int]
    test_indices: list[int]
    cv_scores: dict[str, float]
    best_name: str
    threshold: float
    baseline_test: float
    final_test: float


# ---------------------------------------------------------------- input checks

def _check_labels(y: Sequence[int]) -> None:
    if len(y) == 0:
        raise ValueError("labels must not be empty")
    for label in y:
        if not isinstance(label, int) or isinstance(label, bool) or label not in (0, 1):
            raise ValueError(f"every label must be the integer 0 or 1, got {label!r}")


def _check_rows(X: Sequence[Row]) -> None:
    if len(X) == 0 or len(X[0]) == 0:
        raise ValueError("X needs at least one row and one feature")
    width = len(X[0])
    for row in X:
        if len(row) != width:
            raise ValueError("every row must have the same number of features")
        if not all(math.isfinite(value) for value in row):
            raise ValueError("features must be finite numbers")


def _check_scores(y: Sequence[int], scores: Sequence[float]) -> None:
    _check_labels(y)
    if len(y) != len(scores):
        raise ValueError("labels and scores must have the same length")
    if not all(math.isfinite(s) for s in scores):
        raise ValueError("scores must be finite numbers")


def _indices_by_class(y: Sequence[int]) -> list[list[int]]:
    return [[i for i, label in enumerate(y) if label == c] for c in (0, 1)]


# ---------------------------------------------------------------- part 1: data splits

def stratified_split(y: Sequence[int], test_fraction: float = 0.25,
                     seed: int = 0) -> tuple[list[int], list[int]]:
    """Return (train_indices, test_indices), both increasing."""
    _check_labels(y)
    if not 0 < test_fraction < 1:
        raise ValueError("test_fraction must be strictly between 0 and 1")
    rng = random.Random(seed)
    train: list[int] = []
    test: list[int] = []
    for members in _indices_by_class(y):
        if len(members) < 2:
            raise ValueError("each class needs at least two rows")
        rng.shuffle(members)
        # Exact arithmetic: 0.29 * 50 is slightly below 14.5 in floats.
        wanted = math.floor(Fraction(str(test_fraction)) * len(members) + Fraction(1, 2))
        size = min(max(wanted, 1), len(members) - 1)  # both sides keep both classes
        test += members[:size]
        train += members[size:]
    return sorted(train), sorted(test)


def stratified_folds(y: Sequence[int], k: int = 5, seed: int = 0) -> list[list[int]]:
    """Return k lists of indices, each increasing."""
    _check_labels(y)
    if k < 2:
        raise ValueError("k must be at least 2")
    rng = random.Random(seed)
    folds: list[list[int]] = [[] for _ in range(k)]
    position = 0  # it carries over between classes, so the total sizes stay even too
    for members in _indices_by_class(y):
        if len(members) < k:
            raise ValueError("each class needs at least k rows")
        rng.shuffle(members)
        for index in members:
            folds[position % k].append(index)
            position += 1
    return [sorted(fold) for fold in folds]


# ---------------------------------------------------------------- part 2: metrics

def binary_metrics(y_true: Sequence[int], y_pred: Sequence[int]) -> dict[str, float]:
    """Return a dict with the keys accuracy, precision, recall and f1."""
    _check_labels(y_true)
    _check_labels(y_pred)
    if len(y_true) != len(y_pred):
        raise ValueError("the two label lists must have the same length")
    tp = sum(1 for t, p in zip(y_true, y_pred) if t == 1 and p == 1)
    correct = sum(1 for t, p in zip(y_true, y_pred) if t == p)
    actual, predicted = sum(y_true), sum(y_pred)
    return {
        "accuracy": correct / len(y_true),
        "precision": tp / predicted if predicted else 0.0,
        "recall": tp / actual if actual else 0.0,
        "f1": 2 * tp / (actual + predicted) if actual + predicted else 0.0,
    }


def roc_auc(y_true: Sequence[int], scores: Sequence[float]) -> float:
    """Return the fraction of (positive, negative) pairs that the scores rank correctly."""
    _check_scores(y_true, scores)
    positives = sum(y_true)
    negatives = len(y_true) - positives
    if positives == 0 or negatives == 0:
        raise ValueError("ROC AUC needs both classes")
    order = sorted(range(len(scores)), key=lambda i: scores[i])
    half_wins = 0  # counted in halves, so the arithmetic stays exact
    negatives_below = 0
    start = 0
    while start < len(order):
        end = start
        group = [0, 0]  # how many negatives and positives share this score
        while end < len(order) and scores[order[end]] == scores[order[start]]:
            group[y_true[order[end]]] += 1
            end += 1
        half_wins += group[1] * (2 * negatives_below + group[0])
        negatives_below += group[0]
        start = end
    return half_wins / (2 * positives * negatives)


def score(y_true: Sequence[int], probabilities: Sequence[float], metric: str = "f1",
          threshold: float = 0.5) -> float:
    """Return the named metric. A probability equal to the threshold counts as label 1."""
    if metric not in METRICS:
        raise ValueError(f"unknown metric {metric!r}")
    if metric == "roc_auc":
        return roc_auc(y_true, probabilities)
    _check_scores(y_true, probabilities)
    return binary_metrics(y_true, [int(p >= threshold) for p in probabilities])[metric]


def best_threshold(y_true: Sequence[int], scores: Sequence[float],
                   metric: str = "f1") -> tuple[float, float]:
    """Return (threshold, value) with the largest value of the metric."""
    if metric not in ("accuracy", "f1"):
        raise ValueError("only accuracy and f1 depend on a threshold")
    _check_scores(y_true, scores)
    n, positives = len(y_true), sum(y_true)

    def value(tp: int, predicted: int) -> float:
        if metric == "f1":
            return 2 * tp / (predicted + positives) if predicted + positives else 0.0
        true_negatives = (n - positives) - (predicted - tp)
        return (tp + true_negatives) / n

    # Start with nothing predicted positive, then lower the cut one distinct score at a time.
    order = sorted(range(n), key=lambda i: scores[i], reverse=True)
    best = (value(0, 0), -math.inf, -math.inf)  # (value, closeness to 0.5, prefer lower)
    tp = predicted = 0
    while predicted < n:
        current = scores[order[predicted]]
        while predicted < n and scores[order[predicted]] == current:
            tp += y_true[order[predicted]]
            predicted += 1
        if predicted == n:
            cut = current
        else:
            below = scores[order[predicted]]
            cut = below / 2 + current / 2
            if not below < cut <= current:  # neighboring floats have no number between them
                cut = current
        best = max(best, (value(tp, predicted), -abs(cut - 0.5), -cut))
    return -best[2], best[0]


# ---------------------------------------------------------------- models

class _Scaler:
    """Column means and standard deviations, learned from training rows only."""

    def __init__(self, X: Sequence[Row]) -> None:
        # Dividing by the largest size first keeps the squares from overflowing
        # or vanishing when a column is in very large or very small units.
        self.sizes = [max(map(abs, col)) or 1.0 for col in zip(*X)]
        self.means = []
        self.scales = []
        for col, size in zip(zip(*X), self.sizes):
            units = [v / size for v in col]
            mean = sum(units) / len(units)
            spread = math.sqrt(sum((v - mean) ** 2 for v in units) / len(units))
            self.means.append(mean)
            self.scales.append(spread if min(col) != max(col) and spread > 0 else 1.0)

    def apply(self, row: Row) -> list[float]:
        if len(row) != len(self.means):
            raise ValueError("a row has a different number of features than the training data")
        return [(v / size - m) / s
                for v, size, m, s in zip(row, self.sizes, self.means, self.scales)]


def _sigmoid(z: float) -> float:
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)


def _softplus(z: float) -> float:
    """Return log(1 + e^z) without overflow."""
    return max(z, 0.0) + math.log1p(math.exp(-abs(z)))


def _dot(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(p * q for p, q in zip(a, b))


def _solve(A: list[list[float]], b: list[float]) -> list[float]:
    """Solve A x = b by Gaussian elimination with partial pivoting."""
    n = len(b)
    M = [row[:] + [rhs] for row, rhs in zip(A, b)]
    for c in range(n):
        pivot = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[pivot] = M[pivot], M[c]
        for r in range(c + 1, n):
            f = M[r][c] / M[c][c]
            for j in range(c, n + 1):
                M[r][j] -= f * M[c][j]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        x[r] = (M[r][n] - sum(M[r][j] * x[j] for j in range(r + 1, n))) / M[r][r]
    return x


class LogisticModel:
    """Logistic regression with an L2 penalty, trained by Newton steps.

    degree=2 adds every square and pairwise product, so the boundary can curve.
    balanced=True gives both classes the same total weight in the loss.
    """

    def __init__(self, l2: float = 0.01, degree: int = 1, balanced: bool = False) -> None:
        if not l2 > 0 or degree not in (1, 2):
            raise ValueError("l2 must be positive and degree must be 1 or 2")
        self.l2, self.degree, self.balanced = l2, degree, balanced

    def _expand(self, row: Row) -> list[float]:
        z = self._scaler.apply(row)
        out = [1.0] + z  # the leading 1 is the intercept
        if self.degree == 2:
            out += [z[i] * z[j] for i in range(len(z)) for j in range(i, len(z))]
        return out

    def _loss(self, w: Sequence[float]) -> float:
        data = 0.0
        for row, label, weight in zip(self._rows, self._y, self._weights):
            z = _dot(row, w)
            data += weight * (_softplus(z) - label * z)
        return data / len(self._y) + 0.5 * self.l2 * _dot(w[1:], w[1:])

    def fit(self, X: Sequence[Row], y: Sequence[int]) -> "LogisticModel":
        _check_rows(X)
        _check_labels(y)
        if len(X) != len(y) or len(set(y)) < 2:
            raise ValueError("training needs one label per row and both classes")
        n, positives = len(y), sum(y)
        self._scaler = _Scaler(X)
        self._rows = [self._expand(row) for row in X]
        self._y = list(y)
        class_weight = [n / (2 * (n - positives)), n / (2 * positives)] if self.balanced else [1.0, 1.0]
        self._weights = [class_weight[label] for label in y]
        size = len(self._rows[0])
        w = [0.0] * size
        loss = self._loss(w)
        for _ in range(50):
            # The intercept (index 0) is not penalized.
            gradient = [0.0] + [self.l2 * v for v in w[1:]]
            hessian = [[0.0] * size for _ in range(size)]
            for j in range(size):
                hessian[j][j] = self.l2 if j else 1e-12
            for row, label, weight in zip(self._rows, self._y, self._weights):
                p = _sigmoid(_dot(row, w))
                g, h = weight * (p - label) / n, weight * p * (1 - p) / n
                for i in range(size):
                    gradient[i] += g * row[i]
                    hr = h * row[i]
                    for j in range(size):
                        hessian[i][j] += hr * row[j]
            if max(abs(g) for g in gradient) < 1e-9:
                break
            step = _solve(hessian, gradient)
            rate = 1.0
            while rate > 1e-10:  # halve the step until the loss really falls
                trial = [a - rate * b for a, b in zip(w, step)]
                trial_loss = self._loss(trial)
                if trial_loss < loss:
                    break
                rate /= 2
            else:
                break
            w, loss = trial, trial_loss
        self._w = w
        del self._rows, self._y, self._weights
        return self

    def predict_proba(self, X: Sequence[Row]) -> list[float]:
        _check_rows(X)
        return [_sigmoid(_dot(self._expand(row), self._w)) for row in X]


class NeighborsModel:
    """The share of label 1 among the k nearest training rows, after scaling.

    All training rows count when there are fewer than k.
    """

    def __init__(self, k: int = 5) -> None:
        if k < 1:
            raise ValueError("k must be at least 1")
        self.k = k

    def fit(self, X: Sequence[Row], y: Sequence[int]) -> "NeighborsModel":
        _check_rows(X)
        _check_labels(y)
        if len(X) != len(y):
            raise ValueError("training needs one label per row")
        self._scaler = _Scaler(X)
        self._rows = [self._scaler.apply(row) for row in X]
        self._y = list(y)
        return self

    def predict_proba(self, X: Sequence[Row]) -> list[float]:
        _check_rows(X)
        out = []
        for row in X:
            z = self._scaler.apply(row)
            # Sorting pairs breaks a distance tie by the earlier training row.
            near = sorted((sum((a - b) ** 2 for a, b in zip(z, r)), i)
                          for i, r in enumerate(self._rows))[:self.k]
            out.append(sum(self._y[i] for _, i in near) / len(near))
        return out


def default_candidates() -> dict[str, ModelFactory]:
    """Return a dict from a name to a function that builds an untrained model. The baseline is first."""
    return {
        "baseline": lambda: LogisticModel(l2=0.01),
        "linear_balanced": lambda: LogisticModel(l2=0.01, balanced=True),
        "quadratic_l2_0.001": lambda: LogisticModel(l2=0.001, degree=2),
        "quadratic_l2_0.01": lambda: LogisticModel(l2=0.01, degree=2),
        "quadratic_l2_0.1": lambda: LogisticModel(l2=0.1, degree=2),
        "neighbors_5": lambda: NeighborsModel(5),
        "neighbors_15": lambda: NeighborsModel(15),
    }


# ---------------------------------------------------------------- part 3: the experiment

def cross_validate(make_model: ModelFactory, X: Sequence[Row], y: Sequence[int],
                   metric: str = "f1", k: int = 5, seed: int = 0) -> tuple[float, list[float]]:
    """Return (mean fold score at threshold 0.5, one held-out probability per row)."""
    _check_rows(X)
    if len(X) != len(y):
        raise ValueError("X and y must have the same length")
    held_out = [0.0] * len(y)
    fold_scores = []
    for fold in stratified_folds(y, k, seed):
        inside = set(fold)
        rest = [i for i in range(len(y)) if i not in inside]
        model = make_model()  # a new model each time, so nothing leaks between folds
        model.fit([X[i] for i in rest], [y[i] for i in rest])
        probabilities = model.predict_proba([X[i] for i in fold])
        for i, p in zip(fold, probabilities):
            held_out[i] = p
        fold_scores.append(score([y[i] for i in fold], probabilities, metric))
    return sum(fold_scores) / k, held_out


def run_experiment(X: Sequence[Row], y: Sequence[int],
                   candidates: dict[str, ModelFactory] | None = None, metric: str = "f1",
                   test_fraction: float = 0.25, k: int = 5, seed: int = 0) -> ExperimentReport:
    """Return the report of one full experiment."""
    if metric not in METRICS:
        raise ValueError(f"unknown metric {metric!r}")
    _check_rows(X)
    if len(X) != len(y):
        raise ValueError("X and y must have the same length")
    if candidates is None:
        candidates = default_candidates()
    if not candidates:
        raise ValueError("at least one candidate is needed")
    train, test = stratified_split(y, test_fraction, seed)
    X_train, y_train = [X[i] for i in train], [y[i] for i in train]
    X_test, y_test = [X[i] for i in test], [y[i] for i in test]

    # Every choice below this line sees the training part only.
    cv_scores: dict[str, float] = {}
    held_out: dict[str, list[float]] = {}
    for name, make_model in candidates.items():
        cv_scores[name], held_out[name] = cross_validate(make_model, X_train, y_train, metric, k, seed)
    best_name = max(cv_scores, key=lambda name: cv_scores[name])  # max keeps the first of a tie
    threshold = 0.5
    if metric != "roc_auc":
        threshold, _ = best_threshold(y_train, held_out[best_name], metric)

    # The test part is used once here, after every choice is fixed.
    baseline = next(iter(candidates.values()))()
    baseline.fit(X_train, y_train)
    final = candidates[best_name]()
    final.fit(X_train, y_train)
    return ExperimentReport(
        metric=metric, train_indices=train, test_indices=test, cv_scores=cv_scores,
        best_name=best_name, threshold=threshold,
        baseline_test=score(y_test, baseline.predict_proba(X_test), metric),
        final_test=score(y_test, final.predict_proba(X_test), metric, threshold),
    )
