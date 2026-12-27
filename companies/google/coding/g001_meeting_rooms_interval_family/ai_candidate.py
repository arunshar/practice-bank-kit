"""Meeting Rooms and the interval scheduling family.

Intervals are half-open, [start, end). The module covers the base minimum-rooms
problem, the room assignment follow-up, and the common interview variants: cyclic
days, daily jobs, on-call consolidation, the gate, free time, car rentals, exact
concurrency, weighted job scheduling, a CPU pool, and Meeting Rooms III.
"""

from __future__ import annotations

import heapq
from bisect import bisect_right
from collections import defaultdict
from typing import Hashable, Iterable, Sequence

Interval = tuple[int, int]


# ---------------------------------------------------------------------------
# Base problem
# ---------------------------------------------------------------------------


def intervals_overlap(a: Sequence[int], b: Sequence[int]) -> bool:
    """Return True when two half-open intervals share at least one instant."""
    return max(a[0], b[0]) < min(a[1], b[1])


def min_meeting_rooms(intervals: Iterable[Sequence[int]]) -> int:
    """Return the minimum number of rooms needed (LC 253).

    Sort meetings by start time and keep a min-heap of end times for rooms in use.
    If the earliest-ending room is free before the next meeting starts, reuse it.
    Runs in O(n log n) time and O(n) space.
    """
    ordered = sorted((s, e) for s, e in intervals)
    ends: list[int] = []
    for s, e in ordered:
        if ends and ends[0] < s:
            heapq.heapreplace(ends, e)
        else:
            heapq.heappush(ends, e)
    return len(ends)


def peak_concurrency(intervals: Iterable[Sequence[int]]) -> int:
    """Return the largest number of intervals active at one instant (sweep line)."""
    events: list[tuple[int, int]] = []
    for s, e in intervals:
        events.append((s, 1))
        events.append((e, -1))
    events.sort()
    cur = best = 0
    for _, delta in events:
        cur += delta
        best = max(best, cur)
    return best


def assign_rooms(intervals: Sequence[Sequence[int]]) -> tuple[int, list[int]]:
    """Return (room_count, room id for each input interval), with rooms numbered from 0.

    The free room with the smallest id is reused first.
    """
    order = sorted(range(len(intervals)), key=lambda i: (intervals[i][0], intervals[i][1]))
    busy: list[tuple[int, int]] = []
    free: list[int] = []
    rooms = 0
    result = [-1] * len(intervals)
    for i in order:
        s, e = intervals[i]
        while busy and busy[0][0] <= s:
            heapq.heappush(free, heapq.heappop(busy)[1])
        if free:
            room = heapq.heappop(free)
        else:
            room = rooms
            rooms += 1
        result[i] = room
        heapq.heappush(busy, (e, room))
    return rooms, result


def min_rooms_sharded(shards: Sequence[Sequence[Sequence[int]]]) -> int:
    """Return the global peak when meetings are split across shards.

    Each shard emits a sorted stream of (time, net change). The streams are merged
    with a k-way merge, and all changes at one time are applied before reading.
    """
    streams: list[list[tuple[int, int]]] = []
    for shard in shards:
        deltas: dict[int, int] = defaultdict(int)
        for s, e in shard:
            deltas[s] += 1
            deltas[e] -= 1
        streams.append(sorted(deltas.items()))
    cur = best = 0
    pending_time: int | None = None
    pending = 0
    for t, d in heapq.merge(*streams):
        if pending_time is not None and t != pending_time:
            cur += pending
            best = max(best, cur)
            pending = 0
        pending_time = t
        pending += d
    if pending_time is not None:
        cur += pending
        best = max(best, cur)
    return best


# ---------------------------------------------------------------------------
# Cyclic days and daily recurring jobs
# ---------------------------------------------------------------------------


def _circle_pieces(start: int, length: int, period: int) -> list[Interval]:
    """Project [start, start + length) onto the circle [0, period)."""
    if length >= period:
        return [(0, period)]
    s = start % period
    e = s + length
    if e <= period:
        return [(s, e)]
    return [(s, period), (0, e - period)]


def min_rooms_cyclic(intervals: Iterable[Sequence[int]], period: int = 24) -> int:
    """Return the peak overlap for a schedule that repeats every `period` hours.

    An end at or before the start means the meeting crosses midnight.
    """
    pieces: list[Interval] = []
    for s, e in intervals:
        length = e - s if e > s else e - s + period
        pieces.extend(_circle_pieces(s, length, period))
    return peak_concurrency(pieces)


def _merge_intervals(intervals: Iterable[Interval]) -> list[Interval]:
    """Return the union of half-open intervals, merging touching ones."""
    out: list[list[int]] = []
    for s, e in sorted(intervals):
        if out and s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return [(s, e) for s, e in out]


