"""e011: uniform random sample from a stream, with an empirical check."""

from __future__ import annotations

import heapq
import math
import random
import sys
from collections import Counter
from dataclasses import dataclass
from itertools import combinations, islice
from typing import Any, Callable, Hashable, Iterable, Optional, Sequence

Sampler = Callable[[Iterable[Any], int, random.Random], Sequence[Any]]


def _check_k(k: int) -> None:
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError("k must be an integer that is at least 1")


def _exponential(rng: random.Random) -> float:
    """Return a strictly positive draw from the exponential law with rate 1."""
    u = rng.random()
    while u == 0.0:  # random() lies in [0, 1), and log(0) is undefined.
        u = rng.random()
    return -math.log(u)


def sample_stream(
    stream: Iterable[Any], k: int, rng: Optional[random.Random] = None
) -> list[Any]:
    """Return a uniform random sample of min(k, n) of the n stream items.

    The order of the result is free. Raise ValueError for a bad k.
    """
    sampler = StreamSampler(k, rng)
    for item in stream:
        sampler.add(item)
    return sampler.sample()


class StreamSampler:
    """Hold a uniform random sample of the items added so far."""

    def __init__(self, k: int, rng: Optional[random.Random] = None) -> None:
        """Create an empty sampler for k items.

        Raise ValueError unless k is an integer that is at least 1.
        """
        _check_k(k)
        self._k = k
        self._rng = random.Random() if rng is None else rng
        self._kept: list[Any] = []
        self._seen = 0

    @property
    def seen(self) -> int:
        """Return how many items have been added."""
        return self._seen

    def add(self, item: Any) -> None:
        """Take the next item of the stream."""
        self._seen += 1
        if len(self._kept) < self._k:
            self._kept.append(item)
            return
        # The slot is uniform over all positions seen, this item included.
        slot = self._rng.randrange(self._seen)
        if slot < self._k:
            self._kept[slot] = item

    def sample(self) -> list[Any]:
        """Return a new list with min(k, seen) items, in any order.

        Every subset of that size of the items added so far is equally likely.
        """
        return list(self._kept)


@dataclass(frozen=True)
class UniformityReport:
    """The result of a simulation that checks a sampler.

    counts: how often each outcome occurred. An outcome that never occurred
        has the count 0.
    expected: the count that every outcome has on average if the sampler is
        uniform.
    largest_gap: the largest value of abs(count - expected) / expected.
    p_value: the approximate chance that a uniform sampler gives counts at
        least as uneven as these. It lies between 0 and 1.
    passed: True when p_value is at least alpha.
    """

    counts: dict[Hashable, int]
    expected: float
    largest_gap: float
    p_value: float
    passed: bool


