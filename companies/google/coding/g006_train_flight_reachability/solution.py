"""g006: train or flight schedule reachability with timed connections.

A train (or flight) is a tuple (from_station, to_station, departure, arrival).
The traveler is at `source` from `start_time`. At the source the traveler may
board any train with departure >= start_time. After arriving at a station at
time t, the traveler may board a train from that station only when its
departure >= t + min_transfer. min_transfer = 0 allows equal-time transfers,
and min_transfer = 1 gives the strict "departs after arrival" rule for integer
times. Each train is used at most once and waiting is unlimited.

Public API:
    earliest_arrival(...)   -> Optional[int]
    can_reach(...)          -> bool
    can_reach_strict(...)   -> bool
    earliest_itinerary(...) -> Optional[List[int]]   (train indices in order)
    min_total_wait(...)     -> Optional[int]
    solve_json(text)        -> "true" or "false"     (practice-page format)
"""

from __future__ import annotations

import heapq
import json
from bisect import bisect_left
from collections import defaultdict
from typing import Dict, List, Optional, Sequence, Tuple

Train = Tuple[str, str, int, int]


def _validate(trains: Sequence[Train], min_transfer: int) -> None:
    if min_transfer < 0:
        raise ValueError("min_transfer must be non-negative")
    for t in trains:
        if len(t) != 4:
            raise ValueError("each train must be (from, to, departure, arrival)")
        if t[3] < t[2]:
            raise ValueError("arrival must not be earlier than departure")


def _earliest_search(
    trains: Sequence[Train],
    source: str,
    destination: str,
    start_time: int,
    min_transfer: int,
) -> Tuple[Optional[int], Dict[str, int]]:
    """Dijkstra on earliest arrival time per station.

    Key fact: if the traveler can be at station s at time t, then being there
    earlier is never worse, because the set of boardable trains only grows as
    the ready time drops. So each station only needs its earliest arrival, and
    Dijkstra ordered by that time settles every station once.

    Returns (earliest arrival at destination or None, parent map) where the
    parent map gives, for each reached station, the index of the train that
    first delivered the traveler there.
    """
    _validate(trains, min_transfer)
    if source == destination:
        return start_time, {}

    # Outgoing trains per station, sorted by departure, plus a parallel list
    # of departures for binary search.
    out: Dict[str, List[Tuple[int, int, str, int]]] = defaultdict(list)
    for idx, (u, v, dep, arr) in enumerate(trains):
        out[u].append((dep, arr, v, idx))
    deps: Dict[str, List[int]] = {}
    for u in out:
        out[u].sort()
        deps[u] = [e[0] for e in out[u]]

    best: Dict[str, int] = {source: start_time}
    parent: Dict[str, int] = {}
    done = set()
    heap: List[Tuple[int, str]] = [(start_time, source)]
    while heap:
        t, s = heapq.heappop(heap)
        if s in done:
            continue
        done.add(s)
        if s == destination:
            return t, parent
        # At the source the traveler starts "fresh" with no transfer buffer.
        ready = start_time if s == source else t + min_transfer
        edges = out.get(s)
        if not edges:
            continue
        for k in range(bisect_left(deps[s], ready), len(edges)):
            _dep, arr, v, idx = edges[k]
            if v not in done and arr < best.get(v, float("inf")):
                best[v] = arr
                parent[v] = idx
                heapq.heappush(heap, (arr, v))
    return None, parent


def earliest_arrival(
    trains: Sequence[Train],
    source: str,
    destination: str,
    start_time: int = 0,
    min_transfer: int = 0,
) -> Optional[int]:
    """Earliest time the traveler can be at destination, or None."""
    t, _ = _earliest_search(trains, source, destination, start_time, min_transfer)
    return t


def can_reach(
    trains: Sequence[Train],
    source: str,
    destination: str,
    start_time: int = 0,
    min_transfer: int = 0,
) -> bool:
    """Base question: is the destination reachable? Equal-time transfer allowed."""
    return earliest_arrival(trains, source, destination, start_time, min_transfer) is not None


