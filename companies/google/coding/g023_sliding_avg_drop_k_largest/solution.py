"""g023: Sliding-window average after removing the K largest values.

Three implementations live here.

1. sliding_avg_drop_k_largest: offline, Fenwick trees over compressed values.
   Each window answers "sum of the w - k smallest values" in O(log n).
2. sliding_avg_drop_k_largest_heaps: the two-multiset idea, built from two
   heaps with lazy deletion. It needs no knowledge of future values.
3. StreamingDropKAverage: the same two-heap structure behind a push() API,
   for the streaming follow-up.

The variant sliding_trimmed_mean drops the k largest and the j smallest values.
All sums use Python ints, so they are exact. Division happens once per window.
"""

from __future__ import annotations

import heapq
from bisect import bisect_left
from collections import deque
from typing import Deque, Dict, List, Optional, Sequence, Tuple


def _validate(n: int, w: int, k: int) -> None:
    if not (1 <= w <= n):
        raise ValueError("window size must satisfy 1 <= w <= n")
    if not (0 <= k < w):
        raise ValueError("k must satisfy 0 <= k < w")


class _Fenwick:
    """Fenwick tree (binary indexed tree) with 1-based positions."""

    def __init__(self, size: int) -> None:
        self.size = size
        self.tree = [0] * (size + 1)
        # Largest power of two not above size, used by the descent search.
        self.top_bit = 1 << (size.bit_length() - 1) if size > 0 else 0

    def add(self, pos: int, delta: int) -> None:
        while pos <= self.size:
            self.tree[pos] += delta
            pos += pos & -pos


class _OrderStatSums:
    """Counts and sums per compressed value, with a 'sum of m smallest' query."""

    def __init__(self, sorted_unique: List[int]) -> None:
        self.vals = sorted_unique
        self.cnt = _Fenwick(len(sorted_unique))
        self.sm = _Fenwick(len(sorted_unique))

    def insert(self, value: int) -> None:
        pos = bisect_left(self.vals, value) + 1
        self.cnt.add(pos, 1)
        self.sm.add(pos, value)

    def erase(self, value: int) -> None:
        pos = bisect_left(self.vals, value) + 1
        self.cnt.add(pos, -1)
        self.sm.add(pos, -value)

    def sum_smallest(self, m: int) -> int:
        """Return the sum of the m smallest stored values (duplicates count)."""
        if m <= 0:
            return 0
        # Binary descent: find the longest prefix of positions holding < m items.
        pos, taken, total = 0, 0, 0
        step = self.cnt.top_bit
        ct, st = self.cnt.tree, self.sm.tree
        while step:
            nxt = pos + step
            if nxt <= self.cnt.size and taken + ct[nxt] < m:
                pos = nxt
                taken += ct[nxt]
                total += st[nxt]
            step >>= 1
        # Position pos + 1 holds the value that completes the m smallest.
        # Take only as many copies of it as we still need.
        return total + (m - taken) * self.vals[pos]


def sliding_trimmed_mean(nums: Sequence[int], w: int, drop_large: int,
                         drop_small: int = 0) -> List[float]:
    """Mean of each window after dropping drop_large largest and drop_small smallest.

    Time O(n log n), space O(n).
    """
    n = len(nums)
    _validate(n, w, drop_large)
    if drop_small < 0 or drop_large + drop_small >= w:
        raise ValueError("need 0 <= drop_small and drop_large + drop_small < w")
    keep = w - drop_large - drop_small
    ds = _OrderStatSums(sorted(set(nums)))
    out: List[float] = []
    for i, x in enumerate(nums):
        ds.insert(x)
        if i >= w:
            ds.erase(nums[i - w])
        if i >= w - 1:
            # Sum of ranks drop_small+1 .. drop_small+keep (ascending order).
            s = ds.sum_smallest(drop_small + keep) - ds.sum_smallest(drop_small)
            out.append(s / keep)
    return out


def sliding_avg_drop_k_largest(nums: Sequence[int], w: int, k: int) -> List[float]:
    """Base problem, offline Fenwick version. Time O(n log n), space O(n)."""
    return sliding_trimmed_mean(nums, w, k, 0)


