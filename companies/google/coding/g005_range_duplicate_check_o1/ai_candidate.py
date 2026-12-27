"""Range duplicate checks: one query, a sliding window, and many queries.

All ranges are 0-indexed and inclusive on both ends. The static checker
answers each query from a precomputed array of previous occurrences, and the
dynamic checker supports point updates with a max segment tree.
"""

from __future__ import annotations

import bisect
from typing import Dict, Hashable, List, Sequence


def is_distinct_set(a: Sequence[Hashable], l: int, r: int) -> bool:
    """Return True when a[l..r] holds no repeated value."""
    seen = set()
    for i in range(l, r + 1):
        if a[i] in seen:
            return False
        seen.add(a[i])
    return True


def has_duplicate_within_k(a: Sequence[Hashable], k: int) -> bool:
    """Return True when some i < j has a[i] == a[j] and j - i <= k.

    A set holds the current window of k values, so the scan is O(n) time
    and O(min(n, k)) space.
    """
    if k <= 0:
        return False
    window = set()
    for j, x in enumerate(a):
        if x in window:
            return True
        window.add(x)
        if j >= k - 1:
            window.discard(a[j - k + 1])
    return False


def build_prev(a: Sequence[Hashable]) -> List[int]:
    """prev[i] is the last index before i holding a[i], or -1 if none."""
    last: Dict[Hashable, int] = {}
    prev = [-1] * len(a)
    for i, x in enumerate(a):
        prev[i] = last.get(x, -1)
        last[x] = i
    return prev


class RangeDistinct:
    """Static range-distinct checker.

    A range [l, r] is distinct exactly when every prev[j] with l <= j <= r
    is smaller than l. reach[r] = max(prev[0..r]) gives the leftmost start of
    a duplicate-free window ending at r. update() rebuilds in O(n).
    """

    def __init__(self, a: Sequence[Hashable]) -> None:
        self._a = list(a)
        self._rebuild()

    def _rebuild(self) -> None:
        self._prev = build_prev(self._a)
        self._reach = [-1] * len(self._a)
        best = -1
        for j, p in enumerate(self._prev):
            if p > best:
                best = p
            self._reach[j] = best

    def leftmost_start(self, r: int) -> int:
        """Smallest l such that a[l..r] is distinct."""
        return self._reach[r] + 1

    def query(self, l: int, r: int) -> bool:
        if not (0 <= l <= r < len(self._a)):
            raise IndexError("need 0 <= l <= r < n")
        return max(self._prev[l : r + 1]) < l

    def update(self, i: int, v: Hashable) -> None:
        """Set a[i] = v in O(n) by recomputing prev and reach."""
        if not (0 <= i < len(self._a)):
            raise IndexError("need 0 <= i < n")
        self._a[i] = v
        self._rebuild()


class _MaxSegTree:
    """Point-assign, range-max segment tree over integers."""

    def __init__(self, values: List[int]) -> None:
        self._n = max(1, len(values))
        self._t = [-1] * (2 * self._n)
        for i, v in enumerate(values):
            self._t[self._n + i] = v
        for i in range(self._n - 1, 0, -1):
            self._t[i] = max(self._t[2 * i], self._t[2 * i + 1])

    def set(self, i: int, v: int) -> None:
        i += self._n
        self._t[i] = v
        i //= 2
        while i:
            self._t[i] = max(self._t[2 * i], self._t[2 * i + 1])
            i //= 2

    def max(self, l: int, r: int) -> int:
        """Max over [l, r] inclusive."""
        res = -1
        l += self._n
        r += self._n + 1
        while l < r:
            if l & 1:
                res = max(res, self._t[l])
                l += 1
            if r & 1:
                r -= 1
                res = max(res, self._t[r])
            l //= 2
            r //= 2
        return res


class DynamicRangeDistinct:
    """Range-distinct checker with point updates.

    prev[] lives in a max segment tree, and each value keeps a sorted list of
    the positions that hold it. A range [l, r] is distinct exactly when
    max(prev[l..r]) < l. Queries and tree updates are O(log n).
    """

    def __init__(self, a: Sequence[Hashable]) -> None:
        self._a = list(a)
        self._pos: Dict[Hashable, List[int]] = {}
        for i, x in enumerate(self._a):
            self._pos.setdefault(x, []).append(i)
        self._tree = _MaxSegTree(build_prev(self._a))

    def query(self, l: int, r: int) -> bool:
        if not (0 <= l <= r < len(self._a)):
            raise IndexError("need 0 <= l <= r < n")
        return self._tree.max(l, r) < l

    def _fix_next(self, lst: List[int], k: int) -> None:
        """Recompute prev for the element at position k of lst, if present."""
        if 0 <= k < len(lst):
            self._tree.set(lst[k], lst[k - 1] if k > 0 else -1)

    def update(self, i: int, v: Hashable) -> None:
        if not (0 <= i < len(self._a)):
            raise IndexError("need 0 <= i < n")
        old = self._a[i]
        if old == v:
            return
        lst = self._pos[old]
        lst.pop(bisect.bisect_left(lst, i))
        if not lst:
            del self._pos[old]
        self._a[i] = v
        lst = self._pos.setdefault(v, [])
        k = bisect.bisect_left(lst, i)
        lst.insert(k, i)
        self._fix_next(lst, k)
        self._fix_next(lst, k + 1)
