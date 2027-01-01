"""End-to-end tabular modeling: load, check, clean, encode, train and evaluate."""
from __future__ import annotations

import bisect
import csv
import io
import math
import random
import re
from collections import Counter
from fractions import Fraction
from typing import Any, Callable, NamedTuple, Sequence

Row = dict[str, Any]
Matrix = list[list[float]]

DEFAULT_MISSING = ("", "n/a", "nan", "null")

# float() also accepts "1_000", "inf" and non-ASCII digits, so the format is checked first.
_NUMBER = re.compile(r"[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?")


class Schema(NamedTuple):
    """The role of each column. Carried columns are kept as text and are never model inputs."""

    key: str
    numeric: tuple[str, ...]
    categorical: tuple[str, ...]
    target: str
    carried: tuple[str, ...] = ()


class DuplicateReport(NamedTuple):
    """The count of exact repeats of earlier rows, and the sorted keys with different contents.

    A key is the value of one column, or a tuple of values when the key has several columns.
    """

    repeated_rows: int
    conflicting_keys: tuple[Any, ...]


class NumericSummary(NamedTuple):
    """Facts about one numeric column. The five statistics are None without any value."""

    missing: int
    minimum: float | None
    lower_quartile: float | None
    median: float | None
    upper_quartile: float | None
    maximum: float | None
    outliers: int


class Profile(NamedTuple):
    """Facts about a table. Each categorical column maps values to counts, and None counts missing cells."""

    row_count: int
    positive_rate: float
    numeric: dict[str, NumericSummary]
    categorical: dict[str, dict[str | None, int]]


class Split(NamedTuple):
    """Rows with value <= threshold go left. The impurity is the row-weighted mean Gini of both sides."""

    column: int
    threshold: float
    impurity: float


class ReliabilityBin(NamedTuple):
    """The rows whose score lies from low up to high, their mean score and their share of positives."""

    low: float
    high: float
    count: int
    mean_score: float
    positive_share: float


class Confusion(NamedTuple):
    """Counts of true positives, false positives, false negatives and true negatives."""

    tp: int
    fp: int
    fn: int
    tn: int


# ------------------------------------------------------------ loading and checking the table

def load_table(text: str, schema: Schema,
               missing_tokens: Sequence[str] = DEFAULT_MISSING) -> list[Row]:
    """Return one dict per data line, holding only the columns of the schema.

    Numeric cells become float, the target becomes int, other cells become stripped text,
    and missing cells become None. Raise ValueError for a bad header, a line of the wrong
    width, a malformed number, a blank key, or a target other than 0 or 1.
    """
    wanted = [schema.key, *schema.numeric, *schema.categorical, schema.target, *schema.carried]
    if len(set(wanted)) != len(wanted):
        raise ValueError("a column has two roles in the schema")
    missing = {token.strip().lower() for token in missing_tokens}
    reader = csv.reader(io.StringIO(text.removeprefix("\ufeff"), newline=""))
    header = [name.strip() for name in next(reader, [])]
    if len(set(header)) != len(header):
        raise ValueError("the header repeats a column name")
    absent = [name for name in wanted if name not in header]
    if absent:
        raise ValueError(f"columns not in the file: {absent}")
    position = {name: header.index(name) for name in wanted}
    numeric = set(schema.numeric)

    rows: list[Row] = []
    for cells in reader:
        if not cells or (len(cells) == 1 and not cells[0].strip()):  # a blank line
            continue
        where = f"line {reader.line_num}"
        if len(cells) != len(header):
            raise ValueError(f"{where}: expected {len(header)} fields, found {len(cells)}")
        row: Row = {}
        for name in wanted:
            cell = cells[position[name]].strip()
            if name == schema.key:
                if not cell:
                    raise ValueError(f"{where}: the key is blank")
                row[name] = cell
            elif name == schema.target:
                if cell not in ("0", "1"):
                    raise ValueError(f"{where}: the target must be 0 or 1, found {cell!r}")
                row[name] = int(cell)
            elif cell.lower() in missing:
                row[name] = None
            elif name in numeric:
                if not _NUMBER.fullmatch(cell) or not math.isfinite(float(cell)):
                    raise ValueError(f"{where}: {name} is not a finite number: {cell!r}")
                row[name] = float(cell)
            else:
                row[name] = cell
        rows.append(row)
    return rows


