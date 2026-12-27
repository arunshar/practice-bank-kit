"""g061: Random Pick with Weight (LC 528) and its variants.

Base: prefix sums plus a lower-bound binary search. Build O(n), pick O(log n).
Variants and follow-ups: zero-based target convention, alias method for O(1)
picks, Fenwick tree for weights that change, Efraimidis-Spirakis keys for
sampling without replacement, and weighted reservoir sampling for a stream.
"""

from __future__ import annotations

import bisect
import heapq
import itertools
import math
import random
from typing import Iterable, List, Optional, Sequence, Tuple


def _check_weights(w: Sequence[float]) -> None:
    """Reject an empty list or a nonpositive weight."""
    if not w:
        raise ValueError("weights must be non-empty")
    for x in w:
        if x <= 0:
            raise ValueError("weights must be positive")


class WeightedPicker:
    """Base problem and Variants A and C (one-based targets, >= search)."""

    def __init__(self, w: Sequence[int], rng: Optional[random.Random] = None) -> None:
        _check_weights(w)
        # prefix[i] = w[0] + ... + w[i]; strictly increasing since w[i] > 0.
        self.prefix: List[int] = list(itertools.accumulate(w))
        self.total: int = self.prefix[-1]
        self.rng = rng if rng is not None else random.Random()

    def locate(self, target: int) -> int:
        """Smallest i with prefix[i] >= target, for 1 <= target <= total."""
        if not 1 <= target <= self.total:
            raise ValueError("target out of range")
        # bisect_left finds the first position whose value is >= target.
        return bisect.bisect_left(self.prefix, target)

    def pick_index(self) -> int:
        """Return i with probability w[i] / total."""
        # Index i owns the targets prefix[i-1]+1 .. prefix[i], which is w[i] values.
        return self.locate(self.rng.randint(1, self.total))

    pickIndex = pick_index  # LeetCode-style alias


class ZeroBasedPicker:
    """Variant B: target drawn from [0, total), search for prefix[i] > target."""

    def __init__(self, w: Sequence[int], rng: Optional[random.Random] = None) -> None:
        _check_weights(w)
        self.prefix: List[int] = list(itertools.accumulate(w))
        self.total: int = self.prefix[-1]
        self.rng = rng if rng is not None else random.Random()

    def locate(self, target: int) -> int:
        """Smallest i with prefix[i] > target, for 0 <= target < total."""
        if not 0 <= target < self.total:
            raise ValueError("target out of range")
        # bisect_right finds the first position whose value is > target.
        return bisect.bisect_right(self.prefix, target)

    def pick_index(self) -> int:
        return self.locate(self.rng.randrange(self.total))


class FloatWeightedPicker:
    """Follow-up 3: real-valued weights with a uniform draw in [0, total)."""

    def __init__(self, w: Sequence[float], rng: Optional[random.Random] = None) -> None:
        _check_weights(w)
        self.prefix: List[float] = list(itertools.accumulate(float(x) for x in w))
        self.total: float = self.prefix[-1]
        self.rng = rng if rng is not None else random.Random()

    def locate(self, u: float) -> int:
        """Smallest i with prefix[i] > u, clamped so rounding never runs off the end."""
        i = bisect.bisect_right(self.prefix, u)
        return min(i, len(self.prefix) - 1)

    def pick_index(self) -> int:
        return self.locate(self.rng.random() * self.total)


