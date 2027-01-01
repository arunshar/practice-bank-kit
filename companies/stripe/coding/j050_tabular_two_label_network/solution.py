"""Two-target neural network on tabular data, using only the standard library."""

import math
import random
import re
from fractions import Fraction
from operator import mul
from typing import Any, Optional, Sequence, Union

Target = Union[str, int]  # "number", "binary", or the number of classes
Label = Optional[Union[int, float]]
LabelPair = Sequence[Label]
Prediction = Union[float, list[float]]

_MISSING_WORDS = {"", "na", "n/a", "nan", "null", "none"}
# re.ASCII keeps \d to the ten ASCII digits. float() alone would accept others.
_NUMBER = re.compile(r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?", re.ASCII)


# ------------------------------- Parts 2 and 3: columns, encoder, target scaler


def _cell(row: dict[str, Any], column: str) -> Any:
    if column not in row:
        raise ValueError(f"column {column!r} is absent from a row")
    return row[column]


def _parse_number(value: Any) -> Optional[float]:
    """Return a finite float, or None when the cell is missing."""
    if value is None:
        return None
    if isinstance(value, str):
        text = value.strip()
        if text.lower() in _MISSING_WORDS:
            return None
        if not _NUMBER.fullmatch(text):
            raise ValueError(f"not a number: {value!r}")
        number = float(text)
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            number = float(value)
        except OverflowError:
            raise ValueError("number is too large") from None
        if math.isnan(number):
            return None
    else:
        raise ValueError(f"not a number: {value!r}")
    if math.isinf(number):
        raise ValueError(f"infinite value: {value!r}")
    return number


def _known_number(value: Any) -> float:
    """Return a finite number as a float. Text, booleans and NaN raise ValueError."""
    number = None if isinstance(value, str) else _parse_number(value)
    if number is None:
        raise ValueError(f"not a finite number: {value!r}")
    return number


def _parse_category(value: Any) -> Optional[str]:
    """Return trimmed text, or None when the cell is missing."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    return str(value).strip() or None


def _median(values: list[float]) -> float:
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2


def _center_and_spread(values: Sequence[float]) -> tuple[float, float]:
    """Return the mean and the population deviation. A constant list gives a spread of 1."""
    # A constant list has no spread. Compare the values themselves, because
    # rounding in the mean can leave a tiny false spread.
    if min(values) == max(values):
        return values[0], 1.0
    mean = math.fsum(values) / len(values)
    # hypot is the root of the sum of squares, without overflow in the squares.
    size = math.hypot(*(x - mean for x in values))
    return mean, size / math.sqrt(len(values)) if size else 1.0


def _correlation(left: Sequence[float], right: Sequence[float]) -> float:
    """Return the Pearson correlation, or 0.0 when a list is constant."""
    parts = []
    for values in (left, right):
        if min(values) == max(values):
            return 0.0
        mean = math.fsum(values) / len(values)
        shifted = [x - mean for x in values]
        top = max(map(abs, shifted))  # dividing by it keeps the squares small
        parts.append([x / top for x in shifted])
    a, b = parts
    return _dot(a, b) / math.sqrt(_dot(a, a) * _dot(b, b))


def select_numeric(
    rows: Sequence[dict[str, Any]], columns: Sequence[str], max_correlation: float = 0.95
) -> list[str]:
    """Return the numeric columns that are neither constant nor near copies.

    A column goes when all its known values are equal. It also goes when the size
    of its correlation with an earlier kept column is above max_correlation.
    """
    if not 0 <= max_correlation <= 1:
        raise ValueError("max_correlation must lie between 0 and 1")
    if not rows:
        raise ValueError("select_numeric needs at least one row")
    cells = {c: [_parse_number(_cell(row, c)) for row in rows] for c in columns}
    kept: list[str] = []
    for column in columns:
        if len({x for x in cells[column] if x is not None}) < 2:
            continue
        for other in kept:
            pairs = [(x, y) for x, y in zip(cells[column], cells[other])
                     if x is not None and y is not None]
            # Two shared rows always lie on a line, so they prove nothing.
            if len(pairs) >= 3 and abs(_correlation(*zip(*pairs))) > max_correlation:
                break
        else:
            kept.append(column)
    return kept


class TableEncoder:
    """Turn raw table rows into lists of floats, using only the fitted rows."""

    def __init__(self, numeric: Sequence[str], categorical: Sequence[str]) -> None:
        """Store the numeric and the categorical column names."""
        self.numeric = list(numeric)
        self.categorical = list(categorical)
        self.feature_names: list[str] = []
        self._numeric_stats: dict[str, tuple[float, float, float]] = {}
        self._categories: dict[str, list[str]] = {}
        self._fitted = False

    def fit(self, rows: Sequence[dict[str, Any]]) -> "TableEncoder":
        """Learn the column values from the training rows and return self."""
        if not rows:
            raise ValueError("fit needs at least one row")
        names: list[str] = []
        for column in self.numeric:
            cells = [_parse_number(_cell(row, column)) for row in rows]
            known = [cell for cell in cells if cell is not None]
            fill = _median(known) if known else 0.0
            filled = [fill if cell is None else cell for cell in cells]
            self._numeric_stats[column] = (fill, *_center_and_spread(filled))
            names += [column, f"{column}_missing"]
        for column in self.categorical:
            cells = {_parse_category(_cell(row, column)) for row in rows}
            values = sorted(cell for cell in cells if cell is not None)
            self._categories[column] = values
            names += [f"{column}={value}" for value in values]
            names.append(f"{column}=<other>")
        self.feature_names = names
        self._fitted = True
        return self

    def transform(self, rows: Sequence[dict[str, Any]]) -> list[list[float]]:
        """Return one list of floats per row, in the order of feature_names."""
        if not self._fitted:
            raise ValueError("call fit before transform")
        slots = {
            column: {value: i for i, value in enumerate(values)}
            for column, values in self._categories.items()
        }
        result = []
        for row in rows:
            features: list[float] = []
            for column in self.numeric:
                fill, mean, spread = self._numeric_stats[column]
                cell = _parse_number(_cell(row, column))
                value = fill if cell is None else cell
                features += [(value - mean) / spread, float(cell is None)]
            for column in self.categorical:
                slot = slots[column]
                block = [0.0] * (len(slot) + 1)
                category = _parse_category(_cell(row, column))
                # The last position takes both missing and unseen values.
                block[slot.get(category, len(slot))] = 1.0
                features += block
            result.append(features)
        return result


class TargetScaler:
    """Bring a numeric target to mean 0 and deviation 1, and back."""

    def __init__(self) -> None:
        self.mean = 0.0
        self.spread = 1.0

    def fit(self, values: Sequence[Optional[float]]) -> "TargetScaler":
        """Learn the mean and the deviation of the known training values, and return self."""
        known = [_known_number(value) for value in values if value is not None]
        if not known:
            raise ValueError("fit needs at least one known value")
        self.mean, self.spread = _center_and_spread(known)
        return self

    def transform(self, values: Sequence[Optional[float]]) -> list[Optional[float]]:
        """Return the scaled values. None stays None."""
        return [None if v is None else (_known_number(v) - self.mean) / self.spread
                for v in values]

    def restore(self, values: Sequence[float]) -> list[float]:
        """Return scaled values, such as predictions, in the original unit."""
        return [value * self.spread + self.mean for value in values]


# --------------------------------------------------------- Part 1: split the rows


def _is_group_key(key: Any) -> bool:
    if isinstance(key, tuple):
        return all(map(_is_group_key, key))
    return key is None or isinstance(key, (int, str))


def split_rows(
    groups: Sequence[Any], test_fraction: float = 0.2, seed: int = 0
) -> tuple[list[int], list[int]]:
    """Return sorted training indices and sorted test indices.

    groups holds one key per row, and each key keeps about the same share on both
    sides. A key is None, an integer, text or a tuple of those.
    """
    if not 0 < test_fraction < 1:
        raise ValueError("test_fraction must lie strictly between 0 and 1")
    members_of: dict[Any, list[int]] = {}
    for index, key in enumerate(groups):
        # A float key is almost surely a numeric target, where every row is its own group.
        if not _is_group_key(key):
            raise ValueError(f"bad group key: {key!r}")
        members_of.setdefault(key, []).append(index)
    rng = random.Random(seed)
    # Read the fraction as it is written, because 50 * 0.29 is below 14.5 in floats.
    share = Fraction(str(test_fraction))
    train: list[int] = []
    test: list[int] = []
    for members in members_of.values():
        rng.shuffle(members)
        size = len(members)
        take = math.floor(size * share + Fraction(1, 2))
        # Keep one row on each side when the group is large enough for that.
        take = 0 if size == 1 else min(max(take, 1), size - 1)
        test += members[:take]
        train += members[take:]
    return sorted(train), sorted(test)


# ------------------------------------------------------------ Part 4: the network


def _dot(left: Sequence[float], right: Sequence[float]) -> float:
    return sum(map(mul, left, right))


def _sigmoid(z: float) -> float:
    """Evaluate the sigmoid so that exp never receives a large positive number."""
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    tail = math.exp(z)
    return tail / (1.0 + tail)


def _softplus(z: float) -> float:
    """Return log(1 + exp(z)) without overflow."""
    return max(z, 0.0) + math.log1p(math.exp(-abs(z)))


def _log_softmax(logits: Sequence[float]) -> list[float]:
    top = max(logits)
    log_total = math.log(math.fsum(math.exp(z - top) for z in logits))
    return [z - top - log_total for z in logits]


class TwoLabelNetwork:
    """A network with one shared hidden layer and two outputs."""

    def __init__(
        self,
        n_features: int,
        hidden: int,
        seed: int = 0,
        targets: Sequence[Target] = ("number", "binary"),
        loss_weights: Sequence[float] = (1.0, 1.0),
        positive_weights: Sequence[float] = (1.0, 1.0),
    ) -> None:
        """Create the parameters from the seed and store the loss settings.

        Each target is "number", "binary", or an integer k of at least 2 for a
        label with the classes 0 to k-1.
        """
        if n_features < 1 or hidden < 1:
            raise ValueError("n_features and hidden must be at least 1")
        if not len(targets) == len(loss_weights) == len(positive_weights) == 2:
            raise ValueError("each setting needs exactly two values")
        for target in targets:
            is_class_count = type(target) is int and target >= 2
            if target not in ("number", "binary") and not is_class_count:
                raise ValueError(f"unknown target type: {target!r}")
        if any(not math.isfinite(w) or w < 0 for w in loss_weights):
            raise ValueError("loss weights must be finite and not negative")
        for target, weight in zip(targets, positive_weights):
            if not math.isfinite(weight) or weight <= 0:
                raise ValueError("positive weights must be finite and above 0")
            if target != "binary" and weight != 1.0:
                raise ValueError("positive weights apply only to yes/no labels")
        self.n_features = n_features
        self.hidden = hidden
        self.targets = tuple(targets)
        # A numeric or yes/no target needs one output, and k classes need k outputs.
        self._head_sizes = tuple(t if isinstance(t, int) else 1 for t in self.targets)
        self.loss_weights = tuple(loss_weights)
        self.positive_weights = tuple(positive_weights)

        # Random weights make the hidden units differ. Equal units would receive
        # equal gradients and stay equal. Biases can start at zero.
        rng = random.Random(seed)
        hidden_limit = math.sqrt(6.0 / n_features)  # He uniform, for ReLU
        head_limit = math.sqrt(3.0 / hidden)
        values = [
            rng.uniform(-hidden_limit, hidden_limit)
            for _ in range(hidden * n_features)
        ]
        values += [0.0] * hidden
        for size in self._head_sizes:
            values += [
                rng.uniform(-head_limit, head_limit) for _ in range(size * hidden)
            ]
            values += [0.0] * size
        self._values = values

    # ---- parameters

    def parameters(self) -> list[float]:
        """Return a copy of all parameters as one flat list."""
        return list(self._values)

    def set_parameters(self, values: Sequence[float]) -> None:
        """Replace all parameters with the values of one flat list."""
        if len(values) != len(self._values):
            raise ValueError(f"expected {len(self._values)} parameters")
        if not all(math.isfinite(value) for value in values):
            raise ValueError("parameters must be finite")
        self._values = [float(value) for value in values]

    def _unpack(self):
        """Cut the flat list into (hidden rows, hidden biases, heads)."""
        d, h, values = self.n_features, self.hidden, self._values
        rows = [values[k * d : (k + 1) * d] for k in range(h)]
        position = h * d
        biases = values[position : position + h]
        position += h
        heads = []
        for size in self._head_sizes:
            weights = [
                values[position + c * h : position + (c + 1) * h] for c in range(size)
            ]
            position += size * h
            heads.append((weights, values[position : position + size]))
            position += size
        return rows, biases, heads

    # ---- validation

    def _check_features(self, features: Sequence[Sequence[float]]) -> None:
        for row in features:
            if len(row) != self.n_features:
                raise ValueError(f"each row needs {self.n_features} features")
            if not all(map(math.isfinite, row)):
                raise ValueError("features must be finite")

    def _check_batch(self, features, labels) -> None:
        if not features or len(features) != len(labels):
            raise ValueError("features and labels need the same length, at least 1")
        self._check_features(features)
        for pair in labels:
            if len(pair) != 2:
                raise ValueError("each row needs exactly two labels")
            for label, target in zip(pair, self.targets):
                if label is None:
                    continue
                if target == "number":
                    _known_number(label)
                    continue
                classes = 2 if target == "binary" else target
                # Check the range here. Label -1 would otherwise index from the end.
                if not isinstance(label, int) or not 0 <= label < classes:
                    raise ValueError(f"bad label: {label!r}")

    # ---- forward and backward

    @staticmethod
    def _forward(parts, x: Sequence[float]):
        rows, biases, heads = parts
        active = [
            max(0.0, _dot(row, x) + bias) for row, bias in zip(rows, biases)
        ]
        logits = [
            [_dot(row, active) + bias for row, bias in zip(weights, head_biases)]
            for weights, head_biases in heads
        ]
        return active, logits

    def _label_loss(self, head: int, logits: list[float], label: Any) -> float:
        """Return the loss of one known label, computed from the raw outputs."""
        target = self.targets[head]
        if isinstance(target, int):
            return -_log_softmax(logits)[label]
        z = logits[0]
        if target == "number":
            return (z - label) * (z - label)
        if label == 1:
            return self.positive_weights[head] * _softplus(-z)
        return _softplus(z)

    def _logit_slope(self, head: int, logits: list[float], label: Any) -> list[float]:
        """Return the derivative of _label_loss for each raw output."""
        target = self.targets[head]
        if isinstance(target, int):
            slope = [math.exp(value) for value in _log_softmax(logits)]
            slope[label] -= 1.0
            return slope
        z = logits[0]
        if target == "number":
            return [2.0 * (z - label)]
        if label == 1:
            return [-self.positive_weights[head] * _sigmoid(-z)]
        return [_sigmoid(z)]

    @staticmethod
    def _output(target: Target, logits: list[float]) -> Prediction:
        if target == "number":
            return logits[0]
        if target == "binary":
            return _sigmoid(logits[0])
        return [math.exp(value) for value in _log_softmax(logits)]

    def predict(
        self, features: Sequence[Sequence[float]]
    ) -> list[tuple[Prediction, Prediction]]:
        """Return the two predictions of each row.

        A numeric target gives the number itself. A yes/no label gives the
        probability of 1. A label with several classes gives one probability per class.
        """
        self._check_features(features)
        parts = self._unpack()
        result = []
        for x in features:
            _, logits = self._forward(parts, x)
            first, second = map(self._output, self.targets, logits)
            result.append((first, second))
        return result

    def loss(
        self, features: Sequence[Sequence[float]], labels: Sequence[LabelPair]
    ) -> float:
        """Return the weighted sum of the two average losses."""
        self._check_batch(features, labels)
        return self._loss(features, labels)

    def _loss(self, features, labels) -> float:
        parts = self._unpack()
        totals, known = [0.0, 0.0], [0, 0]
        for x, pair in zip(features, labels):
            _, logits = self._forward(parts, x)
            for head, label in enumerate(pair):
                if label is not None:
                    totals[head] += self._label_loss(head, logits[head], label)
                    known[head] += 1
        return sum(
            weight * total / count
            for weight, total, count in zip(self.loss_weights, totals, known)
            if count
        )

    def gradient(
        self, features: Sequence[Sequence[float]], labels: Sequence[LabelPair]
    ) -> list[float]:
        """Return the derivative of the loss for each parameter, in flat order."""
        self._check_batch(features, labels)
        return self._gradient(features, labels)

    def _gradient(self, features, labels) -> list[float]:
        d, h = self.n_features, self.hidden
        parts = self._unpack()
        heads = parts[2]
        # Each row's share is loss weight / number of known labels.
        known = [sum(pair[j] is not None for pair in labels) for j in range(2)]
        share = [w / n if n else 0.0 for w, n in zip(self.loss_weights, known)]

        hidden_grad = [[0.0] * d for _ in range(h)]
        bias_grad = [0.0] * h
        head_grad = [
            ([[0.0] * h for _ in range(size)], [0.0] * size)
            for size in self._head_sizes
        ]
        for x, pair in zip(features, labels):
            active, logits = self._forward(parts, x)
            # back[k] collects dLoss/dHidden[k] from BOTH outputs.
            back = [0.0] * h
            for j, label in enumerate(pair):
                if label is None or share[j] == 0.0:
                    continue
                weights = heads[j][0]
                weight_grad, output_bias_grad = head_grad[j]
                for c, slope in enumerate(self._logit_slope(j, logits[j], label)):
                    slope *= share[j]
                    output_bias_grad[c] += slope
                    row_grad, row_weights = weight_grad[c], weights[c]
                    for k in range(h):
                        row_grad[k] += slope * active[k]
                        back[k] += slope * row_weights[k]
            for k in range(h):
                if active[k] > 0.0:  # ReLU passes nothing back at or below zero
                    signal = back[k]
                    bias_grad[k] += signal
                    row_grad = hidden_grad[k]
                    for i in range(d):
                        row_grad[i] += signal * x[i]

        flat = [value for row in hidden_grad for value in row] + bias_grad
        for weight_grad, output_bias_grad in head_grad:
            flat += [value for row in weight_grad for value in row]
            flat += output_bias_grad
        return flat

    # ------------------------------------------------- Part 5: train and evaluate

    def fit(
        self,
        features: Sequence[Sequence[float]],
        labels: Sequence[LabelPair],
        epochs: int,
        learning_rate: float = 0.01,
        batch_size: int = 32,
        seed: int = 0,
    ) -> list[float]:
        """Train on the rows and return the loss on all rows after each epoch."""
        self._check_batch(features, labels)
        if epochs < 0 or batch_size < 1:
            raise ValueError("epochs must be at least 0 and batch_size at least 1")
        if not math.isfinite(learning_rate) or learning_rate <= 0:
            raise ValueError("learning_rate must be finite and above 0")
        rng = random.Random(seed)
        order = list(range(len(features)))
        # Adam keeps a running mean of each gradient and of its square.
        beta1, beta2, epsilon = 0.9, 0.999, 1e-8
        first = [0.0] * len(self._values)
        second = [0.0] * len(self._values)
        step = 0
        history = []
        for _ in range(epochs):
            rng.shuffle(order)
            for start in range(0, len(order), batch_size):
                batch = order[start : start + batch_size]
                grad = self._gradient(
                    [features[i] for i in batch], [labels[i] for i in batch]
                )
                step += 1
                scale1 = 1 - beta1**step
                scale2 = 1 - beta2**step
                for p, g in enumerate(grad):
                    first[p] = beta1 * first[p] + (1 - beta1) * g
                    second[p] = beta2 * second[p] + (1 - beta2) * g * g
                    self._values[p] -= (
                        learning_rate
                        * (first[p] / scale1)
                        / (math.sqrt(second[p] / scale2) + epsilon)
                    )
            history.append(self._loss(features, labels))
        return history


def regression_scores(
    targets: Sequence[float], predictions: Sequence[float]
) -> tuple[float, float]:
    """Return (mean squared error, R squared)."""
    truth = [_known_number(value) for value in targets]
    guesses = [_known_number(value) for value in predictions]
    if len(truth) != len(guesses):
        raise ValueError("targets and predictions need the same length")
    if len(set(truth)) < 2:
        raise ValueError("R squared needs at least two different targets")
    mean = math.fsum(truth) / len(truth)
    error = math.fsum((y - p) * (y - p) for y, p in zip(truth, guesses))
    total = math.fsum((y - mean) * (y - mean) for y in truth)
    return error / len(truth), 1.0 - error / total


def classification_scores(
    labels: Sequence[int], probabilities: Sequence[float], threshold: float = 0.5
) -> tuple[float, float]:
    """Return (accuracy, F1). A probability above the threshold predicts 1."""
    if not labels or len(labels) != len(probabilities):
        raise ValueError("labels and probabilities need the same length, at least 1")
    if any(not isinstance(y, int) or y not in (0, 1) for y in labels):
        raise ValueError("labels must be 0 or 1")
    if any(math.isnan(p) for p in probabilities):
        raise ValueError("probabilities must not be NaN")
    chosen = [p > threshold for p in probabilities]
    correct = sum(y == c for y, c in zip(labels, chosen))
    hits = sum(1 for y, c in zip(labels, chosen) if y and c)
    marked = sum(labels) + sum(chosen)  # 2 * hits + false alarms + misses
    return correct / len(labels), 2 * hits / marked if marked else 0.0


def average_precision(labels: Sequence[int], scores: Sequence[float]) -> float:
    """Return the sum of (gain in recall) x (precision) over falling scores.

    Rows with equal scores enter together.
    """
    if len(labels) != len(scores):
        raise ValueError("labels and scores need the same length")
    if any(not isinstance(y, int) or y not in (0, 1) for y in labels):
        raise ValueError("labels must be 0 or 1")
    if any(math.isnan(score) for score in scores):
        raise ValueError("scores must not be NaN")
    positives = sum(labels)
    if positives == 0:
        raise ValueError("average precision needs at least one positive label")
    order = sorted(range(len(scores)), key=lambda i: -scores[i])
    result = 0.0
    seen = hits = hits_before = 0
    for position, i in enumerate(order):
        seen += 1
        hits += labels[i]
        last_of_tie = position + 1 == len(order) or scores[order[position + 1]] != scores[i]
        if last_of_tie:
            result += (hits - hits_before) / positives * (hits / seen)
            hits_before = hits
    return result