def _key_columns(key: str | Sequence[str]) -> tuple[str, ...]:
    columns = (key,) if isinstance(key, str) else tuple(key)
    if not columns or len(set(columns)) != len(columns):
        raise ValueError("a key needs at least one column, and no column twice")
    return columns


def duplicate_keys(rows: Sequence[Row], key: str | Sequence[str]) -> dict[tuple[Any, ...], int]:
    """Return the number of rows for each key that stands in more than one row.

    The key is one column name or a sequence of names, and it comes back as a tuple of
    values. The result keeps the order of the first rows. A missing cell counts as a value.
    Raise ValueError for no column or a repeated column.
    """
    columns = _key_columns(key)
    counts = Counter(tuple(row[name] for name in columns) for row in rows)
    return {values: count for values, count in counts.items() if count > 1}


def remove_duplicates(rows: Sequence[Row], key: str | Sequence[str],
                      on_conflict: str = "raise") -> tuple[list[Row], DuplicateReport]:
    """Return the rows with one row per key, in input order, and a DuplicateReport.

    The key is one column name or a sequence of names. An exact repeat keeps its first
    copy. For a key with different contents, "raise" raises ValueError, "drop" removes
    every row of that key, and "first" keeps the first.
    """
    if on_conflict not in ("raise", "drop", "first"):
        raise ValueError(f"unknown on_conflict: {on_conflict!r}")
    columns = _key_columns(key)
    versions: dict[tuple[Any, ...], list[Row]] = {}
    repeated = 0
    for row in rows:
        seen = versions.setdefault(tuple(row[name] for name in columns), [])
        if row in seen:
            repeated += 1
        else:
            seen.append(row)
    # None does not compare with text, so a missing part sorts after every value.
    clashing = sorted((values for values, seen in versions.items() if len(seen) > 1),
                      key=lambda values: [(part is None, part) for part in values])
    conflicts = tuple(values[0] if isinstance(key, str) else values for values in clashing)
    if conflicts and on_conflict == "raise":
        raise ValueError(f"keys with conflicting rows: {conflicts}")
    # A dict keeps insertion order, so the first copies come out in input order.
    kept = [seen[0] for seen in versions.values() if len(seen) == 1 or on_conflict == "first"]
    return kept, DuplicateReport(repeated, conflicts)


def quantile(values: Sequence[float], fraction: float) -> float:
    """Return the quantile at a fraction from 0 to 1, with linear interpolation between
    neighboring sorted values. Raise ValueError for no values or a bad fraction."""
    if not values or not 0 <= fraction <= 1:
        raise ValueError("quantile needs values and a fraction from 0 to 1")
    ordered = sorted(values)
    place = fraction * (len(ordered) - 1)
    below = math.floor(place)
    above = min(below + 1, len(ordered) - 1)
    return ordered[below] + (ordered[above] - ordered[below]) * (place - below)


def outlier_fences(values: Sequence[float], factor: float = 1.5) -> tuple[float, float]:
    """Return (low, high), which lie factor times the interquartile range outside the
    quartiles. Return (-inf, inf) when that range is zero. A value on a fence is inside."""
    if not (math.isfinite(factor) and factor >= 0):
        raise ValueError("factor must be finite and at least 0")
    q1, q3 = quantile(values, 0.25), quantile(values, 0.75)
    spread = q3 - q1
    if spread == 0:  # Half the column is one value, so clipping could erase the rest.
        return -math.inf, math.inf
    return q1 - factor * spread, q3 + factor * spread


def profile_table(rows: Sequence[Row], schema: Schema) -> Profile:
    """Return the Profile of the rows. Raise ValueError when there are no rows."""
    if not rows:
        raise ValueError("no rows to profile")
    numeric: dict[str, NumericSummary] = {}
    for name in schema.numeric:
        values = [row[name] for row in rows if row[name] is not None]
        missing = len(rows) - len(values)
        if not values:
            numeric[name] = NumericSummary(missing, None, None, None, None, None, 0)
            continue
        low, high = outlier_fences(values)
        numeric[name] = NumericSummary(
            missing, *(quantile(values, f) for f in (0, 0.25, 0.5, 0.75, 1)),
            sum(not low <= value <= high for value in values))
    categorical = {name: dict(Counter(row[name] for row in rows)) for name in schema.categorical}
    return Profile(len(rows), sum(row[schema.target] for row in rows) / len(rows),
                   numeric, categorical)


