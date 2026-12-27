"""Train or flight schedule reachability with timed connections.

A train is a tuple (from_station, to_station, departure, arrival). The traveler
starts at `source` at `start_time` and may board a train from the current
station when its departure is at least the ready time. After arriving at time t,
the ready time is t + min_transfer. Waiting at a station is unlimited.

Approach: Dijkstra keyed on the earliest arrival time at each station. Being at
a station earlier is never worse, so one time per station is enough. The
minimum-wait follow-up runs Dijkstra on a time-expanded graph.

Public API:
    earliest_arrival(...)   -> Optional[int]
    can_reach(...)          -> bool
    can_reach_strict(...)   -> bool
    earliest_itinerary(...) -> Optional[List[int]]
    min_total_wait(...)     -> Optional[int]
    solve_json(text)        -> "true" or "false"
"""

from __future__ import annotations

import heapq
import json
from bisect import bisect_left
from collections import defaultdict
from typing import Dict, List, Optional, Sequence, Set, Tuple

Train = Tuple[str, str, int, int]


def _validate(trains: Sequence[Train], min_transfer: int) -> None:
    if min_transfer < 0:
        raise ValueError("min_transfer must be non-negative")
    for train in trains:
        if len(train) != 4:
            raise ValueError("each train must be (from, to, departure, arrival)")
        if train[3] < train[2]:
            raise ValueError("arrival must not be earlier than departure")


def _build_departures(
    trains: Sequence[Train],
) -> Tuple[Dict[str, List[Tuple[int, int, str, int]]], Dict[str, List[int]]]:
    """Group trains by origin, sorted by departure, with a departure index."""
    outgoing: Dict[str, List[Tuple[int, int, str, int]]] = defaultdict(list)
    for idx, (u, v, dep, arr) in enumerate(trains):
        outgoing[u].append((dep, arr, v, idx))
    departures: Dict[str, List[int]] = {}
    for station, edges in outgoing.items():
        edges.sort()
        departures[station] = [edge[0] for edge in edges]
    return outgoing, departures


def _earliest_search(
    trains: Sequence[Train],
    source: str,
    destination: str,
    start_time: int,
    min_transfer: int,
) -> Tuple[Optional[int], Dict[str, int]]:
    """Return (earliest arrival at destination or None, parent train per station)."""
    _validate(trains, min_transfer)
    if source == destination:
        return start_time, {}

    outgoing, departures = _build_departures(trains)
    best: Dict[str, int] = {source: start_time}
    parent: Dict[str, int] = {}
    settled: Set[str] = set()
    heap: List[Tuple[int, str]] = [(start_time, source)]

    while heap:
        time, station = heapq.heappop(heap)
        if station in settled:
            continue
        settled.add(station)
        if station == destination:
            return time, parent

        edges = outgoing.get(station)
        if not edges:
            continue
        ready = time + min_transfer
        first = bisect_left(departures[station], ready)
        for _dep, arr, nxt, idx in edges[first:]:
            if nxt not in best:
                best[nxt] = arr
                parent[nxt] = idx
                heapq.heappush(heap, (arr, nxt))
    return None, parent


def earliest_arrival(
    trains: Sequence[Train],
    source: str,
    destination: str,
    start_time: int = 0,
    min_transfer: int = 0,
) -> Optional[int]:
    """Earliest time the traveler can be at destination, or None."""
    arrival, _ = _earliest_search(trains, source, destination, start_time, min_transfer)
    return arrival


def can_reach(
    trains: Sequence[Train],
    source: str,
    destination: str,
    start_time: int = 0,
    min_transfer: int = 0,
) -> bool:
    """Whether the destination is reachable. Equal-time transfers are allowed."""
    return earliest_arrival(trains, source, destination, start_time, min_transfer) is not None


def can_reach_strict(
    trains: Sequence[Train], source: str, destination: str, start_time: int = 0
) -> bool:
    """Variant where each connection must depart strictly after the arrival."""
    return can_reach(trains, source, destination, start_time, min_transfer=1)


def earliest_itinerary(
    trains: Sequence[Train],
    source: str,
    destination: str,
    start_time: int = 0,
    min_transfer: int = 0,
) -> Optional[List[int]]:
    """Train indices of one earliest-arrival itinerary, [] if source == destination."""
    arrival, parent = _earliest_search(trains, source, destination, start_time, min_transfer)
    if arrival is None:
        return None
    path: List[int] = []
    station = destination
    while station != source:
        idx = parent[station]
        path.append(idx)
        station = trains[idx][0]
    path.reverse()
    return path


def min_total_wait(
    trains: Sequence[Train],
    source: str,
    destination: str,
    start_time: int = 0,
    min_transfer: int = 0,
) -> Optional[int]:
    """Smallest total waiting time over all feasible itineraries, or None.

    Each station gets a sorted timeline of event times (departures and
    arrival + min_transfer). Consecutive timeline nodes are joined by waiting
    edges weighted by the time gap. Each train is a 0-weight edge from its
    departure node to its own arrival node, which links back into the timeline
    at arrival + min_transfer with weight min_transfer. Waiting at the source
    before the first train is free.
    """
    _validate(trains, min_transfer)
    if source == destination:
        return 0

    events: Dict[str, Set[int]] = defaultdict(set)
    for u, v, dep, arr in trains:
        events[u].add(dep)
        events[v].add(arr + min_transfer)
    timeline: Dict[str, List[int]] = {s: sorted(ts) for s, ts in events.items()}

    offset: Dict[str, int] = {}
    station_of: List[str] = []
    for station, ts in timeline.items():
        offset[station] = len(station_of)
        station_of.extend([station] * len(ts))
    base = len(station_of)

    def node_at(station: str, time: int) -> int:
        return offset[station] + timeline[station].index(time)

    boards: Dict[int, List[int]] = defaultdict(list)
    for i, (u, _v, dep, _arr) in enumerate(trains):
        boards[node_at(u, dep)].append(i)

    dist: List[float] = [float("inf")] * (base + len(trains))
    heap: List[Tuple[int, int]] = []
    if source in timeline:
        ts = timeline[source]
        for k in range(bisect_left(ts, start_time), len(ts)):
            dist[offset[source] + k] = 0
            heap.append((0, offset[source] + k))
    heapq.heapify(heap)

    def relax(node: int, d: int) -> None:
        if d < dist[node]:
            dist[node] = d
            heapq.heappush(heap, (d, node))

    while heap:
        d, node = heapq.heappop(heap)
        if d > dist[node]:
            continue
        if node >= base:
            i = node - base
            v, arr = trains[i][1], trains[i][3]
            if v == destination:
                return d
            relax(node_at(v, arr + min_transfer), d + min_transfer)
            continue
        station = station_of[node]
        k = node - offset[station]
        ts = timeline[station]
        if k + 1 < len(ts):
            relax(node + 1, d + ts[k + 1] - ts[k])
        for i in boards.get(node, ()):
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
