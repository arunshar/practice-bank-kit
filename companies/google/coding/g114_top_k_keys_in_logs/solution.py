"""g114: the k most frequent keys of a list, a log, a stream or many shards.

The order of the result is free, and any key may win a tie for the last
place. If fewer than k distinct keys exist, all of them are returned.
"""

from __future__ import annotations

import hashlib
import heapq
import math
import os
import random
import tempfile
from collections import Counter
from collections.abc import Callable, Hashable, Iterable, Iterator, Mapping, Sequence
from itertools import groupby, islice
from typing import TypeVar

T = TypeVar("T", bound=Hashable)


def _check_positive(value: int, name: str) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be an integer of at least 1")


# ------------------------------------------- four builds on top of the counts


def top_k_sort(items: Iterable[T], k: int) -> list[T]:
    """Baseline: sort all distinct keys by count."""
    _check_positive(k, "k")
    counts = Counter(items)
    return sorted(counts, key=counts.__getitem__, reverse=True)[:k]


def _heap_select(pairs: Iterable[tuple[T, int]], k: int) -> list[tuple[int, T]]:
    """Return up to k (count, key) pairs with the highest counts, unordered."""
    # The weakest kept pair is on top. The serial number is unique, so the
    # heap never compares two keys.
    heap: list[tuple[int, int, T]] = []
    for serial, (key, count) in enumerate(pairs):
        if len(heap) < k:
            heapq.heappush(heap, (count, serial, key))
        elif count > heap[0][0]:
            heapq.heapreplace(heap, (count, serial, key))
    return [(count, key) for count, _, key in heap]


def top_k_heap(items: Iterable[T], k: int) -> list[T]:
    """Keep a min-heap of at most k keys."""
    _check_positive(k, "k")
    return [key for _, key in _heap_select(Counter(items).items(), k)]


def top_k_buckets(items: Iterable[T], k: int) -> list[T]:
    """Use the count as an array index and read from the highest count."""
    _check_positive(k, "k")
    counts = Counter(items)
    buckets: list[list[T]] = [[] for _ in range(max(counts.values(), default=0) + 1)]
    for key, count in counts.items():
        buckets[count].append(key)
    ordered = (key for bucket in reversed(buckets) for key in bucket)
    return list(islice(ordered, k))


def top_k_quickselect(
    items: Iterable[T], k: int, rng: random.Random | None = None
) -> list[T]:
    """Partition the (key, count) pairs until the first k are the best k."""
    _check_positive(k, "k")
    chooser = rng if rng is not None else random.Random()
    pairs = list(Counter(items).items())
    if k >= len(pairs):
        return [key for key, _ in pairs]

    low, high = 0, len(pairs) - 1
    rounds_left = 2 * len(pairs).bit_length()
    # Pairs left of low are in the answer. Pairs right of high are not.
    while low < high:
        if rounds_left == 0:
            # Too many bad pivots: sort what is left to cap the worst case.
            pairs[low : high + 1] = sorted(
                pairs[low : high + 1], key=lambda pair: pair[1], reverse=True
            )
            break
        rounds_left -= 1
        pivot = pairs[chooser.randint(low, high)][1]
        # Three blocks: above the pivot, equal to it, below it.
        above, scan, below = low, low, high
        while scan <= below:
            count = pairs[scan][1]
            if count > pivot:
                pairs[above], pairs[scan] = pairs[scan], pairs[above]
                above += 1
                scan += 1
            elif count < pivot:
                pairs[below], pairs[scan] = pairs[scan], pairs[below]
                below -= 1
            else:
                scan += 1
        # Now pairs[above : below + 1] all have the pivot count.
        if k <= above:
            high = above - 1
        elif k <= below + 1:
            break
        else:
            low = below + 1
    return [key for key, _ in pairs[:k]]


# ------------------------------------------------------------ logs and streams


def first_field(line: str) -> str | None:
    """Return the text before the first white space, or None if blank."""
    parts = line.split(None, 1)
    return parts[0] if parts else None


KeyOf = Callable[[str], "str | None"]