# ------------------------------------------------------------ splitting

def _check_fraction(fraction: float) -> None:
    if not 0 < fraction < 1:
        raise ValueError("test_fraction must be strictly between 0 and 1")


def _exact(fraction: float) -> Fraction:
    """Read the fraction as it is written, because 50 * 0.29 is below 14.5 in floating point."""
    return Fraction(str(fraction))


def _test_size(count: int, fraction: float) -> int:
    """Round half up, and leave at least one row on each side."""
    return min(count - 1, max(1, math.floor(count * _exact(fraction) + Fraction(1, 2))))


def split_rows(rows: Sequence[Row], target: str, test_fraction: float,
               seed: int) -> tuple[list[Row], list[Row]]:
    """Return (train, test) in input order, with test_fraction of each class in test.

    Each class count is rounded half up, and each class keeps at least one row per side.
    Raise ValueError when a class has fewer than two rows.
    """
    _check_fraction(test_fraction)
    rng = random.Random(seed)
    chosen: set[int] = set()
    for label in (0, 1):
        members = [i for i, row in enumerate(rows) if row[target] == label]
        if len(members) < 2:
            raise ValueError(f"class {label} needs at least two rows")
        chosen.update(rng.sample(members, _test_size(len(members), test_fraction)))
    return ([row for i, row in enumerate(rows) if i not in chosen],
            [row for i, row in enumerate(rows) if i in chosen])


def split_by_time(rows: Sequence[Row], time_column: str,
                  test_fraction: float) -> tuple[list[Row], list[Row]]:
    """Return (train, test) in input order, where every train time is before every test time.

    The cut is the time of the first row in the latest test_fraction of the rows, and all
    rows at the cut time go to test. Raise ValueError for a missing time or an empty train.
    """
    _check_fraction(test_fraction)
    if len(rows) < 2 or any(row[time_column] is None for row in rows):
        raise ValueError("a time split needs two rows or more and no missing time")
    ordered = sorted(row[time_column] for row in rows)
    cut = ordered[len(rows) - _test_size(len(rows), test_fraction)]
    train = [row for row in rows if row[time_column] < cut]
    if not train:
        raise ValueError("every row falls on or after the cut time")
    return train, [row for row in rows if row[time_column] >= cut]


def split_by_group(rows: Sequence[Row], group_column: str, test_fraction: float,
                   seed: int) -> tuple[list[Row], list[Row]]:
    """Return (train, test) in input order, with no group on both sides.

    Whole groups go to test in random order until test holds at least test_fraction of the
    rows, but one group always stays in train. Raise ValueError for a missing group or
    fewer than two groups.
    """
    _check_fraction(test_fraction)
    sizes = Counter(row[group_column] for row in rows)
    if None in sizes or len(sizes) < 2:
        raise ValueError("a group split needs two groups or more and no missing group")
    groups = sorted(sizes)
    random.Random(seed).shuffle(groups)
    chosen: set[str] = set()
    held = 0
    wanted = _exact(test_fraction) * len(rows)
    for group in groups[:-1]:
        if held >= wanted:
            break
        chosen.add(group)
        held += sizes[group]
    return ([row for row in rows if row[group_column] not in chosen],
            [row for row in rows if row[group_column] in chosen])


# ------------------------------------------------------------ features

class Preprocessor:
    """What was learned from the rows given to fit_preprocessor. Build it only there."""

    _schema: Schema
    _medians: dict[str, float]
    _fences: dict[str, tuple[float, float]]
    _categories: dict[str, tuple[str, ...]]

    @classmethod
    def _of(cls, schema: Schema, medians: dict[str, float], fences: dict[str, tuple[float, float]],
            categories: dict[str, tuple[str, ...]]) -> Preprocessor:
        fitted = cls()
        fitted._schema, fitted._medians = schema, medians
        fitted._fences, fitted._categories = fences, categories
        return fitted

    def feature_names(self) -> list[str]:
        """Return the names of the output columns.

        They are "x" and "x:missing" per numeric column, then
        "c=value" per known value in sorted order and "c:missing" per categorical column.
        """
        names: list[str] = []
        for name in self._schema.numeric:
            names += [name, f"{name}:missing"]
        for name in self._schema.categorical:
            names += [f"{name}={value}" for value in self._categories[name]]
            names.append(f"{name}:missing")
        return names

    def transform(self, rows: Sequence[Row]) -> Matrix:
        """Return one list of floats per row, with one value for each name in feature_names.

        A category that was not known at fitting time gives 0.0 in every column of its block.
        """
        matrix: Matrix = []
        for row in rows:
            line: list[float] = []
            for name in self._schema.numeric:
                value = row[name]
                low, high = self._fences[name]
                filled = self._medians[name] if value is None else value
                line += [min(max(filled, low), high), float(value is None)]
            for name in self._schema.categorical:
                value = row[name]
                line += [float(value == known) for known in self._categories[name]]
                line.append(float(value is None))
            matrix.append(line)
        return matrix


