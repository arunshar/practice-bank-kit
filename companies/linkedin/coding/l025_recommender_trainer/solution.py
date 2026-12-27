"""l025: Text-embedding recommender training pipeline.

The code uses only the standard library, so the network math is written out by
hand. Rows are lists of floats. See question.md for the data contract.
"""

from __future__ import annotations

import json
import math
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol, Sequence, Union

EntityId = Union[int, str]
Pair = tuple[EntityId, EntityId]
Row = list[float]

LABEL_VALUES = {"clicked": 1, "skipped": 0}


class TextEmbedder(Protocol):
    """The part of the provided LocalLLM class that the trainer uses."""

    def generate_embeddings(self, texts: list[str]) -> list[list[float]]:
        """Return one vector per text, in the order of the texts."""


def _check_fraction(value: Any) -> None:
    if type(value) not in (int, float) or not 0 <= value < 1:
        raise ValueError("validation_fraction must be a number in [0, 1)")


@dataclass(frozen=True)
class TrainConfig:
    """Settings for one run. A bad value raises ValueError."""

    hidden_size: int = 8
    learning_rate: float = 0.1
    epochs: int = 50
    batch_size: int = 16
    validation_fraction: float = 0.2
    embed_batch_size: int = 32
    on_missing: str = "raise"
    seed: int = 0

    def __post_init__(self) -> None:
        for name in ("hidden_size", "epochs", "batch_size", "embed_batch_size"):
            value = getattr(self, name)
            if type(value) is not int or value < 1:
                raise ValueError(f"{name} must be an integer of at least 1")
        rate = self.learning_rate
        if type(rate) not in (int, float) or not 0 < rate < math.inf:
            raise ValueError("learning_rate must be a positive finite number")
        fraction = self.validation_fraction
        if type(fraction) not in (int, float) or not 0 <= fraction < 1:
            raise ValueError("validation_fraction must be a number in [0, 1)")
        if type(self.seed) is not int:
            raise ValueError("seed must be an integer")
        if self.on_missing not in ("raise", "skip"):
            raise ValueError("on_missing must be 'raise' or 'skip'")


@dataclass(frozen=True)
class Interaction:
    """One labeled event. The label is 1 for clicked and 0 for skipped."""

    member_id: EntityId
    item_id: EntityId
    label: int


@dataclass
class FeatureTable:
    """Model input. Position i of rows, labels and pairs is one interaction."""

    rows: list[Row]
    labels: list[int]
    pairs: list[Pair]
    skipped: int = 0


@dataclass
class TrainingHistory:
    """Mean loss after each epoch. validation_loss is empty without a split."""

    train_loss: list[float] = field(default_factory=list)
    validation_loss: list[float] = field(default_factory=list)


@dataclass
class Gradients:
    """Derivatives of the mean loss, shaped like the matching MLP attributes."""

    w1: list[Row]
    b1: Row
    w2: Row
    b2: float


# ---------------------------------------------------------------- text fields


def profile_to_text(profile: dict[str, Any]) -> str:
    """Return the text for one member profile, in the layout of question.md."""
    lines = [
        f"headline: {_text(profile, 'headline')}",
        f"title: {_text(profile, 'title')}",
    ]
    for list_name, line_name, place in (
        ("positions", "position", "company"),
        ("educations", "education", "school"),
    ):
        entries = profile.get(list_name)
        if entries is None:
            entries = []
        if not isinstance(entries, list):
            raise ValueError(f"{list_name} must be a list")
        for entry in entries:
            if not isinstance(entry, dict):
                raise ValueError(f"each entry of {list_name} must be an object")
            # Only a null or missing end date means that the entry is current.
            end = "present" if entry.get("endDate") is None else _text(entry, "endDate")
            lines.append(
                f"{line_name}: {_text(entry, place)} | "
                f"{_text(entry, 'description')} | "
                f"{_text(entry, 'startDate')} to {end}"
            )
    return "\n".join(lines)


def _text(record: dict[str, Any], key: str) -> str:
    """A missing or null field reads as an empty string."""
    value = record.get(key)
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError(f"{key} must be a string or null")
    return value


# --------------------------------------------------------------- loading


def _check_id(value: Any, name: str) -> None:
    # True == 1 == 1.0 as a dict key, so a lookup alone would accept all three.
    if type(value) not in (int, str) or value == "":
        raise ValueError(f"{name} must be an integer or a non-empty string")


def _entity_id(record: Any, key: str) -> EntityId:
    if not isinstance(record, dict):
        raise ValueError("each record must be a JSON object")
    value = record.get(key)
    _check_id(value, key)
    return value


def _read_array(path: Path) -> list[Any]:
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, list):
        raise ValueError(f"{path.name} must hold a JSON array")
    return data


