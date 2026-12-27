"""m072: uniform random sample from a stream of unknown length."""

from __future__ import annotations

import heapq
import math
import random
import sys
from itertools import islice
from typing import Any, Iterable, Optional, Sequence


def _check_k(k: int) -> None:
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError("k must be an integer that is at least 1")


def _exponential(rng: random.Random) -> float:
    """Return a strictly positive draw from the exponential law with rate 1."""
    u = rng.random()
    while u == 0.0:  # random() lies in [0, 1), and log(0) is undefined.
        u = rng.random()
    return -math.log(u)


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