def fit_preprocessor(rows: Sequence[Row], schema: Schema,
                     clip_factor: float | None = 1.5) -> Preprocessor:
    """Return a Preprocessor learned from these rows. With clip_factor None, numeric values
    are not limited. Raise ValueError when a numeric column has no value at all."""
    medians: dict[str, float] = {}
    fences: dict[str, tuple[float, float]] = {}
    for name in schema.numeric:
        values = [row[name] for row in rows if row[name] is not None]
        if not values:
            raise ValueError(f"{name} has no value in these rows, so drop the column")
        medians[name] = quantile(values, 0.5)
        fences[name] = ((-math.inf, math.inf) if clip_factor is None
                        else outlier_fences(values, clip_factor))
    categories = {name: tuple(sorted({row[name] for row in rows} - {None}))
                  for name in schema.categorical}
    return Preprocessor._of(schema, medians, fences, categories)


# ------------------------------------------------------------ model

def _check_labels(labels: Sequence[int]) -> None:
    if not labels:
        raise ValueError("no rows")
    if any(label not in (0, 1) for label in labels):
        raise ValueError("labels must be 0 or 1")


def _check_training_data(features: Sequence[Sequence[float]], labels: Sequence[int]) -> int:
    _check_labels(labels)
    if len(features) != len(labels):
        raise ValueError("features and labels differ in length")
    width = len(features[0])
    if width == 0 or any(len(line) != width for line in features):
        raise ValueError("every feature row needs the same nonzero width")
    if any(not math.isfinite(value) for line in features for value in line):
        raise ValueError("features must be finite")
    return width


def _find_split(features: Sequence[Sequence[float]], labels: Sequence[int],
                row_ids: Sequence[int], columns: Sequence[int], min_leaf: int) -> Split | None:
    total, positives = len(row_ids), sum(labels[i] for i in row_ids)
    best: tuple[int, int, int, float] | None = None  # numerator, denominator, column, threshold
    for column in sorted(columns):
        pairs = sorted((features[i][column], labels[i]) for i in row_ids)
        left_pos = 0
        for left in range(1, total):
            value, label = pairs[left - 1]
            left_pos += label
            following = pairs[left][0]
            right = total - left
            # A cut between equal values does not exist, so the sweep skips it.
            if value == following or left < min_leaf or right < min_leaf:
                continue
            right_pos = positives - left_pos
            # The impurity is (2/total) * (LP*LN/L + RP*RN/R). Whole numbers keep ties exact.
            numerator = (left_pos * (left - left_pos) * right
                         + right_pos * (right - right_pos) * left)
            denominator = left * right
            if best is None or numerator * best[1] < best[0] * denominator:
                middle = value + (following - value) / 2
                if not value <= middle < following:  # neighboring floats, or overflow
                    middle = value
                best = numerator, denominator, column, middle
    if best is None:
        return None
    return Split(best[2], best[3], 2 * best[0] / (best[1] * total))


def best_split(features: Sequence[Sequence[float]], labels: Sequence[int],
               columns: Sequence[int], min_leaf: int = 1) -> Split | None:
    """Return the Split with the lowest impurity that leaves min_leaf rows on each side.

    Only the given column numbers are used. The threshold is halfway between two neighboring
    distinct values. A tie goes to the lowest column, then to the lowest threshold. Return
    None when no split is allowed. Raise ValueError for bad data, columns or min_leaf.
    """
    width = _check_training_data(features, labels)
    if any(not 0 <= column < width for column in columns) or min_leaf < 1:
        raise ValueError("a column number or min_leaf is out of range")
    return _find_split(features, labels, range(len(labels)), columns, min_leaf)