def _index_by_id(records: list[Any], key: str) -> dict[EntityId, dict[str, Any]]:
    index: dict[EntityId, dict[str, Any]] = {}
    for record in records:
        entity = _entity_id(record, key)
        if entity in index:
            raise ValueError(f"{key} {entity!r} appears twice")
        index[entity] = record
    return index


# ------------------------------------------------------------------ split


def split_indices(
    pairs: Sequence[Pair], validation_fraction: float, seed: int
) -> tuple[list[int], list[int]]:
    """Return (training positions, validation positions), each in rising order.

    Equal pairs land on the same side. With G distinct pairs, the validation
    side gets int(fraction * G) of them, raised to 1 when the fraction is
    above 0 and G is at least 2. The same seed gives the same split.
    """
    _check_fraction(validation_fraction)
    distinct = list(dict.fromkeys(pairs))  # first-seen order, so it is repeatable
    random.Random(seed).shuffle(distinct)
    count = int(validation_fraction * len(distinct))
    if validation_fraction > 0 and count == 0 and len(distinct) >= 2:
        count = 1
    held_out = set(distinct[:count])
    train = [i for i, pair in enumerate(pairs) if pair not in held_out]
    validation = [i for i, pair in enumerate(pairs) if pair in held_out]
    return train, validation


# ---------------------------------------------------------------- the network


def sigmoid(logit: float) -> float:
    """Return 1 / (1 + exp(-logit)) for any finite logit without overflow."""
    if logit >= 0:
        return 1.0 / (1.0 + math.exp(-logit))
    value = math.exp(logit)
    return value / (1.0 + value)


def binary_log_loss(logits: Sequence[float], labels: Sequence[int]) -> float:
    """Return the mean binary cross-entropy, for any finite logits."""
    _check_labels(labels, len(logits))
    total = 0.0
    for z, y in zip(logits, labels):
        # -y*log(p) - (1-y)*log(1-p), rewritten so that p never reaches a log.
        total += max(z, 0.0) - z * y + math.log1p(math.exp(-abs(z)))
    return total / len(logits)


def _check_labels(labels: Sequence[int], expected: int) -> None:
    if len(labels) != expected:
        raise ValueError("rows and labels must have the same length")
    if expected == 0:
        raise ValueError("at least one row is needed")
    if any(type(y) is not int or y not in (0, 1) for y in labels):
        raise ValueError("each label must be the integer 0 or 1")


