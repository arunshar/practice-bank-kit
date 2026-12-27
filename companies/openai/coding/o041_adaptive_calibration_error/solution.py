"""o041: loss bounds for one example, and Adaptive Calibration Error (ACE)."""
from __future__ import annotations

import math
import operator
from itertools import accumulate
from typing import List, NamedTuple, Optional, Sequence, Tuple

SUM_TOLERANCE = 1e-4  # a row of probabilities must add up to 1 within this amount


class ReliabilityBin(NamedTuple):
    """One bin: its size, its mean confidence and its observed hit rate."""

    count: int
    mean_confidence: float
    hit_rate: float

    @property
    def gap(self) -> float:
        """Return the absolute difference between hit rate and mean confidence."""
        return abs(self.hit_rate - self.mean_confidence)


# ------------------------------------------------------------------ validation

def _positive_int(value: int, name: str) -> int:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be an integer")
    try:
        number = operator.index(value)  # also accepts NumPy integers
    except TypeError:
        raise ValueError(f"{name} must be an integer") from None
    if number < 1:
        raise ValueError(f"{name} must be at least 1")
    return number


def _check_label(label: int, num_classes: int) -> int:
    # A label of -1 would silently read the last class, so check the range here.
    if isinstance(label, bool):
        raise ValueError("a label must be an integer class index")
    try:
        index = operator.index(label)
    except TypeError:
        raise ValueError("a label must be an integer class index") from None
    if not 0 <= index < num_classes:
        raise ValueError(f"label {index} is outside 0..{num_classes - 1}")
    return index


def _check_probability(value: float) -> float:
    # float() would also read text such as "0.5", so reject text and booleans.
    if isinstance(value, (str, bytes, bool)):
        raise ValueError("a probability must be a number")
    try:
        number = float(value)
    except (TypeError, OverflowError):
        raise ValueError("a probability must be a number") from None
    # The comparison is False for nan, so nan is rejected too. Float32 softmax
    # output can exceed 1 by a rounding error, so a tiny excess is clipped.
    if not 0.0 <= number <= 1.0 + 1e-6:
        raise ValueError(f"{number} is not a probability")
    return min(number, 1.0)


def _check_row(row: Sequence[float]) -> List[float]:
    values = [_check_probability(value) for value in row]
    if len(values) < 2:
        raise ValueError("a row needs at least two classes")
    if abs(math.fsum(values) - 1.0) > SUM_TOLERANCE:
        raise ValueError("a row of probabilities must add up to 1")
    return values


def _check_batch(
    probs: Sequence[Sequence[float]], labels: Sequence[int]
) -> Tuple[List[List[float]], List[int]]:
    rows = [_check_row(row) for row in probs]
    if not rows:
        raise ValueError("at least one example is needed")
    if len(rows) != len(labels):
        raise ValueError("probs and labels need the same length")
    num_classes = len(rows[0])
    if any(len(row) != num_classes for row in rows):
        raise ValueError("every row needs the same number of classes")
    return rows, [_check_label(label, num_classes) for label in labels]


# ---------------------------------------------------------- part 1: loss bounds

def cross_entropy(row: Sequence[float], label: int) -> float:
    """Return minus the natural log of row[label], or inf when row[label] is 0."""
    values = _check_row(row)
    p_true = values[_check_label(label, len(values))]
    return math.inf if p_true == 0.0 else 0.0 - math.log(p_true)


def loss_bounds(num_classes: int, correct: bool) -> Tuple[float, float]:
    """Return (lower, upper) bounds of the cross-entropy loss of one example.

    correct says whether the predicted class equals the true class.
    The upper bound is math.inf when the loss has no finite bound.
    """
    classes = _positive_int(num_classes, "num_classes")
    if classes < 2:
        raise ValueError("num_classes must be at least 2")
    if correct:
        # The true class holds the largest of K numbers that sum to 1: 1/K <= p <= 1.
        return 0.0, math.log(classes)
    # Another class is at least as large as the true class: 0 <= p <= 1/2.
    return math.log(2.0), math.inf


# ------------------------------------------------------------------ part 2: ACE