def _keys(lines: Iterable[str], key_of: KeyOf) -> Iterator[str]:
    for line in lines:
        key = key_of(line)
        if key is not None:
            yield key


def top_k_from_log(
    lines: Iterable[str], k: int, key_of: KeyOf = first_field
) -> list[str]:
    """Read the lines once and return the k most frequent keys.

    `key_of` returns the key of a line, or None to skip the line.
    """
    return top_k_heap(_keys(lines, key_of), k)


class _Leaders:
    """The k best keys when every new score of a key beats its old score."""

    def __init__(self, k: int) -> None:
        self._k = k
        self._scores: dict[Hashable, int] = {}
        self._heap: list[tuple[int, int, Hashable]] = []  # some entries are old
        self._serial = 0

    def offer(self, key: Hashable, score: int) -> None:
        if key not in self._scores and len(self._scores) == self._k:
            while self._scores.get(self._heap[0][2]) != self._heap[0][0]:
                heapq.heappop(self._heap)  # the key now has a higher score
            if score <= self._heap[0][0]:
                return
            del self._scores[heapq.heappop(self._heap)[2]]
        self._scores[key] = score
        self._serial += 1
        heapq.heappush(self._heap, (score, self._serial, key))
        if len(self._heap) > 2 * self._k:
            # Drop all old entries at once, so memory stays O(k).
            self._heap = [
                (s, i, name) for i, (name, s) in enumerate(self._scores.items())
            ]
            heapq.heapify(self._heap)

    def ranked(self) -> list[tuple[Hashable, int]]:
        return sorted(self._scores.items(), key=lambda pair: -pair[1])


class OnlineTopK:
    """Exact counts plus the current best k, ready after every event."""

    def __init__(self, k: int) -> None:
        _check_positive(k, "k")
        self._counts: Counter[Hashable] = Counter()
        self._leaders = _Leaders(k)

    def add(self, key: Hashable) -> None:
        self._counts[key] += 1
        self._leaders.offer(key, self._counts[key])

    def top_k(self) -> list[tuple[Hashable, int]]:
        """Return (key, count) pairs, highest count first."""
        return self._leaders.ranked()


# ------------------------------------------ the count map does not fit in memory


def _write_run(folder: str, name: int, pairs: Iterable[tuple[str, int]]) -> str:
    path = os.path.join(folder, f"run{name}")
    with open(path, "w", encoding="utf-8", newline="\n") as run:
        for key, count in pairs:
            run.write(f"{count} {key}\n")
    return path


def _read_run(path: str) -> Iterator[tuple[str, int]]:
    with open(path, encoding="utf-8", newline="\n") as run:
        for line in run:
            count, key = line[:-1].split(" ", 1)
            yield key, int(count)


def _merge_runs(paths: Sequence[str]) -> Iterator[tuple[str, int]]:
    """Merge runs sorted by key and add the counts of equal keys."""
    readers = [_read_run(path) for path in paths]
    try:
        merged = heapq.merge(*readers)
        for key, same in groupby(merged, key=lambda pair: pair[0]):
            yield key, sum(count for _, count in same)
    finally:
        for reader in readers:
            reader.close()


def top_k_external(
    lines: Iterable[str],
    k: int,
    max_keys: int,
    fan_in: int = 16,
    key_of: KeyOf = first_field,
) -> list[str]:
    """Exact answer with at most `max_keys` counters in memory at one time.

    A full map is written to disk as a run sorted by key. The runs are then
    merged, at most `fan_in` at a time, and equal keys meet in the merge.
    """
    _check_positive(k, "k")
    _check_positive(max_keys, "max_keys")
    _check_positive(fan_in, "fan_in")
    if fan_in < 2:
        raise ValueError("fan_in must be at least 2")
    with tempfile.TemporaryDirectory() as folder:
        runs: list[str] = []
        made = 0
        counts: dict[str, int] = {}
        for key in _keys(lines, key_of):
            if "\n" in key:
                raise ValueError("a key must not contain a line feed")
            if key not in counts and len(counts) == max_keys:
                runs.append(_write_run(folder, made, sorted(counts.items())))
                made += 1
                counts.clear()
            counts[key] = counts.get(key, 0) + 1
        if not runs:
            return [key for _, key in _heap_select(counts.items(), k)]
        runs.append(_write_run(folder, made, sorted(counts.items())))
        made += 1
        counts.clear()

        while len(runs) > fan_in:
            merged: list[str] = []
            for start in range(0, len(runs), fan_in):
                batch = runs[start : start + fan_in]
                merged.append(_write_run(folder, made, _merge_runs(batch)))
                made += 1
                for path in batch:
                    os.remove(path)
            runs = merged
        return [key for _, key in _heap_select(_merge_runs(runs), k)]