class _Node:
    """A leaf when split is None. The share is the fraction of positive training rows."""

    __slots__ = ("share", "split", "left", "right")

    def __init__(self, share: float) -> None:
        self.share = share
        self.split: Split | None = None
        self.left: _Node | None = None
        self.right: _Node | None = None


def _grow_tree(features: Sequence[Sequence[float]], labels: Sequence[int], row_ids: list[int],
               max_depth: int, min_leaf: int, per_split: int, rng: random.Random) -> _Node:
    width = len(features[0])
    root = _Node(sum(labels[i] for i in row_ids) / len(row_ids))
    pending = [(root, row_ids, 0)]  # an explicit stack, so a deep tree is safe
    while pending:
        node, members, depth = pending.pop()
        if depth == max_depth or node.share in (0.0, 1.0):
            continue
        order = rng.sample(range(width), width)
        split = _find_split(features, labels, members, order[:per_split], min_leaf)
        # The sampled columns may all be constant here, so later columns get a turn.
        for column in order[per_split:]:
            if split is not None:
                break
            split = _find_split(features, labels, members, [column], min_leaf)
        if split is None:
            continue
        node.split = split
        sides: tuple[list[int], list[int]] = ([], [])
        for i in members:
            sides[features[i][split.column] > split.threshold].append(i)
        node.left, node.right = (_Node(sum(labels[i] for i in side) / len(side))
                                 for side in sides)
        pending += [(node.left, sides[0], depth + 1), (node.right, sides[1], depth + 1)]
    return root


class Forest:
    """A trained model. Build it with train_forest."""

    _trees: list[_Node]
    _width: int

    @classmethod
    def _of(cls, trees: list[_Node], width: int) -> Forest:
        model = cls()
        model._trees, model._width = trees, width
        return model

    def predict(self, features: Sequence[Sequence[float]]) -> list[float]:
        """Return one score from 0 to 1 per row, where higher means more likely positive.
        Raise ValueError when a row has a different width from the training rows."""
        scores = []
        for line in features:
            if len(line) != self._width:
                raise ValueError(f"expected {self._width} features, found {len(line)}")
            total = 0.0
            for node in self._trees:
                while node.split is not None:
                    goes_left = line[node.split.column] <= node.split.threshold
                    node = node.left if goes_left else node.right
                total += node.share
            scores.append(total / len(self._trees))
        return scores


def train_forest(features: Sequence[Sequence[float]], labels: Sequence[int],
                 tree_count: int = 30, max_depth: int = 6, min_leaf: int = 3,
                 columns_per_split: int | None = None, resample: bool = True,
                 seed: int = 0) -> Forest:
    """Return a Forest trained on these rows. The same arguments give the same Forest.

    columns_per_split None means the whole part of the square root of the width. With
    resample False, every tree sees each row exactly once. Raise ValueError for bad data
    or for a setting that is out of range.
    """
    width = _check_training_data(features, labels)
    per_split = math.isqrt(width) if columns_per_split is None else columns_per_split
    if tree_count < 1 or max_depth < 0 or min_leaf < 1 or not 1 <= per_split <= width:
        raise ValueError("a forest setting is out of range")
    rng = random.Random(seed)
    everyone = range(len(labels))
    trees = [_grow_tree(features, labels,
                        rng.choices(everyone, k=len(everyone)) if resample else list(everyone),
                        max_depth, min_leaf, per_split, rng)
             for _ in range(tree_count)]
    return Forest._of(trees, width)


# ------------------------------------------------------------ evaluation

def _check_scores(labels: Sequence[int], scores: Sequence[float], both: bool = False) -> None:
    _check_labels(labels)
    if len(labels) != len(scores) or any(not math.isfinite(score) for score in scores):
        raise ValueError("scores must be finite, one per label")
    if both and len(set(labels)) < 2:
        raise ValueError("this metric needs both classes")


def confusion_at(labels: Sequence[int], scores: Sequence[float], threshold: float) -> Confusion:
    """Return the Confusion when a row is flagged if its score is at least the threshold."""
    _check_scores(labels, scores)
    if math.isnan(threshold):
        raise ValueError("the threshold is not a number")
    counts = Counter((label, score >= threshold) for label, score in zip(labels, scores))
    return Confusion(counts[1, True], counts[0, True], counts[1, False], counts[0, False])


