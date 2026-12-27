"""s019: a batch loader that mixes sources by weight and can resume."""

from __future__ import annotations

import hashlib
import math
from fractions import Fraction
from typing import Any, Dict, Iterator, List, Optional, Sequence, Tuple, Union

Weight = Union[int, float, Fraction]

STATE_VERSION = 1


def _check_int(value: object, name: str, minimum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")
    return value


def _integer_weights(weights: Sequence[Weight]) -> List[int]:
    """Scale the weights to the smallest integers with the same ratios."""
    exact: List[Fraction] = []
    for weight in weights:
        if isinstance(weight, bool) or not isinstance(weight, (int, float, Fraction)):
            raise ValueError("a weight must be a number")
        if isinstance(weight, float) and not math.isfinite(weight):
            raise ValueError("a weight must be finite")
        # str() keeps the decimal that was typed, so 0.1 means 1/10.
        value = Fraction(str(weight)) if isinstance(weight, float) else Fraction(weight)
        if value <= 0:
            raise ValueError("a weight must be positive")
        exact.append(value)
    if not exact:
        raise ValueError("at least one source is needed")
    scale = math.lcm(*(value.denominator for value in exact))
    whole = [int(value * scale) for value in exact]
    divisor = math.gcd(*whole)
    return [value // divisor for value in whole]


def _pick_balanced(weights: Sequence[int], counts: Sequence[int], active: Sequence[int]) -> int:
    """Pick the source of the next item from the items given so far.

    Source i may take slot k only while counts[i] < k * w_i / W, so it never
    runs ahead. Among those sources, the one whose next item is due soonest
    goes first. The lower index wins a tie.
    """
    total = sum(weights[i] for i in active)
    slot = sum(counts[i] for i in active) + 1
    best = -1
    best_due = 0
    for i in active:
        if counts[i] * total >= slot * weights[i]:
            continue
        # Last slot that keeps source i at or above floor(k * w_i / W).
        due = -(-(counts[i] + 1) * total // weights[i])
        if best < 0 or due < best_due:
            best, best_due = i, due
    return best


def _hash_int(*parts: object) -> int:
    """A repeatable 256-bit number that does not depend on Python's version."""
    text = "/".join(str(part) for part in parts)
    return int.from_bytes(hashlib.sha256(text.encode("ascii")).digest(), "big")


def mix_counts(weights: Sequence[Weight], batch_size: int, num_batches: int) -> List[List[int]]:
    """Return, for each batch, how many items every source gives to it.

    The sources are treated as endless. After any number of batches, the total
    of each source is its exact share of all items, rounded down or up. Raise
    ValueError for bad weights, batch_size < 1 or num_batches < 0.
    """
    whole = _integer_weights(weights)
    _check_int(batch_size, "batch_size", 1)
    _check_int(num_batches, "num_batches", 0)
    active = range(len(whole))
    counts = [0] * len(whole)
    table: List[List[int]] = []
    for _ in range(num_batches):
        before = list(counts)
        for _ in range(batch_size):
            counts[_pick_balanced(whole, counts, active)] += 1
        table.append([after - old for after, old in zip(counts, before)])
    return table


class _Cursor:
    """Everything that changes while the loader runs."""

    def __init__(self, passes: List[int], positions: List[int], counts: List[int]) -> None:
        self.passes = passes  # complete passes over each source
        self.positions = positions  # items used in the current pass
        self.counts = counts  # items given since the set of sources last changed

    def copy(self) -> "_Cursor":
        return _Cursor(list(self.passes), list(self.positions), list(self.counts))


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
        or "random". Raise ValueError for any other value, for bad weights, for
        a number of weights that differs from the number of sources, for
        batch_size < 1, for a seed that is not an integer, and for an empty
        source with "repeat".
        """
        if len(sources) != len(weights):
            raise ValueError("sources and weights must have the same length")
        if on_exhausted not in ("continue", "stop", "repeat"):
            raise ValueError("on_exhausted must be continue, stop or repeat")
        if selection not in ("balanced", "random"):
            raise ValueError("selection must be balanced or random")
        if isinstance(seed, bool) or not isinstance(seed, int):
            raise ValueError("seed must be an integer")
        self._weights = _integer_weights(weights)
        self._batch_size = _check_int(batch_size, "batch_size", 1)
        self._sources = list(sources)
        self._lengths = [len(source) for source in self._sources]
        if on_exhausted == "repeat" and 0 in self._lengths:
            raise ValueError("an empty source cannot repeat")
        self._on_exhausted = on_exhausted
        self._selection = selection
        self._shuffle = bool(shuffle)
        self._seed = seed
        size = len(self._sources)
        self._cursor = _Cursor([0] * size, [0] * size, [0] * size)
        # One cached item order per source: (pass number, order).
        self._orders: Dict[int, Tuple[int, List[int]]] = {}

    def __iter__(self) -> Iterator[List[Tuple[int, Any]]]:
        """Return the loader itself, at its current place."""
        return self

    def __next__(self) -> List[Tuple[int, Any]]:
        """Return the next batch, or raise StopIteration when no item is left.

        Only the last batch may hold fewer than batch_size items. When reading
        an item fails, the loader stays before this batch.
        """
        # Work on a copy, so that a failed read leaves the place unchanged.
        cursor = self._cursor.copy()
        batch: List[Tuple[int, Any]] = []
        while len(batch) < self._batch_size:
            place = self._advance(cursor)
            if place is None:
                break
            source, index = place
            batch.append((source, self._sources[source][index]))
        if not batch:
            raise StopIteration
        self._cursor = cursor
        return batch

    def state_dict(self) -> Dict[str, Any]:
        """Return the current place as a new dict that json.dumps accepts."""
        cursor = self._cursor.copy()
        return {
            "version": STATE_VERSION,
            "setup": self._setup(),
            "passes": cursor.passes,
            "positions": cursor.positions,
            "counts": cursor.counts,
        }

    def load_state_dict(self, state: Dict[str, Any]) -> None:
        """Move to a saved place, so that the next batch follows it.

        Raise ValueError when the state is malformed or was saved by a loader
        with other lengths, weight ratios or options. The batch size may
        differ. After an error, the loader keeps its old place.
        """
        if not isinstance(state, dict) or state.get("version") != STATE_VERSION:
            raise ValueError("unknown state version")
        if state.get("setup") != self._setup():
            raise ValueError("the state belongs to a loader with another setup")
        columns: List[List[int]] = []
        for name in ("passes", "positions", "counts"):
            column = state.get(name)
            if not isinstance(column, list) or len(column) != len(self._sources):
                raise ValueError(f"{name} must hold one number per source")
            columns.append([_check_int(value, name, 0) for value in column])
        repeat = self._on_exhausted == "repeat"
        for done, position, count, length in zip(*columns, self._lengths):
            # With "repeat", a finished pass is stored as position 0.
            if position > length or (repeat and position == length):
                raise ValueError("a position lies outside its source")
            if done and not repeat:
                raise ValueError("this loader reads each source only once")
            if count > done * length + position:
                raise ValueError("a count is larger than the items given")
        self._cursor = _Cursor(*columns)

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

    def _advance(self, cursor: _Cursor) -> Optional[Tuple[int, int]]:
        """Move the cursor by one item and return (source, index), or None."""
        everyone = range(len(self._sources))
        if self._on_exhausted == "continue":
            active = [i for i in everyone if cursor.positions[i] < self._lengths[i]]
            if not active:
                return None
        else:
            active = list(everyone)

        if self._selection == "balanced":
            source = _pick_balanced(self._weights, cursor.counts, active)
        else:
            source = self._pick_random(cursor, active)

        position = cursor.positions[source]
        if position == self._lengths[source]:
            return None  # "stop": it is the turn of a source with no items left.
        index = self._item_index(source, cursor.passes[source], position)
        cursor.positions[source] += 1
        cursor.counts[source] += 1
        if cursor.positions[source] == self._lengths[source]:
            if self._on_exhausted == "repeat":
                cursor.passes[source] += 1
                cursor.positions[source] = 0
            elif self._on_exhausted == "continue":
                # The mix changes here, so the shares are counted afresh.
                cursor.counts = [0] * len(cursor.counts)
        return source, index

    def _pick_random(self, cursor: _Cursor, active: Sequence[int]) -> int:
        """Draw a source by weight from the seed and the slot number alone."""
        slot = sum(
            done * length + position
            for done, length, position in zip(cursor.passes, self._lengths, cursor.positions)
        )
        ticket = _hash_int("slot", self._seed, slot) % sum(self._weights[i] for i in active)
        for i in active:
            ticket -= self._weights[i]
            if ticket < 0:
                return i
        raise AssertionError("unreachable: the ticket is below the total weight")

    def _item_index(self, source: int, pass_number: int, position: int) -> int:
        if not self._shuffle:
            return position
        cached = self._orders.get(source)
        if cached is None or cached[0] != pass_number:
            order = sorted(
                range(self._lengths[source]),
                key=lambda i: _hash_int("item", self._seed, source, pass_number, i),
            )
            cached = (pass_number, order)
            self._orders[source] = cached
        return cached[1][position]