def min_servers_daily(jobs: Iterable[tuple[Hashable, int, int]], period: int = 24) -> int:
    """Return the servers needed for daily jobs given as (job_id, start_hour, duration).

    Copies of the same job share a server, so each job's pieces are merged first.
    """
    by_job: dict[Hashable, list[Interval]] = defaultdict(list)
    for job_id, start, duration in jobs:
        by_job[job_id].extend(_circle_pieces(start, duration, period))
    pieces: list[Interval] = []
    for parts in by_job.values():
        pieces.extend(_merge_intervals(parts))
    return peak_concurrency(pieces)


# ---------------------------------------------------------------------------
# On-call consolidation
# ---------------------------------------------------------------------------


def _sorted_labels(labels: Iterable[Hashable]) -> list:
    """Sort names, numbers and (id, name) tuples by value, and mixed types by repr."""
    items = list(labels)
    kinds = {type(x) for x in items}
    if len(kinds) == 1 and kinds <= {str, int, tuple}:
        try:
            return sorted(items)
        except TypeError:  # tuples whose fields cannot be compared
            pass
    return sorted(items, key=lambda x: (type(x).__name__, repr(x)))


def consolidate_on_call(
    rotations: Iterable[tuple[Hashable, int, int]],
) -> list[tuple[int, int, list]]:
    """Return maximal segments (start, end, sorted labels) where the on-call set is fixed."""
    events: dict[int, list[tuple[int, Hashable]]] = defaultdict(list)
    for label, s, e in rotations:
        if s >= e:
            continue
        events[s].append((1, label))
        events[e].append((-1, label))
    active: dict[Hashable, int] = defaultdict(int)
    out: list[tuple[int, int, list]] = []
    times = sorted(events)
    for i, t in enumerate(times):
        for delta, label in events[t]:
            active[label] += delta
            if active[label] == 0:
                del active[label]
        if i + 1 == len(times) or not active:
            continue
        nxt = times[i + 1]
        names = _sorted_labels(active)
        if out and out[-1][1] == t and out[-1][2] == names:
            out[-1] = (out[-1][0], nxt, names)
        else:
            out.append((t, nxt, names))
    return out


def on_call_with_metadata(
    records: Iterable[tuple[int, str, int, int]],
) -> list[tuple[int, int, int, list[tuple[int, str]]]]:
    """Records are (employee_id, name, start, end). Return (start, end, count, people)."""
    labelled = [((eid, name), s, e) for eid, name, s, e in records]
    return [(s, e, len(p), sorted(p)) for s, e, p in consolidate_on_call(labelled)]


# ---------------------------------------------------------------------------
# Gate entry and exit
# ---------------------------------------------------------------------------


def gate_times(arrival: Sequence[int], action: Sequence[int]) -> list[int]:
    """Return the time each person passes the gate. action[i] is 0 to enter, 1 to exit.

    After an idle tick exit wins. Otherwise the direction used on the previous tick
    wins. Within a direction the smaller index goes first.
    """
    n = len(arrival)
    order = sorted(range(n), key=lambda i: (arrival[i], i))
    queues: list[list[int]] = [[], []]
    res = [0] * n
    t = 0
    last = 1
    p = 0
    done = 0
    while done < n:
        while p < n and arrival[order[p]] <= t:
            heapq.heappush(queues[action[order[p]]], order[p])
            p += 1
        if not queues[0] and not queues[1]:
            t = arrival[order[p]]
            last = 1
            continue
        side = last if queues[last] else 1 - last
        i = heapq.heappop(queues[side])
        res[i] = t
        done += 1
        last = side
        t += 1
    return res


# ---------------------------------------------------------------------------
# Common free time
# ---------------------------------------------------------------------------


def common_free_time(
    busy: dict[Hashable, Sequence[Sequence[int]]],
    attendees: Iterable[Hashable],
    window: Interval,
) -> list[Interval]:
    """Return the ranges inside window [lo, hi) where every attendee is free."""
    lo, hi = window
    union: list[Interval] = []
    for person in attendees:
        for s, e in busy.get(person, []):
            s, e = max(s, lo), min(e, hi)
            if s < e:
                union.append((s, e))
    free: list[Interval] = []
    cur = lo
    for s, e in _merge_intervals(union):
        if s > cur:
            free.append((cur, s))
        cur = max(cur, e)
    if cur < hi:
        free.append((cur, hi))
    return free


# ---------------------------------------------------------------------------
# Car rental assignment
# ---------------------------------------------------------------------------