def can_reach_strict(
    trains: Sequence[Train], source: str, destination: str, start_time: int = 0
) -> bool:
    """Variant: a connection must depart strictly after the arrival (integer times)."""
    return can_reach(trains, source, destination, start_time, min_transfer=1)


def earliest_itinerary(
    trains: Sequence[Train],
    source: str,
    destination: str,
    start_time: int = 0,
    min_transfer: int = 0,
) -> Optional[List[int]]:
    """Train indices of one earliest-arrival itinerary, or None if unreachable.

    Returns [] when source == destination.
    """
    t, parent = _earliest_search(trains, source, destination, start_time, min_transfer)
    if t is None:
        return None
    path: List[int] = []
    s = destination
    while s != source:
        idx = parent[s]
        path.append(idx)
        s = trains[idx][0]
    path.reverse()
    return path


def min_total_wait(
    trains: Sequence[Train],
    source: str,
    destination: str,
    start_time: int = 0,
    min_transfer: int = 0,
) -> Optional[int]:
    """Follow-up: smallest sum of waits over all feasible itineraries.

    A wait is (next departure - previous arrival) at each connection. Waiting
    at the source before the first train is free. Returns 0 when
    source == destination and None when the destination is unreachable.

    Method: a time-expanded graph. Each station gets a timeline of the
    distinct times at which something can happen there (departures, and
    arrival + min_transfer). Consecutive timeline nodes are joined by a
    waiting edge whose weight is the time gap. A train is a 0-weight edge
    from its departure node to its own arrival node, and the arrival node
    links to the timeline at arr + min_transfer with weight min_transfer.
    All source timeline nodes at or after start_time start at distance 0.
    Dijkstra then gives the minimum total wait.
    """
    _validate(trains, min_transfer)
    if source == destination:
        return 0
    n = len(trains)

    times: Dict[str, set] = defaultdict(set)
    for u, v, dep, arr in trains:
        times[u].add(dep)
        times[v].add(arr + min_transfer)
    timeline: Dict[str, List[int]] = {s: sorted(ts) for s, ts in times.items()}
    offset: Dict[str, int] = {}
    station_of: List[str] = []
    for s, ts in timeline.items():
        offset[s] = len(station_of)
        station_of.extend([s] * len(ts))
    base = len(station_of)  # arrival node for train i is base + i

    def tnode(s: str, time: int) -> int:
        return offset[s] + bisect_left(timeline[s], time)

    dep_from: Dict[int, List[int]] = defaultdict(list)
    for i, (u, _v, dep, _arr) in enumerate(trains):
        dep_from[tnode(u, dep)].append(i)

    inf = float("inf")
    dist: List[float] = [inf] * (base + n)
    heap: List[Tuple[int, int]] = []
    if source in timeline:
        for k in range(bisect_left(timeline[source], start_time), len(timeline[source])):
            node = offset[source] + k
            dist[node] = 0
            heap.append((0, node))
    heapq.heapify(heap)

    def relax(node: int, d: int) -> None:
        if d < dist[node]:
            dist[node] = d
            heapq.heappush(heap, (d, node))

    while heap:
        d, node = heapq.heappop(heap)
        if d > dist[node]:
            continue
        if node >= base:  # arrival node of train i
            i = node - base
            v, arr = trains[i][1], trains[i][3]
            if v == destination:
                return d
            relax(tnode(v, arr + min_transfer), d + min_transfer)
            continue
        s = station_of[node]
        k = node - offset[s]
        ts = timeline[s]
        if k + 1 < len(ts):
            relax(node + 1, d + ts[k + 1] - ts[k])
        for i in dep_from.get(node, ()):
            relax(base + i, d)
    return None


def solve_json(text: str) -> str:
    """Practice-page I/O: JSON object in, one lowercase line "true"/"false" out."""
    obj = json.loads(text)
    trains = [tuple(t) for t in obj.get("trains", [])]
    ok = can_reach(
        trains,  # type: ignore[arg-type]
        obj["source"],
        obj["destination"],
        int(obj.get("start_time", 0)),
    )
    return "true" if ok else "false"


if __name__ == "__main__":
    import sys

    print(solve_json(sys.stdin.read()))
