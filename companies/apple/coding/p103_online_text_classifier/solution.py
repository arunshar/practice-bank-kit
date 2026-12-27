"""Text classifier that learns from a stream of (text, label) records.

Only the standard library is used. Vectors are plain lists of floats.
"""

from __future__ import annotations

import hashlib
import math
import random
import re
from typing import Callable, Iterable

# A token is a maximal run of letters or digits in any script.
_TOKEN = re.compile(r"[^\W_]+")

Vector = list[float]


def _tokens(text: str) -> list[str]:
    return _TOKEN.findall(text.lower())


def _softmax_and_log(logits: Vector) -> tuple[Vector, Vector]:
    """Return (probabilities, log probabilities) without overflow."""
    top = max(logits)
    exps = [math.exp(z - top) for z in logits]
    total = sum(exps)
    log_total = math.log(total)
    return [e / total for e in exps], [z - top - log_total for z in logits]


def _sigmoid(z: float) -> float:
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    return math.exp(z) / (1.0 + math.exp(z))


class OnlineTextClassifier:
    """Classify short texts and learn from one labeled record at a time."""

    def __init__(
        self,
        num_classes: int,
        vocab_size: int = 2**15,
        embed_dim: int = 32,
        lr: float = 0.1,
        seed: int = 0,
    ) -> None:
        """Create an untrained model with class ids 0 to num_classes - 1.

        Raise ValueError if num_classes < 2, vocab_size < 1, embed_dim < 1,
        or lr is not a positive finite number.
        """
        if num_classes < 2:
            raise ValueError("num_classes must be at least 2")
        self._setup(num_classes, vocab_size, embed_dim, lr, seed)

    def _setup(self, num_classes: int, vocab_size: int, embed_dim: int,
               lr: float, seed: int) -> None:
        if vocab_size < 1 or embed_dim < 1:
            raise ValueError("vocab_size and embed_dim must be at least 1")
        if not (math.isfinite(lr) and lr > 0):
            raise ValueError("lr must be a positive finite number")
        self.num_classes = num_classes
        self.vocab_size = vocab_size
        self.embed_dim = embed_dim
        self.lr = lr
        self.seed = seed
        # Token vectors are stored only after a training step touches them.
        self._rows: dict[int, Vector] = {}
        self._w: list[Vector] = [[0.0] * num_classes for _ in range(embed_dim)]
        self._b: Vector = [0.0] * num_classes

    # -- features -------------------------------------------------------

    def _bucket(self, key: str) -> int:
        # hash() is salted per process, so a fixed digest is used instead.
        digest = hashlib.blake2b(key.encode("utf-8", "surrogatepass"),
                                 digest_size=8).digest()
        return int.from_bytes(digest, "big") % self.vocab_size

    def _features(self, text: str) -> list[int]:
        return [self._bucket(token) for token in _tokens(text)]

    def _feature_weights(self, ids: list[int]) -> Vector:
        """One pooling weight per feature occurrence. The weights sum to 1."""
        return [1.0 / len(ids)] * len(ids) if ids else []

    def _row(self, bucket: int) -> Vector:
        """The stored vector, or its fixed starting value (not stored)."""
        row = self._rows.get(bucket)
        if row is None:
            rng = random.Random(f"{self.seed}:{bucket}")
            row = [rng.gauss(0.0, 0.01) for _ in range(self.embed_dim)]
        return row

    def _pool(self, ids: list[int], weights: Vector) -> Vector:
        x = [0.0] * self.embed_dim
        for bucket, weight in zip(ids, weights):
            for d, value in enumerate(self._row(bucket)):
                x[d] += weight * value
        return x

    def _logits(self, x: Vector) -> Vector:
        logits = list(self._b)
        for x_d, w_d in zip(x, self._w):
            for c, w in enumerate(w_d):
                logits[c] += x_d * w
        return logits

    # -- public reads ---------------------------------------------------

    def embed_token(self, token: str) -> Vector:
        """Return a copy of the current vector of one token.

        Case is ignored. Raise ValueError if the argument is not exactly
        one token.
        """
        lowered = token.lower()
        if _tokens(token) != [lowered]:
            raise ValueError("expected exactly one token")
        return list(self._row(self._bucket(lowered)))

    def embed_document(self, text: str) -> Vector:
        """Return the vector of a text, all zeros if it has no tokens."""
        ids = self._features(text)
        return self._pool(ids, self._feature_weights(ids))

    def head_parameters(self) -> tuple[list[Vector], Vector]:
        """Return copies of (W, b). W[d][c] links dimension d to class c."""
        return [list(row) for row in self._w], list(self._b)

    def predict_proba(self, text: str) -> Vector:
        """Return one probability per class. The model does not change."""
        return _softmax_and_log(self._logits(self.embed_document(text)))[0]

    def predict(self, text: str) -> int:
        """Return the most likely class id, the smallest id on a tie."""
        logits = self._logits(self.embed_document(text))
        return max(range(len(logits)), key=logits.__getitem__)

    # -- learning -------------------------------------------------------

    def _check_label(self, label: int) -> None:
        if (not isinstance(label, int) or isinstance(label, bool)
                or not 0 <= label < self.num_classes):
            raise ValueError(f"label must be an int in [0, {self.num_classes})")

    def observe(self, text: str, label: int) -> float:
        """Learn from one record and return its loss from before the update.

        The loss is -ln(probability of label). Raise ValueError for a label
        outside 0 to num_classes - 1, and leave the model unchanged.
        """
        self._check_label(label)
        return self._learn(self._features(text), self._softmax_loss(label))

    def _softmax_loss(
        self, label: int
    ) -> Callable[[Vector], tuple[float, Vector]]:
        def loss_and_grad(logits: Vector) -> tuple[float, Vector]:
            probs, log_probs = _softmax_and_log(logits)
            grad = list(probs)
            grad[label] -= 1.0
            return -log_probs[label], grad
        return loss_and_grad

    def _learn(
        self,
        ids: list[int],
        loss_and_grad: Callable[[Vector], tuple[float, Vector]],
    ) -> float:
        weights = self._feature_weights(ids)
        x = self._pool(ids, weights)
        loss, g = loss_and_grad(self._logits(x))

        # Every gradient is computed from the old parameters.
        dx = [sum(w * gc for w, gc in zip(w_d, g)) for w_d in self._w]
        share: dict[int, float] = {}
        for bucket, weight in zip(ids, weights):
            share[bucket] = share.get(bucket, 0.0) + weight  # repeats add up

        for bucket, total in share.items():
            row = self._rows.setdefault(bucket, self._row(bucket))
            self._apply(("row", bucket), row, [total * v for v in dx])
        for d, w_d in enumerate(self._w):
            self._apply(("w", d), w_d, [x[d] * gc for gc in g])
        self._apply(("b", 0), self._b, g)
        return loss

    def _apply(self, key: tuple[str, int], param: Vector, grad: Vector) -> None:
        for i, value in enumerate(grad):
            param[i] -= self.lr * value


