"""c050: train and run a binary classifier for short sequences.

Everything here uses the standard library, so the training step is written out by hand.
solution.md holds the same model in PyTorch, which the interview allows.

Run `python3 solution.py` for a short demonstration on made-up data.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence
from operator import mul

# A point is a list of feature values. None or NaN marks a missing value.
Value = float | None
Point = Sequence[Value]
PointSequence = Sequence[Point]

_LARGEST_VALUE = 1e100  # larger inputs could overflow when they are squared or scaled
_HIDDEN = 8  # width of the point encoder and of the head
_BATCH_SIZE = 16
_LEARNING_RATE = 0.02


# ---------------------------------------------------------------------------
# Input checks
# ---------------------------------------------------------------------------


def _is_missing(value: Value) -> bool:
    return value is None or value != value  # NaN is the only number that differs from itself


def _check_labels(labels: Sequence[int], expected: int) -> None:
    if len(labels) != expected:
        raise ValueError("there must be exactly one label per sequence")
    if any(label not in (0, 1) for label in labels):
        raise ValueError("every label must be 0 or 1")


def _check_points(sequence: PointSequence, num_features: int) -> None:
    for point in sequence:
        if len(point) != num_features:
            raise ValueError(f"every point needs {num_features} features")
        if any(not _is_missing(v) and abs(v) > _LARGEST_VALUE for v in point):
            raise ValueError("feature values must be between -1e100 and 1e100")


def _observed_mean_and_std(
    sequences: Sequence[PointSequence], num_features: int
) -> tuple[list[float], list[float]]:
    """Mean and standard deviation per feature. A feature with no values gives 0 and 0."""
    columns: list[list[float]] = [[] for _ in range(num_features)]
    for sequence in sequences:
        _check_points(sequence, num_features)
        for point in sequence:
            for column, value in zip(columns, point):
                if not _is_missing(value):
                    column.append(value)
    means, stds = [], []
    for column in columns:
        mean = math.fsum(column) / len(column) if column else 0.0
        constant = not column or min(column) == max(column)
        variance = 0.0 if constant else math.fsum((v - mean) ** 2 for v in column) / len(column)
        means.append(mean)
        stds.append(math.sqrt(variance))
    return means, stds


class _Preprocessor:
    """Fill, scale and flag features, with every statistic taken from training data only."""

    def __init__(self, sequences: Sequence[PointSequence], num_features: int) -> None:
        self.means, self.stds = _observed_mean_and_std(sequences, num_features)
        flags = [[_is_missing(p[f]) for s in sequences for p in s] for f in range(num_features)]
        # A flag that never varied in training has an untrained weight, so it stays off.
        self.flag_is_useful = [any(column) and not all(column) for column in flags]

    def transform(self, sequence: PointSequence) -> list[list[float]]:
        rows = []
        for point in sequence:
            scaled, flags = [], []
            for value, mean, std, useful in zip(point, self.means, self.stds, self.flag_is_useful):
                missing = _is_missing(value)
                # A filled value equals the mean, so it becomes 0 after scaling. A feature that
                # was constant or absent in training (std 0) also gives 0, for any new value.
                scaled.append(0.0 if missing or std == 0.0 else (value - mean) / std)
                flags.append(1.0 if missing and useful else 0.0)
            rows.append(scaled + flags)
        return rows


# ---------------------------------------------------------------------------
# The network and its training step
# ---------------------------------------------------------------------------


def _dot(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(map(mul, a, b))


class _Network:
    """Shared point encoder, mean over points, one hidden head layer, one raw score.

    A layer is a list of rows. The last entry of a row is its bias, so each input vector
    gets a trailing 1. With linear=True the encoder and the hidden layer are left out.
    """

    def __init__(self, input_size: int, extra_size: int, linear: bool, rng: random.Random) -> None:
        def layer(rows: int, inputs: int) -> list[list[float]]:
            bound = math.sqrt(6.0 / (rows + inputs))
            return [[rng.uniform(-bound, bound) for _ in range(inputs)] + [0.0] for _ in range(rows)]

        if linear:
            self.encoder, self.head = [], []
            self.output = layer(1, input_size + extra_size)
        else:
            self.encoder = layer(_HIDDEN, input_size)
            self.head = layer(_HIDDEN, _HIDDEN + extra_size)
            self.output = layer(1, _HIDDEN)
        self.rows = self.encoder + self.head + self.output  # the same row objects, in one list

    def _forward(self, points: list[list[float]], extra: list[float]):
        inputs = [point + [1.0] for point in points]
        if self.encoder:
            encoded = [[math.tanh(_dot(row, x)) for row in self.encoder] for x in inputs]
        else:
            encoded = points
        count = len(points)  # the number of real points, never a padded length
        pooled = [sum(column) / count for column in zip(*encoded)] + extra + [1.0]
        hidden = [math.tanh(_dot(row, pooled)) for row in self.head] + [1.0] if self.head else pooled
        return _dot(self.output[0], hidden), inputs, encoded, pooled, hidden

    def score(self, points: list[list[float]], extra: list[float]) -> float:
        return self._forward(points, extra)[0]

    def gradient(self, batch: list[tuple[list[list[float]], list[float], int]]) -> list[list[float]]:
        """Gradient of the mean loss over the batch, one list per entry of self.rows."""
        grads = [[0.0] * len(row) for row in self.rows]
        encoder_grads = grads[: len(self.encoder)]
        head_grads = grads[len(self.encoder) : len(self.encoder) + len(self.head)]
        output_grad = grads[-1]

        def add(target: list[float], factor: float, vector: list[float]) -> None:
            for i, v in enumerate(vector):
                target[i] += factor * v

        for points, extra, label in batch:
            score, inputs, encoded, pooled, hidden = self._forward(points, extra)
            # d loss / d score is (probability - label), which is why the loss takes raw scores.
            d_score = (probability_from_score(score) - label) / len(batch)
            add(output_grad, d_score, hidden)
            if not self.head:
                continue
            d_pooled = [0.0] * len(pooled)
            for row, target, weight, h in zip(self.head, head_grads, self.output[0], hidden):
                d_row = d_score * weight * (1.0 - h * h)
                add(target, d_row, pooled)
                add(d_pooled, d_row, row)
            for x, code in zip(inputs, encoded):
                for target, d, h in zip(encoder_grads, d_pooled, code):
                    add(target, d / len(points) * (1.0 - h * h), x)
        return grads


class _Adam:
    """The Adam update rule for a list of rows."""

    def __init__(self, rows: list[list[float]]) -> None:
        self.rows = rows
        self.first = [[0.0] * len(row) for row in rows]
        self.second = [[0.0] * len(row) for row in rows]
        self.step_count = 0

    def step(self, grads: list[list[float]]) -> None:
        self.step_count += 1
        fix1 = 1.0 - 0.9**self.step_count
        fix2 = 1.0 - 0.999**self.step_count
        for row, grad, m, v in zip(self.rows, grads, self.first, self.second):
            for i, g in enumerate(grad):
                m[i] = 0.9 * m[i] + 0.1 * g
                v[i] = 0.999 * v[i] + 0.001 * g * g
                row[i] -= _LEARNING_RATE * (m[i] / fix1) / (math.sqrt(v[i] / fix2) + 1e-8)


# ---------------------------------------------------------------------------
# The train and predict code that both public classes use
# ---------------------------------------------------------------------------


class _Trainer:
    """Train and use one network for a public class.

    check_sequence raises ValueError for a sequence that the class does not accept.
    network_input turns the preprocessed rows of a sequence into points and extra inputs.
    """

    def __init__(
        self,
        num_features: int,
        linear: bool,
        epochs: int,
        seed: int,
        check_sequence: Callable[[PointSequence], None],
        network_input: Callable[[list[list[float]]], tuple[list[list[float]], list[float]]],
    ) -> None:
        if num_features < 1 or epochs < 1:
            raise ValueError("num_features and epochs must be at least 1")
        self._num_features = num_features
        self._linear = linear
        self._epochs = epochs
        self._seed = seed
        self._check_sequence = check_sequence
        self._to_input = network_input
        self._preprocessor: _Preprocessor | None = None
        self._network: _Network | None = None

    def _network_input(self, sequence: PointSequence) -> tuple[list[list[float]], list[float]]:
        return self._to_input(self._preprocessor.transform(sequence))

    def fit(self, sequences: Sequence[PointSequence], labels: Sequence[int]) -> None:
        """Train from scratch on the sequences and their 0 or 1 labels."""
        _check_labels(labels, len(sequences))
        if not sequences:
            raise ValueError("training needs at least one sequence")
        for sequence in sequences:
            self._check_sequence(sequence)
        rng = random.Random(self._seed)  # a private generator, so results repeat exactly
        self._preprocessor = _Preprocessor(sequences, self._num_features)
        examples = [(*self._network_input(s), y) for s, y in zip(sequences, labels)]
        points, extra, _ = examples[0]
        self._network = _Network(len(points[0]), len(extra), self._linear, rng)
        optimizer = _Adam(self._network.rows)
        for _ in range(self._epochs):
            rng.shuffle(examples)
            for start in range(0, len(examples), _BATCH_SIZE):
                optimizer.step(self._network.gradient(examples[start : start + _BATCH_SIZE]))

    def _fitted_network(self) -> _Network:
        if self._network is None:
            raise RuntimeError("call fit before using the model")
        return self._network

    def _scores(self, sequences: Sequence[PointSequence]) -> list[float]:
        network = self._fitted_network()
        for sequence in sequences:
            self._check_sequence(sequence)
        return [network.score(*self._network_input(s)) for s in sequences]

    def predict_proba(self, sequences: Sequence[PointSequence]) -> list[float]:
        """Return the probability of label 1 for each sequence, in input order."""
        return [probability_from_score(score) for score in self._scores(sequences)]

    def loss(self, sequences: Sequence[PointSequence], labels: Sequence[int]) -> float:
        """Return the mean negative log likelihood of the labels under the trained model."""
        return binary_loss(self._scores(sequences), labels)

    # The next three let a test compare the training step with finite differences.
    def get_weights(self) -> list[float]:
        """Return a flat copy of every trained number in the model."""
        return [w for row in self._fitted_network().rows for w in row]

    def set_weights(self, weights: Sequence[float]) -> None:
        """Replace every trained number, in the order that get_weights uses."""
        rows = self._fitted_network().rows
        if len(weights) != sum(len(row) for row in rows):
            raise ValueError("wrong number of weights")
        start = 0
        for row in rows:
            row[:] = weights[start : start + len(row)]  # in place, so every layer sees it
            start += len(row)

    def loss_gradient(self, sequences: Sequence[PointSequence], labels: Sequence[int]) -> list[float]:
        """Return the derivative of loss(sequences, labels) for each entry of get_weights."""
        network = self._fitted_network()
        _check_labels(labels, len(sequences))
        if not sequences:
            raise ValueError("at least one sequence is needed")
        for sequence in sequences:
            self._check_sequence(sequence)
        batch = [(*self._network_input(s), y) for s, y in zip(sequences, labels)]
        return [g for row in network.gradient(batch) for g in row]


# ---------------------------------------------------------------------------
# Public models
# ---------------------------------------------------------------------------


class FixedLengthClassifier:
    """Binary classifier for sequences that all have num_points points and no missing values.

    With linear=True the raw score must be a linear function of the input values.
    The same data and seed give the same model. Bad input raises ValueError, and using the
    model before fit raises RuntimeError.
    """

    def __init__(
        self,
        num_points: int = 16,
        num_features: int = 6,
        linear: bool = False,
        epochs: int = 40,
        seed: int = 0,
    ) -> None:
        self._trainer = _Trainer(
            num_features, linear, epochs, seed, self._check_sequence, self._network_input
        )
        self._num_features = num_features
        if num_points < 1:
            raise ValueError("num_points must be at least 1")
        self._num_points = num_points

    def fit(self, sequences: Sequence[PointSequence], labels: Sequence[int]) -> FixedLengthClassifier:
        """Train from scratch on the sequences and their 0 or 1 labels, and return self."""
        self._trainer.fit(sequences, labels)
        return self

    def predict_proba(self, sequences: Sequence[PointSequence]) -> list[float]:
        """Return the probability of label 1 for each sequence, in input order."""
        return self._trainer.predict_proba(sequences)

    def predict(self, sequences: Sequence[PointSequence], threshold: float = 0.5) -> list[int]:
        """Return 1 for each sequence whose probability is at least threshold, and 0 otherwise."""
        return [1 if p >= threshold else 0 for p in self.predict_proba(sequences)]

    def get_weights(self) -> list[float]:
        """Return a flat copy of every trained number in the model."""
        return self._trainer.get_weights()

    def set_weights(self, weights: Sequence[float]) -> None:
        """Replace every trained number, in the order that get_weights uses."""
        self._trainer.set_weights(weights)

    def loss(self, sequences: Sequence[PointSequence], labels: Sequence[int]) -> float:
        """Return the mean negative log likelihood of the labels under the trained model."""
        return self._trainer.loss(sequences, labels)

    def loss_gradient(self, sequences: Sequence[PointSequence], labels: Sequence[int]) -> list[float]:
        """Return the derivative of loss(sequences, labels) for each entry of get_weights."""
        return self._trainer.loss_gradient(sequences, labels)

    def _check_sequence(self, sequence: PointSequence) -> None:
        if len(sequence) != self._num_points:
            raise ValueError(f"every sequence needs {self._num_points} points")
        _check_points(sequence, self._num_features)
        if any(_is_missing(v) for point in sequence for v in point):
            raise ValueError("this model does not accept missing values")

    def _network_input(self, rows: list[list[float]]) -> tuple[list[list[float]], list[float]]:
        # One long vector per sequence, which the network sees as a single point.
        return [[v for row in rows for v in row[: self._num_features]]], []


class VariableLengthClassifier:
    """Binary classifier for sequences with min_points to max_points points.

    With order_matters=False the prediction must not depend on the order of the points.
    With order_matters=True the model must be able to use the order. With use_length=True it
    must be able to use the number of points. None and NaN mark missing values.
    The same data and seed give the same model. Bad input raises ValueError, and using the
    model before fit raises RuntimeError.
    """

    def __init__(
        self,
        num_features: int = 6,
        min_points: int = 16,
        max_points: int = 100,
        order_matters: bool = False,
        use_length: bool = False,
        epochs: int = 40,
        seed: int = 0,
    ) -> None:
        self._trainer = _Trainer(
            num_features, False, epochs, seed, self._check_sequence, self._network_input
        )
        self._num_features = num_features
        if not 1 <= min_points <= max_points:
            raise ValueError("lengths must satisfy 1 <= min_points <= max_points")
        self._min_points = min_points
        self._max_points = max_points
        self._order_matters = order_matters
        self._use_length = use_length

    def fit(self, sequences: Sequence[PointSequence], labels: Sequence[int]) -> VariableLengthClassifier:
        """Train from scratch on the sequences and their 0 or 1 labels, and return self."""
        self._trainer.fit(sequences, labels)
        return self

    def predict_proba(self, sequences: Sequence[PointSequence]) -> list[float]:
        """Return the probability of label 1 for each sequence, in input order."""
        return self._trainer.predict_proba(sequences)

    def predict(self, sequences: Sequence[PointSequence], threshold: float = 0.5) -> list[int]:
        """Return 1 for each sequence whose probability is at least threshold, and 0 otherwise."""
        return [1 if p >= threshold else 0 for p in self.predict_proba(sequences)]

    def get_weights(self) -> list[float]:
        """Return a flat copy of every trained number in the model."""
        return self._trainer.get_weights()

    def set_weights(self, weights: Sequence[float]) -> None:
        """Replace every trained number, in the order that get_weights uses."""
        self._trainer.set_weights(weights)

    def loss(self, sequences: Sequence[PointSequence], labels: Sequence[int]) -> float:
        """Return the mean negative log likelihood of the labels under the trained model."""
        return self._trainer.loss(sequences, labels)

    def loss_gradient(self, sequences: Sequence[PointSequence], labels: Sequence[int]) -> list[float]:
        """Return the derivative of loss(sequences, labels) for each entry of get_weights."""
        return self._trainer.loss_gradient(sequences, labels)

    def _check_sequence(self, sequence: PointSequence) -> None:
        if not self._min_points <= len(sequence) <= self._max_points:
            raise ValueError(f"a sequence needs {self._min_points} to {self._max_points} points")
        _check_points(sequence, self._num_features)

    def _network_input(self, rows: list[list[float]]) -> tuple[list[list[float]], list[float]]:
        count = len(rows)
        if self._order_matters:
            # The position runs from -1 at the first point to 1 at the last point.
            for i, row in enumerate(rows):
                row.append(2.0 * i / (count - 1) - 1.0 if count > 1 else 0.0)
        if not self._use_length:
            return rows, []
        span = self._max_points - self._min_points
        return rows, [2.0 * (count - self._min_points) / span - 1.0 if span else 0.0]

    def predict_proba_padded(
        self, points: Sequence[PointSequence], mask: Sequence[Sequence[bool]]
    ) -> list[float]:
        """Return predict_proba for the real points only, given the output shape of pad_batch.

        A point counts only when its mask entry is True, so the contents of all other points
        have no effect. Raise ValueError when the shapes of points and mask differ.
        """
        if len(points) != len(mask) or any(len(p) != len(m) for p, m in zip(points, mask)):
            raise ValueError("points and mask must have the same shape")
        return self.predict_proba([[p for p, real in zip(ps, ms) if real] for ps, ms in zip(points, mask)])


# ---------------------------------------------------------------------------
# Public functions
# ---------------------------------------------------------------------------


def fit_fill_values(sequences: Sequence[PointSequence], num_features: int = 6) -> list[float]:
    """Return one fill value per feature: the mean of its observed values over all points.

    None and NaN are missing and do not count. A feature with no observed value gets 0.0.
    Raise ValueError when a point does not have num_features values or a value is outside
    -1e100 to 1e100.
    """
    means, _ = _observed_mean_and_std(sequences, num_features)
    return means


def pad_batch(
    sequences: Sequence[PointSequence], num_features: int = 6, pad_value: float = 0.0
) -> tuple[list[list[list[Value]]], list[list[bool]]]:
    """Return (points, mask), where every sequence is extended to the longest length.

    New points go at the end and hold pad_value in every feature. mask[i][j] is True when
    points[i][j] is a real point. Missing values inside real points stay as they are.
    An empty batch returns ([], []). The input is not changed. Raise ValueError for the same
    bad points as fit_fill_values.
    """
    for sequence in sequences:
        _check_points(sequence, num_features)
    longest = max((len(sequence) for sequence in sequences), default=0)
    points: list[list[list[Value]]] = []
    mask: list[list[bool]] = []
    for sequence in sequences:
        extra = longest - len(sequence)
        points.append([list(p) for p in sequence] + [[pad_value] * num_features for _ in range(extra)])
        mask.append([True] * len(sequence) + [False] * extra)
    return points, mask


def probability_from_score(score: float) -> float:
    """Return 1 / (1 + e^(-score)) for any finite score, without overflow."""
    if score >= 0:
        return 1.0 / (1.0 + math.exp(-score))
    small = math.exp(score)
    return small / (1.0 + small)


def binary_loss(scores: Sequence[float], labels: Sequence[int]) -> float:
    """Return the mean negative log likelihood of the labels, given one raw score per label.

    The probability of label 1 is probability_from_score(score). The result must stay
    finite for every finite score. Raise ValueError when the inputs are empty, when their
    lengths differ, or when a label is not 0 or 1.
    """
    _check_labels(labels, len(scores))
    if not scores:
        raise ValueError("at least one score is needed")
    # max(s, 0) - s*y + log(1 + e^-|s|) equals the textbook formula and never takes log(0).
    total = 0.0
    for score, label in zip(scores, labels):
        total += max(score, 0.0) - score * label + math.log1p(math.exp(-abs(score)))
    return total / len(scores)


def choose_threshold(probabilities: Sequence[float], labels: Sequence[int]) -> float:
    """Return the threshold t with the highest accuracy, where the prediction is 1 when p >= t.

    The candidates are the distinct probabilities and math.inf. The lowest candidate wins a
    tie. Raise ValueError when the inputs are empty, when their lengths differ, when a label
    is not 0 or 1, or when a probability is outside 0 to 1.
    """
    _check_labels(labels, len(probabilities))
    if not probabilities:
        raise ValueError("at least one probability is needed")
    if any(not 0.0 <= p <= 1.0 for p in probabilities):  # NaN fails this test too
        raise ValueError("probabilities must lie between 0 and 1")
    pairs = sorted(zip(probabilities, labels))
    # At the lowest candidate every prediction is 1, so the correct ones are the ones.
    correct = sum(labels)
    best_correct, best_threshold = correct, pairs[0][0]
    i = 0
    while i < len(pairs):
        value = pairs[i][0]
        while i < len(pairs) and pairs[i][0] == value:  # these predictions turn from 1 to 0
            correct += -1 if pairs[i][1] == 1 else 1
            i += 1
        candidate = pairs[i][0] if i < len(pairs) else math.inf
        if correct > best_correct:
            best_correct, best_threshold = correct, candidate
    return best_threshold


def _demo() -> None:
    """Train on made-up sets, then report accuracy on sequences the model never saw."""
    rng = random.Random(7)

    def sample() -> tuple[list[list[Value]], int]:
        label = rng.randrange(2)
        spread = 1.5 if label else 0.7  # the label sets the spread of feature 0
        length = rng.randint(16, 100)
        points = [[rng.gauss(0, spread)] + [rng.gauss(0, 1) for _ in range(5)] for _ in range(length)]
        return [[None if rng.random() < 0.1 else v for v in p] for p in points], label

    data = [sample() for _ in range(160)]
    sequences, labels = [s for s, _ in data], [y for _, y in data]
    model = VariableLengthClassifier(epochs=40).fit(sequences[:100], labels[:100])
    threshold = choose_threshold(model.predict_proba(sequences[100:130]), labels[100:130])
    predictions = model.predict(sequences[130:], threshold)
    accuracy = sum(p == y for p, y in zip(predictions, labels[130:])) / 30
    print(f"threshold {threshold:.3f}, test accuracy {accuracy:.3f} on 30 sequences")


if __name__ == "__main__":
    _demo()
