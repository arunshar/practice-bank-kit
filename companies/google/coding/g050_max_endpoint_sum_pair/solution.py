"""g050: Maximum endpoint contribution in an array (total minus middle).

For a pair i < j, total - middle = (arr[i] + ... + arr[j]) - (arr[i+1] + ... + arr[j-1])
which simplifies to arr[i] + arr[j]. The task is therefore the best two-element
sum with i < j, and ties go to the lexicographically smallest (i, j).
"""

from __future__ import annotations

import heapq
from typing import List, Optional, Sequence, Tuple

Pair = Tuple[int, int, int]  # (i, j, value)


def best_endpoint_pair(arr: Sequence[int]) -> Pair:
    """Return (i, j, value) maximizing arr[i] + arr[j] with i < j.

    One pass over j. For each j we keep the largest value seen in arr[0..j-1]
    together with its EARLIEST index, because the earliest index gives the
    smallest i for that j. Ties across different j are broken by (i, j).
    Time O(n), space O(1).
    """
    n = len(arr)
    if n < 2:
        raise ValueError("need at least two values")
    best_i, best_val = 0, arr[0]          # prefix maximum and its earliest index
    ans: Pair = (0, 1, arr[0] + arr[1])
    for j in range(1, n):
        cand = best_val + arr[j]
        # Larger score wins. On an equal score the smaller (i, j) wins.
        if cand > ans[2] or (cand == ans[2] and (best_i, j) < (ans[0], ans[1])):
            ans = (best_i, j, cand)
        if arr[j] > best_val:              # strict ">" keeps the earliest index
            best_i, best_val = j, arr[j]
    return ans


def best_endpoint_value(arr: Sequence[int]) -> int:
    """Variant 1: return only the best score."""
    return best_endpoint_pair(arr)[2]


def solve(text: str) -> str:
    """Parse 'n a0 a1 ... a(n-1)' and return 'i j bestValue'."""
    tokens = text.split()
    if not tokens:
        raise ValueError("empty input")
    n = int(tokens[0])
    arr = [int(t) for t in tokens[1:1 + n]]
    if len(arr) != n:
        raise ValueError("input has fewer values than n")
    i, j, v = best_endpoint_pair(arr)
    return f"{i} {j} {v}"


def best_pair_min_gap(arr: Sequence[int], d: int) -> Optional[Pair]:
    """Variant 2: maximize arr[i] + arr[j] subject to j - i >= d (d >= 1).

    When j advances by one, index j - d becomes a legal left endpoint, so we
    fold it into a running maximum. Returns None when no pair is legal.
    Time O(n), space O(1).
    """
    if d < 1:
        raise ValueError("d must be at least 1")
    n = len(arr)
    if n - 1 < d:
        return None
    best_i, best_val = 0, arr[0]
    ans: Optional[Pair] = None
    for j in range(d, n):
        k = j - d                           # newly legal left endpoint
        if arr[k] > best_val:
            best_i, best_val = k, arr[k]
        cand = best_val + arr[j]
        if ans is None or cand > ans[2] or (
            cand == ans[2] and (best_i, j) < (ans[0], ans[1])
        ):
            ans = (best_i, j, cand)
    return ans


def best_sightseeing_pair(arr: Sequence[int]) -> Pair:
    """Variant 3: maximize arr[i] + arr[j] - (j - i) with i < j.

    The score splits into (arr[i] + i) + (arr[j] - j), so we keep the running
    maximum of arr[i] + i with its earliest index. Time O(n), space O(1).
    """
    n = len(arr)
    if n < 2:
        raise ValueError("need at least two values")
    best_i, best_left = 0, arr[0] + 0
    ans: Pair = (0, 1, arr[0] + arr[1] - 1)
    for j in range(1, n):
        cand = best_left + arr[j] - j
        if cand > ans[2] or (cand == ans[2] and (best_i, j) < (ans[0], ans[1])):
            ans = (best_i, j, cand)
        if arr[j] + j > best_left:
            best_i, best_left = j, arr[j] + j
    return ans


class StreamingBestPair:
    """Variant 4: values arrive one by one. O(1) memory and O(1) per value."""

    def __init__(self) -> None:
        self._count = 0
        self._best_i = -1
        self._best_val = 0
        self._ans: Optional[Pair] = None

    def add(self, x: int) -> None:
        j = self._count
        if j > 0:
            cand = self._best_val + x
            ans = self._ans
            if ans is None or cand > ans[2] or (
                cand == ans[2] and (self._best_i, j) < (ans[0], ans[1])
            ):
                self._ans = (self._best_i, j, cand)
        if j == 0 or x > self._best_val:
            self._best_i, self._best_val = j, x
        self._count += 1

    def best(self) -> Optional[Pair]:
        """Return the current best (i, j, value), or None before two values."""
        return self._ans


def top_k_pairs(arr: Sequence[int], k: int) -> List[Pair]:
    """Follow-up 5: the k best pairs, ranked by value desc, then (i, j) asc.

    Key fact: every pair in the answer uses two elements from the top k + 1
    elements ranked by (value desc, index asc). If an element b sits outside
    that set, at least k + 1 elements outrank it. At most one of them is the
    partner, so swapping b for any of the others gives at least k pairs that
    are strictly better under the ranking. So we select
    m = min(n, k + 1) elements in O(n log m) and rank all m^2 / 2 pairs.
    """
    n = len(arr)
    if k <= 0 or n < 2:
        return []
    m = min(n, k + 1)
    chosen = heapq.nsmallest(m, range(n), key=lambda idx: (-arr[idx], idx))
    chosen.sort()
    pairs: List[Pair] = []
    for a in range(len(chosen)):
        for b in range(a + 1, len(chosen)):
            i, j = chosen[a], chosen[b]
            pairs.append((i, j, arr[i] + arr[j]))
    pairs.sort(key=lambda p: (-p[2], p[0], p[1]))
    return pairs[:k]


if __name__ == "__main__":
    import sys

    print(solve(sys.stdin.read()))