def _dot(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


class MLP:
    """One tanh hidden layer and one output logit.

    logit = w2 . tanh(w1 x + b1) + b2, where w1 has one row per hidden unit.
    The attributes w1, b1, w2 and b2 are plain lists and one float.
    """

    def __init__(self, input_size: int, hidden_size: int, seed: int = 0) -> None:
        if input_size < 1 or hidden_size < 1:
            raise ValueError("sizes must be at least 1")
        rng = random.Random(seed)
        # Glorot range. Random values also make the hidden units differ, and
        # equal units would receive equal updates forever.
        limit1 = math.sqrt(6.0 / (input_size + hidden_size))
        limit2 = math.sqrt(6.0 / (hidden_size + 1))
        self.input_size = input_size
        self.hidden_size = hidden_size
        self.w1 = [
            [rng.uniform(-limit1, limit1) for _ in range(input_size)]
            for _ in range(hidden_size)
        ]
        self.b1 = [0.0] * hidden_size
        self.w2 = [rng.uniform(-limit2, limit2) for _ in range(hidden_size)]
        self.b2 = 0.0

    def _hidden(self, row: Row) -> Row:
        if len(row) != self.input_size:
            raise ValueError(f"a row must have {self.input_size} values")
        return [math.tanh(_dot(w, row) + b) for w, b in zip(self.w1, self.b1)]

    def forward(self, rows: Sequence[Row]) -> list[float]:
        """Return one logit per row."""
        return [_dot(self.w2, self._hidden(row)) + self.b2 for row in rows]

    def loss_and_gradients(
        self, rows: Sequence[Row], labels: Sequence[int]
    ) -> tuple[float, Gradients]:
        """Return the mean loss and its derivatives. Parameters do not change."""
        _check_labels(labels, len(rows))
        n = len(rows)
        # Fresh zeros on every call are the hand-written form of zero_grad().
        grad = Gradients(
            w1=[[0.0] * self.input_size for _ in range(self.hidden_size)],
            b1=[0.0] * self.hidden_size,
            w2=[0.0] * self.hidden_size,
            b2=0.0,
        )
        logits: list[float] = []
        for row, y in zip(rows, labels):
            hidden = self._hidden(row)
            logit = _dot(self.w2, hidden) + self.b2
            logits.append(logit)
            # d(loss)/d(logit) = p - y, divided by n because the loss is a mean.
            delta = (sigmoid(logit) - y) / n
            grad.b2 += delta
            for j, h in enumerate(hidden):
                grad.w2[j] += delta * h
                # tanh'(a) = 1 - tanh(a)^2
                back = delta * self.w2[j] * (1.0 - h * h)
                grad.b1[j] += back
                grad_row = grad.w1[j]
                for k, x in enumerate(row):
                    grad_row[k] += back * x
        return binary_log_loss(logits, labels), grad

    def apply_gradients(self, grad: Gradients, learning_rate: float) -> None:
        """Move every parameter by -learning_rate times its derivative."""
        for j in range(self.hidden_size):
            weights, slopes = self.w1[j], grad.w1[j]
            for k in range(self.input_size):
                weights[k] -= learning_rate * slopes[k]
            self.b1[j] -= learning_rate * grad.b1[j]
            self.w2[j] -= learning_rate * grad.w2[j]
        self.b2 -= learning_rate * grad.b2


# ------------------------------------------------- scaling fitted on train rows


def _fit_scaling(rows: Sequence[Row]) -> tuple[Row, Row]:
    """Mean and standard deviation of each column. A constant column gets 1."""
    n = len(rows)
    means = [math.fsum(column) / n for column in zip(*rows)]
    scales = []
    for column, mean in zip(zip(*rows), means):
        # hypot does not overflow when a squared deviation would.
        deviation = math.hypot(*(x - mean for x in column)) / math.sqrt(n)
        # The relative bound also catches a constant column with round-off.
        scales.append(deviation if deviation > 1e-9 * abs(mean) else 1.0)
    return means, scales


def _scale(row: Row, scaling: tuple[Row, Row]) -> Row:
    return [(x - m) / s for x, m, s in zip(row, *scaling)]


# ---------------------------------------------------------------- the trainer


class RecommenderTrainer:
    """Loads the data, builds text features and trains a click classifier.

    After load_data, profiles and items map an ID to its record, and
    interactions is a list of Interaction. After train, model is the MLP.
    """

    def __init__(self, llm: TextEmbedder, config: TrainConfig | None = None) -> None:
        self.llm = llm
        self.config = config if config is not None else TrainConfig()
        self.profiles: dict[EntityId, dict[str, Any]] = {}
        self.items: dict[EntityId, dict[str, Any]] = {}
        self.interactions: list[Interaction] = []
        self.model: MLP | None = None
        self._scaling: tuple[Row, Row] | None = None
        self._vectors: dict[str, Row] = {}  # text -> embedding
        self._dimension: int | None = None

    # ---- step 1: files to indexed records

    def load_data(
        self,
        profile_text_path: str | Path,
        item_text_path: str | Path,
        labeled_dataset_folder: str | Path,
    ) -> None:
        """Read all files and replace the loaded data.

        A malformed record raises ValueError and keeps the earlier data.
        """
        profiles = _index_by_id(_read_array(Path(profile_text_path)), "memberId")
        items = _index_by_id(_read_array(Path(item_text_path)), "itemId")
        for record in profiles.values():
            profile_to_text(record)  # Raises for a field of the wrong type.
        for item in items.values():
            if not isinstance(item.get("text"), str):
                raise ValueError("item text must be a string")

        folder = Path(labeled_dataset_folder)
        if not folder.is_dir():
            raise ValueError("labeled_dataset_folder must be a folder")
        interactions: list[Interaction] = []
        # Sorted names make the row order the same on every machine.
        files = [path for path in folder.glob("*.json") if path.is_file()]
        for path in sorted(files, key=lambda p: p.name):
            for record in _read_array(path):
                member = _entity_id(record, "memberId")
                item_id = _entity_id(record, "itemId")
                label = record.get("label")
                if not isinstance(label, str) or label not in LABEL_VALUES:
                    raise ValueError(f"unknown label {label!r}")
                interactions.append(Interaction(member, item_id, LABEL_VALUES[label]))

        self.profiles, self.items = profiles, items
        self.interactions = interactions

    # ---- step 2: records to feature rows

    def prepare_features(
        self, interactions: Sequence[Interaction] | None = None
    ) -> FeatureTable:
        """Return one row per usable interaction, in the given order.

        A row is the member vector followed by the item vector. The default
        input is the loaded interactions. An interaction with an unknown ID
        raises ValueError, or is left out and counted, as config.on_missing says.
        An ID of the wrong type always raises ValueError.
        """
        source = self.interactions if interactions is None else interactions
        usable: list[Interaction] = []
        skipped = 0
        for event in source:
            if type(event.label) is not int or event.label not in (0, 1):
                raise ValueError("each label must be the integer 0 or 1")
            _check_id(event.member_id, "member_id")
            _check_id(event.item_id, "item_id")
            if event.member_id in self.profiles and event.item_id in self.items:
                usable.append(event)
            elif self.config.on_missing == "skip":
                skipped += 1
            else:
                raise ValueError(
                    f"unknown ID in pair ({event.member_id!r}, {event.item_id!r})"
                )
        # One list of events drives all three columns, so they stay aligned.
        pairs = [(event.member_id, event.item_id) for event in usable]
        return FeatureTable(
            rows=self._build_rows(pairs),
            labels=[event.label for event in usable],
            pairs=pairs,
            skipped=skipped,
        )

    def _build_rows(self, pairs: Sequence[Pair]) -> list[Row]:
        # Serialize each entity once, even when it is in many pairs.
        member_text = {
            m: profile_to_text(self.profiles[m]) for m in dict.fromkeys(p[0] for p in pairs)
        }
        item_text = {
            i: self.items[i]["text"] for i in dict.fromkeys(p[1] for p in pairs)
        }
        self._embed([*member_text.values(), *item_text.values()])
        return [
            self._vectors[member_text[m]] + self._vectors[item_text[i]]
            for m, i in pairs
        ]

    def _embed(self, texts: Sequence[str]) -> None:
        """Embed the texts that have no stored vector yet, in batches.

        A batch is stored only after every vector in it has passed the checks.
        """
        new = [t for t in dict.fromkeys(texts) if t not in self._vectors]
        size = self.config.embed_batch_size
        for start in range(0, len(new), size):
            batch = new[start : start + size]
            vectors = self.llm.generate_embeddings(batch)
            if len(vectors) != len(batch):
                raise ValueError("the embedder must return one vector per text")
            try:
                rows = [[float(x) for x in vector] for vector in vectors]
            except (TypeError, OverflowError) as error:
                raise ValueError("embeddings must be lists of numbers") from error
            size_seen = self._dimension or len(rows[0])
            if size_seen == 0 or any(len(row) != size_seen for row in rows):
                raise ValueError("all embeddings must have one non-zero size")
            if not all(math.isfinite(x) for row in rows for x in row):
                raise ValueError("embeddings must be finite")
            self._dimension = size_seen
            self._vectors.update(zip(batch, rows))

    # ---- step 3: feature rows to a trained model

    def train(self, table: FeatureTable) -> TrainingHistory:
        """Fit a new model on the training part of the table.

        Return the mean loss on both parts after every epoch. Validation rows
        never affect the model. The same table and config give the same result.
        """
        if len(table.pairs) != len(table.rows):
            raise ValueError("rows and pairs must have the same length")
        _check_labels(table.labels, len(table.rows))
        width = len(table.rows[0])
        if any(len(row) != width for row in table.rows):
            raise ValueError("all rows must have the same length")
        if not all(math.isfinite(x) for row in table.rows for x in row):
            raise ValueError("feature values must be finite")

        config = self.config
        train_at, valid_at = split_indices(
            table.pairs, config.validation_fraction, config.seed
        )
        # Split first, then fit the scaling, so no validation value leaks in.
        scaling = _fit_scaling([table.rows[i] for i in train_at])
        x_train = [_scale(table.rows[i], scaling) for i in train_at]
        y_train = [table.labels[i] for i in train_at]
        x_valid = [_scale(table.rows[i], scaling) for i in valid_at]
        y_valid = [table.labels[i] for i in valid_at]

        model = MLP(width, config.hidden_size, config.seed)
        rng = random.Random(config.seed)
        order = list(range(len(x_train)))
        history = TrainingHistory()
        for _ in range(config.epochs):
            rng.shuffle(order)
            for start in range(0, len(order), config.batch_size):
                batch = order[start : start + config.batch_size]
                _, grad = model.loss_and_gradients(
                    [x_train[i] for i in batch], [y_train[i] for i in batch]
                )
                model.apply_gradients(grad, config.learning_rate)
            # Evaluation runs forward only, so it cannot change the model.
            history.train_loss.append(binary_log_loss(model.forward(x_train), y_train))
            if x_valid:
                history.validation_loss.append(
                    binary_log_loss(model.forward(x_valid), y_valid)
                )
        self.model, self._scaling = model, scaling
        return history

    def predict(self, pairs: Sequence[Pair]) -> list[float]:
        """Return the click probability of each (member ID, item ID) pair.

        An unknown or malformed ID raises ValueError. A call before train raises RuntimeError.
        """
        if self.model is None or self._scaling is None:
            raise RuntimeError("call train before predict")
        for member, item in pairs:
            _check_id(member, "member ID")
            _check_id(item, "item ID")
            if member not in self.profiles or item not in self.items:
                raise ValueError(f"unknown ID in pair ({member!r}, {item!r})")
        rows = [_scale(row, self._scaling) for row in self._build_rows(pairs)]
        return [sigmoid(z) for z in self.model.forward(rows)]
