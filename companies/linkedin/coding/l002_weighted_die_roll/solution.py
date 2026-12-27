"""Weighted sampling from a discrete distribution, with its variants and follow-ups."""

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


# ---------- shared private helpers ----------

def _as_float(value: object, what: str) -> float:
    """Convert a real number to a finite float, or raise ValueError."""
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"{what} must be a real number")
    try:
        number = float(value)
    except OverflowError as exc:  # an int too large for a float
        raise ValueError(f"{what} is too large") from exc
    if not math.isfinite(number):
        raise ValueError(f"{what} must be finite")
    return number


def _as_weight(value: object) -> float:
    number = _as_float(value, "a weight")
    if number < 0:
        raise ValueError("a weight must be nonnegative")
    return number


def _as_weights(values: Sequence[float]) -> list[float]:
    """Validate a whole list. At least one weight must be positive."""
    weights = [_as_weight(v) for v in values]
    if not weights:
        raise ValueError("at least one category is required")
    if max(weights) == 0:
        raise ValueError("at least one weight must be positive")
    if sum(weights) > 1e307:
        # The sum overflows or comes close to it. A power of two rescales the weights
        # without rounding them (apart from values that become subnormal).
        weights = [math.ldexp(w, -64) for w in weights]
    return weights


def _as_distribution(probs: Sequence[float]) -> list[float]:
    """Validate a list whose sum must be 1 within SUM_TOLERANCE."""
    weights = [_as_weight(p) for p in probs]
    if not weights:
        raise ValueError("at least one category is required")
    try:
        total = math.fsum(weights)
    except OverflowError as exc:
        raise ValueError("the probabilities must sum to 1") from exc
    if abs(total - 1.0) > SUM_TOLERANCE:
        raise ValueError("the probabilities must sum to 1")
    return weights


def _upper_bounds(weights: list[float]) -> list[float]:
    """Prefix sums divided by the last one, so the final entry is exactly 1.0."""
    running = list(accumulate(weights))
    total = running[-1]
    return [r / total for r in running]


def _as_unit(u: float) -> float:
    number = _as_float(u, "the draw")
    if not 0.0 <= number < 1.0:
        raise ValueError("the draw must be in [0, 1)")
    return number


def _as_index(index: int, size: int) -> int:
    if isinstance(index, bool) or not isinstance(index, int):
        raise ValueError("the index must be an integer")
    if not 0 <= index < size:
        raise ValueError("the index is out of range")
    return index


# ---------- base problem ----------

class Sampler:
    """Draw a 0-based category index from a fixed probability list."""

    def __init__(self, probs: Sequence[float], rng: random.Random | None = None) -> None:
        """Store the distribution.

        Raise ValueError for an empty list, for an entry that is negative, not finite or
        not a number, and for a sum that differs from 1 by more than SUM_TOLERANCE.
        """
        self._bounds = _upper_bounds(_as_distribution(probs))
        self._rng = rng if rng is not None else random.Random()

    def pick(self, u: float) -> int:
        """Return the index whose interval, closed on the left and open on the right, holds u.

        The intervals tile [0, 1) in index order, and each length is that entry's
        probability. Raise ValueError unless 0 <= u < 1.
        """
        # The first bound strictly greater than u. Equal bounds are skipped, so an
        # entry with probability zero is never returned.
        return bisect_right(self._bounds, _as_unit(u))

    def sample(self) -> int:
        """Return one random index, where index i has probability probs[i]."""
        return self.pick(self._rng.random())


class WeightedDie:
    """Roll an unfair die whose faces are numbered from 1."""

    def __init__(self, probabilities: Sequence[float], rng: random.Random | None = None) -> None:
        """Store the die. Raise ValueError for the same inputs that Sampler rejects."""
        self._sampler = Sampler(probabilities, rng)

    def pick(self, u: float) -> int:
        """Return the 1-based face for a given draw u. Raise ValueError unless 0 <= u < 1."""
        return self._sampler.pick(u) + 1

    def roll(self) -> int:
        """Return one random face, where face i + 1 has probability probabilities[i]."""
        return self._sampler.sample() + 1


