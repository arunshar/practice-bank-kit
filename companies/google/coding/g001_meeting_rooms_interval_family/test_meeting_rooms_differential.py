"""Brute-force checks for the meeting-rooms family.

The oracles count overlaps directly. They do not use heaps or sweep compression.
"""
from __future__ import annotations

import random
import unittest

SEED = 20261211


def _active(intervals, t):
    return sum(1 for s, e in intervals if s <= t < e)


def _event_times(intervals):
    return sorted({s for s, e in intervals} | {e for s, e in intervals})


def oracle_min_rooms(intervals):
    if not intervals:
        return 0
    return max(_active(intervals, s) for s, _ in intervals)


def oracle_overlap(a, b):
    return max(a[0], b[0]) < min(a[1], b[1])


def oracle_assign(intervals):
    order = sorted(range(len(intervals)), key=lambda i: (intervals[i][0], intervals[i][1], i))
    end_of = []
    result = [-1] * len(intervals)
    for i in order:
        s, e = intervals[i]
        room = None
        for r, end in enumerate(end_of):
            if end <= s:
                room = r
                end_of[r] = e
                break
        if room is None:
            room = len(end_of)
            end_of.append(e)
        result[i] = room
    return len(end_of), result


def oracle_cyclic(intervals, period):
    pieces = []
    for s, e in intervals:
        length = e - s if e > s else e - s + period
        if length >= period:
            pieces.append((0, period))
            continue
        s = s % period
        end = s + length
        if end <= period:
            pieces.append((s, end))
        else:
            pieces.append((s, period))
            pieces.append((0, end - period))
    return oracle_min_rooms(pieces)


def oracle_daily(jobs, period):
    by_job = {}
    for job_id, start, duration in jobs:
        by_job.setdefault(job_id, []).append((start, duration))
    pieces = []
    for parts in by_job.values():
        raw = []
        for start, duration in parts:
            if duration >= period:
                raw.append((0, period))
                continue
            s = start % period
            end = s + duration
            if end <= period:
                raw.append((s, end))
            else:
                raw.append((s, period))
                raw.append((0, end - period))
        raw.sort()
        merged = []
        for s, e in raw:
            if merged and s <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], e))
            else:
                merged.append((s, e))
        pieces.extend(merged)
    return oracle_min_rooms(pieces)


def oracle_on_call(rotations):
    events = {}
    for label, s, e in rotations:
        if s >= e:
            continue
        events.setdefault(s, []).append((1, label))
        events.setdefault(e, []).append((-1, label))
    active = {}
    out = []
    times = sorted(events)
    for i, t in enumerate(times):
        for delta, label in events[t]:
            active[label] = active.get(label, 0) + delta
            if active[label] == 0:
                del active[label]
        if i + 1 == len(times) or not active:
            continue
        nxt = times[i + 1]
        names = sorted(active, key=lambda x: (type(x).__name__, repr(x)))
        if out and out[-1][1] == t and out[-1][2] == names:
            out[-1] = (out[-1][0], nxt, names)
        else:
            out.append((t, nxt, names))
    return out


def oracle_gate(arrival, action):
    n = len(arrival)
    waiting = [[], []]
    arrived = [False] * n
    res = [0] * n
    t = 0
    last = 1
    done = 0
    while done < n:
        for i in range(n):
            if not arrived[i] and arrival[i] <= t:
                waiting[action[i]].append(i)
                arrived[i] = True
        if not waiting[0] and not waiting[1]:
            t = min(arrival[i] for i in range(n) if not arrived[i])
            last = 1
            continue
        side = last if waiting[last] else 1 - last
        waiting[side].sort()
        i = waiting[side].pop(0)
        res[i] = t
        done += 1
        last = side
        t += 1
    return res


def oracle_free(busy, attendees, window):
    lo, hi = window
    spans = []
    for person in attendees:
        for s, e in busy.get(person, []):
            s, e = max(s, lo), min(e, hi)
            if s < e:
                spans.append((s, e))
    spans.sort()
    merged = []
    for s, e in spans:
        if merged and s <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], e))
        else:
            merged.append((s, e))
    free = []
    cur = lo
    for s, e in merged:
        if s > cur:
            free.append((cur, s))
        cur = max(cur, e)
    if cur < hi:
        free.append((cur, hi))
    return free


def oracle_cars(requests, n_cars):
    order = sorted(range(len(requests)), key=lambda i: (requests[i][0], requests[i][1], i))
    end_of = []
    car_of = [0] * len(requests)
    for i in order:
        pick, ret, _ = requests[i]
        car = None
        for c, end in enumerate(end_of, start=1):
            if end <= pick:
                car = c
                end_of[c - 1] = ret
                break
        if car is None:
            if n_cars is not None and len(end_of) == n_cars:
                return -1
            end_of.append(ret)
            car = len(end_of)
        car_of[i] = car
    return len(end_of), [(requests[i][2], car_of[i]) for i in range(len(requests))]


