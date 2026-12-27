"""c048: Uniform random symbol from a stream of unknown length."""

from __future__ import annotations

import random
from typing import Any, Iterable, Optional


def _require_positive_int(value: Any, name: str) -> None:
    # bool is a subclass of int, so it needs its own check.
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be an integer of at least 1")


class SymbolSampler:
    """Holds one arrival, chosen with equal chances from all arrivals so far."""

    def __init__(self, rng: Optional[random.Random] = None) -> None:
        """Start with no arrivals. Use rng for all randomness when it is given."""
        self._rng = rng if rng is not None else random.Random()
        self._seen = 0
        self._kept: Any = None

    @property
    def seen(self) -> int:
        """Return the number of arrivals so far."""
        return self._seen

    def add(self, symbol: Any) -> None:
        """Record the next arrival."""
        self._seen += 1
        # randrange(n) is 0 with chance exactly 1/n. The first arrival has
        # randrange(1) == 0, so it is kept without a special case.
        if self._rng.randrange(self._seen) == 0:
            self._kept = symbol

    def current(self) -> Any:
        """Return the chosen arrival. Raise ValueError when nothing has arrived."""
        # Test the counter, because None is a legal symbol.
        if self._seen == 0:
            raise ValueError("no symbol has arrived")
        return self._kept


def random_symbol(stream: Iterable[Any], rng: Optional[random.Random] = None) -> Any:
    """Return one arrival of stream, each with the same chance.

    Read the stream once. Raise ValueError when it is empty.
    """
    sampler = SymbolSampler(rng)
    for symbol in stream:
        sampler.add(symbol)
    return sampler.current()


class SymbolGroupSampler:
    """Holds group_size arrivals, with every group of that size equally likely."""

    def __init__(self, group_size: int, rng: Optional[random.Random] = None) -> None:
        """Start with no arrivals. Raise ValueError when group_size is not an int >= 1."""
        _require_positive_int(group_size, "group_size")
        self._group_size = group_size
        self._rng = rng if rng is not None else random.Random()
        self._seen = 0
        self._kept: list[Any] = []

    @property
    def seen(self) -> int:
        """Return the number of arrivals so far."""
        return self._seen

    def add(self, symbol: Any) -> None:
        """Record the next arrival."""
        self._seen += 1
        if len(self._kept) < self._group_size:
            self._kept.append(symbol)
            return
        # The slot is below group_size with chance group_size / seen. When it
        # is, it also names a uniformly random member to throw out.
        slot = self._rng.randrange(self._seen)
        if slot < self._group_size:
            self._kept[slot] = symbol

    def current(self) -> list[Any]:
        """Return a new list of the chosen arrivals, or of all arrivals when there are fewer."""
        return list(self._kept)


class WeightedSymbolSampler:
    """Holds one arrival, chosen with chance equal to its weight over the total weight."""

    def __init__(self, rng: Optional[random.Random] = None) -> None:
        """Start with no arrivals. Use rng for all randomness when it is given."""
        self._rng = rng if rng is not None else random.Random()
        self._total_weight = 0
        self._kept: Any = None

    @property
    def total_weight(self) -> int:
        """Return the sum of all weights so far."""
        return self._total_weight

    def add(self, symbol: Any, weight: int) -> None:
        """Record the next arrival. Raise ValueError when weight is not an int >= 1."""
        _require_positive_int(weight, "weight")  # Check before any change.
        self._total_weight += weight
        if self._rng.randrange(self._total_weight) < weight:
            self._kept = symbol

    def current(self) -> Any:
        """Return the chosen arrival. Raise ValueError when nothing has arrived."""
        if self._total_weight == 0:
            raise ValueError("no symbol has arrived")
        return self._kept


def merge_samplers(
    left: SymbolSampler,
    right: SymbolSampler,
    rng: Optional[random.Random] = None,
) -> SymbolSampler:
    """Return a new sampler that covers the arrivals of both inputs.

    Every arrival of either input has the same chance. The inputs stay unchanged.
    The new sampler uses rng for this call and for its later arrivals.
    """
    merged = SymbolSampler(rng)
    merged._seen = left.seen + right.seen
    if merged._seen > 0:
        # Pick a side in proportion to how many arrivals it has read.
        take_left = merged._rng.randrange(merged._seen) < left.seen
        merged._kept = left.current() if take_left else right.current()
    return merged