class _TopKSplit:
    """Holds a multiset split into the k largest ('top') and the rest.

    Items are (value, index) pairs, so duplicates are distinct items and ties
    break by index. 'top' is a min-heap and 'rest' is a max-heap (negated).
    Deleted items stay in their heap until they reach the top (lazy deletion).
    """

    def __init__(self, k: int) -> None:
        self.k = k
        self.top: List[Tuple[int, int]] = []
        self.rest: List[Tuple[int, int]] = []
        self.loc: Dict[int, str] = {}  # index -> 'T' or 'R' for live items
        self.top_size = 0
        self.rest_size = 0
        self.top_sum = 0
        self.rest_sum = 0

    def _prune_top(self) -> None:
        while self.top and self.loc.get(self.top[0][1]) != "T":
            heapq.heappop(self.top)

    def _prune_rest(self) -> None:
        while self.rest and self.loc.get(-self.rest[0][1]) != "R":
            heapq.heappop(self.rest)

    def _rest_to_top(self) -> None:
        self._prune_rest()
        nv, ni = heapq.heappop(self.rest)
        v, i = -nv, -ni
        self.rest_size -= 1
        self.rest_sum -= v
        self.loc[i] = "T"
        heapq.heappush(self.top, (v, i))
        self.top_size += 1
        self.top_sum += v

    def _top_to_rest(self) -> None:
        self._prune_top()
        v, i = heapq.heappop(self.top)
        self.top_size -= 1
        self.top_sum -= v
        self.loc[i] = "R"
        heapq.heappush(self.rest, (-v, -i))
        self.rest_size += 1
        self.rest_sum += v

    def add(self, value: int, index: int) -> None:
        # Enter through 'rest', promote its max, then demote if top is too big.
        self.loc[index] = "R"
        heapq.heappush(self.rest, (-value, -index))
        self.rest_size += 1
        self.rest_sum += value
        self._rest_to_top()
        if self.top_size > self.k:
            self._top_to_rest()

    def remove(self, value: int, index: int) -> None:
        side = self.loc.pop(index)
        if side == "T":
            self.top_size -= 1
            self.top_sum -= value
        else:
            self.rest_size -= 1
            self.rest_sum -= value
        # Refill 'top' so it again holds the k largest live items.
        while self.top_size < self.k and self.rest_size > 0:
            self._rest_to_top()
        self._compact()

    def _compact(self) -> None:
        """Rebuild a heap when stale entries outnumber live ones.

        A stale entry deep inside a heap may never surface (for example, the
        oldest and smallest value in an increasing stream). Without this step a
        long stream would grow the heaps without bound. A rebuild costs the heap
        length, and at least half of that length is stale entries removed, so the
        cost is amortized O(1) per removal and live memory stays O(w).
        """
        if len(self.rest) > 2 * self.rest_size + 16:
            self.rest = [e for e in self.rest if self.loc.get(-e[1]) == "R"]
            heapq.heapify(self.rest)
        if len(self.top) > 2 * self.top_size + 16:
            self.top = [e for e in self.top if self.loc.get(e[1]) == "T"]
            heapq.heapify(self.top)


def sliding_avg_drop_k_largest_heaps(nums: Sequence[int], w: int, k: int) -> List[float]:
    """Base problem with two lazy heaps. Time O(n log w), space O(w)."""
    n = len(nums)
    _validate(n, w, k)
    split = _TopKSplit(k)
    out: List[float] = []
    for i, x in enumerate(nums):
        split.add(x, i)
        if i >= w:
            split.remove(nums[i - w], i - w)
        if i >= w - 1:
            out.append(split.rest_sum / (w - k))
    return out


class StreamingDropKAverage:
    """Streaming follow-up: push one value, get the current window's answer.

    push returns None until w values have arrived. Memory is O(w), because
    stale heap entries are pruned when they surface and the heaps are rebuilt
    when stale entries outnumber live ones. Each push is amortized O(log w).
    """

    def __init__(self, w: int, k: int) -> None:
        if not (0 <= k < w):
            raise ValueError("need 0 <= k < w")
        self.w = w
        self.k = k
        self._split = _TopKSplit(k)
        self._window: Deque[Tuple[int, int]] = deque()
        self._next = 0

    def push(self, value: int) -> Optional[float]:
        idx = self._next
        self._next += 1
        self._split.add(value, idx)
        self._window.append((value, idx))
        if len(self._window) > self.w:
            old_v, old_i = self._window.popleft()
            self._split.remove(old_v, old_i)
        if len(self._window) < self.w:
            return None
        return self._split.rest_sum / (self.w - self.k)


def format_averages(avgs: Sequence[float]) -> str:
    """Format as the practice version expects: 6 decimals, space separated."""
    return " ".join(f"{a:.6f}" for a in avgs)


def solve_io(text: str) -> str:
    """Parse 'n w k' then n numbers, and return the formatted output line."""
    data = text.split()
    n, w, k = int(data[0]), int(data[1]), int(data[2])
    nums = [int(t) for t in data[3:3 + n]]
    return format_averages(sliding_avg_drop_k_largest(nums, w, k))


if __name__ == "__main__":
    import sys

    print(solve_io(sys.stdin.read()))