def assign_cars(
    requests: Sequence[tuple[int, int, Hashable]], n_cars: int | None = None
) -> tuple[int, list[tuple[Hashable, int]]] | int:
    """Assign each (pickup, return, id) request to a car numbered from 1.

    Returns (cars_used, [(id, car_id)] in input order), or -1 when n_cars cars are
    not enough. A car returned at t can be picked up again at t, and the free car
    with the smallest number is used first.
    """
    order = sorted(range(len(requests)), key=lambda i: (requests[i][0], requests[i][1]))
    free_at: list[int] = []
    car_of = [0] * len(requests)
    for i in order:
        pick, ret, _ = requests[i]
        for c, t in enumerate(free_at):
            if t <= pick:
                car = c + 1
                break
        else:
            if n_cars is not None and len(free_at) == n_cars:
                return -1
            free_at.append(ret)
            car = len(free_at)
        free_at[car - 1] = ret
        car_of[i] = car
    return len(free_at), [(requests[i][2], car_of[i]) for i in range(len(requests))]


def car_order_lists(
    requests: Sequence[tuple[int, int, Hashable]],
) -> tuple[dict[Hashable, int], dict[int, list[Hashable]]]:
    """Return the reservation-to-car map and each car's rentals in pickup order."""
    result = assign_cars(requests)
    assert not isinstance(result, int)
    _, pairs = result
    res_to_car = dict(pairs)
    by_car: dict[int, list[tuple[int, Hashable]]] = defaultdict(list)
    for (pick, _, rid), (_, car) in zip(requests, pairs):
        by_car[car].append((pick, rid))
    return res_to_car, {c: [rid for _, rid in sorted(v, key=lambda x: x[0])] for c, v in by_car.items()}


# ---------------------------------------------------------------------------
# Exact concurrency
# ---------------------------------------------------------------------------


def exact_concurrency(
    meetings: Iterable[Sequence[int]], x: int
) -> tuple[int, list[Interval]]:
    """Return (max_active, merged half-open ranges where exactly x meetings are active)."""
    deltas: dict[int, int] = defaultdict(int)
    for s, e in meetings:
        deltas[s] += 1
        deltas[e] -= 1
    times = sorted(deltas)
    cur = best = 0
    out: list[Interval] = []
    for i, t in enumerate(times):
        cur += deltas[t]
        best = max(best, cur)
        if cur == x and i + 1 < len(times):
            nxt = times[i + 1]
            if out and out[-1][1] == t:
                out[-1] = (out[-1][0], nxt)
            else:
                out.append((t, nxt))
    return best, out


# ---------------------------------------------------------------------------
# Maximum-profit job scheduling (LC 1235)
# ---------------------------------------------------------------------------


def max_profit_jobs(start: Sequence[int], end: Sequence[int], profit: Sequence[int]) -> int:
    """Return the best total profit from non-overlapping jobs (weighted interval scheduling)."""
    jobs = sorted(zip(end, start, profit))
    ends = [e for e, _, _ in jobs]
    best = [0] * (len(jobs) + 1)
    for k, (e, s, p) in enumerate(jobs, start=1):
        j = bisect_right(ends, s, 0, k - 1)
        best[k] = max(best[k - 1], best[j] + p)
    return best[-1]


# ---------------------------------------------------------------------------
# CPU pool completion time
# ---------------------------------------------------------------------------


def cpu_completion_time(scheduled: Sequence[int], duration: int, k: int) -> int:
    """Return when the last task finishes on k CPUs with equal-length tasks."""
    if not scheduled:
        return 0
    free_at = [0] * min(k, len(scheduled))
    last = 0
    for s in sorted(scheduled):
        begin = max(s, free_at[0])
        finish = begin + duration
        heapq.heapreplace(free_at, finish)
        last = max(last, finish)
    return last


# ---------------------------------------------------------------------------
# Meeting Rooms III (LC 2402)
# ---------------------------------------------------------------------------


def most_booked_room(n: int, meetings: Sequence[Sequence[int]]) -> int:
    """Return the room that hosted the most meetings, preferring the smaller number on ties.

    Free rooms sit in a min-heap of room numbers and busy rooms in a min-heap of
    (end_time, room). A delayed meeting keeps its original duration.
    """
    free = list(range(n))
    heapq.heapify(free)
    busy: list[tuple[int, int]] = []
    count = [0] * n
    for s, e in sorted((m[0], m[1]) for m in meetings):
        while busy and busy[0][0] <= s:
            heapq.heappush(free, heapq.heappop(busy)[1])
        if free:
            room = heapq.heappop(free)
            heapq.heappush(busy, (e, room))
        else:
            t, room = heapq.heappop(busy)
            heapq.heappush(busy, (t + (e - s), room))
        count[room] += 1
    best = 0
    for r in range(1, n):
        if count[r] >= count[best]:
            best = r
    return best
