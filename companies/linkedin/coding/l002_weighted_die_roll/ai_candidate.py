"""Weighted sampling from discrete distributions.

Fixed inputs use prefix sums with binary search, repeated draws use the alias method,
and changing weights use a tree of sums. The module also covers streams, rejection
sampling and a few continuous distributions.
"""

from __future__ import annotations

import json
import math
import random
import sys
from bisect import bisect_right
from collections.abc import Hashable, Sequence
from itertools import accumulate
from numbers import Real

SUM_TOLERANCE = 1e-9
SAFE_TOTAL = 1e307


# ---------- validation ----------

def _finite(value: object, name: str) -> float:
    """Return value as a finite float, or raise ValueError."""
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"{name} must be a real number")
    try:
        result = float(value)
    except OverflowError as exc:
        raise ValueError(f"{name} is too large") from exc
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def _nonnegative(value: object, name: str) -> float:
    result = _finite(value, name)
    if result < 0:
        raise ValueError(f"{name} must not be negative")
    return result


def _nonnegative_list(values: Sequence[float], name: str) -> list[float]:
    result = [_nonnegative(v, name) for v in values]
    if not result:
        raise ValueError("the input must not be empty")
    return result


def _unit_draw(u: float) -> float:
    result = _finite(u, "u")
    if result < 0.0 or result >= 1.0:
        raise ValueError("u must satisfy 0 <= u < 1")
    return result


def _position(index: int, size: int, name: str = "index") -> int:
    if isinstance(index, bool) or not isinstance(index, int):
        raise ValueError(f"{name} must be an integer")
    if index < 0 or index >= size:
        raise ValueError(f"{name} is out of range")
    return index


def _checked_probabilities(probs: Sequence[float]) -> list[float]:
    """Validate probabilities that must sum to 1 within SUM_TOLERANCE."""
    values = _nonnegative_list(probs, "probability")
    try:
        total = math.fsum(values)
    except OverflowError as exc:
        raise ValueError("probabilities must sum to 1") from exc
    if abs(total - 1.0) > SUM_TOLERANCE:
        raise ValueError("probabilities must sum to 1")
    return values


def _checked_weights(weights: Sequence[float]) -> list[float]:
    """Validate weights with any positive sum, scaled down if the sum could overflow."""
    values = _nonnegative_list(weights, "weight")
    if not any(values):
        raise ValueError("at least one weight must be positive")
    if sum(values) > SAFE_TOTAL:
        values = [math.ldexp(v, -64) for v in values]
    return values


# ---------- fixed distributions ----------

class Sampler:
    """Sample a 0-based index from a list of probabilities in O(log N) per draw."""

    def __init__(self, probs: Sequence[float], rng: random.Random | None = None) -> None:
        """Validate the probabilities and precompute the cumulative distribution."""
        self._cdf = list(accumulate(_checked_probabilities(probs)))
        self._cdf[-1] = 1.0
        self._rng = rng if rng is not None else random.Random()

    def pick(self, u: float) -> int:
        """Return the index whose interval [left, right) contains u."""
        return bisect_right(self._cdf, _unit_draw(u))

    def sample(self) -> int:
        """Return a random index."""
        return self.pick(self._rng.random())


class WeightedDie:
    """An unfair die with faces numbered from 1 to N."""

    def __init__(self, probabilities: Sequence[float], rng: random.Random | None = None) -> None:
        """Validate the face probabilities and prepare the sampler."""
        self._sampler = Sampler(probabilities, rng)

    def pick(self, u: float) -> int:
        """Return the 1-based face for the uniform draw u."""
        return self._sampler.pick(u) + 1

    def roll(self) -> int:
        """Return a random 1-based face."""
        return self._sampler.sample() + 1


def faces_for_draws(text: str) -> str:
    """Read {"probabilities": [...], "draws": [...]} and return a JSON array of faces."""
    try:
        payload = json.loads(text)
    except RecursionError as exc:
        raise ValueError("the JSON text is nested too deeply") from exc
    if not isinstance(payload, dict):
        raise ValueError("expected a JSON object")
    probabilities = payload.get("probabilities")
    draws = payload.get("draws")
    if not isinstance(probabilities, list) or not isinstance(draws, list):
        raise ValueError("probabilities and draws must be arrays")
    die = WeightedDie(probabilities)
    return json.dumps([die.pick(u) for u in draws])