def faces_for_draws(text: str) -> str:
    """Return a JSON array with the 1-based face for each given draw.

    The text is a JSON object with the keys "probabilities" and "draws".
    Raise ValueError when the text or the values are invalid.
    """
    try:
        data = json.loads(text)  # JSONDecodeError is a ValueError
    except RecursionError as exc:  # thousands of nested brackets
        raise ValueError("the text is nested too deeply") from exc
    if not isinstance(data, dict):
        raise ValueError("the text must be a JSON object")
    probabilities, draws = data.get("probabilities"), data.get("draws")
    if not isinstance(probabilities, list) or not isinstance(draws, list):
        raise ValueError("probabilities and draws must both be arrays")
    die = WeightedDie(probabilities)
    return json.dumps([die.pick(u) for u in draws])


# ---------- variants of the input ----------

def probabilities_from_logits(logits: Sequence[float]) -> list[float]:
    """Return the softmax of the logits as a list of probabilities.

    An entry of negative infinity gets probability 0. Raise ValueError for an empty list,
    for NaN or positive infinity, and when every entry is negative infinity.
    """
    values = [v if isinstance(v, float) and v == -math.inf else _as_float(v, "a logit")
              for v in logits]
    if not values:
        raise ValueError("at least one logit is required")
    top = max(values)
    if top == -math.inf:
        raise ValueError("at least one logit must be finite")
    # After the shift the largest exponent is 0, so exp cannot overflow.
    scaled = [math.exp(v - top) for v in values]
    total = math.fsum(scaled)
    return [s / total for s in scaled]


class WeightSampler:
    """Draw a 0-based index in proportion to nonnegative weights with any positive sum."""

    def __init__(self, weights: Sequence[float], rng: random.Random | None = None) -> None:
        """Store the weights.

        Raise ValueError for an empty list, for an entry that is negative, not finite or
        not a number, and when no weight is positive.
        """
        self._bounds = _upper_bounds(_as_weights(weights))
        self._rng = rng if rng is not None else random.Random()

    def pick(self, u: float) -> int:
        """Return the index whose interval, closed on the left and open on the right, holds u.

        The intervals tile [0, 1) in index order, with length weight / sum of weights.
        Raise ValueError unless 0 <= u < 1.
        """
        return bisect_right(self._bounds, _as_unit(u))

    def sample(self) -> int:
        """Return one random index with probability weight / sum of weights."""
        return self.pick(self._rng.random())


class IntegerWeightSampler:
    """Draw a 0-based index in exact proportion to nonnegative integer weights."""

    def __init__(self, weights: Sequence[int], rng: random.Random | None = None) -> None:
        """Store the weights.

        Raise ValueError for an empty list, for an entry that is negative or not an
        integer, and when no weight is positive.
        """
        for w in weights:
            if isinstance(w, bool) or not isinstance(w, int) or w < 0:
                raise ValueError("each weight must be a nonnegative integer")
        self._running = list(accumulate(weights))
        if not self._running or self._running[-1] == 0:
            raise ValueError("at least one weight must be positive")
        self._rng = rng if rng is not None else random.Random()

    def pick(self, ticket: int) -> int:
        """Return the owner of a ticket, where index i owns weights[i] consecutive tickets.

        Tickets start at 0 and are handed out in index order. Raise ValueError unless
        ticket is an integer with 0 <= ticket < sum of weights.
        """
        return bisect_right(self._running, _as_index(ticket, self._running[-1]))

    def sample(self) -> int:
        """Return one random index with probability exactly weight / sum of weights."""
        return self.pick(self._rng.randrange(self._running[-1]))


def draw_counts(probs: Sequence[float], num_draws: int,
                rng: random.Random | None = None) -> list[int]:
    """Return how often each index came up in num_draws independent draws.

    Raise ValueError when num_draws is not a nonnegative integer or probs is invalid.
    """
    if isinstance(num_draws, bool) or not isinstance(num_draws, int) or num_draws < 0:
        raise ValueError("num_draws must be a nonnegative integer")
    sampler = Sampler(probs, rng)
    counts = [0] * len(probs)
    for _ in range(num_draws):
        counts[sampler.sample()] += 1
    return counts