def oracle_exact(meetings, x):
    events = _event_times(meetings)
    best = 0
    out = []
    for i, t in enumerate(events):
        c = _active(meetings, t)
        best = max(best, c)
        if c == x and i + 1 < len(events):
            nxt = events[i + 1]
            if out and out[-1][1] == t:
                out[-1] = (out[-1][0], nxt)
            else:
                out.append((t, nxt))
    return best, out


def oracle_profit(start, end, profit):
    n = len(start)
    best = 0
    for mask in range(1 << n):
        jobs = [i for i in range(n) if mask & (1 << i)]
        jobs.sort(key=lambda i: end[i])
        ok = True
        total = 0
        last = None
        for i in jobs:
            if last is not None and start[i] < last:
                ok = False
                break
            total += profit[i]
            last = end[i]
        if ok:
            best = max(best, total)
    return best


def oracle_cpu(scheduled, duration, k):
    if not scheduled:
        return 0
    free = [0] * min(k, len(scheduled))
    last = 0
    for s in sorted(scheduled):
        j = free.index(min(free))
        begin = max(s, free[j])
        free[j] = begin + duration
        last = max(last, free[j])
    return last


def oracle_most_booked(n, meetings):
    free = set(range(n))
    busy = []
    count = [0] * n
    for s, e in sorted((m[0], m[1]) for m in meetings):
        still = []
        for end, room in busy:
            if end <= s:
                free.add(room)
            else:
                still.append((end, room))
        busy = still
        dur = e - s
        if free:
            room = min(free)
            free.remove(room)
            finish = e
        else:
            end, room = min(busy)
            busy.remove((end, room))
            finish = end + dur
        busy.append((finish, room))
        count[room] += 1
    return max(range(n), key=lambda r: (count[r], -r))


def _shrink(items, fails):
    items = list(items)
    changed = True
    while changed:
        changed = False
        for i in range(len(items)):
            trial = items[:i] + items[i + 1:]
            if fails(trial):
                items = trial
                changed = True
                break
    return items


class MeetingRoomsDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        def interval(span=12):
            a = rng.randint(-3, span)
            b = rng.randint(a + 1, span + 4)
            return (a, b)

        explicit = [
            [],
            [(0, 1)],
            [(0, 5), (0, 5)],
            [(1, 2), (2, 3)],
            [(0, 30), (5, 10), (15, 20)],
            [(-5, -1), (-3, 0)],
            [(10**9 - 5, 10**9)],
        ]
        for iv in explicit:
            self.assertEqual(solution.min_meeting_rooms(iv), oracle_min_rooms(iv), iv)
            self.assertEqual(solution.peak_concurrency(iv), oracle_min_rooms(iv), iv)
            checked += 2

        while checked < 500:
            kind = checked % 12
            if kind in (0, 1):
                iv = [interval() for _ in range(rng.randint(0, 7))]
                got_m = solution.min_meeting_rooms(iv)
                want_m = oracle_min_rooms(iv)
                if got_m != want_m:
                    small = _shrink(iv, lambda xs: solution.min_meeting_rooms(xs) != oracle_min_rooms(xs))
                    self.fail(f"min_meeting_rooms seed {SEED} minimal {small}")
                got_p = solution.peak_concurrency(iv)
                if got_p != want_m:
                    small = _shrink(iv, lambda xs: solution.peak_concurrency(xs) != oracle_min_rooms(xs))
                    self.fail(f"peak_concurrency seed {SEED} minimal {small}")
                got_a = solution.assign_rooms(iv)
                want_a = oracle_assign(iv)
                if got_a != want_a:
                    small = _shrink(iv, lambda xs: solution.assign_rooms(xs) != oracle_assign(xs))
                    self.fail(f"assign_rooms seed {SEED} minimal {small}")
                shards = [iv[: len(iv) // 2], iv[len(iv) // 2:]]
                if solution.min_rooms_sharded(shards) != oracle_min_rooms(iv):
                    self.fail(f"min_rooms_sharded seed {SEED} {iv}")
                checked += 4
            elif kind == 2:
                a, b = interval(8), interval(8)
                if solution.intervals_overlap(a, b) != oracle_overlap(a, b):
                    self.fail(f"intervals_overlap seed {SEED} {(a, b)}")
                checked += 1
            elif kind == 3:
                period = rng.choice((4, 6, 8))
                iv = []
                for _ in range(rng.randint(0, 5)):
                    s = rng.randint(0, period - 1)
                    e = rng.randint(0, period + 3)
                    iv.append((s, e))
                if solution.min_rooms_cyclic(iv, period) != oracle_cyclic(iv, period):
                    small = _shrink(iv, lambda xs: solution.min_rooms_cyclic(xs, period) != oracle_cyclic(xs, period))
                    self.fail(f"min_rooms_cyclic seed {SEED} period {period} minimal {small}")
                checked += 1
            elif kind == 4:
                period = 6
                jobs = []
                for _ in range(rng.randint(0, 5)):
                    jobs.append((rng.choice("ab"), rng.randint(0, 5), rng.randint(1, 8)))
                if solution.min_servers_daily(jobs, period) != oracle_daily(jobs, period):
                    self.fail(f"min_servers_daily seed {SEED} {jobs}")
                checked += 1
            elif kind == 5:
                rot = []
                for _ in range(rng.randint(0, 5)):
                    s = rng.randint(0, 8)
                    rot.append((rng.choice("ABC"), s, s + rng.randint(0, 5)))
                if solution.consolidate_on_call(rot) != oracle_on_call(rot):
                    small = _shrink(rot, lambda xs: solution.consolidate_on_call(xs) != oracle_on_call(xs))
                    self.fail(f"consolidate_on_call seed {SEED} minimal {small}")
                checked += 1
            elif kind == 6:
                n = rng.randint(0, 5)
                arrival = [rng.randint(0, 6) for _ in range(n)]
                action = [rng.randint(0, 1) for _ in range(n)]
                if solution.gate_times(arrival, action) != oracle_gate(arrival, action):
                    self.fail(f"gate_times seed {SEED} {(arrival, action)}")
                checked += 1
            elif kind == 7:
                people = ["a", "b"]
                busy = {}
                for p in people:
                    busy[p] = [interval(8) for _ in range(rng.randint(0, 3))]
                window = (0, 10)
                attendees = people[: rng.randint(0, 2)]
                if solution.common_free_time(busy, attendees, window) != oracle_free(busy, attendees, window):
                    self.fail(f"common_free_time seed {SEED} {(busy, attendees, window)}")
                checked += 1
            elif kind == 8:
                req = []
                for i in range(rng.randint(0, 5)):
                    s = rng.randint(0, 8)
                    req.append((s, s + rng.randint(1, 4), 100 + i))
                cap = rng.choice((None, 1, 2, 3))
                if solution.assign_cars(req, cap) != oracle_cars(req, cap):
                    small = _shrink(req, lambda xs: solution.assign_cars(xs, cap) != oracle_cars(xs, cap))
                    self.fail(f"assign_cars seed {SEED} cap {cap} minimal {small}")
                checked += 1
            elif kind == 9:
                iv = [interval(10) for _ in range(rng.randint(0, 6))]
                x = rng.randint(0, max(1, len(iv)))
                if solution.exact_concurrency(iv, x) != oracle_exact(iv, x):
                    small = _shrink(iv, lambda xs: solution.exact_concurrency(xs, x) != oracle_exact(xs, x))
                    self.fail(f"exact_concurrency seed {SEED} x {x} minimal {small}")
                checked += 1
            elif kind == 10:
                n = rng.randint(0, 8)
                start, end, profit = [], [], []
                for _ in range(n):
                    s = rng.randint(-2, 8)
                    start.append(s)
                    end.append(s + rng.randint(1, 5))
                    profit.append(rng.randint(-3, 9))
                if solution.max_profit_jobs(start, end, profit) != oracle_profit(start, end, profit):
                    self.fail(f"max_profit_jobs seed {SEED} {(start, end, profit)}")
                checked += 1
            else:
                starts = [rng.randint(0, 8) for _ in range(rng.randint(0, 6))]
                duration = rng.randint(1, 5)
                k = rng.randint(1, 4)
                if solution.cpu_completion_time(starts, duration, k) != oracle_cpu(starts, duration, k):
                    self.fail(f"cpu_completion_time seed {SEED} {(starts, duration, k)}")
                n = rng.randint(1, 3)
                meetings = [interval(8) for _ in range(rng.randint(0, 5))]
                if solution.most_booked_room(n, meetings) != oracle_most_booked(n, meetings):
                    small = _shrink(
                        meetings,
                        lambda xs: solution.most_booked_room(n, xs) != oracle_most_booked(n, xs),
                    )
                    self.fail(f"most_booked_room seed {SEED} n {n} minimal {small}")
                checked += 2


if __name__ == "__main__":
    unittest.main()
