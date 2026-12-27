"""p046: the most frequent values of a list, a file, a stream or several servers.

Ranking rule for all variants: higher count first, then smaller value first.
"""

from __future__ import annotations

import hashlib
import heapq
import math
import os
import random
import re
import tempfile
from collections import Counter, deque
from typing import Iterable, Mapping, Sequence, TypeVar

T = TypeVar("T", int, str)


# --------------------------------------------------------------------------
# Shared private helpers
# --------------------------------------------------------------------------

def _require_positive_int(value: int, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be an integer of at least 1")


def _best_first(counts: Iterable[tuple[T, int]], k: int) -> list[tuple[T, int]]:
    """The k best (value, count) pairs in ranking order, with a heap of size k."""
    return heapq.nsmallest(k, counts, key=lambda item: (-item[1], item[0]))


def _count_and_check(nums: Sequence[int], k: int) -> Counter[int]:
    _require_positive_int(k, "k")
    counts = Counter(nums)
    if k > len(counts):
        raise ValueError("k is larger than the number of distinct values")
    return counts


# --------------------------------------------------------------------------
# Base problem
# --------------------------------------------------------------------------

def top_k_frequent(nums: Sequence[int], k: int) -> list[int]:
    """Return the k values that appear most often in nums, in any order.

    If two values tie for the last place, the smaller value is returned.
    Raise ValueError unless 1 <= k <= number of distinct values.
    """
    counts = _count_and_check(nums, k)

    # buckets[c] holds every value that appears exactly c times. No count can
    # exceed len(nums), so len(nums) + 1 buckets are enough.
    buckets: list[list[int]] = [[] for _ in range(len(nums) + 1)]
    for value, count in counts.items():
        buckets[count].append(value)

    result: list[int] = []
    for bucket in reversed(buckets):
        missing = k - len(result)
        if len(bucket) > missing:
            # This only happens when the uniqueness promise is broken.
            bucket = heapq.nsmallest(missing, bucket)
        result.extend(bucket)
        if len(result) == k:
            break
    return result


def top_k_frequent_alternative(nums: Sequence[int], k: int) -> list[int]:
    """Return the same set of values as top_k_frequent, in any order.

    Raise ValueError unless 1 <= k <= number of distinct values.
    """
    counts = _count_and_check(nums, k)

    # Min-heap of the k best values so far, with the weakest one on top.
    # Negating the value makes the larger value the weaker one in a tie.
    heap: list[tuple[int, int]] = []
    for value, count in counts.items():
        entry = (count, -value)
        if len(heap) < k:
            heapq.heappush(heap, entry)
        elif entry > heap[0]:
            heapq.heapreplace(heap, entry)
    return [-negated for _, negated in heap]


# --------------------------------------------------------------------------
# Variant 1: log lines
# --------------------------------------------------------------------------

def top_n_log_lines(lines: Iterable[str], n: int) -> list[tuple[str, int]]:
    """Return the n most frequent lines as (line, count) pairs, best first.

    Equal counts are ordered by the text of the line. One line ending is
    removed from each line, and lines with only white space are skipped.
    Return all distinct lines if there are fewer than n.
    Raise ValueError if n is not an integer of at least 1.
    """
    _require_positive_int(n, "n")
    counts: Counter[str] = Counter()
    for raw in lines:
        if raw.endswith("\r\n"):
            line = raw[:-2]
        elif raw.endswith("\n"):
            line = raw[:-1]
        else:
            line = raw
        if line.strip():
            counts[line] += 1
    return _best_first(counts.items(), n)


# --------------------------------------------------------------------------
# Follow-up 1: a file that does not fit in memory
# --------------------------------------------------------------------------

_INTEGER = re.compile(r"[+-]?[0-9]+")  # ASCII digits only
_FAN_OUT = 16  # one hexadecimal digit of the digest per level


def _parse_line(line: str) -> int | None:
    text = line.strip()
    if not text:
        return None
    if not _INTEGER.fullmatch(text):
        raise ValueError(f"not an integer: {text!r}")
    return int(text)


def _count_file(path: str | os.PathLike[str], limit: int) -> dict[int, int] | None:
    """Count the values of a file, or return None once more than limit differ."""
    counts: dict[int, int] = {}
    with open(path, encoding="utf-8") as source:
        for line in source:
            value = _parse_line(line)
            if value is None:
                continue
            if value not in counts and len(counts) == limit:
                return None
            counts[value] = counts.get(value, 0) + 1
    return counts


def _split_file(
    path: str | os.PathLike[str], level: int, directory: str
) -> list[str]:
    """Write each value to one of 16 files. Equal values share a file."""
    folder = tempfile.mkdtemp(dir=directory)
    parts = [os.path.join(folder, str(i)) for i in range(_FAN_OUT)]
    outputs = [open(part, "w", encoding="utf-8") for part in parts]
    try:
        with open(path, encoding="utf-8") as source:
            for line in source:
                value = _parse_line(line)
                if value is None:
                    continue
                digest = hashlib.blake2b(str(value).encode(), digest_size=32)
                # A new digit per level, so a crowded file really spreads out.
                digit = int(digest.hexdigest()[level], 16)
                outputs[digit].write(f"{value}\n")
    finally:
        for output in outputs:
            output.close()
    return parts


def top_k_from_file(
    path: str | os.PathLike[str], k: int, max_counters: int
) -> list[int]:
    """Return the k most frequent integers of a file, best first.

    The file holds one integer per line, and blank lines are skipped. At most
    max_counters different values are counted at one time. Return all distinct
    values if there are fewer than k. Raise ValueError if k or max_counters is
    not an integer of at least 1, or if a line is not an integer.
    """
    _require_positive_int(k, "k")
    _require_positive_int(max_counters, "max_counters")
    best: list[tuple[int, int]] = []
    with tempfile.TemporaryDirectory() as directory:
        pending: list[tuple[str | os.PathLike[str], int]] = [(path, 0)]
        while pending:
            current, level = pending.pop()
            counts = _count_file(current, max_counters)
            if counts is None:
                parts = _split_file(current, level, directory)
                pending.extend((part, level + 1) for part in parts)
            else:
                # A value lives in one file only, so its count is final here.
                best = _best_first([*best, *_best_first(counts.items(), k)], k)
            if level > 0:
                os.remove(current)  # a temporary part, never the input file
    return [value for value, _ in best]


# --------------------------------------------------------------------------
# Follow-up 2: an endless stream
# --------------------------------------------------------------------------

class _Leaderboard:
    """The k best values, when each new score of a value beats its old score."""

    def __init__(self, k: int) -> None:
        self._k = k
        self._scores: dict[int, int] = {}  # the members and their scores
        self._heap: list[tuple[int, int]] = []  # (score, -value), some outdated

    def offer(self, value: int, score: int) -> None:
        entry = (score, -value)
        if value not in self._scores and len(self._scores) == self._k:
            self._drop_outdated_top()
            if entry < self._heap[0]:
                return
            _, negated = heapq.heappop(self._heap)
            del self._scores[-negated]
        self._scores[value] = score
        heapq.heappush(self._heap, entry)
        if len(self._heap) > 2 * self._k:
            # Rebuild from the members, so the heap keeps at most 2k entries.
            self._heap = [(s, -v) for v, s in self._scores.items()]
            heapq.heapify(self._heap)

    def _drop_outdated_top(self) -> None:
        while True:
            score, negated = self._heap[0]
            if self._scores.get(-negated) == score:
                return
            heapq.heappop(self._heap)

    def ranked(self) -> list[tuple[int, int]]:
        return sorted(self._scores.items(), key=lambda item: (-item[1], item[0]))


class TopKStream:
    """Report the k most frequent values of everything added so far.

    Raise ValueError if k is not an integer of at least 1.
    """

    def __init__(self, k: int) -> None:
        _require_positive_int(k, "k")
        self._counts: Counter[int] = Counter()
        self._board = _Leaderboard(k)

    def add(self, num: int) -> None:
        """Take in the next number of the stream."""
        self._counts[num] += 1
        self._board.offer(num, self._counts[num])

    def top_k(self) -> list[int]:
        """Return the k most frequent values, best first, or all if fewer."""
        return [value for value, _ in self._board.ranked()]


# --------------------------------------------------------------------------
# Variant 2: sliding window
# --------------------------------------------------------------------------

class SlidingTopK:
    """Report the k most frequent values among the last window numbers.

    Raise ValueError if k or window is not an integer of at least 1.
    """

    def __init__(self, k: int, window: int) -> None:
        _require_positive_int(k, "k")
        _require_positive_int(window, "window")
        self._k = k
        self._window = window
        self._recent: deque[int] = deque()
        self._counts: dict[int, int] = {}

    def add(self, num: int) -> None:
        """Take in the next number of the stream."""
        self._recent.append(num)
        self._counts[num] = self._counts.get(num, 0) + 1
        if len(self._recent) > self._window:
            old = self._recent.popleft()
            self._counts[old] -= 1
            if self._counts[old] == 0:
                del self._counts[old]  # memory stays bounded by the window

    def top_k(self) -> list[int]:
        """Return the k most frequent values, best first, or all if fewer."""
        return [value for value, _ in _best_first(self._counts.items(), self._k)]


# --------------------------------------------------------------------------
# Variant 3: several servers
# --------------------------------------------------------------------------

def top_k_from_servers(server_values: Sequence[Sequence[int]], k: int) -> list[int]:
    """Return the k most frequent values over all servers, best first.

    server_values holds one sequence of integers per server. Return all
    distinct values if there are fewer than k.
    Raise ValueError if k is not an integer of at least 1.
    """
    _require_positive_int(k, "k")
    if not server_values:
        return []
    owners: list[Counter[int]] = [Counter() for _ in server_values]
    for values in server_values:
        local: Mapping[int, int] = Counter(values)  # each server counts locally
        for value, count in local.items():
            # One owner per value receives all partial counts of that value.
            owners[hash(value) % len(owners)][value] += count
    finalists = [pair for owner in owners for pair in _best_first(owner.items(), k)]
    return [value for value, _ in _best_first(finalists, k)]


# --------------------------------------------------------------------------
# Variant 4: every value above the median count
# --------------------------------------------------------------------------

def values_above_median_frequency(nums: Sequence[int]) -> list[int]:
    """Return the values whose count is strictly above the median count.

    The median is taken over the counts of the distinct values. With an even
    number of them it is the mean of the two middle counts. Best first.
    """
    ranked = sorted(Counter(nums).items(), key=lambda item: (-item[1], item[0]))
    if not ranked:
        return []
    size = len(ranked)
    # Twice the median, which avoids fractions.
    double_median = ranked[(size - 1) // 2][1] + ranked[size // 2][1]
    return [value for value, count in ranked if 2 * count > double_median]


# --------------------------------------------------------------------------
# Variant 5: more than n/k occurrences
# --------------------------------------------------------------------------

def heavy_hitters(nums: Sequence[int], k: int) -> list[int]:
    """Return the values that appear strictly more than len(nums) / k times.

    The result is best first.
    Raise ValueError if k is not an integer of at least 1.
    """
    _require_positive_int(k, "k")
    # Pass 1 (Misra-Gries): keep at most k - 1 counters.
    counters: dict[int, int] = {}
    for value in nums:
        if value in counters:
            counters[value] += 1
        elif len(counters) < k - 1:
            counters[value] = 1
        else:
            # Cancel this value together with one unit of every counter.
            counters = {v: c - 1 for v, c in counters.items() if c > 1}

    # Pass 2: the survivors are only candidates, so count them exactly.
    exact = dict.fromkeys(counters, 0)
    for value in nums:
        if value in exact:
            exact[value] += 1
    winners = [(v, c) for v, c in exact.items() if c * k > len(nums)]
    return [value for value, _ in _best_first(winners, k)]


# --------------------------------------------------------------------------
# Variant 6: approximate counts
# --------------------------------------------------------------------------

_PRIME = (1 << 61) - 1
_VALUE_LIMIT = 1 << 60  # keeps all values distinct modulo the prime


class ApproximateCounter:
    """Estimate how often each value was added, without one count per value.

    An estimate is never below the true count. For any one value it exceeds
    the true count by more than error * (number of additions) with probability
    at most failure_probability. Raise ValueError unless both parameters lie
    strictly between 0 and 1.
    """

    def __init__(
        self, error: float, failure_probability: float, seed: int = 0
    ) -> None:
        if not 0 < error < 1:
            raise ValueError("error must lie strictly between 0 and 1")
        if not 0 < failure_probability < 1:
            raise ValueError("failure_probability must lie strictly between 0 and 1")
        self._width = math.ceil(math.e / error)
        # -log(p) equals log(1/p), but 1/p would overflow for a tiny p.
        depth = math.ceil(-math.log(failure_probability))
        rng = random.Random(seed)
        self._hashes = [
            (rng.randrange(1, _PRIME), rng.randrange(_PRIME)) for _ in range(depth)
        ]
        self._rows = [[0] * self._width for _ in range(depth)]

    def _columns(self, value: int) -> list[int]:
        if not -_VALUE_LIMIT < value < _VALUE_LIMIT:
            raise ValueError("value must lie strictly between -2**60 and 2**60")
        return [((a * value + b) % _PRIME) % self._width for a, b in self._hashes]

    def add(self, value: int) -> None:
        """Record one occurrence of value. Raise ValueError if out of range."""
        for row, column in zip(self._rows, self._columns(value)):
            row[column] += 1

    def estimate(self, value: int) -> int:
        """Return the estimated count of value."""
        # Every cell holds the true count plus collisions, so take the smallest.
        return min(row[c] for row, c in zip(self._rows, self._columns(value)))


class ApproximateTopK:
    """Report k values that are likely the most frequent, with estimated counts.

    The parameters are those of ApproximateCounter, and k must be an integer
    of at least 1. Raise ValueError otherwise.
    """

    def __init__(
        self, k: int, error: float, failure_probability: float, seed: int = 0
    ) -> None:
        _require_positive_int(k, "k")
        self._counter = ApproximateCounter(error, failure_probability, seed)
        self._board = _Leaderboard(k)

    def add(self, value: int) -> None:
        """Take in the next value. Raise ValueError if it is out of range."""
        self._counter.add(value)
        self._board.offer(value, self._counter.estimate(value))

    def top_k(self) -> list[tuple[int, int]]:
        """Return (value, estimate) pairs, highest estimate first.

        Equal estimates are ordered by smaller value first. Return a pair for
        every value seen if there are fewer than k.
        """
        return self._board.ranked()