def summarize(confusion: Confusion) -> dict[str, float]:
    """Return accuracy, precision, recall and f1. A ratio with a zero denominator is 0.0."""
    tp, fp, fn, tn = confusion

    def ratio(top: int, bottom: int) -> float:
        return top / bottom if bottom else 0.0

    return {"accuracy": ratio(tp + tn, tp + fp + fn + tn), "precision": ratio(tp, tp + fp),
            "recall": ratio(tp, tp + fn), "f1": ratio(2 * tp, 2 * tp + fp + fn)}


def _sweep(labels: Sequence[int], scores: Sequence[float]) -> list[tuple[float, int, int]]:
    """Return (threshold, tp, fp) per distinct score, from the highest score down."""
    points: list[tuple[float, int, int]] = []
    tp = fp = 0
    for score, label in sorted(zip(scores, labels), reverse=True):
        tp += label
        fp += 1 - label
        if points and points[-1][0] == score:
            points[-1] = (score, tp, fp)  # tied rows are flagged together
        else:
            points.append((score, tp, fp))
    return points


def roc_auc(labels: Sequence[int], scores: Sequence[float]) -> float:
    """Return the chance that a random positive scores above a random negative, where a
    tie counts one half. Raise ValueError unless both classes are present."""
    _check_scores(labels, scores, both=True)
    area, last_tp, last_fp = 0, 0, 0
    for _, tp, fp in _sweep(labels, scores):
        area += (fp - last_fp) * (tp + last_tp)  # twice the trapezoid
        last_tp, last_fp = tp, fp
    return area / (2 * last_tp * last_fp)


def average_precision(labels: Sequence[int], scores: Sequence[float]) -> float:
    """Return the sum, over distinct scores from high to low, of the precision at that
    score times the recall gained there. Raise ValueError unless both classes are present."""
    _check_scores(labels, scores, both=True)
    total, last_tp = 0.0, 0
    for _, tp, fp in _sweep(labels, scores):
        total += (tp - last_tp) * tp / (tp + fp)
        last_tp = tp
    return total / last_tp


def choose_threshold(labels: Sequence[int], scores: Sequence[float],
                     false_positive_cost: float, false_negative_cost: float) -> tuple[float, float]:
    """Return (threshold, cost) with the lowest total cost of errors on these rows.

    The candidates are the distinct scores and infinity, which flags nothing. A tie goes to
    the highest threshold. Raise ValueError unless both costs are finite and positive.
    """
    _check_scores(labels, scores)
    if not all(math.isfinite(c) and c > 0 for c in (false_positive_cost, false_negative_cost)):
        raise ValueError("costs must be finite and positive")
    positives = sum(labels)
    best = (math.inf, positives * false_negative_cost)
    for threshold, tp, fp in _sweep(labels, scores):
        cost = fp * false_positive_cost + (positives - tp) * false_negative_cost
        if cost < best[1]:
            best = (threshold, cost)
    return best


# ------------------------------------------------------------ calibration

Calibrator = Callable[[Sequence[float]], list[float]]


def _check_probabilities(scores: Sequence[float]) -> None:
    if any(not 0 <= score <= 1 for score in scores):  # nan fails this test as well
        raise ValueError("calibration needs scores from 0 to 1")


def reliability_table(labels: Sequence[int], scores: Sequence[float],
                      bin_count: int = 10) -> list[ReliabilityBin]:
    """Return the nonempty bins of equal width from 0 to 1, from low scores to high ones.

    A score on an inner edge belongs to the upper bin, and 1 belongs to the last bin.
    Raise ValueError for bad labels, a score outside 0 to 1, or a bin_count below 1.
    """
    _check_scores(labels, scores)
    _check_probabilities(scores)
    if bin_count < 1:
        raise ValueError("bin_count must be at least 1")
    edges = [i / bin_count for i in range(bin_count + 1)]
    members: dict[int, list[tuple[float, int]]] = {}
    for label, score in zip(labels, scores):
        place = bisect.bisect_right(edges, score, 1, bin_count) - 1
        members.setdefault(place, []).append((score, label))
    return [ReliabilityBin(edges[i], edges[i + 1], len(rows),
                           sum(score for score, _ in rows) / len(rows),
                           sum(label for _, label in rows) / len(rows))
            for i, rows in sorted(members.items())]


