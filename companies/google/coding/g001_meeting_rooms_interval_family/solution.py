"""g001: Meeting Rooms and the interval scheduling family.

Every interval in this module is half-open, [start, end). A meeting that ends at t
and a meeting that starts at t never conflict. All functions use only the Python
standard library.
"""

from __future__ import annotations

import heapq
from bisect import bisect_right
from collections import defaultdict
from typing import Hashable, Iterable, Sequence

Interval = tuple[int, int]


# ---------------------------------------------------------------------------
# Base problem: Meeting Rooms II (minimum rooms) and its building blocks
# ---------------------------------------------------------------------------


def intervals_overlap(a: Sequence[int], b: Sequence[int]) -> bool:
    """Return True when two half-open intervals share at least one instant."""
    return max(a[0], b[0]) < min(a[1], b[1])


def min_meeting_rooms(intervals: Iterable[Sequence[int]]) -> int:
    """Minimum rooms so that every meeting runs (LC 253).

    Sort by start and keep a min-heap of end times for busy rooms. Before placing a
    meeting, free the room that ends earliest if it ends by the new start. The heap
    size at the end is the peak number of rooms ever open. O(n log n) time.
    """
    ordered = sorted((s, e) for s, e in intervals)
    ends: list[int] = []
    for s, e in ordered:
        if ends and ends[0] <= s:  # half-open: ending at s frees the room
            heapq.heapreplace(ends, e)
        else:
            heapq.heappush(ends, e)
    return len(ends)


def peak_concurrency(intervals: Iterable[Sequence[int]]) -> int:
    """Sweep-line form of the same answer (parking-lot variant).

    Ends sort before starts at equal times, so touching intervals do not stack.
    """
    events: list[tuple[int, int]] = []
    for s, e in intervals:
        events.append((s, 1))
        events.append((e, -1))
    events.sort()  # (t, -1) sorts before (t, +1)
    cur = best = 0
    for _, delta in events:
        cur += delta
        best = max(best, cur)
    return best


def assign_rooms(intervals: Sequence[Sequence[int]]) -> tuple[int, list[int]]:
    """Follow-up: return (room_count, room_id per input interval).

    Room ids start at 0. A freed room with the smallest id is reused first, which
    keeps the output deterministic and the room count minimal.
    """
    order = sorted(range(len(intervals)), key=lambda i: (intervals[i][0], intervals[i][1]))
    busy: list[tuple[int, int]] = []  # (end, room)
    free: list[int] = []  # room ids, min-heap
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
    """Follow-up: global peak when meetings live on many shards.

    Each shard reduces its meetings to a sorted list of (time, delta) pairs, which
    a real system would compute in parallel. The coordinator merges the sorted
    streams with a k-way merge and sweeps once. A peak cannot be computed from
    per-shard peaks alone, because shard peaks may happen at different times.
    """
    streams: list[list[tuple[int, int]]] = []
    for shard in shards:
        deltas: dict[int, int] = defaultdict(int)
        for s, e in shard:
            deltas[s] += 1
            deltas[e] -= 1
        streams.append(sorted(deltas.items()))
    cur = best = 0
    merged = heapq.merge(*streams)
    pending_time: int | None = None
    pending = 0
    for t, d in merged:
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
# Variant 2 and 3: cyclic 24-hour time and daily recurring jobs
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
    """Peak concurrency on a schedule that repeats every `period` hours.

    Each interval is (start, end) with 0 <= start < period. When end <= start the
    meeting crosses midnight, so (22, 2) means 22:00 to 02:00 the next day. End may
    also exceed period, so (22, 26) means the same thing. An interval of length 0 is
    read as "ends at its start the next day", which is a full day.
    """
    pieces: list[Interval] = []
    for s, e in intervals:
        length = e - s if e > s else e - s + period
        pieces.extend(_circle_pieces(s, length, period))
    return peak_concurrency(pieces)


