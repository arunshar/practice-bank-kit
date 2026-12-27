"""Weighted, resumable batch loading.

The loader treats its output as one long sequence of items, and the batch size
only cuts that sequence into lists. The place in the sequence is described by
three integers per source, so a checkpoint stays small however long the job runs.
"""

from __future__ import annotations

import hashlib
import math
from fractions import Fraction
from typing import Any, Dict, Iterator, List, Optional, Sequence, Tuple, Union

Weight = Union[int, float, Fraction]

STATE_VERSION = 1
POLICIES = ("continue", "stop", "repeat")
SELECTIONS = ("balanced", "random")


def _require_int(value: object, name: str, minimum: int) -> int:
    """Return value when it is a real integer that is large enough."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")
    return value


def _normalize_weights(weights: Sequence[Weight]) -> List[int]:
    """Scale the weights to the smallest integers with the same ratios."""
    exact: List[Fraction] = []
    for weight in weights:
        if isinstance(weight, bool) or not isinstance(weight, (int, float, Fraction)):
            raise ValueError("a weight must be a number")
        if isinstance(weight, float):
            if not math.isfinite(weight):
                raise ValueError("a weight must be finite")
            # Going through str() keeps the decimal as written: 0.1 is 1/10.
            value = Fraction(str(weight))
        else:
            value = Fraction(weight)
        if value <= 0:
            raise ValueError("a weight must be positive")
        exact.append(value)
    if not exact:
        raise ValueError("at least one source is needed")
    scale = math.lcm(*(value.denominator for value in exact))
    whole = [int(value * scale) for value in exact]
    divisor = math.gcd(*whole)
    return [value // divisor for value in whole]


def _next_source(weights: Sequence[int], counts: Sequence[int], active: Sequence[int]) -> int:
    """Pick the source that is furthest behind its share of the next slot.

    The share of source i after k items is k * w_i / W. Both sides are
    multiplied by W, so the comparison uses integers only. The lower index
    wins a tie.
    """
    total = sum(weights[i] for i in active)
    slot = sum(counts[i] for i in active) + 1
    return max(active, key=lambda i: (slot * weights[i] - counts[i] * total, -i))


def _digest(*parts: object) -> int:
    """Hash the parts to a 256-bit integer that is the same on every machine."""
    text = "/".join(str(part) for part in parts)
    return int.from_bytes(hashlib.sha256(text.encode("ascii")).digest(), "big")


def mix_counts(weights: Sequence[Weight], batch_size: int, num_batches: int) -> List[List[int]]:
    """Return one row per batch with the number of items from every source.

    The sources are treated as endless. The counts carry over from batch to
    batch, so weights that do not divide the batch size still get their exact
    share over time. Raise ValueError for bad weights, batch_size < 1 or
    num_batches < 0.
    """
    whole = _normalize_weights(weights)
    _require_int(batch_size, "batch_size", 1)
    _require_int(num_batches, "num_batches", 0)
    active = range(len(whole))
    counts = [0] * len(whole)
    table: List[List[int]] = []
    for _ in range(num_batches):
        row = [0] * len(whole)
        for _ in range(batch_size):
            source = _next_source(whole, counts, active)
            counts[source] += 1
            row[source] += 1
        table.append(row)
    return table


class _Place:
    """The moving part of a loader: three integers per source."""

    def __init__(self, passes: List[int], positions: List[int], counts: List[int]) -> None:
        self.passes = passes  # complete passes over each source
        self.positions = positions  # items used in the current pass
        self.counts = counts  # items given since the mix last changed

    def copy(self) -> "_Place":
        return _Place(list(self.passes), list(self.positions), list(self.counts))


class WeightedBatchLoader:
    """Iterate over batches of (source_index, item) pairs mixed by weight."""

    def __init__(
        self,
        sources: Sequence[Sequence[Any]],
        weights: Sequence[Weight],
        batch_size: int,
        on_exhausted: str = "continue",
        selection: str = "balanced",
        shuffle: bool = False,
        seed: int = 0,
    ) -> None:
        """Prepare a loader that stands before its first batch.

        on_exhausted is "continue", "stop" or "repeat". selection is "balanced"
        or "random". Raise ValueError for any argument that breaks the rules.
        """
        if len(sources) != len(weights):
            raise ValueError("sources and weights must have the same length")
        if on_exhausted not in POLICIES:
            raise ValueError(f"on_exhausted must be one of {POLICIES}")
        if selection not in SELECTIONS:
            raise ValueError(f"selection must be one of {SELECTIONS}")
        if isinstance(seed, bool) or not isinstance(seed, int):
            raise ValueError("seed must be an integer")
        self._weights = _normalize_weights(weights)
        self._batch_size = _require_int(batch_size, "batch_size", 1)
        self._sources = list(sources)
        self._lengths = [len(source) for source in self._sources]
        if on_exhausted == "repeat" and 0 in self._lengths:
            raise ValueError("an empty source cannot repeat")
        self._on_exhausted = on_exhausted
        self._selection = selection
        self._shuffle = bool(shuffle)
        self._seed = seed
        size = len(self._sources)
        self._place = _Place([0] * size, [0] * size, [0] * size)
        # The shuffled order of the current pass, one per source.
        self._orders: Dict[int, List[int]] = {}

    def __iter__(self) -> Iterator[List[Tuple[int, Any]]]:
        """Return the loader itself, at its current place."""
        return self

    def __next__(self) -> List[Tuple[int, Any]]:
        """Return the next batch, or raise StopIteration when no item is left.

        The batch is built on a copy of the place, which is stored only after
        every read has succeeded.
        """
        place = self._place.copy()
        batch: List[Tuple[int, Any]] = []
        while len(batch) < self._batch_size:
            step = self._advance(place)
            if step is None:
                break
            source, index = step
            batch.append((source, self._sources[source][index]))
        if not batch:
            raise StopIteration
        self._place = place
        return batch

    def state_dict(self) -> Dict[str, Any]:
        """Return the current place as a new dict that json.dumps accepts."""
        place = self._place.copy()
        return {
            "version": STATE_VERSION,
            "setup": self._setup(),
            "passes": place.passes,
            "positions": place.positions,
            "counts": place.counts,
        }

    def load_state_dict(self, state: Dict[str, Any]) -> None:
        """Move to a saved place, so that the next batch follows it.

        The whole state is checked before anything changes, so the loader
        keeps its old place when this raises ValueError. The batch size may
        differ from that of the loader that saved the state.
        """
        if not isinstance(state, dict) or state.get("version") != STATE_VERSION:
            raise ValueError("unknown state version")
        if state.get("setup") != self._setup():
            raise ValueError("the state belongs to a loader with another setup")
        for name in ("passes", "positions", "counts"):
            column = state.get(name)
            if not isinstance(column, list) or len(column) != len(self._sources):
                raise ValueError(f"{name} must hold one number per source")
            for value in column:
                _require_int(value, name, 0)
        place = _Place(state["passes"], state["positions"], state["counts"])
        repeat = self._on_exhausted == "repeat"
        for i, length in enumerate(self._lengths):
            done, position = place.passes[i], place.positions[i]
            # With "repeat", a finished pass is stored as position 0.
            if position > length or (repeat and position == length):
                raise ValueError("a position lies outside its source")
            if done and not repeat:
                raise ValueError("this loader reads each source only once")
            if place.counts[i] > done * length + position:
                raise ValueError("a count is larger than the items given")
        self._place = place

    def _setup(self) -> Dict[str, Any]:
        """The settings that decide the item sequence. Batch size does not."""
        return {
            "lengths": list(self._lengths),
            "weights": list(self._weights),
            "on_exhausted": self._on_exhausted,
            "selection": self._selection,
            "shuffle": self._shuffle,
            "seed": self._seed,
        }

    def _advance(self, place: _Place) -> Optional[Tuple[int, int]]:
        """Move the place by one item and return (source, index), or None."""
        active = list(range(len(self._sources)))
        if self._on_exhausted == "continue":
            active = [i for i in active if place.positions[i] < self._lengths[i]]
            if not active:
                return None

        if self._selection == "balanced":
            source = _next_source(self._weights, place.counts, active)
        else:
            source = self._draw_source(place, active)

        position = place.positions[source]
        if position == self._lengths[source]:
            return None  # "stop": the chosen source has nothing left.
        index = self._item_index(source, place.passes[source], position)
        place.positions[source] += 1
        place.counts[source] += 1
        if place.positions[source] == self._lengths[source]:
            if self._on_exhausted == "repeat":
                place.passes[source] += 1
                place.positions[source] = 0
                self._orders.pop(source, None)  # the next pass has its own order
            elif self._on_exhausted == "continue":
                # The mix changes here, so the shares are counted afresh.
                place.counts = [0] * len(place.counts)
        return source, index

    def _draw_source(self, place: _Place, active: Sequence[int]) -> int:
        """Draw a source by weight from the seed and the slot number alone."""
        slot = sum(
            done * length + position
            for done, length, position in zip(place.passes, self._lengths, place.positions)
        )
        ticket = _digest("slot", self._seed, slot) % sum(self._weights[i] for i in active)
        for i in active:
            ticket -= self._weights[i]
            if ticket < 0:
                return i
        raise AssertionError("unreachable: the ticket is below the total weight")

    def _item_index(self, source: int, pass_number: int, position: int) -> int:
        """Translate a position in the current pass to an index in the source."""
        if not self._shuffle:
            return position
        if source not in self._orders:
            self._orders[source] = sorted(
                range(self._lengths[source]),
                key=lambda i: _digest("item", self._seed, source, pass_number, i),
            )
        return self._orders[source][position]
