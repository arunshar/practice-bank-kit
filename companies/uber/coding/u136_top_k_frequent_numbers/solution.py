"""u136: the k most frequent numbers of an array, of a stream or of many servers.

Ranking rule: the higher count comes first, and then the smaller value.
"""

import heapq
import random
from collections import Counter
from typing import Iterable, Sequence


def _require_positive_int(value: int, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be an integer of at least 1")


def _count_and_check(nums: Sequence[int], k: int) -> Counter[int]:
    _require_positive_int(k, "k")
    counts = Counter(nums)
    if k > len(counts):
        raise ValueError("k is larger than the number of distinct values")
    return counts


def top_k_frequent(nums: Sequence[int], k: int) -> list[int]:
    """Return the k values that appear most often in nums, in any order.

    If values tie for the last place, the smaller ones are returned. Raise
    ValueError unless 1 <= k <= number of distinct values.
    """
    counts = _count_and_check(nums, k)
    # buckets[c] holds the values that appear exactly c times. A count is at
    # most len(nums), so len(nums) + 1 buckets are enough.
    buckets: list[list[int]] = [[] for _ in range(len(nums) + 1)]
    for value, count in counts.items():
        buckets[count].append(value)

    result: list[int] = []
    for bucket in reversed(buckets):
        missing = k - len(result)
        if len(bucket) > missing:
            # This happens only when the answer is not unique.
            bucket = heapq.nsmallest(missing, bucket)
        result.extend(bucket)
        if len(result) == k:
            break
    return result


def top_k_frequent_second_method(nums: Sequence[int], k: int) -> list[int]:
    """Return the same set of values as top_k_frequent, in any order.

    Raise ValueError unless 1 <= k <= number of distinct values.
    """
    counts = _count_and_check(nums, k)
    # A min-heap with the k best values so far and the weakest one on top.
    # The negated value makes the larger value the weaker one in a tie.
    heap: list[tuple[int, int]] = []
    for value, count in counts.items():
        entry = (count, -value)
        if len(heap) < k:
            heapq.heappush(heap, entry)
        elif entry > heap[0]:
            heapq.heapreplace(heap, entry)
    return [-negated for _, negated in heap]


def top_k_frequent_third_method(nums: Sequence[int], k: int) -> list[int]:
    """Return the same set of values as top_k_frequent, in any order.

    Raise ValueError unless 1 <= k <= number of distinct values.
    """
    counts = _count_and_check(nums, k)
    values = list(counts)

    def rank(value: int) -> tuple[int, int]:
        return (-counts[value], value)  # smaller means better, and no two tie

    low, high = 0, len(values) - 1
    while low < high:
        chosen = random.randint(low, high)
        values[chosen], values[high] = values[high], values[chosen]
        pivot = rank(values[high])
        border = low  # values[low:border] rank before the pivot
        for i in range(low, high):
            if rank(values[i]) < pivot:
                values[border], values[i] = values[i], values[border]
                border += 1
        values[border], values[high] = values[high], values[border]
        # The pivot is now at its final index, which is border.
        if border < k - 1:
            low = border + 1
        elif border > k:
            high = border - 1
        else:
            break  # the first k places hold the k best values
    return values[:k]


class TopKStream:
    """Variant 1: report the k most frequent values of everything added so far.

    Raise ValueError if k is not an integer of at least 1.
    """

    def __init__(self, k: int) -> None:
        _require_positive_int(k, "k")
        self._k = k
        self._counts: Counter[int] = Counter()
        self._best: set[int] = set()  # the current k best values
        # Entries are (count, -value), and some of them are out of date.
        self._heap: list[tuple[int, int]] = []

    def add(self, num: int) -> None:
        """Take in the next number of the stream."""
        self._counts[num] += 1
        entry = (self._counts[num], -num)
        if num not in self._best and len(self._best) == self._k:
            if entry < self._weakest():
                return
            _, negated = heapq.heappop(self._heap)
            self._best.remove(-negated)
        self._best.add(num)
        heapq.heappush(self._heap, entry)
        if len(self._heap) > 2 * self._k:
            # Rebuild without the outdated entries, so the heap stays small.
            self._heap = [(self._counts[v], -v) for v in self._best]
            heapq.heapify(self._heap)

    def _weakest(self) -> tuple[int, int]:
        """Drop outdated entries from the top and return the first valid one."""
        # A value outside _best has no valid entry here, because its entry was
        # popped when it left. So comparing the count is enough.
        while self._heap[0][0] != self._counts[-self._heap[0][1]]:
            heapq.heappop(self._heap)
        return self._heap[0]

    def top_k(self) -> list[int]:
        """Return the k most frequent values, best first, or all if fewer."""
        return sorted(self._best, key=lambda v: (-self._counts[v], v))


def _best_first(counts: Iterable[tuple[int, int]], k: int) -> list[tuple[int, int]]:
    return heapq.nsmallest(k, counts, key=lambda pair: (-pair[1], pair[0]))


def top_k_from_servers(server_values: Sequence[Sequence[int]], k: int) -> list[int]:
    """Variant 2: Return the k most frequent values over all servers, best first.

    server_values holds one sequence of integers per server. Return all
    distinct values if there are fewer than k. Raise ValueError if k is not an
    integer of at least 1.
    """
    _require_positive_int(k, "k")
    if not server_values:
        return []
    owners: list[Counter[int]] = [Counter() for _ in server_values]
    for values in server_values:
        for value, count in Counter(values).items():  # each server counts alone
            # One owner per value receives every partial count of that value.
            owners[value % len(owners)][value] += count
    finalists = [pair for owner in owners for pair in _best_first(owner.items(), k)]
    return [value for value, _ in _best_first(finalists, k)]