# ---------- follow-ups ----------

class RepeatedDrawSampler:
    """Draw 0-based indices from fixed weights when draws far outnumber setups."""

    def __init__(self, weights: Sequence[float], rng: random.Random | None = None) -> None:
        """Store the weights. Raise ValueError for the inputs that WeightSampler rejects."""
        values = _as_weights(weights)
        self._size = len(values)
        self._rng = rng if rng is not None else random.Random()
        # Vose's alias method over the positive entries only. Zero entries get no
        # column, so rounding cannot make them reachable.
        self._labels = [i for i, w in enumerate(values) if w > 0]
        columns = len(self._labels)
        total = sum(values)
        height = [values[i] / total * columns for i in self._labels]
        self._keep = [1.0] * columns
        self._other = list(range(columns))
        small = [c for c, h in enumerate(height) if h < 1.0]
        large = [c for c, h in enumerate(height) if h >= 1.0]
        while small and large:
            low, high = small.pop(), large.pop()
            self._keep[low] = height[low]
            self._other[low] = high  # high fills the rest of the column of low
            height[high] -= 1.0 - height[low]
            (small if height[high] < 1.0 else large).append(high)
        # Whatever is left has height 1 up to rounding, so keep = 1.0 is right for it.

    def sample(self) -> int:
        """Return one random index with probability weight / sum of weights."""
        column = self._rng.randrange(len(self._labels))
        if self._rng.random() >= self._keep[column]:
            column = self._other[column]
        return self._labels[column]

    def probability_of(self, index: int) -> float:
        """Return the probability with which sample returns index, computed from stored state.

        Raise ValueError when index is not an integer from 0 to N - 1.
        """
        _as_index(index, self._size)
        parts = []
        for column, keep in enumerate(self._keep):
            if self._labels[column] == index:
                parts.append(keep)
            if self._labels[self._other[column]] == index:
                parts.append(1.0 - keep)
        return math.fsum(parts) / len(self._keep)


def expected_rejection_proposals(weights: Sequence[float]) -> float:
    """Return the mean number of proposals per accepted draw for rejection sampling.

    The proposal is a uniform index. The acceptance chance is weight / largest weight.
    Raise ValueError for the inputs that WeightSampler rejects.
    """
    values = _as_weights(weights)
    return len(values) * (max(values) / sum(values))


def rejection_sample(weights: Sequence[float],
                     rng: random.Random | None = None) -> tuple[int, int]:
    """Return (index, number of proposals used) for one draw by rejection sampling.

    Raise ValueError for the inputs that WeightSampler rejects.
    """
    values = _as_weights(weights)
    source = rng if rng is not None else random.Random()
    top = max(values)
    proposals = 0
    while True:
        proposals += 1
        index = source.randrange(len(values))
        # The ratio is at most 1 and random() < 1. A zero weight is never accepted.
        if source.random() < values[index] / top:
            return index, proposals


class StreamPicker:
    """Hold one item from a stream, chosen in proportion to weight among all items so far."""

    def __init__(self, rng: random.Random | None = None) -> None:
        """Start with an empty stream."""
        self._rng = rng if rng is not None else random.Random()
        self._total = 0.0
        self._item: Hashable = None

    def add(self, item: Hashable, weight: float) -> None:
        """Take the next item of the stream.

        Raise ValueError, and leave the state unchanged, for a weight that is negative,
        not finite or not a number, or that makes the total overflow.
        """
        w = _as_weight(weight)
        if w == 0:
            return
        total = self._total + w
        if math.isinf(total):
            raise ValueError("the total weight is too large")
        # The first positive item is taken without a draw.
        if self._total == 0 or self._rng.random() * total < w:
            self._item = item
        self._total = total

    def current(self) -> Hashable:
        """Return the held item. Raise ValueError when no item had a positive weight."""
        if self._total == 0:
            raise ValueError("no item with a positive weight has arrived")
        return self._item