def probabilities_from_logits(logits: Sequence[float]) -> list[float]:
    """Return the softmax of the logits. Negative infinity marks a blocked category."""
    values = []
    for logit in logits:
        if isinstance(logit, float) and logit == -math.inf:
            values.append(logit)
        else:
            values.append(_finite(logit, "logit"))
    if not values:
        raise ValueError("the input must not be empty")
    largest = max(values)
    if largest == -math.inf:
        raise ValueError("at least one logit must be finite")
    exps = [math.exp(v - largest) for v in values]
    total = math.fsum(exps)
    return [e / total for e in exps]


class WeightSampler:
    """Sample a 0-based index in proportion to nonnegative weights."""

    def __init__(self, weights: Sequence[float], rng: random.Random | None = None) -> None:
        """Validate the weights and precompute the normalized cumulative weights."""
        running = list(accumulate(_checked_weights(weights)))
        total = running[-1]
        self._cdf = [r / total for r in running]
        self._rng = rng if rng is not None else random.Random()

    def pick(self, u: float) -> int:
        """Return the index whose interval [left, right) contains u."""
        return bisect_right(self._cdf, _unit_draw(u))

    def sample(self) -> int:
        """Return a random index."""
        return self.pick(self._rng.random())


class IntegerWeightSampler:
    """Sample a 0-based index in proportion to integer weights, using tickets."""

    def __init__(self, weights: Sequence[int], rng: random.Random | None = None) -> None:
        """Validate the weights and precompute the cumulative ticket counts."""
        for weight in weights:
            if isinstance(weight, bool) or not isinstance(weight, int) or weight < 0:
                raise ValueError("weights must be nonnegative integers")
        self._cumulative = list(accumulate(weights))
        if not self._cumulative or self._cumulative[-1] == 0:
            raise ValueError("at least one weight must be positive")
        self._total = self._cumulative[-1]
        self._rng = rng if rng is not None else random.Random()

    def pick(self, ticket: int) -> int:
        """Return the index that owns the given ticket."""
        return bisect_right(self._cumulative, _position(ticket, self._total, "ticket"))

    def sample(self) -> int:
        """Return the owner of a random ticket."""
        return self.pick(int(self._rng.random() * self._total))


def draw_counts(probs: Sequence[float], num_draws: int,
                rng: random.Random | None = None) -> list[int]:
    """Simulate num_draws draws and return the count of each index."""
    if isinstance(num_draws, bool) or not isinstance(num_draws, int) or num_draws < 0:
        raise ValueError("num_draws must be a nonnegative integer")
    sampler = Sampler(probs, rng)
    counts = [0] * len(probs)
    for _ in range(num_draws):
        counts[sampler.sample()] += 1
    return counts


class RepeatedDrawSampler:
    """Sample in O(1) per draw with Vose's alias method, after an O(N) setup."""

    def __init__(self, weights: Sequence[float], rng: random.Random | None = None) -> None:
        """Validate the weights and build the alias table over the positive entries."""
        values = _checked_weights(weights)
        self._n = len(values)
        self._rng = rng if rng is not None else random.Random()
        self._items = [i for i, v in enumerate(values) if v > 0]
        size = len(self._items)
        total = sum(values)
        scaled = [values[i] / total * size for i in self._items]
        self._threshold = [1.0] * size
        self._alias = list(range(size))
        under = [k for k in range(size) if scaled[k] < 1.0]
        over = [k for k in range(size) if scaled[k] >= 1.0]
        while under and over:
            lo = under.pop()
            hi = over.pop()
            self._threshold[lo] = scaled[lo]
            self._alias[lo] = hi
            scaled[hi] -= 1.0 - scaled[lo]
            if scaled[hi] < 1.0:
                under.append(hi)
            else:
                over.append(hi)

    def sample(self) -> int:
        """Return a random index."""
        slot = self._rng.randrange(len(self._items))
        if self._rng.random() < self._threshold[slot]:
            return self._items[slot]
        return self._items[self._alias[slot]]

    def probability_of(self, index: int) -> float:
        """Return the probability that the alias table assigns to index."""
        _position(index, self._n)
        shares = []
        for slot, threshold in enumerate(self._threshold):
            if self._items[slot] == index:
                shares.append(threshold)
            if self._items[self._alias[slot]] == index:
                shares.append(1.0 - threshold)
        return math.fsum(shares) / len(self._items)


# ---------- rejection sampling ----------

def expected_rejection_proposals(weights: Sequence[float]) -> float:
    """Return the mean number of uniform proposals per accepted draw."""
    values = _checked_weights(weights)
    return len(values) * (max(values) / sum(values))


