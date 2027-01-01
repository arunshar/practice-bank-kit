"""Class-balanced sampling from a JSON object that maps each label to its examples."""

from __future__ import annotations

import json
import math
import random
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping, Sequence
from itertools import accumulate
from numbers import Real
from typing import Any

Buckets = Mapping[str, Sequence[Any]]
Pair = tuple[str, Any]
ShardSummary = dict[str, tuple[int, Any]]


# ---------- shared private helpers ----------

def _reject_repeated_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Build a dict from JSON pairs. json.loads alone would keep only the last value."""
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"repeated key {key!r}")
        result[key] = value
    return result


def _reject_constant(name: str) -> None:
    """json.loads accepts NaN and Infinity, although JSON does not allow them."""
    raise ValueError(f"{name} is not valid JSON")


def _check_buckets(buckets: Buckets) -> None:
    """Raise ValueError unless buckets maps strings to lists or tuples."""
    if not isinstance(buckets, Mapping):
        raise ValueError("buckets must map each label to a list of examples")
    for label, examples in buckets.items():
        if not isinstance(label, str):
            raise ValueError("a label must be a string")
        # A string is also a sequence, so a loose check would sample its characters.
        if not isinstance(examples, (list, tuple)):
            raise ValueError(f"the value of {label!r} must be a list")


def _copy_buckets(buckets: Buckets) -> dict[str, list[Any]]:
    """Validate the mapping and copy each bucket, including the empty ones."""
    _check_buckets(buckets)
    return {label: list(examples) for label, examples in buckets.items()}


def _non_empty(buckets: Buckets) -> dict[str, list[Any]]:
    """Return a validated copy that holds only the classes with examples."""
    kept = {label: rows for label, rows in _copy_buckets(buckets).items() if rows}
    if not kept:
        raise ValueError("at least one class needs an example")
    return kept


def _check_size(size: int) -> int:
    if isinstance(size, bool) or not isinstance(size, int) or size < 0:
        raise ValueError("size must be an integer of at least 0")
    return size


def _rng_or_new(rng: random.Random | None) -> random.Random:
    return random.Random() if rng is None else rng


def _pop_random(items: list[Any], rng: random.Random) -> Any:
    """Remove and return a uniform item in O(1): swap it to the end, then pop."""
    i = rng.randrange(len(items))
    items[i], items[-1] = items[-1], items[i]
    return items.pop()


# ---------- base problem ----------

def stratified_sample(training: Buckets, rng: random.Random | None = None) -> Pair:
    """Return one (label, example) pair. Every class with examples is equally likely.

    Each example is equally likely within its class. Raise ValueError if no class
    has an example.
    """
    _check_buckets(training)
    rng = _rng_or_new(rng)
    # A class without examples is left out, because it could not return anything.
    labels = [label for label, examples in training.items() if examples]
    if not labels:
        raise ValueError("at least one class needs an example")
    label = rng.choice(labels)
    return label, rng.choice(training[label])


def uniform_sample(training: Buckets, rng: random.Random | None = None) -> Pair:
    """Return one (label, example) pair. Every example of the dataset is equally likely.

    Raise ValueError if no class has an example.
    """
    _check_buckets(training)
    total = sum(len(examples) for examples in training.values())
    if total == 0:
        raise ValueError("at least one class needs an example")
    # Number the examples class by class, and walk to the class that holds the position.
    position = _rng_or_new(rng).randrange(total)
    for label, examples in training.items():
        if position < len(examples):
            return label, examples[position]
        position -= len(examples)
    raise AssertionError("unreachable: position is below the total")


# ---------- variant 7: a reusable sampler ----------

def load_buckets(text: str) -> dict[str, list[Any]]:
    """Parse a JSON object and return a dict from class label to list of examples.

    Raise ValueError for broken JSON, a repeated key, a top level that is not an
    object, or a value that is not an array. Empty arrays are kept.
    """
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    try:
        data = json.loads(text, object_pairs_hook=_reject_repeated_keys,
                          parse_constant=_reject_constant)
    except RecursionError as exc:
        raise ValueError("the JSON is nested too deeply") from exc
    if not isinstance(data, dict):
        raise ValueError("the top level must be a JSON object")
    return _copy_buckets(data)


class ClassBalancedSampler:
    """Return random (label, example) pairs in which every class is equally likely.

    labels lists the classes that can be returned, and empty_labels lists the classes
    without examples. Both follow the input order. Raise ValueError if no class has
    an example.
    """

    def __init__(self, buckets: Buckets, rng: random.Random | None = None) -> None:
        copied = _copy_buckets(buckets)
        self.labels: list[str] = [label for label, rows in copied.items() if rows]
        self.empty_labels: list[str] = [label for label, rows in copied.items() if not rows]
        if not self.labels:
            raise ValueError("at least one class needs an example")
        # A list gives O(1) access by position, which a dict does not offer. The pairs
        # are separate from self.labels, so a caller may sort or edit that list.
        self._classes = [(label, copied[label]) for label in self.labels]
        self._rng = _rng_or_new(rng)

    def sample(self) -> Pair:
        """Return one (label, example) pair, independent of all earlier requests.

        Each class is equally likely, and so is each example within its class.
        """
        label, rows = self._classes[self._rng.randrange(len(self._classes))]
        return label, rows[self._rng.randrange(len(rows))]

    def sample_batch(self, size: int) -> list[Pair]:
        """Return a list of size independent pairs. Raise ValueError for a bad size."""
        return [self.sample() for _ in range(_check_size(size))]


# ---------- variants ----------

def balanced_batch(buckets: Buckets, size: int, rng: random.Random | None = None) -> list[Pair]:
    """Return size pairs in random order, with class counts that differ by at most 1.

    Chance decides which classes get one more. Examples may repeat, and each example
    of a class is equally likely.
    """
    kept = _non_empty(buckets)
    _check_size(size)
    rng = _rng_or_new(rng)
    labels = list(kept)
    share, extra = divmod(size, len(labels))
    # rng.sample picks distinct classes, so no class gets two extra places.
    slots = labels * share + rng.sample(labels, extra)
    rng.shuffle(slots)
    return [(label, rng.choice(kept[label])) for label in slots]


class NoRepeatSampler:
    """Return class-balanced pairs without early repeats inside a class.

    An example comes back only after all other examples of its class were returned.
    """

    def __init__(self, buckets: Buckets, rng: random.Random | None = None) -> None:
        self._rows = _non_empty(buckets)
        self._labels = list(self._rows)
        self._unused: dict[str, list[Any]] = {label: [] for label in self._labels}
        self._rng = _rng_or_new(rng)

    def sample(self) -> Pair:
        """Return one (label, example) pair. Every class is equally likely."""
        label = self._rng.choice(self._labels)
        if not self._unused[label]:  # start the next pass over this class
            self._unused[label] = list(self._rows[label])
        return label, _pop_random(self._unused[label], self._rng)


def draw_each_once(buckets: Buckets, rng: random.Random | None = None) -> Iterator[Pair]:
    """Return an iterator that gives every (label, example) pair exactly once.

    Each step picks uniformly among the classes with unused examples, and then
    uniformly among the unused examples of that class. Bad input raises ValueError
    at the call itself.
    """
    kept = _non_empty(buckets)  # runs now, because this function is not a generator
    return _drain(kept, _rng_or_new(rng))


def _drain(unused: dict[str, list[Any]], rng: random.Random) -> Iterator[Pair]:
    active = list(unused)
    while active:
        i = rng.randrange(len(active))
        label = active[i]
        yield label, _pop_random(unused[label], rng)
        if not unused[label]:
            active[i] = active[-1]
            active.pop()


def class_probabilities(buckets: Buckets, alpha: float) -> dict[str, float]:
    """Return the probability of each class that has examples.

    The probability is proportional to the class size raised to the power alpha.
    Raise ValueError unless 0 <= alpha <= 1.
    """
    if isinstance(alpha, bool) or not isinstance(alpha, Real) or not 0 <= alpha <= 1:
        raise ValueError("alpha must be a number from 0 to 1")  # NaN fails the range too
    powers = {label: len(rows) ** float(alpha) for label, rows in _non_empty(buckets).items()}
    total = math.fsum(powers.values())
    return {label: power / total for label, power in powers.items()}


class TemperedSampler:
    """Return random pairs whose class follows class_probabilities(buckets, alpha)."""

    def __init__(self, buckets: Buckets, alpha: float, rng: random.Random | None = None) -> None:
        self._rows = _non_empty(buckets)
        probabilities = class_probabilities(buckets, alpha)
        self._labels = list(probabilities)
        self._bounds = list(accumulate(probabilities.values()))
        self._rng = _rng_or_new(rng)

    def sample(self) -> Pair:
        """Return one (label, example) pair. Examples of one class are equally likely."""
        # choices() runs a binary search on the prefix sums and rescales by the last one.
        label = self._rng.choices(self._labels, cum_weights=self._bounds)[0]
        return label, self._rng.choice(self._rows[label])


def row_weights(labels: Sequence[str]) -> list[float]:
    """Return one weight per row, where labels[i] is the class of row i.

    The weights sum to 1. Drawing rows with these weights makes every class equally
    likely, and every row within a class equally likely.
    """
    if not labels:
        raise ValueError("at least one row is required")
    if isinstance(labels, str) or not all(isinstance(label, str) for label in labels):
        raise ValueError("labels must be a list of strings")
    counts = Counter(labels)
    return [1 / (len(counts) * counts[label]) for label in labels]


def pick_from_stream(records: Iterable[Sequence[Any]], rng: random.Random | None = None) -> Pair:
    """Read (label, example) records once and return one random pair.

    Every class that occurs is equally likely, and so is every record of a class.
    Raise ValueError for an empty stream or a malformed record.
    """
    rng = _rng_or_new(rng)
    return pick_from_shards([summarize_shard(records, rng)], rng)


# ---------- follow-ups ----------

def summarize_shard(records: Iterable[Sequence[Any]],
                    rng: random.Random | None = None) -> ShardSummary:
    """Read the (label, example) records of one shard once.

    Return a dict from label to (count, example), where count is the number of
    records of that class and example is one of them, each equally likely. An empty
    shard gives an empty dict. Raise ValueError for a malformed record.
    """
    rng = _rng_or_new(rng)
    summary: ShardSummary = {}
    for record in records:
        if not isinstance(record, (tuple, list)) or len(record) != 2:
            raise ValueError("a record must be a (label, example) pair")
        label, example = record
        if not isinstance(label, str):
            raise ValueError("a label must be a string")
        count, held = summary.get(label, (0, None))
        count += 1
        # The n-th record of a class replaces the held one with probability 1/n.
        summary[label] = (count, example if rng.randrange(count) == 0 else held)
    return summary


def pick_from_shards(summaries: Iterable[ShardSummary],
                     rng: random.Random | None = None) -> Pair:
    """Return one random pair from the results of summarize_shard.

    Every class that occurs in some shard is equally likely, and so is every record
    of a class, whatever the shard sizes are. Raise ValueError if there is no record.
    """
    rng = _rng_or_new(rng)
    parts: dict[str, list[tuple[int, Any]]] = {}
    for summary in summaries:
        for label, part in summary.items():
            parts.setdefault(label, []).append(part)
    if not parts:
        raise ValueError("there are no records")
    label = rng.choice(list(parts))
    # A shard must win in proportion to its records of this class.
    counts = [count for count, _ in parts[label]]
    return label, rng.choices([held for _, held in parts[label]], weights=counts)[0]


def correction_weights(buckets: Buckets) -> dict[str, float]:
    """Return a loss weight for each class that has examples.

    With these weights, the expected weighted loss under class-balanced sampling
    equals the plain average loss over all examples.
    """
    kept = _non_empty(buckets)
    total = sum(len(rows) for rows in kept.values())
    # natural share of the class / its share under balanced sampling
    return {label: len(rows) * len(kept) / total for label, rows in kept.items()}