def min_servers_daily(jobs: Iterable[tuple[Hashable, int, int]], period: int = 24) -> int:
    """Daily recurring jobs (job_id, start_hour, duration_hours).

    Copies of the same job may share a server, so a job counts once at any instant
    even if yesterday's copy still runs. A job whose duration is at least `period`
    covers the whole circle and so occupies a server of its own all day.
    """
    by_job: dict[Hashable, list[Interval]] = defaultdict(list)
    for job_id, start, duration in jobs:
        by_job[job_id].extend(_circle_pieces(start, duration, period))
    pieces: list[Interval] = []
    for parts in by_job.values():
        pieces.extend(_merge_intervals(parts))  # one job never counts twice
    return peak_concurrency(pieces)


def _merge_intervals(intervals: Iterable[Interval]) -> list[Interval]:
    """Union of half-open intervals. Touching intervals merge."""
    out: list[list[int]] = []
    for s, e in sorted(intervals):
        if out and s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return [(s, e) for s, e in out]


# ---------------------------------------------------------------------------
# Variants 4 and 5: on-call rotation consolidation (with optional metadata)
# ---------------------------------------------------------------------------


def consolidate_on_call(
    rotations: Iterable[tuple[Hashable, int, int]],
) -> list[tuple[int, int, list]]:
    """Return maximal segments (start, end, sorted active labels).

    Gaps with nobody on call are skipped. Two touching segments with the same set
    of people merge into one. Labels may be names or (id, name) tuples, so the same
    code serves the metadata variant. Time is O(E log E) for the sweep plus the sort of the
    active labels in each segment, O(a log a) for a segment with a active labels.
    """
    events: dict[int, list[tuple[int, Hashable]]] = defaultdict(list)
    for label, s, e in rotations:
        if s >= e:
            continue
        events[s].append((1, label))
        events[e].append((-1, label))
    active: dict[Hashable, int] = defaultdict(int)  # label -> open shift count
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


def on_call_with_metadata(
    records: Iterable[tuple[int, str, int, int]],
) -> list[tuple[int, int, int, list[tuple[int, str]]]]:
    """Records are (employee_id, name, start, end). Return (start, end, count, people)."""
    labelled = [((eid, name), s, e) for eid, name, s, e in records]
    return [(s, e, len(p), sorted(p)) for s, e, p in consolidate_on_call(labelled)]


# ---------------------------------------------------------------------------
# Variant 6: gate entry and exit with tie-break rules
# ---------------------------------------------------------------------------


def gate_times(arrival: Sequence[int], action: Sequence[int]) -> list[int]:
    """One person passes the gate per tick. action[i] is 0 for enter, 1 for exit.

    If the gate was idle on the previous tick (or this is the first tick), exit
    wins. If it was used to enter, enter wins. If it was used to exit, exit wins.
    Inside a group the smaller index goes first. Returns the pass time per person.
    """
    n = len(arrival)
    order = sorted(range(n), key=lambda i: (arrival[i], i))
    queues: list[list[int]] = [[], []]  # heaps of (index) for enter, exit
    res = [0] * n
    t = 0
    last = 1  # 1 means exit wins; idle and exit both give exit priority
    p = 0
    done = 0
    while done < n:
        while p < n and arrival[order[p]] <= t:
            heapq.heappush(queues[action[order[p]]], order[p])
            p += 1
        if not queues[0] and not queues[1]:
            t = arrival[order[p]]  # jump over idle time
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
# Variant 7: common free time for a set of attendees
# ---------------------------------------------------------------------------


def common_free_time(
    busy: dict[Hashable, Sequence[Sequence[int]]],
    attendees: Iterable[Hashable],
    window: Interval,
) -> list[Interval]:
    """Ranges inside window [lo, hi) where every requested attendee is free.

    Union all busy intervals of the attendees, then take the complement inside the
    window. An attendee with no calendar entry is treated as free all day.
    """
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
# Variant 8: car rental assignment with an optional fleet cap
# ---------------------------------------------------------------------------


