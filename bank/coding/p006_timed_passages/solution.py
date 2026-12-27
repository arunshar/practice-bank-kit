"""Earliest arrival when each passage opens and closes in time windows."""

import heapq
from bisect import bisect_right


def _departure_ranges(duration, windows):
    """Return sorted, disjoint ranges of allowed departure minutes.

    The result is a pair of lists: first departures and last departures.
    """
    usable = sorted(
        (opened, closed - duration)
        for opened, closed in windows
        if closed - duration >= opened
    )
    firsts, lasts = [], []
    for first, last in usable:
        if lasts and first <= lasts[-1]:
            lasts[-1] = max(lasts[-1], last)
        else:
            firsts.append(first)
            lasts.append(last)
    return firsts, lasts


def _next_departure(firsts, lasts, ready):
    """Return the earliest allowed departure at or after ready, or None."""
    i = bisect_right(firsts, ready) - 1
    if i >= 0 and ready <= lasts[i]:
        return ready
    if i + 1 < len(firsts):
        return firsts[i + 1]
    return None


def earliest_arrival(n, passages, source, target, start):
    outgoing = [[] for _ in range(n)]
    for u, v, duration, windows in passages:
        firsts, lasts = _departure_ranges(duration, windows)
        if firsts:
            outgoing[u].append((v, duration, firsts, lasts))

    best = [None] * n
    best[source] = start
    heap = [(start, source)]
    while heap:
        now, camp = heapq.heappop(heap)
        if now > best[camp]:
            continue  # A better arrival was already processed.
        if camp == target:
            return now
        for v, duration, firsts, lasts in outgoing[camp]:
            departure = _next_departure(firsts, lasts, now)
            if departure is None:
                continue
            arrival = departure + duration
            if best[v] is None or arrival < best[v]:
                best[v] = arrival
                heapq.heappush(heap, (arrival, v))
    return None