def _chi_square_tail(statistic: float, degrees: int) -> float:
    """Return P(X >= statistic) for a chi-square X with whole degrees >= 1."""
    y = statistic / 2
    if y <= 0:
        return 1.0
    # The tail is a finite sum. Odd degrees start from erfc, even ones from 0.
    odd = degrees % 2
    total = math.erfc(math.sqrt(y)) if odd else 0.0
    for i in range(degrees // 2):
        power = i + odd / 2
        # Work in logs, so that large terms do not overflow.
        total += math.exp(power * math.log(y) - y - math.lgamma(power + 1))
    return min(1.0, total)


def check_uniformity(
    sampler: Sampler,
    n: int,
    k: int,
    trials: int,
    rng: Optional[random.Random] = None,
    alpha: float = 0.001,
    by: str = "item",
) -> UniformityReport:
    """Run sampler(stream, k, rng) many times and report how even the result is.

    Every trial passes a fresh one-pass iterator over the positions 0 to n - 1.
    With by="item", the outcomes are the positions, and a trial counts each
    position in its sample. With by="set", the outcomes are the sorted tuples
    of min(k, n) positions, and a trial counts one tuple.

    Raise ValueError for a bad argument, for too few trials, or for a sample
    that does not hold min(k, n) different positions of the stream. The trials
    are too few when k < n and an outcome is expected to occur fewer than 5
    times, or to be absent from fewer than 5 trials.
    """
    _check_k(k)
    for name, value in (("n", n), ("trials", trials)):
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise ValueError(f"{name} must be an integer that is at least 1")
    if isinstance(alpha, bool) or not isinstance(alpha, float) or not 0 < alpha < 1:
        raise ValueError("alpha must be a float between 0 and 1")
    if by not in ("item", "set"):
        raise ValueError('by must be "item" or "set"')
    rng = random.Random() if rng is None else rng

    size = min(k, n)
    # Each trial hits `hits` of the `cells` outcomes.
    cells, hits = (n, size) if by == "item" else (math.comb(n, size), 1)
    # Whole numbers keep the limit of 5 exact.
    if size < n and trials * min(hits, cells - hits) < 5 * cells:
        raise ValueError("too few trials for a reliable check")

    seen: Counter[Hashable] = Counter()
    for _ in range(trials):
        got = list(sampler(iter(range(n)), k, rng))
        # The type test stops True and 1.0 from passing as position 1.
        if (
            len(got) != size
            or any(type(p) is not int or not 0 <= p < n for p in got)
            or len(set(got)) != size
        ):
            raise ValueError("the sampler returned an invalid sample")
        if by == "item":
            seen.update(got)
        else:
            seen[tuple(sorted(got))] += 1

    outcomes = range(n) if by == "item" else combinations(range(n), size)
    counts = {outcome: seen[outcome] for outcome in outcomes}
    expected = trials * hits / cells
    largest_gap = max(abs(c - expected) for c in counts.values()) / expected
    if cells == hits:  # Every outcome is certain, so nothing can be uneven.
        p_value = 1.0
    else:
        pearson = sum((c - expected) ** 2 for c in counts.values()) / expected
        # The hits inside one trial exclude each other, which shrinks the
        # spread. This factor restores the usual law. It is 1 when hits is 1.
        statistic = pearson * (cells - 1) / (cells - hits)
        p_value = _chi_square_tail(statistic, cells - 1)
    return UniformityReport(counts, expected, largest_gap, p_value, p_value >= alpha)


def merge_samples(
    sample_a: Sequence[Any],
    seen_a: int,
    sample_b: Sequence[Any],
    seen_b: int,
    k: int,
    rng: Optional[random.Random] = None,
) -> list[Any]:
    """Return a uniform sample of min(k, seen_a + seen_b) items of both streams.

    Each input is a uniform sample of size min(k, seen) of its own stream.
    The inputs stay unchanged. Raise ValueError for a bad k, a bad count, or a
    sample whose size is not min(k, seen).
    """
    _check_k(k)
    for sample, seen in ((sample_a, seen_a), (sample_b, seen_b)):
        if isinstance(seen, bool) or not isinstance(seen, int) or seen < 0:
            raise ValueError("a count must be an integer that is at least 0")
        if len(sample) != min(k, seen):
            raise ValueError("a sample must hold min(k, seen) items")
    rng = random.Random() if rng is None else rng
    pool_a, pool_b = list(sample_a), list(sample_b)
    left_a, left_b = seen_a, seen_b
    merged: list[Any] = []
    for _ in range(min(k, seen_a + seen_b)):
        # Draw from the full streams: side A owns left_a of the remaining items.
        if rng.randrange(left_a + left_b) < left_a:
            pool, left_a = pool_a, left_a - 1
        else:
            pool, left_b = pool_b, left_b - 1
        # Any unused item of that side's sample is a fair stand-in.
        pick = rng.randrange(len(pool))
        pool[pick], pool[-1] = pool[-1], pool[pick]
        merged.append(pool.pop())
    return merged


def sample_stream_fewer_draws(
    stream: Iterable[Any], k: int, rng: Optional[random.Random] = None
) -> list[Any]:
    """Return the same kind of sample as sample_stream.

    On a long stream, the number of random numbers drawn must be far smaller
    than the number of items. Raise ValueError for a bad k.
    """
    _check_k(k)
    rng = random.Random() if rng is None else rng
    items = iter(stream)
    kept = list(islice(items, min(k, sys.maxsize)))  # islice rejects larger values
    if len(kept) < k:
        return kept
    end = object()
    # Picture a uniform key in (0, 1) per item, with the k smallest keys kept.
    # log_w is the log of the largest kept key, so an item enters with chance w.
    log_w = 0.0
    while True:
        log_w -= _exponential(rng) / k
        # Compute log(1 - w) without losing digits near w = 1 or near w = 0.
        if log_w > -math.log(2):
            log_reject = math.log(-math.expm1(log_w))
        else:
            log_reject = math.log1p(-math.exp(log_w))
        # The number of rejected items before the next entry is geometric.
        gap = min(_exponential(rng) / -log_reject, float(2**53))
        item = next(islice(items, min(int(gap), sys.maxsize), None), end)
        if item is end:
            return kept
        kept[rng.randrange(k)] = item


def sample_weighted_stream(
    stream: Iterable[tuple[Any, float]], k: int, rng: Optional[random.Random] = None
) -> list[Any]:
    """Return up to k items from a stream of (item, weight) pairs.

    The result follows the law of k draws without replacement, where each draw
    picks a remaining item with probability weight / total remaining weight.
    An item of weight 0 is never returned. The order of the result is free.
    Raise ValueError for a bad k, or for a weight that is negative, not finite,
    or not an int or a float.
    """
    _check_k(k)
    rng = random.Random() if rng is None else rng
    # Entries are (-key, order, item), so the root holds the largest key.
    # The order number breaks ties, so items are never compared.
    heap: list[tuple[float, int, Any]] = []
    for order, (item, weight) in enumerate(stream):
        if isinstance(weight, bool) or not isinstance(weight, (int, float)):
            raise ValueError("a weight must be an int or a float")
        if weight < 0 or (isinstance(weight, float) and not math.isfinite(weight)):
            raise ValueError("a weight must be finite and at least 0")
        if weight == 0:
            continue
        # This is log(exponential / weight). The log form avoids overflow.
        key = math.log(_exponential(rng)) - math.log(weight)
        entry = (-key, order, item)
        if len(heap) < k:
            heapq.heappush(heap, entry)
        elif key < -heap[0][0]:
            heapq.heapreplace(heap, entry)
    return [item for _, _, item in heap]