class PerWeightRateClassifier(OnlineTextClassifier):
    """Same model, but every single number has its own step size.

    For a number with gradient g, the step is lr * g / (sqrt(S) + 1e-8),
    where S is the sum of its squared gradients so far, including this one.
    A token's gradient is summed over its repeats before it is squared.
    """

    def _setup(self, *args) -> None:
        super()._setup(*args)
        self._squares: dict[tuple[str, int], Vector] = {}

    def _apply(self, key: tuple[str, int], param: Vector, grad: Vector) -> None:
        squares = self._squares.setdefault(key, [0.0] * len(param))
        for i, value in enumerate(grad):
            squares[i] += value * value
            param[i] -= self.lr * value / (math.sqrt(squares[i]) + 1e-8)


class RareWordWeightedClassifier(OnlineTextClassifier):
    """Same model, but words seen in fewer records count for more.

    A document vector is the weighted average of its token vectors. Each
    occurrence has weight ln((1 + N) / (1 + df)) + 1, where N is the number
    of records observed so far and df is how many of them held the token.
    observe uses the counts from before the current record.
    """

    def _setup(self, *args) -> None:
        super()._setup(*args)
        self._records = 0
        self._record_counts: dict[int, int] = {}

    def _feature_weights(self, ids: list[int]) -> Vector:
        raw = [
            math.log((1 + self._records) / (1 + self._record_counts.get(i, 0)))
            + 1.0
            for i in ids
        ]
        total = sum(raw)
        return [value / total for value in raw]

    def observe(self, text: str, label: int) -> float:
        """Learn from one record and return its loss from before the update."""
        loss = super().observe(text, label)
        self._records += 1
        for bucket in set(self._features(text)):
            self._record_counts[bucket] = self._record_counts.get(bucket, 0) + 1
        return loss


