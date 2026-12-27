"""g005: Range duplicate check with constant-time queries.

All ranges are 0-indexed and inclusive on both ends.
"""

from __future__ import annotations

import bisect
from typing import Dict, Hashable, List, Sequence


# Stage 1: one query with a hash set, O(r - l + 1) time and space.
def is_distinct_set(a: Sequence[Hashable], l: int, r: int) -> bool:
    """Return True when a[l..r] holds no repeated value."""
    seen = set()
    for i in range(l, r + 1):
        if a[i] in seen:
            return False
        seen.add(a[i])
    return True


# Stage 2: sliding window. Any two equal values at most k apart?
def has_duplicate_within_k(a: Sequence[Hashable], k: int) -> bool:
    """Return True when some i < j has a[i] == a[j] and j - i <= k.

    The set holds the last k values, so time is O(n) and space is O(min(n, k)).
    """
    if k <= 0:
        return False
    window = set()
    for j, x in enumerate(a):
        if x in window:
            return True
        window.add(x)
        if j - k >= 0:
            window.discard(a[j - k])
    return False


def build_prev(a: Sequence[Hashable]) -> List[int]:
    """prev[i] is the last index before i holding a[i], or -1 if none."""
    last: Dict[Hashable, int] = {}
    prev = [-1] * len(a)
    for i, x in enumerate(a):
        prev[i] = last.get(x, -1)
        last[x] = i
    return prev


# Stage 3: O(n) preprocessing, O(1) query.
class RangeDistinct:
    """Static range-distinct checker.

    reach[j] = max(prev[0..j]). A range [l, r] is distinct exactly when
    reach[r] < l. Indices k < l always have prev[k] < k < l, so they never
    break the test, and the prefix maximum equals the range maximum where
    it matters. update() rebuilds in O(n), which meets the linear target.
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
        return self._reach[r] < l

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


# Follow-up: logarithmic queries and updates.
class DynamicRangeDistinct:
    """Range-distinct checker with point updates.

    Keeps prev[] in a max segment tree and one sorted index list per value.
    A range [l, r] is distinct exactly when max(prev[l..r]) < l.
    Changing a[i] touches at most three prev entries: prev[i] itself, the
    next index after i with the old value, and the next index after i with
    the new value. Query is O(log n). Update is O(log n) for the tree plus
    a list insert; a balanced BST per value would make that O(log n) too.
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
            raise IndexError("need 0 <= i < n")  # a negative i would corrupt the lists
        old = self._a[i]
        if old == v:
            return
        # Remove i from the old value's list. Its successor now links past i.
        lst = self._pos[old]
        k = bisect.bisect_left(lst, i)
        lst.pop(k)
        self._fix_next(lst, k)
        if not lst:
            del self._pos[old]
        # Insert i into the new value's list and fix i and its successor.
        self._a[i] = v
        lst = self._pos.setdefault(v, [])
        k = bisect.bisect_left(lst, i)
        lst.insert(k, i)
        self._fix_next(lst, k)
        self._fix_next(lst, k + 1)