class _SortedColumn:
    """Confidences in increasing order, with running sums of confidence and hits."""

    def __init__(self, confidences: Sequence[float], hits: Sequence[int]) -> None:
        # sorted() is stable, so equal confidences stay in input order.
        order = sorted(range(len(confidences)), key=confidences.__getitem__)
        self.size = len(order)
        self._confidence = list(accumulate((confidences[i] for i in order), initial=0.0))
        self._hits = list(accumulate((hits[i] for i in order), initial=0))

    def bin(self, start: int, stop: int) -> ReliabilityBin:
        count = stop - start
        return ReliabilityBin(
            count,
            (self._confidence[stop] - self._confidence[start]) / count,
            (self._hits[stop] - self._hits[start]) / count,
        )

    def bins(self, num_bins: int) -> List[ReliabilityBin]:
        used = min(num_bins, self.size)  # so that no bin is empty
        edges = [r * self.size // used for r in range(used + 1)]
        return [self.bin(a, b) for a, b in zip(edges, edges[1:])]

    def mean_gap(self, num_bins: int) -> float:
        bins = self.bins(num_bins)
        return math.fsum(b.gap for b in bins) / len(bins)


def reliability_bins(
    confidences: Sequence[float], hits: Sequence[int], num_bins: int
) -> List[ReliabilityBin]:
    """Return the bins, lowest confidence first, by the rule in the question.

    hits[i] is 1 when the event that confidences[i] describes happened, else 0.
    """
    values = [_check_probability(value) for value in confidences]
    if not values:
        raise ValueError("at least one confidence is needed")
    if len(values) != len(hits):
        raise ValueError("confidences and hits need the same length")
    if any(hit not in (0, 1) for hit in hits):
        raise ValueError("every hit must be 0 or 1")
    outcomes = [int(hit) for hit in hits]
    return _SortedColumn(values, outcomes).bins(_positive_int(num_bins, "num_bins"))


def _class_columns(
    rows: List[List[float]], labels: List[int], threshold: Optional[float] = None
) -> List[_SortedColumn]:
    """One column per class. A class with no value above threshold is left out."""
    columns = []
    for k in range(len(rows[0])):
        kept = [
            (row[k], int(label == k))
            for row, label in zip(rows, labels)
            if threshold is None or row[k] > threshold
        ]
        if kept:
            columns.append(_SortedColumn([p for p, _ in kept], [h for _, h in kept]))
    return columns


def _mean(values: Sequence[float]) -> float:
    return math.fsum(values) / len(values)


def adaptive_calibration_error(
    probs: Sequence[Sequence[float]],
    labels: Sequence[int],
    num_bins: int = 15,
    threshold: Optional[float] = None,
) -> float:
    """Return the ACE of the predictions, a number from 0 to 1.

    When threshold is given, only probabilities strictly above it are scored.
    """
    rows, truth = _check_batch(probs, labels)
    bins = _positive_int(num_bins, "num_bins")
    if threshold is not None:
        threshold = _check_probability(threshold)
        if threshold == 1.0:
            raise ValueError("threshold must be in [0, 1)")
    columns = _class_columns(rows, truth, threshold)
    if not columns:
        raise ValueError("no probability is above the threshold")
    return _mean([column.mean_gap(bins) for column in columns])


# -------------------------------------------------------------------- variants

def _top_label(
    probs: Sequence[Sequence[float]], labels: Sequence[int]
) -> Tuple[List[float], List[int]]:
    rows, truth = _check_batch(probs, labels)
    confidences = [max(row) for row in rows]
    # list.index returns the first match, so the lowest class index wins a tie.
    hits = [int(row.index(top) == y) for row, top, y in zip(rows, confidences, truth)]
    return confidences, hits


def top_label_ace(
    probs: Sequence[Sequence[float]], labels: Sequence[int], num_bins: int = 15
) -> float:
    """Return the mean bin gap when only the predicted class of each row is scored."""
    confidences, hits = _top_label(probs, labels)
    return _SortedColumn(confidences, hits).mean_gap(_positive_int(num_bins, "num_bins"))


def expected_calibration_error(
    probs: Sequence[Sequence[float]], labels: Sequence[int], num_bins: int = 15
) -> float:
    """Return the top-label ECE with bins of equal width on [0, 1]."""
    confidences, hits = _top_label(probs, labels)
    bins = _positive_int(num_bins, "num_bins")
    members: List[List[int]] = [[] for _ in range(bins)]
    for i, confidence in enumerate(confidences):
        members[min(int(confidence * bins), bins - 1)].append(i)  # 1.0 joins the last bin
    # (count / N) * |hit rate - mean confidence| equals |sum of (hit - confidence)| / N.
    return math.fsum(
        abs(math.fsum(hits[i] - confidences[i] for i in group)) for group in members
    ) / len(confidences)


def ace_curve(
    probs: Sequence[Sequence[float]], labels: Sequence[int], bin_counts: Sequence[int]
) -> List[float]:
    """Return the ACE for each entry of bin_counts, in the same order."""
    rows, truth = _check_batch(probs, labels)
    counts = [_positive_int(count, "a bin count") for count in bin_counts]
    columns = _class_columns(rows, truth)  # sort once, then reuse for every count
    return [_mean([column.mean_gap(count) for column in columns]) for count in counts]


def averaged_ace(
    probs: Sequence[Sequence[float]], labels: Sequence[int], bin_counts: Sequence[int]
) -> float:
    """Return the mean of the ACE values over all the given bin counts."""
    curve = ace_curve(probs, labels, bin_counts)
    if not curve:
        raise ValueError("at least one bin count is needed")
    return _mean(curve)


def sliding_window_ace(
    probs: Sequence[Sequence[float]], labels: Sequence[int], window: int
) -> float:
    """Return the mean gap over every run of window neighbors, averaged over classes.

    Neighbors are examples that are adjacent in the order of the class probability.
    A window longer than the data is cut to the number of examples.
    """
    rows, truth = _check_batch(probs, labels)
    width = min(_positive_int(window, "window"), len(rows))
    return _mean([
        _mean([column.bin(s, s + width).gap for s in range(column.size - width + 1)])
        for column in _class_columns(rows, truth)
    ])