def rejection_sample(weights: Sequence[float],
                     rng: random.Random | None = None) -> tuple[int, int]:
    """Return (index, proposals used) for one draw by rejection sampling."""
    values = _checked_weights(weights)
    generator = rng if rng is not None else random.Random()
    largest = max(values)
    used = 0
    while True:
        used += 1
        index = generator.randrange(len(values))
        if generator.random() < values[index] / largest:
            return index, used


# ---------- streaming and changing weights ----------

class StreamPicker:
    """Weighted reservoir sampling with a reservoir of one item."""

    def __init__(self, rng: random.Random | None = None) -> None:
        """Start with an empty stream."""
        self._rng = rng if rng is not None else random.Random()
        self._total = 0.0
        self._held: Hashable = None

    def add(self, item: Hashable, weight: float) -> None:
        """Process the next item of the stream."""
        value = _nonnegative(weight, "weight")
        if value == 0:
            return
        new_total = self._total + value
        if math.isinf(new_total):
            raise ValueError("the total weight is too large")
        if self._total == 0 or self._rng.random() * new_total < value:
            self._held = item
        self._total = new_total

    def current(self) -> Hashable:
        """Return the held item."""
        if self._total == 0:
            raise ValueError("no item with a positive weight has arrived")
        return self._held


class AdjustableSampler:
    """Sample from weights that may change, with O(log N) updates and draws."""

    def __init__(self, weights: Sequence[float], rng: random.Random | None = None) -> None:
        """Validate the weights and build a binary tree of sums."""
        values = _nonnegative_list(weights, "weight")
        self._n = len(values)
        self._rng = rng if rng is not None else random.Random()
        self._base = 1
        while self._base < self._n:
            self._base *= 2
        self._sums = [0.0] * (2 * self._base)
        self._sums[self._base:self._base + self._n] = values
        for node in range(self._base - 1, 0, -1):
            self._sums[node] = self._sums[2 * node] + self._sums[2 * node + 1]
        if math.isinf(self._sums[1]):
            raise ValueError("the total weight is too large")

    def set_weight(self, index: int, weight: float) -> None:
        """Replace the weight of one index."""
        leaf = self._base + _position(index, self._n)
        value = _nonnegative(weight, "weight")
        previous = self._sums[leaf]
        self._store(leaf, value)
        if math.isinf(self._sums[1]):
            self._store(leaf, previous)
            raise ValueError("the total weight is too large")

    def _store(self, leaf: int, value: float) -> None:
        self._sums[leaf] = value
        node = leaf // 2
        while node >= 1:
            self._sums[node] = self._sums[2 * node] + self._sums[2 * node + 1]
            node //= 2

    def pick(self, u: float) -> int:
        """Return the index whose interval [left, right) contains u."""
        remaining = _unit_draw(u) * self._sums[1]
        if self._sums[1] == 0:
            raise ValueError("at least one weight must be positive")
        node = 1
        while node < self._base:
            left = 2 * node
            right = left + 1
            if remaining <= self._sums[left] or self._sums[right] == 0:
                node = left
            else:
                remaining -= self._sums[left]
                node = right
        return node - self._base

    def sample(self) -> int:
        """Return a random index according to the current weights."""
        return self.pick(self._rng.random())


# ---------- continuous distributions ----------

def exponential_from_uniform(u: float, rate: float) -> float:
    """Return the inverse CDF of the exponential distribution at u."""
    lam = _finite(rate, "rate")
    if lam <= 0:
        raise ValueError("rate must be positive")
    return -math.log1p(-_unit_draw(u)) / lam


def _polar_to_xy(distance: float, angle: float) -> tuple[float, float]:
    return distance * math.cos(angle), distance * math.sin(angle)


def gaussian_pair(rng: random.Random | None = None) -> tuple[float, float]:
    """Return two independent standard normal draws with the Box-Muller method."""
    generator = rng if rng is not None else random.Random()
    distance = math.sqrt(2.0 * exponential_from_uniform(generator.random(), 1.0))
    return _polar_to_xy(distance, 2.0 * math.pi * generator.random())


def point_in_disk(radius: float, rng: random.Random | None = None) -> tuple[float, float]:
    """Return a point distributed uniformly over the area of a disk."""
    size = _nonnegative(radius, "radius")
    generator = rng if rng is not None else random.Random()
    distance = size * math.sqrt(generator.random())
    return _polar_to_xy(distance, 2.0 * math.pi * generator.random())


if __name__ == "__main__":
    print(faces_for_draws(sys.stdin.read()))