class WordPairClassifier(OnlineTextClassifier):
    """Same model, but each pair of neighboring tokens is also a feature.

    The pair (a, b) has the lookup key "a_b" in the same table. A document
    vector is the average over all tokens and all neighboring pairs.
    """

    def _features(self, text: str) -> list[int]:
        tokens = _tokens(text)
        pairs = [f"{a}_{b}" for a, b in zip(tokens, tokens[1:])]
        return [self._bucket(key) for key in tokens + pairs]


class MultiTagClassifier(OnlineTextClassifier):
    """A record may carry any number of the classes, including none.

    Each class has its own independent probability.
    """

    def predict_proba(self, text: str) -> Vector:
        """Return one independent probability per class."""
        return [_sigmoid(z) for z in self._logits(self.embed_document(text))]

    def predict(self, text: str) -> list[int]:
        """Return the class ids with probability above 0.5, in order."""
        return [c for c, p in enumerate(self.predict_proba(text)) if p > 0.5]

    def observe(self, text: str, labels: Iterable[int]) -> float:
        """Learn from one record and return its loss from before the update.

        The loss is the sum over classes of -ln(probability of the true
        yes or no answer). Repeated ids in labels count once.
        """
        wanted = list(labels)
        for label in wanted:
            self._check_label(label)
        present = set(wanted)

        def loss_and_grad(logits: Vector) -> tuple[float, Vector]:
            loss, grad = 0.0, []
            for c, z in enumerate(logits):
                y = 1.0 if c in present else 0.0
                loss += max(z, 0.0) - z * y + math.log1p(math.exp(-abs(z)))
                grad.append(_sigmoid(z) - y)
            return loss, grad

        return self._learn(self._features(text), loss_and_grad)


class OpenLabelClassifier(OnlineTextClassifier):
    """Labels are strings that are not known before the stream starts.

    predict_proba returns probabilities in the order of the labels list.
    """

    def __init__(self, vocab_size: int = 2**15, embed_dim: int = 32,
                 lr: float = 0.1, seed: int = 0) -> None:
        """Create a model that knows no labels yet."""
        self._setup(0, vocab_size, embed_dim, lr, seed)
        self.labels: list[str] = []

    def predict_proba(self, text: str) -> Vector:
        """Return one probability per known label, or an empty list."""
        return super().predict_proba(text) if self.labels else []

    def predict(self, text: str) -> str | None:
        """Return the most likely label, the earliest seen on a tie.

        Return None while no label has been seen.
        """
        if not self.labels:
            return None
        return self.labels[super().predict(text)]

    def observe(self, text: str, label: str) -> float:
        """Learn from one record and return its loss from before the update.

        A new label joins the model first, so it is part of that loss.
        """
        if not isinstance(label, str):
            raise ValueError("label must be a string")
        features = self._features(text)  # a bad text fails before the model changes
        if label not in self.labels:
            self.labels.append(label)
            self.num_classes += 1
            for w_d in self._w:
                w_d.append(0.0)
            self._b.append(0.0)
        target = self.labels.index(label)
        return self._learn(features, self._softmax_loss(target))


def train_stream(
    stream: Iterable[tuple[str, int]],
    num_classes: int,
    report_every: int = 1000,
    report: Callable[[str], None] = print,
    **model_options,
) -> OnlineTextClassifier:
    """Train a new model in one pass over the stream and return it.

    After every report_every records, call report with the line
    "step N: avg loss X", where X is the mean loss so far to 4 decimals.
    """
    if report_every < 1:
        raise ValueError("report_every must be at least 1")
    model = OnlineTextClassifier(num_classes, **model_options)
    total = 0.0
    for step, (text, label) in enumerate(stream, start=1):
        total += model.observe(text, label)
        if step % report_every == 0:
            report(f"step {step}: avg loss {total / step:.4f}")
    return model