# ------------------------------------------------------------------ distributed


def _digest(key: str) -> int:
    """A 56-bit hash that is the same on every machine and in every run."""
    return int.from_bytes(hashlib.blake2b(key.encode(), digest_size=7).digest(), "big")


def top_k_sharded(machines: Sequence[Iterable[str]], k: int) -> list[tuple[str, int]]:
    """Return (key, count) pairs, best first, for keys spread over machines.

    Each machine counts locally and sends every partial count to the one
    owner of that key. Each owner reports its top k, and one merge finishes.
    """
    _check_positive(k, "k")
    if not machines:
        return []
    owners: list[Counter[str]] = [Counter() for _ in machines]
    for keys in machines:
        partial: Mapping[str, int] = Counter(keys)
        for key, count in partial.items():
            owners[_digest(key) % len(owners)][key] += count
    reports = [sorted(_heap_select(owner.items(), k), reverse=True) for owner in owners]
    best = heapq.merge(*reports, reverse=True)  # k-way merge of sorted reports
    return [(key, count) for count, key in islice(best, k)]


# ------------------------------------------------------------------ approximate

_PRIME = (1 << 61) - 1


class CountMinSketch:
    """Estimates that are never too low.

    For one key, the estimate exceeds the true count by more than
    error * (number of additions) with probability at most `failure`.
    """

    def __init__(self, error: float, failure: float, seed: int = 0) -> None:
        if not 0 < error < 1 or not 0 < failure < 1:
            raise ValueError("error and failure must lie strictly between 0 and 1")
        self.width = math.ceil(math.e / error)
        self.depth = math.ceil(-math.log(failure))
        rng = random.Random(seed)
        self._hashes = [
            (rng.randrange(1, _PRIME), rng.randrange(_PRIME)) for _ in range(self.depth)
        ]
        self._rows = [[0] * self.width for _ in range(self.depth)]

    def _cells(self, key: str) -> list[int]:
        x = _digest(key)
        return [(a * x + b) % _PRIME % self.width for a, b in self._hashes]

    def add(self, key: str, count: int = 1) -> None:
        _check_positive(count, "count")
        for row, cell in zip(self._rows, self._cells(key)):
            row[cell] += count

    def estimate(self, key: str) -> int:
        return min(row[cell] for row, cell in zip(self._rows, self._cells(key)))

    def merge(self, other: CountMinSketch) -> None:
        """Add the sketch of another machine. Both need equal settings."""
        if (self.width, self._hashes) != (other.width, other._hashes):
            raise ValueError("the sketches must share their size and seed")
        for mine, theirs in zip(self._rows, other._rows):
            mine[:] = [a + b for a, b in zip(mine, theirs)]


class ApproximateTopK:
    """Likely top k with fixed memory: a sketch plus k candidate keys."""

    def __init__(self, k: int, error: float, failure: float, seed: int = 0) -> None:
        _check_positive(k, "k")
        self._sketch = CountMinSketch(error, failure, seed)
        self._leaders = _Leaders(k)

    def add(self, key: str) -> None:
        self._sketch.add(key)
        self._leaders.offer(key, self._sketch.estimate(key))

    def top_k(self) -> list[tuple[Hashable, int]]:
        """Return (key, estimate) pairs, highest estimate first."""
        return self._leaders.ranked()