def calibration_error(labels: Sequence[int], scores: Sequence[float], bin_count: int = 10) -> float:
    """Return the mean distance between score and positive share over the bins of
    reliability_table, where each bin counts by its number of rows."""
    table = reliability_table(labels, scores, bin_count)
    return sum(b.count * abs(b.mean_score - b.positive_share) for b in table) / len(labels)


def brier_score(labels: Sequence[int], scores: Sequence[float]) -> float:
    """Return the mean squared distance between score and label. Raise ValueError for bad
    labels or a score outside 0 to 1."""
    _check_scores(labels, scores)
    _check_probabilities(scores)
    return sum((score - label) ** 2 for label, score in zip(labels, scores)) / len(labels)


def fit_isotonic(labels: Sequence[int], scores: Sequence[float]) -> Calibrator:
    """Return a function from scores to probabilities that never falls as the score grows.

    Among all such functions it has the lowest squared error on these rows. A new score
    takes the value of the nearest fitted score at or below it, and a score below all of
    them takes the lowest value. Raise ValueError for bad labels or a score outside 0 to 1.
    """
    _check_scores(labels, scores)
    _check_probabilities(scores)
    positives: dict[float, int] = {}
    counts = Counter(scores)
    for label, score in zip(labels, scores):
        positives[score] = positives.get(score, 0) + label
    blocks: list[tuple[float, int, int]] = []  # first score, positives, rows
    for score in sorted(counts):
        first, pos, count = score, positives[score], counts[score]
        # Join with the block before while its share is higher. Whole numbers keep ties exact.
        while blocks and blocks[-1][1] * count > pos * blocks[-1][2]:
            first, earlier_pos, earlier_count = blocks.pop()
            pos, count = pos + earlier_pos, count + earlier_count
        blocks.append((first, pos, count))
    starts = [first for first, _, _ in blocks]
    shares = [pos / count for _, pos, count in blocks]

    def apply(new_scores: Sequence[float]) -> list[float]:
        _check_probabilities(new_scores)
        return [shares[max(0, bisect.bisect_right(starts, score) - 1)] for score in new_scores]

    return apply


def _sigmoid(z: float) -> float:
    return 1 / (1 + math.exp(-z)) if z >= 0 else math.exp(z) / (1 + math.exp(z))


def _softplus(z: float) -> float:
    return max(z, 0.0) + math.log1p(math.exp(-abs(z)))


def fit_platt(labels: Sequence[int], scores: Sequence[float]) -> Calibrator:
    """Return the function 1 / (1 + exp(-(a * score + b))) with the best a and b.

    The fit minimizes the log loss against the targets (P + 1) / (P + 2) for the P
    positives and 1 / (N + 2) for the N negatives. Raise ValueError for bad labels, a
    score outside 0 to 1, or a class that is absent.
    """
    _check_scores(labels, scores, both=True)
    _check_probabilities(scores)
    positives = sum(labels)
    negatives = len(labels) - positives
    targets = [(positives + 1) / (positives + 2) if label else 1 / (negatives + 2)
               for label in labels]

    def loss(a: float, b: float) -> float:
        return sum(t * _softplus(-(a * s + b)) + (1 - t) * _softplus(a * s + b)
                   for s, t in zip(scores, targets))

    a, b = 0.0, math.log((positives + 1) / (negatives + 1))
    current = loss(a, b)
    for _ in range(100):  # Newton steps on a convex function of two variables
        fitted = [_sigmoid(a * s + b) for s in scores]
        slope_a = sum((p - t) * s for p, t, s in zip(fitted, targets, scores))
        slope_b = sum(p - t for p, t in zip(fitted, targets))
        if max(abs(slope_a), abs(slope_b)) < 1e-10 * len(labels):
            break
        weights = [p * (1 - p) for p in fitted]
        # The small ridge keeps the matrix invertible when all scores are equal.
        aa = sum(w * s * s for w, s in zip(weights, scores)) + 1e-12
        ab = sum(w * s for w, s in zip(weights, scores))
        bb = sum(weights) + 1e-12
        determinant = aa * bb - ab * ab
        step_a = (bb * slope_a - ab * slope_b) / determinant
        step_b = (aa * slope_b - ab * slope_a) / determinant
        size = 1.0
        while size > 1e-10:
            candidate = loss(a - size * step_a, b - size * step_b)
            if candidate < current:
                break
            size /= 2
        else:
            break  # no step lowers the loss any more
        a, b, current = a - size * step_a, b - size * step_b, candidate

    def apply(new_scores: Sequence[float]) -> list[float]:
        _check_probabilities(new_scores)
        return [_sigmoid(a * score + b) for score in new_scores]

    return apply