def assign_cars(
    requests: Sequence[tuple[int, int, Hashable]], n_cars: int | None = None
) -> tuple[int, list[tuple[Hashable, int]]] | int:
    """Assign each (pickup, return, id) to a car numbered from 1.

    Returns (cars_used, [(id, car_id)] in input order), or -1 when the fleet cap
    n_cars is too small. A car returned at t can be picked up at t. The smallest
    free car id is reused first.
    """
    order = sorted(range(len(requests)), key=lambda i: (requests[i][0], requests[i][1]))
    busy: list[tuple[int, int]] = []  # (return_time, car_id)
    free: list[int] = []
    used = 0
    car_of = [0] * len(requests)
    for i in order:
        pick, ret, _ = requests[i]
        while busy and busy[0][0] <= pick:
            heapq.heappush(free, heapq.heappop(busy)[1])
        if free:
            car = heapq.heappop(free)
        else:
            if n_cars is not None and used == n_cars:
                return -1
            used += 1
            car = used
        car_of[i] = car
        heapq.heappush(busy, (ret, car))
    return used, [(requests[i][2], car_of[i]) for i in range(len(requests))]


def car_order_lists(
    requests: Sequence[tuple[int, int, Hashable]],
) -> tuple[dict[Hashable, int], dict[int, list[Hashable]]]:
    """Newer phrasing: reservation -> car map plus each car's ordered rental record."""
    result = assign_cars(requests)
    assert not isinstance(result, int)
    _, pairs = result
    res_to_car = dict(pairs)
    by_car: dict[int, list[tuple[int, Hashable]]] = defaultdict(list)
    for (pick, _, rid), (_, car) in zip(requests, pairs):
        by_car[car].append((pick, rid))
    return res_to_car, {c: [rid for _, rid in sorted(v, key=lambda x: x[0])] for c, v in by_car.items()}


# ---------------------------------------------------------------------------
# Variant 9: maximum concurrency and maximal ranges with exactly X active
# ---------------------------------------------------------------------------


def exact_concurrency(
    meetings: Iterable[Sequence[int]], x: int
) -> tuple[int, list[Interval]]:
    """Return (max_active, merged half-open ranges where exactly x are active).

    All events that share a time are applied together before the count is read, so
    a meeting ending at t and one starting at t never inflate the count.
    """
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
# Variant 10: maximum-profit job scheduling (LC 1235)
# ---------------------------------------------------------------------------


def max_profit_jobs(start: Sequence[int], end: Sequence[int], profit: Sequence[int]) -> int:
    """Weighted interval scheduling. A job ending at t is compatible with one starting at t.

    Sort jobs by end time. best[k] is the best profit using the first k jobs. For
    job k, binary search the last job whose end is at most its start.
    """
    jobs = sorted(zip(end, start, profit))
    ends = [e for e, _, _ in jobs]
    best = [0] * (len(jobs) + 1)
    for k, (e, s, p) in enumerate(jobs, start=1):
        j = bisect_right(ends, s, 0, k - 1)  # jobs[0..j-1] end <= s
        best[k] = max(best[k - 1], best[j] + p)
    return best[-1]


# ---------------------------------------------------------------------------
# Variant 11: CPU pool completion time
# ---------------------------------------------------------------------------


def cpu_completion_time(scheduled: Sequence[int], duration: int, k: int) -> int:
    """Time the last task finishes when k CPUs run equal-length tasks with no preemption."""
    if not scheduled:
        return 0
    free_at = [0] * min(k, len(scheduled))  # min-heap of CPU free times
    last = 0
    for s in sorted(scheduled):
        begin = max(s, free_at[0])
        finish = begin + duration
        heapq.heapreplace(free_at, finish)
        last = max(last, finish)
    return last


# ---------------------------------------------------------------------------
# Variant 12: Meeting Rooms III (LC 2402, standard rules)
# ---------------------------------------------------------------------------


def most_booked_room(n: int, meetings: Sequence[Sequence[int]]) -> int:
    """Room that hosts the most meetings, ties broken by the smaller room number.

    Keep a heap of free room numbers and a heap of (end_time, room) for busy rooms.
    A delayed meeting keeps its duration and starts when the earliest room frees.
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
            t, room = heapq.heappop(busy)  # earliest end, then smallest room
            heapq.heappush(busy, (t + (e - s), room))
        count[room] += 1
    return max(range(n), key=lambda r: (count[r], -r))
