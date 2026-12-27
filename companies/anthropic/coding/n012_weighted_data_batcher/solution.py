"""Weighted data batcher with resumable state.

DataBatcher            Parts 1 to 3 with exact shares (remainder counters)
StochasticDataBatcher  Part 3 with one random dataset name per slot
ShardedRegistry        follow-up: one GPU's share of every dataset
"""
from __future__ import annotations

import random
from bisect import bisect_right
from itertools import accumulate, islice
from typing import Any, Iterator, Protocol


class DataRegistry(Protocol):
    """The object that the interviewer supplies."""

    def get_iterator(self, name: str, offset: int = 0) -> Iterator[Any]:
        """Return the examples of one dataset, starting at index offset."""
        ...


class DatasetExhausted(Exception):
    """A dataset cannot supply the examples that a batch needs."""

    def __init__(self, name: str) -> None:
        super().__init__(f"dataset {name!r} has no examples left")
        self.name = name


def _is_int(value: object) -> bool:
    # bool is a subclass of int, and True must not pass as the number 1.
    return isinstance(value, int) and not isinstance(value, bool)


def _checked_weights(weights: object) -> dict[str, int]:
    """Validate the weights and return a copy with its names sorted."""
    if not isinstance(weights, dict) or not weights:
        raise ValueError("weights must be a non-empty dict")
    for name, weight in weights.items():
        if not isinstance(name, str):
            raise ValueError("dataset names must be strings")
        if not _is_int(weight) or weight <= 0:
            raise ValueError(f"weight of {name!r} must be a positive integer")
    return {name: weights[name] for name in sorted(weights)}


def _checked_counts(counts: object) -> dict[str, int]:
    """Validate a dict from dataset name to a non-negative integer."""
    if not isinstance(counts, dict):
        raise ValueError("counts must be a dict")
    for name, count in counts.items():
        if not isinstance(name, str) or not _is_int(count) or count < 0:
            raise ValueError("counts must map names to non-negative integers")
    return dict(counts)


