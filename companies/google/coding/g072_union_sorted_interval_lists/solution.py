"""g072: Union of sorted interval lists.

Every function returns the union as a sorted list (or stream) of disjoint
intervals. By default intervals are closed, so touching endpoints merge.
Pass closed=False for half-open intervals, where touching endpoints do not
overlap and the pieces stay separate.
"""

from __future__ import annotations

import heapq
from typing import Iterable, Iterator, List, Optional, Sequence, Tuple

Interval = Tuple[int, int]


def _overlaps(start: int, last_end: int, closed: bool) -> bool:
    """Return True when an interval starting at `start` joins one ending at `last_end`."""
    return start <= last_end if closed else start < last_end


def _absorb(out: List[Interval], iv: Sequence[int], closed: bool) -> None:
    """Merge `iv` into the last output interval, or append it as a new one.

    Callers must feed intervals in nondecreasing order of start.
    """
    s, e = iv[0], iv[1]
    if not closed and s >= e:
        return  # an empty half-open interval [s, s) covers no points
    if out and _overlaps(s, out[-1][1], closed):
        last_s, last_e = out[-1]
        if e > last_e:
            out[-1] = (last_s, e)
    else:
        out.append((s, e))


def union_two(
    a: Sequence[Sequence[int]],
    b: Sequence[Sequence[int]],
    closed: bool = True,
) -> List[Interval]:
    """Union of two start-sorted lists with a two-pointer walk.

    Time O(n + m). Extra space O(1) beyond the output.
    """
    out: List[Interval] = []
    i, j = 0, 0
    while i < len(a) or j < len(b):
        # Take the interval with the smaller start. Ties can go either way.
        if j >= len(b) or (i < len(a) and a[i][0] <= b[j][0]):
            _absorb(out, a[i], closed)
            i += 1
        else:
            _absorb(out, b[j], closed)
            j += 1
    return out


def union_k(
    lists: Sequence[Sequence[Sequence[int]]],
    closed: bool = True,
) -> List[Interval]:
    """Union of K start-sorted lists with a min-heap keyed by start.

    Time O(N log K) for N total intervals. Heap space O(K).
    """
    heap: List[Tuple[int, int, int]] = []  # (start, list index, position)
    for li, lst in enumerate(lists):
        if lst:
            heap.append((lst[0][0], li, 0))
    heapq.heapify(heap)

    out: List[Interval] = []
    while heap:
        _, li, pos = heapq.heappop(heap)
        _absorb(out, lists[li][pos], closed)
        if pos + 1 < len(lists[li]):
            heapq.heappush(heap, (lists[li][pos + 1][0], li, pos + 1))
    return out


def union_stream(
    sources: Iterable[Iterable[Sequence[int]]],
    closed: bool = True,
) -> Iterator[Interval]:
    """Streaming union of K start-sorted iterators.

    Holds one current interval per source plus one pending output interval,
    so working memory is O(K). Output intervals are yielded as soon as no
    later input can extend them.
    """
    iters = [iter(src) for src in sources]
    heap: List[Tuple[int, int, int, int]] = []  # (start, end, source index, seq)
    seq = 0  # tie breaker so the heap never compares beyond integers
    for k, it in enumerate(iters):
        first = next(it, None)
        if first is not None:
            heap.append((first[0], first[1], k, seq))
            seq += 1
    heapq.heapify(heap)

    pending: Optional[Interval] = None
    while heap:
        s, e, k, _ = heapq.heappop(heap)
        nxt = next(iters[k], None)
        if nxt is not None:
            heapq.heappush(heap, (nxt[0], nxt[1], k, seq))
            seq += 1
        if not closed and s >= e:
            continue  # an empty half-open interval covers no points
        if pending is not None and _overlaps(s, pending[1], closed):
            if e > pending[1]:
                pending = (pending[0], e)
        else:
            # Every later start is >= s, so the pending interval is final.
            if pending is not None:
                yield pending
            pending = (s, e)
    if pending is not None:
        yield pending


def merge_unsorted(
    intervals: Iterable[Sequence[int]],
    closed: bool = True,
) -> List[Interval]:
    """Union of arbitrary intervals that may overlap or arrive unsorted.

    Time O(N log N) for the sort, then one linear merge scan.
    """
    out: List[Interval] = []
    for iv in sorted((iv[0], iv[1]) for iv in intervals):
        _absorb(out, iv, closed)
    return out