# ------------------------------------------------------------ uncertainty and importance

def metric_interval(labels: Sequence[int], scores: Sequence[float],
                    metric: Callable[[Sequence[int], Sequence[float]], float],
                    level: float = 0.95, repeats: int = 500, seed: int = 0) -> tuple[float, float]:
    """Return (low, high) for the metric, from the middle `level` share of its values on
    `repeats` samples. Each sample draws rows with replacement inside each class, so the
    class counts stay fixed. Raise ValueError for bad data or settings."""
    _check_scores(labels, scores, both=True)
    if not 0 < level < 1 or repeats < 1:
        raise ValueError("level or repeats is out of range")
    rng = random.Random(seed)
    groups = [[s for y, s in zip(labels, scores) if y == label] for label in (0, 1)]
    sample_labels = [0] * len(groups[0]) + [1] * len(groups[1])
    values = [metric(sample_labels, [s for g in groups for s in rng.choices(g, k=len(g))])
              for _ in range(repeats)]
    return quantile(values, (1 - level) / 2), quantile(values, (1 + level) / 2)


def column_importance(score_rows: Callable[[Sequence[Row]], Sequence[float]],
                      rows: Sequence[Row], columns: Sequence[str], target: str,
                      repeats: int = 5, seed: int = 0) -> dict[str, float]:
    """Return, per column, how much average precision falls on average when the values of
    that one column are shuffled among the rows. The input rows are not changed."""
    if repeats < 1:
        raise ValueError("repeats must be at least 1")
    rng = random.Random(seed)
    labels = [row[target] for row in rows]
    base = average_precision(labels, score_rows(rows))
    drops: dict[str, float] = {}
    for column in columns:
        total = 0.0
        for _ in range(repeats):
            values = [row[column] for row in rows]
            rng.shuffle(values)
            shuffled = [{**row, column: value} for row, value in zip(rows, values)]
            total += base - average_precision(labels, score_rows(shuffled))
        drops[column] = total / repeats
    return drops


# ------------------------------------------------------------ the whole run

class Report(NamedTuple):
    """Every metric is measured on the test rows, and base_rate is the share of test rows with target 1."""

    duplicates: DuplicateReport
    profile: Profile  # of the training rows
    train_keys: list[str]
    validation_keys: list[str]
    test_keys: list[str]
    preprocessor: Preprocessor
    model: Forest
    threshold: float
    confusion: Confusion
    metrics: dict[str, float]  # accuracy, precision, recall, f1, roc_auc, average_precision
    base_rate: float


def run_pipeline(text: str, schema: Schema, false_positive_cost: float = 1.0,
                 false_negative_cost: float = 10.0, on_conflict: str = "raise",
                 seed: int = 0) -> Report:
    """Return the Report of a full run on CSV text, with 60% of each class for training,
    20% for validation and 20% for test. The threshold minimizes cost on validation."""
    rows, duplicates = remove_duplicates(load_table(text, schema), schema.key, on_conflict)
    rest, test = split_rows(rows, schema.target, 0.2, seed)
    train, validation = split_rows(rest, schema.target, 0.25, seed + 1)

    # Everything that learns from data sees the training rows only.
    preprocessor = fit_preprocessor(train, schema)
    model = train_forest(preprocessor.transform(train), [r[schema.target] for r in train],
                         seed=seed)

    def labels_and_scores(part: list[Row]) -> tuple[list[int], list[float]]:
        return [r[schema.target] for r in part], model.predict(preprocessor.transform(part))

    threshold, _ = choose_threshold(*labels_and_scores(validation),
                                    false_positive_cost, false_negative_cost)
    labels, scores = labels_and_scores(test)
    confusion = confusion_at(labels, scores, threshold)
    metrics = summarize(confusion)
    metrics["roc_auc"] = roc_auc(labels, scores)
    metrics["average_precision"] = average_precision(labels, scores)
    return Report(duplicates, profile_table(train, schema),
                  *([r[schema.key] for r in part] for part in (train, validation, test)),
                  preprocessor, model, threshold, confusion, metrics, sum(labels) / len(labels))