class AdjustableSampler:
    """Draw 0-based indices from weights that can change between draws."""

    def __init__(self, weights: Sequence[float], rng: random.Random | None = None) -> None:
        """Store the weights. All of them may be zero.

        Raise ValueError for an empty list, for an entry that is negative, not finite or
        not a number, and when the sum overflows.
        """
        values = [_as_weight(w) for w in weights]
        if not values:
            raise ValueError("at least one category is required")
        self._size = len(values)
        self._rng = rng if rng is not None else random.Random()
        # A complete binary tree of sums. Node k has children 2k and 2k + 1, and the
        # leaves start at _leaves in index order.
        self._leaves = 1
        while self._leaves < self._size:
            self._leaves *= 2
        self._tree = [0.0] * self._leaves + values + [0.0] * (self._leaves - self._size)
        for node in range(self._leaves - 1, 0, -1):
            self._tree[node] = self._tree[2 * node] + self._tree[2 * node + 1]
        if math.isinf(self._tree[1]):
            raise ValueError("the total weight is too large")

    def set_weight(self, index: int, weight: float) -> None:
        """Replace one weight.

        Raise ValueError, and leave the state unchanged, for an index that is not an
        integer from 0 to N - 1, for an invalid weight, and when the sum overflows.
        """
        node = _as_index(index, self._size) + self._leaves
        value = _as_weight(weight)
        old = self._tree[node]
        self._write(node, value)
        if math.isinf(self._tree[1]):
            self._write(node, old)
            raise ValueError("the total weight is too large")

    def _write(self, node: int, value: float) -> None:
        # Each parent is recomputed from its children, so no rounding error builds up
        # over many updates, as it would with "add the difference".
        self._tree[node] = value
        while node > 1:
            node //= 2
            self._tree[node] = self._tree[2 * node] + self._tree[2 * node + 1]

    def pick(self, u: float) -> int:
        """Return the index whose interval, closed on the left and open on the right, holds u.

        The intervals tile [0, 1) in index order, with length weight / sum of the current
        weights. Raise ValueError unless 0 <= u < 1, and when every weight is zero.
        """
        target = _as_unit(u) * self._tree[1]
        if self._tree[1] == 0:
            raise ValueError("at least one weight must be positive")
        node = 1
        while node < self._leaves:
            left, right = self._tree[2 * node], self._tree[2 * node + 1]
            # The test on right keeps rounding from leading into a zero subtree.
            if target < left or right == 0:
                node = 2 * node
            else:
                target -= left
                node = 2 * node + 1
        return node - self._leaves

    def sample(self) -> int:
        """Return one random index in proportion to the current weights.

        Raise ValueError when every weight is zero.
        """
        return self.pick(self._rng.random())


# ---------- continuous draws ----------

def exponential_from_uniform(u: float, rate: float) -> float:
    """Return the x with P(X <= x) = u for an exponential variable X with the given rate.

    Raise ValueError unless 0 <= u < 1 and rate is finite and positive.
    """
    lam = _as_float(rate, "the rate")
    if lam <= 0:
        raise ValueError("the rate must be positive")
    return -math.log1p(-_as_unit(u)) / lam


def gaussian_pair(rng: random.Random | None = None) -> tuple[float, float]:
    """Return two independent standard normal draws, each with mean 0 and variance 1."""
    source = rng if rng is not None else random.Random()
    # Box-Muller: half the squared distance is exponential with rate 1.
    distance = math.sqrt(2.0 * exponential_from_uniform(source.random(), 1.0))
    angle = 2.0 * math.pi * source.random()
    return distance * math.cos(angle), distance * math.sin(angle)


def point_in_disk(radius: float, rng: random.Random | None = None) -> tuple[float, float]:
    """Return a point (x, y) uniform over the area of a disk centered at the origin.

    A radius of 0 gives the origin. Raise ValueError for a negative or non-finite radius.
    """
    size = _as_float(radius, "the radius")
    if size < 0:
        raise ValueError("the radius must be nonnegative")
    source = rng if rng is not None else random.Random()
    # P(distance <= r) = (r / R)^2, so the inverse CDF is R * sqrt(u).
    distance = size * math.sqrt(source.random())
    angle = 2.0 * math.pi * source.random()
    return distance * math.cos(angle), distance * math.sin(angle)


if __name__ == "__main__":
    print(faces_for_draws(sys.stdin.read()))