class DataBatcher:
    """Return batches whose dataset shares follow the weights."""

    _KIND = "exact"

    def __init__(self, registry: DataRegistry, weights: dict[str, int],
                 batch_size: int, on_exhausted: str = "stop") -> None:
        if not _is_int(batch_size) or batch_size <= 0:
            raise ValueError("batch_size must be a positive integer")
        if on_exhausted not in ("stop", "wrap"):
            raise ValueError("on_exhausted must be 'stop' or 'wrap'")
        self._registry = registry
        self._batch_size = batch_size
        self._on_exhausted = on_exhausted
        self._weights = _checked_weights(weights)
        # Examples delivered in the current pass, and finished passes.
        self._positions = dict.fromkeys(self._weights, 0)
        self._epochs = dict.fromkeys(self._weights, 0)
        # Open iterators are only a cache. They are never part of the state.
        self._iterators: dict[str, Iterator[Any]] = {}
        self._reset_schedule()

    # ----- public interface -------------------------------------------------

    def next_batch(self) -> list[Any]:
        """Return the next batch_size examples."""
        saved_schedule = self._schedule_state()
        try:
            batch, positions, epochs = self._read(self._plan_batch())
        except BaseException:
            # All or nothing: a failed batch must not lose any example.
            self._load_schedule(saved_schedule)
            self._iterators.clear()
            raise
        self._positions, self._epochs = positions, epochs
        return batch

    def state_dict(self) -> dict[str, Any]:
        """Return a JSON-friendly snapshot that later calls do not change."""
        return {
            "kind": self._KIND,
            "batch_size": self._batch_size,
            "on_exhausted": self._on_exhausted,
            "weights": dict(self._weights),
            "positions": dict(self._positions),
            "epochs": dict(self._epochs),
            "schedule": self._schedule_state(),
        }

    def load_state_dict(self, state: dict[str, Any]) -> None:
        """Continue from a snapshot. A bad snapshot raises ValueError and changes nothing."""
        if not isinstance(state, dict):
            raise ValueError("state must be a dict")
        missing = self.state_dict().keys() - state.keys()
        if missing:
            raise ValueError(f"state lacks {sorted(missing)}")
        for key, expected in (("kind", self._KIND),
                              ("batch_size", self._batch_size),
                              ("on_exhausted", self._on_exhausted)):
            if type(state[key]) is not type(expected) or state[key] != expected:
                raise ValueError(f"state has a different {key}")
        weights = _checked_weights(state["weights"])
        positions = _checked_counts(state["positions"])
        epochs = _checked_counts(state["epochs"])
        if positions.keys() != epochs.keys() or not weights.keys() <= positions.keys():
            raise ValueError("state does not cover every dataset")

        old_weights = self._weights
        old_schedule = self._schedule_state()
        self._weights = weights
        try:
            self._reset_schedule()
            self._load_schedule(state["schedule"])
        except ValueError:
            self._weights = old_weights
            self._reset_schedule()
            self._load_schedule(old_schedule)
            raise
        self._positions, self._epochs = positions, epochs
        # Old iterators point at old places. The next read opens each dataset
        # once, at its saved offset.
        self._iterators.clear()

    def set_weights(self, weights: dict[str, int]) -> None:
        """Use new weights from the next batch on. Every dataset keeps its place."""
        self._weights = _checked_weights(weights)
        for name in self._weights:
            self._positions.setdefault(name, 0)
            self._epochs.setdefault(name, 0)
        self._reset_schedule()

    # ----- reading ----------------------------------------------------------

    def _read(self, names: list[str]) -> tuple[list[Any], dict[str, int], dict[str, int]]:
        """Read one example per name, and return the new positions uncommitted."""
        positions, epochs = dict(self._positions), dict(self._epochs)
        batch: list[Any] = []
        for name in names:
            while True:
                if name not in self._iterators:
                    self._iterators[name] = self._registry.get_iterator(
                        name, offset=positions[name])
                try:
                    batch.append(next(self._iterators[name]))
                except StopIteration:
                    # Position 0 with nothing to read means an empty dataset,
                    # and wrapping an empty dataset would loop forever.
                    if self._on_exhausted == "stop" or positions[name] == 0:
                        raise DatasetExhausted(name) from None
                    del self._iterators[name]
                    positions[name] = 0
                    epochs[name] += 1
                else:
                    positions[name] += 1
                    break
        return batch, positions, epochs

    # ----- schedule: the only part that the stochastic version replaces -----

    def _reset_schedule(self) -> None:
        total = sum(self._weights.values())
        # Dataset i is owed batch_size * w_i / total examples per batch.
        # Split that into a whole part and a remainder in units of 1/total.
        self._total = total
        self._base = {n: self._batch_size * w // total for n, w in self._weights.items()}
        self._remainder = {n: self._batch_size * w % total for n, w in self._weights.items()}
        self._leftover = self._batch_size - sum(self._base.values())
        self._credit = dict.fromkeys(self._weights, 0)

    def _plan_batch(self) -> list[str]:
        """Return one dataset name per slot and update the counters."""
        counts = dict(self._base)
        for name, extra in self._remainder.items():
            self._credit[name] += extra
        for _ in range(self._leftover):
            # The credits sum to total * (slots still to give), so at least one
            # credit is positive here. min() keeps the first name on a tie.
            name = min((n for n, c in self._credit.items() if c > 0),
                       key=self._batches_until_full_slot)
            self._credit[name] -= self._total
            counts[name] += 1
        return [name for name, count in counts.items() for _ in range(count)]

    def _batches_until_full_slot(self, name: str) -> int:
        """Ceiling of (total - credit) / remainder: the deadline for this slot."""
        return -((self._credit[name] - self._total) // self._remainder[name])

    def _schedule_state(self) -> Any:
        return dict(self._credit)

    def _load_schedule(self, saved: Any) -> None:
        if (not isinstance(saved, dict) or saved.keys() != self._weights.keys()
                or not all(_is_int(c) and abs(c) < self._total for c in saved.values())
                or any(c and not self._remainder[n] for n, c in saved.items())
                or sum(saved.values()) != 0):
            raise ValueError("state has invalid remainder counters")
        self._credit = {name: saved[name] for name in self._weights}


class StochasticDataBatcher(DataBatcher):
    """Return batches whose dataset names are drawn at random by weight."""

    _KIND = "stochastic"

    def __init__(self, registry: DataRegistry, weights: dict[str, int],
                 batch_size: int, seed: int, on_exhausted: str = "stop") -> None:
        if not _is_int(seed):
            raise ValueError("seed must be an integer")
        # A private generator: other users of the random module cannot disturb it.
        self._rng = random.Random(seed)
        super().__init__(registry, weights, batch_size, on_exhausted)

    def _reset_schedule(self) -> None:
        self._names = list(self._weights)
        self._prefix = list(accumulate(self._weights.values()))

    def _plan_batch(self) -> list[str]:
        # Name i owns the integers from prefix[i-1] up to, not including, prefix[i].
        total = self._prefix[-1]
        return [self._names[bisect_right(self._prefix, self._rng.randrange(total))]
                for _ in range(self._batch_size)]

    def _schedule_state(self) -> Any:
        version, words, _ = self._rng.getstate()
        return [version, list(words)]

    def _load_schedule(self, saved: Any) -> None:
        fresh = random.Random()
        try:
            version, words = saved
            fresh.setstate((version, tuple(words), None))
        except (TypeError, ValueError, OverflowError) as error:
            raise ValueError("state has an invalid random generator") from error
        self._rng = fresh


class ShardedRegistry:
    """Follow-up 3: a registry that shows one rank its share of every dataset."""

    def __init__(self, registry: DataRegistry, rank: int, world_size: int) -> None:
        if not _is_int(world_size) or world_size <= 0:
            raise ValueError("world_size must be a positive integer")
        if not _is_int(rank) or not 0 <= rank < world_size:
            raise ValueError("rank must be in [0, world_size)")
        self._registry = registry
        self._rank = rank
        self._world_size = world_size

    def get_iterator(self, name: str, offset: int = 0) -> Iterator[Any]:
        """Return this rank's examples of one dataset, starting at its own index offset."""
        if not _is_int(offset) or offset < 0:
            raise ValueError("offset must be a non-negative integer")
        # Local example k is global example rank + k * world_size.
        start = self._rank + offset * self._world_size
        return islice(self._registry.get_iterator(name, offset=start),
                      0, None, self._world_size)