class AliasPicker:
    """Follow-up 2: Vose alias method. Build O(n), pick O(1)."""

    def __init__(self, w: Sequence[int], rng: Optional[random.Random] = None) -> None:
        _check_weights(w)
        n = len(w)
        total = sum(w)
        self.n = n
        self.rng = rng if rng is not None else random.Random()
        # Scale so the average bucket height is exactly `total` (integer math, no float drift).
        scaled = [x * n for x in w]
        self.total = total
        self.prob: List[int] = [0] * n  # threshold out of `total`
        self.alias: List[int] = list(range(n))
        small = [i for i, s in enumerate(scaled) if s < total]
        large = [i for i, s in enumerate(scaled) if s >= total]
        while small and large:
            s = small.pop()
            g = large.pop()
            self.prob[s] = scaled[s]
            self.alias[s] = g
            scaled[g] -= total - scaled[s]
            (small if scaled[g] < total else large).append(g)
        for i in itertools.chain(small, large):
            self.prob[i] = total  # bucket is full, never use its alias

    def pick_index(self) -> int:
        i = self.rng.randrange(self.n)
        return i if self.rng.randrange(self.total) < self.prob[i] else self.alias[i]

    def probabilities(self) -> List[float]:
        """Exact pick probability per index, for testing the table."""
        out = [0.0] * self.n
        for i in range(self.n):
            keep = self.prob[i] / self.total
            out[i] += keep / self.n
            out[self.alias[i]] += (1 - keep) / self.n
        return out


class DynamicWeightedPicker:
    """Follow-up 1: Fenwick tree. Update O(log n), pick O(log n)."""

    def __init__(self, w: Sequence[int], rng: Optional[random.Random] = None) -> None:
        _check_weights(w)
        self.n = len(w)
        self.w: List[int] = list(w)
        self.tree: List[int] = [0] * (self.n + 1)
        for i, x in enumerate(w):  # O(n) build
            j = i + 1
            self.tree[j] += x
            k = j + (j & -j)
            if k <= self.n:
                self.tree[k] += self.tree[j]
        self.total = sum(w)
        self.rng = rng if rng is not None else random.Random()
        self._log = 1 << (self.n.bit_length())

    def update(self, i: int, new_weight: int) -> None:
        if new_weight <= 0:
            raise ValueError("weights must be positive")
        delta = new_weight - self.w[i]
        self.w[i] = new_weight
        self.total += delta
        j = i + 1
        while j <= self.n:
            self.tree[j] += delta
            j += j & -j

    def locate(self, target: int) -> int:
        """Smallest i with prefix sum >= target, by Fenwick binary lifting."""
        if not 1 <= target <= self.total:
            raise ValueError("target out of range")
        pos, rem, step = 0, target, self._log
        while step:
            nxt = pos + step
            if nxt <= self.n and self.tree[nxt] < rem:
                pos = nxt
                rem -= self.tree[nxt]
            step >>= 1
        return pos  # pos is the 1-based count of elements fully below target

    def pick_index(self) -> int:
        return self.locate(self.rng.randint(1, self.total))


def sample_without_replacement(
    w: Sequence[float], k: int, rng: Optional[random.Random] = None
) -> List[int]:
    """Follow-up 5: Efraimidis-Spirakis. Key u**(1/w); keep the k largest. O(n log k)."""
    _check_weights(w)
    if not 0 <= k <= len(w):
        raise ValueError("k out of range")
    rng = rng if rng is not None else random.Random()
    # log(u)/w is a monotone transform of u**(1/w) and avoids underflow.
    keyed = ((math.log(1.0 - rng.random()) / x, i) for i, x in enumerate(w))
    return [i for _, i in heapq.nlargest(k, keyed)]


def stream_weighted_sample(
    stream: Iterable[Tuple[int, float]], rng: Optional[random.Random] = None
) -> Optional[int]:
    """Follow-up 6: weighted reservoir of size 1. Keep item with prob w / running_total."""
    rng = rng if rng is not None else random.Random()
    chosen: Optional[int] = None
    running = 0.0
    for item, weight in stream:
        if weight <= 0:
            raise ValueError("weights must be positive")
        running += weight
        if rng.random() * running < weight:
            chosen = item
    return chosen


def solve_locate(payload: dict) -> List[int]:
    """Practice-page protocol: {"w": [...], "targets": [...]} -> index list."""
    picker = WeightedPicker(payload["w"])
    return [picker.locate(t) for t in payload["targets"]]
