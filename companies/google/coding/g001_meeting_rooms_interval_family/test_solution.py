"""Tests for g001. Run with: practicebank test g001 --target solution"""

from __future__ import annotations

import random
import unittest
from itertools import combinations

from solution import (
    assign_cars,
    assign_rooms,
    car_order_lists,
    common_free_time,
    consolidate_on_call,
    cpu_completion_time,
    exact_concurrency,
    gate_times,
    intervals_overlap,
    max_profit_jobs,
    min_meeting_rooms,
    min_rooms_cyclic,
    min_rooms_sharded,
    min_servers_daily,
    most_booked_room,
    on_call_with_metadata,
    peak_concurrency,
)


# ----------------------------- brute forces --------------------------------


def brute_peak(intervals):
    """Count active intervals on every unit cell [t, t+1) of an integer timeline."""
    if not intervals:
        return 0
    lo = min(s for s, _ in intervals)
    hi = max(e for _, e in intervals)
    return max([sum(1 for s, e in intervals if s <= t < e) for t in range(lo, hi)] + [0])


def brute_cyclic(intervals, period=24):
    """Unroll three days and count coverage in the middle day."""
    copies = []
    for s, e in intervals:
        length = e - s if e > s else e - s + period
        for d in range(-2, 3):
            copies.append((s + d * period, s + d * period + length))
    return max(sum(1 for s, e in copies if s <= t < e) for t in range(period, 2 * period))


def brute_daily(jobs, period=24):
    best = 0
    for t in range(period, 2 * period):
        active = set()
        for jid, s, dur in jobs:
            for d in range(-5, 3):
                if s + d * period <= t < s + d * period + dur:
                    active.add(jid)
        best = max(best, len(active))
    return best


def brute_on_call(rotations):
    if not rotations:
        return []
    lo = min(s for _, s, _ in rotations)
    hi = max(e for _, _, e in rotations)
    out = []
    for t in range(lo, hi):
        names = sorted({n for n, s, e in rotations if s <= t < e})
        if not names:
            continue
        if out and out[-1][1] == t and out[-1][2] == names:
            out[-1] = (out[-1][0], t + 1, names)
        else:
            out.append((t, t + 1, names))
    return out


def brute_exact(meetings, x):
    lo = min(s for s, _ in meetings)
    hi = max(e for _, e in meetings)
    best = 0
    out = []
    for t in range(lo, hi):
        c = sum(1 for s, e in meetings if s <= t < e)
        best = max(best, c)
        if c == x:
            if out and out[-1][1] == t:
                out[-1] = (out[-1][0], t + 1)
            else:
                out.append((t, t + 1))
    return best, out


def brute_free(busy, attendees, window):
    lo, hi = window
    out = []
    for t in range(lo, hi):
        if all(not (s <= t < e) for p in attendees for s, e in busy.get(p, [])):
            if out and out[-1][1] == t:
                out[-1] = (out[-1][0], t + 1)
            else:
                out.append((t, t + 1))
    return out


def brute_gate(arrival, action):
    n = len(arrival)
    res = [None] * n
    t = 0
    prev = None  # None idle, 0 enter, 1 exit
    while any(r is None for r in res):
        waiting = [i for i in range(n) if res[i] is None and arrival[i] <= t]
        if not waiting:
            prev = None
            t += 1
            continue
        want = 1 if prev in (None, 1) else 0
        group = [i for i in waiting if action[i] == want] or waiting
        i = min(group)
        res[i] = t
        prev = action[i]
        t += 1
    return res


def brute_profit(start, end, profit):
    n = len(start)
    best = 0
    for r in range(n + 1):
        for combo in combinations(range(n), r):
            ok = all(
                end[a] <= start[b] or end[b] <= start[a]
                for a, b in combinations(combo, 2)
            )
            if ok:
                best = max(best, sum(profit[i] for i in combo))
    return best


def brute_cpu(scheduled, duration, k):
    """Tick-by-tick simulation with a FIFO queue of waiting tasks."""
    if not scheduled:
        return 0
    pending = sorted(scheduled)
    cpus = [0] * k  # time each CPU becomes free
    last = 0
    t = 0
    queue = []
    idx = 0
    while idx < len(pending) or queue:
        while idx < len(pending) and pending[idx] <= t:
            queue.append(pending[idx])
            idx += 1
        for c in range(k):
            if queue and cpus[c] <= t:
                queue.pop(0)
                cpus[c] = t + duration
                last = max(last, t + duration)
        t += 1
    return last


def brute_most_booked(n, meetings):
    free_at = [0] * n
    count = [0] * n
    for s, e in sorted(meetings):
        avail = [r for r in range(n) if free_at[r] <= s]
        if avail:
            r = avail[0]
            free_at[r] = e
        else:
            r = min(range(n), key=lambda x: (free_at[x], x))
            free_at[r] = free_at[r] + (e - s)
        count[r] += 1
    m = max(count)
    return count.index(m)


def rand_intervals(rng, n, hi=30, maxlen=8):
    out = []
    for _ in range(n):
        s = rng.randint(0, hi)
        out.append((s, s + rng.randint(1, maxlen)))
    return out


def rooms_valid(intervals, rooms):
    for i, j in combinations(range(len(intervals)), 2):
        if rooms[i] == rooms[j] and intervals_overlap(intervals[i], intervals[j]):
            return False
    return True


# ------------------------------- base --------------------------------------


class TestBase(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(min_meeting_rooms([[0, 30], [5, 10], [15, 20]]), 2)
        self.assertEqual(min_meeting_rooms([[7, 10], [2, 4]]), 1)
        self.assertEqual(peak_concurrency([[0, 30], [5, 10], [15, 20]]), 2)

    def test_overlap_example(self):
        self.assertTrue(intervals_overlap([1, 5], [4, 7]))
        self.assertFalse(intervals_overlap([1, 5], [5, 7]))
        self.assertTrue(intervals_overlap([1, 10], [3, 4]))

    def test_edges(self):
        self.assertEqual(min_meeting_rooms([]), 0)
        self.assertEqual(peak_concurrency([]), 0)
        self.assertEqual(min_meeting_rooms([[3, 4]]), 1)
        self.assertEqual(min_meeting_rooms([[1, 2], [2, 3], [3, 4]]), 1)  # touching
        self.assertEqual(min_meeting_rooms([[1, 5]] * 4), 4)  # identical ties
        big = 10**9
        self.assertEqual(min_meeting_rooms([[0, big], [big - 1, big], [big, 2 * big]]), 2)

    def test_assignment(self):
        meetings = [(0, 30), (5, 10), (15, 20)]
        count, rooms = assign_rooms(meetings)
        self.assertEqual(count, 2)
        self.assertEqual(rooms, [0, 1, 1])
        self.assertEqual(assign_rooms([]), (0, []))

    def test_sharded(self):
        self.assertEqual(min_rooms_sharded([[(0, 30)], [(5, 10)], [(15, 20)]]), 2)
        self.assertEqual(min_rooms_sharded([[(0, 5)], [(5, 9)]]), 1)
        self.assertEqual(min_rooms_sharded([]), 0)

    def test_random(self):
        rng = random.Random(1)
        for _ in range(300):
            iv = rand_intervals(rng, rng.randint(0, 12))
            expect = brute_peak(iv)
            self.assertEqual(min_meeting_rooms(iv), expect)
            self.assertEqual(peak_concurrency(iv), expect)
            count, rooms = assign_rooms(iv)
            self.assertEqual(count, expect)
            self.assertTrue(rooms_valid(iv, rooms))
            shards = [[], [], []]
            for m in iv:
                shards[rng.randrange(3)].append(m)
            self.assertEqual(min_rooms_sharded(shards), expect)


# ----------------------------- variants ------------------------------------


class TestCyclicAndDaily(unittest.TestCase):
    def test_cyclic_basic(self):
        self.assertEqual(min_rooms_cyclic([(22, 2), (1, 3)]), 2)
        self.assertEqual(min_rooms_cyclic([(22, 2), (2, 22)]), 1)
        self.assertEqual(min_rooms_cyclic([(22, 26), (0, 1)]), 2)
        self.assertEqual(min_rooms_cyclic([]), 0)

    def test_long_running_job_example(self):
        # A 36-hour daily job needs a server of its own every hour of the day.
        self.assertEqual(min_servers_daily([("J", 0, 36)]), 1)
        self.assertEqual(min_servers_daily([("J", 0, 36), ("K", 5, 2)]), 2)
        # Copies of one job overlap with each other but still use one server.
        self.assertEqual(min_servers_daily([("J", 20, 30)]), 1)

    def test_random(self):
        rng = random.Random(2)
        for _ in range(150):
            iv = [(rng.randrange(24), rng.randrange(24)) for _ in range(rng.randint(1, 7))]
            self.assertEqual(min_rooms_cyclic(iv), brute_cyclic(iv))
            jobs = [(rng.randrange(4), rng.randrange(24), rng.randint(1, 60))
                    for _ in range(rng.randint(1, 6))]
            self.assertEqual(min_servers_daily(jobs), brute_daily(jobs))


class TestOnCall(unittest.TestCase):
    def test_example(self):
        rot = [("A", 10, 50), ("B", 20, 60), ("C", 30, 40), ("D", 30, 40)]
        self.assertEqual(
            consolidate_on_call(rot),
            [
                (10, 20, ["A"]),
                (20, 30, ["A", "B"]),
                (30, 40, ["A", "B", "C", "D"]),
                (40, 50, ["A", "B"]),
                (50, 60, ["B"]),
            ],
        )

    def test_gap_and_merge(self):
        self.assertEqual(consolidate_on_call([("A", 0, 5), ("A", 5, 9)]), [(0, 9, ["A"])])
        self.assertEqual(
            consolidate_on_call([("A", 0, 2), ("B", 5, 6)]),
            [(0, 2, ["A"]), (5, 6, ["B"])],
        )
        self.assertEqual(consolidate_on_call([]), [])

    def test_on_call_names_are_alphabetical(self):
        # repr() switches quote characters for a name with an apostrophe.
        self.assertEqual(
            consolidate_on_call([("Aaron", 0, 1), ("O'Neil", 0, 1), ("Zed", 0, 1)]),
            [(0, 1, ["Aaron", "O'Neil", "Zed"])],
        )
        self.assertEqual(consolidate_on_call([(10, 0, 1), (9, 0, 1)]), [(0, 1, [9, 10])])
        # Labels that cannot be compared still get one fixed order.
        self.assertEqual(consolidate_on_call([("a", 0, 1), (1, 0, 1)]), [(0, 1, [1, "a"])])
        mixed = [((1, None), 0, 1), ((1, "a"), 0, 1)]
        self.assertEqual(consolidate_on_call(mixed), consolidate_on_call(mixed[::-1]))

    def test_metadata(self):
        rec = [(1, "Ana", 10, 50), (2, "Bo", 20, 60)]
        self.assertEqual(
            on_call_with_metadata(rec),
            [
                (10, 20, 1, [(1, "Ana")]),
                (20, 50, 2, [(1, "Ana"), (2, "Bo")]),
                (50, 60, 1, [(2, "Bo")]),
            ],
        )

    def test_random(self):
        rng = random.Random(3)
        for _ in range(200):
            rot = [(rng.choice("ABCD"), *iv) for iv in rand_intervals(rng, rng.randint(0, 7))]
            self.assertEqual(consolidate_on_call(rot), brute_on_call(rot))


class TestGate(unittest.TestCase):
    def test_lc_style(self):
        self.assertEqual(gate_times([0, 1, 1, 2, 4], [0, 1, 0, 0, 1]), [0, 3, 1, 2, 4])
        self.assertEqual(gate_times([0, 0, 0], [1, 0, 1]), [0, 2, 1])
        self.assertEqual(gate_times([], []), [])
        self.assertEqual(gate_times([7], [0]), [7])

    def test_random(self):
        rng = random.Random(4)
        for _ in range(300):
            n = rng.randint(1, 8)
            arr = [rng.randint(0, 10) for _ in range(n)]
            act = [rng.randint(0, 1) for _ in range(n)]
            self.assertEqual(gate_times(arr, act), brute_gate(arr, act))


class TestFreeTime(unittest.TestCase):
    def test_basic(self):
        busy = {"a": [(9, 10), (12, 13)], "b": [(9, 11)], "c": [(0, 24)]}
        self.assertEqual(common_free_time(busy, ["a", "b"], (8, 18)), [(8, 9), (11, 12), (13, 18)])
        self.assertEqual(common_free_time(busy, ["c"], (8, 18)), [])
        self.assertEqual(common_free_time(busy, [], (8, 18)), [(8, 18)])
        self.assertEqual(common_free_time(busy, ["zed"], (8, 18)), [(8, 18)])

    def test_random(self):
        rng = random.Random(5)
        for _ in range(200):
            busy = {p: rand_intervals(rng, rng.randint(0, 4)) for p in "pqr"}
            who = rng.sample("pqr", rng.randint(0, 3))
            self.assertEqual(common_free_time(busy, who, (0, 40)), brute_free(busy, who, (0, 40)))


class TestCars(unittest.TestCase):
    def test_example(self):
        req = [(1, 5, 101), (5, 8, 102), (2, 6, 103), (8, 10, 104)]
        self.assertEqual(assign_cars(req, 2), (2, [(101, 1), (102, 1), (103, 2), (104, 1)]))
        self.assertEqual(assign_cars(req, 1), -1)

    def test_order_lists(self):
        req = [(1, 5, 101), (5, 8, 102), (2, 6, 103), (8, 10, 104)]
        mapping, lists = car_order_lists(req)
        self.assertEqual(mapping, {101: 1, 102: 1, 103: 2, 104: 1})
        self.assertEqual(lists, {1: [101, 102, 104], 2: [103]})
        self.assertEqual(len(lists), 2)  # final fleet size follow-up

    def test_edges(self):
        self.assertEqual(assign_cars([], 3), (0, []))
        self.assertEqual(assign_cars([(0, 10**9, "x")], 1), (1, [("x", 1)]))

    def test_random(self):
        rng = random.Random(6)
        for _ in range(250):
            iv = rand_intervals(rng, rng.randint(1, 10))
            req = [(s, e, i) for i, (s, e) in enumerate(iv)]
            need = brute_peak(iv)
            cap = rng.randint(1, 6)
            got = assign_cars(req, cap)
            if need > cap:
                self.assertEqual(got, -1)
                continue
            used, pairs = got
            self.assertEqual(used, need)
            cars = [c for _, c in pairs]
            self.assertTrue(all(1 <= c <= cap for c in cars))
            self.assertTrue(rooms_valid(iv, cars))


class TestExactConcurrency(unittest.TestCase):
    def test_example(self):
        self.assertEqual(exact_concurrency([(1, 5), (2, 6), (5, 8)], 2), (2, [(2, 6)]))

    def test_edges(self):
        self.assertEqual(exact_concurrency([(0, 4)], 1), (1, [(0, 4)]))
        self.assertEqual(exact_concurrency([(0, 4)], 2), (1, []))
        self.assertEqual(exact_concurrency([(0, 3), (3, 6)], 1), (1, [(0, 6)]))
        self.assertEqual(exact_concurrency([(0, 10**9), (0, 10**9)], 2), (2, [(0, 10**9)]))

    def test_random(self):
        rng = random.Random(7)
        for _ in range(300):
            iv = rand_intervals(rng, rng.randint(1, 9))
            x = rng.randint(1, len(iv))
            self.assertEqual(exact_concurrency(iv, x), brute_exact(iv, x))


class TestProfit(unittest.TestCase):
    def test_known(self):
        self.assertEqual(max_profit_jobs([1, 2, 3, 3], [3, 4, 5, 6], [50, 10, 40, 70]), 120)
        self.assertEqual(max_profit_jobs([1, 2, 3, 4, 6], [3, 5, 10, 6, 9], [20, 20, 100, 70, 60]), 150)
        self.assertEqual(max_profit_jobs([1, 1, 1], [2, 3, 4], [5, 6, 4]), 6)
        self.assertEqual(max_profit_jobs([], [], []), 0)

    def test_random(self):
        rng = random.Random(8)
        for _ in range(200):
            iv = rand_intervals(rng, rng.randint(0, 9))
            p = [rng.randint(1, 50) for _ in iv]
            s = [a for a, _ in iv]
            e = [b for _, b in iv]
            self.assertEqual(max_profit_jobs(s, e, p), brute_profit(s, e, p))


class TestCpu(unittest.TestCase):
    def test_example(self):
        self.assertEqual(cpu_completion_time([1, 4, 6], 5, 2), 11)

    def test_edges(self):
        self.assertEqual(cpu_completion_time([], 5, 2), 0)
        self.assertEqual(cpu_completion_time([6, 1, 4], 5, 2), 11)  # unsorted
        self.assertEqual(cpu_completion_time([0, 0, 0], 3, 1), 9)
        self.assertEqual(cpu_completion_time([0, 0, 0], 3, 10), 3)
        self.assertEqual(cpu_completion_time([10**9], 10**9, 1), 2 * 10**9)

    def test_random(self):
        rng = random.Random(9)
        for _ in range(200):
            sched = [rng.randint(0, 20) for _ in range(rng.randint(0, 8))]
            d = rng.randint(1, 6)
            k = rng.randint(1, 4)
            self.assertEqual(cpu_completion_time(sched, d, k), brute_cpu(sched, d, k))


class TestMeetingRoomsIII(unittest.TestCase):
    def test_example(self):
        self.assertEqual(most_booked_room(2, [[0, 10], [1, 5], [2, 7], [3, 4]]), 0)
        self.assertEqual(most_booked_room(3, [[1, 20], [2, 10], [3, 5], [4, 9], [6, 8]]), 1)

    def test_edges(self):
        self.assertEqual(most_booked_room(1, [[0, 1]]), 0)
        self.assertEqual(most_booked_room(5, [[0, 1]]), 0)

    def test_random(self):
        rng = random.Random(10)
        for _ in range(300):
            n = rng.randint(1, 4)
            starts = rng.sample(range(40), rng.randint(1, 10))  # distinct starts
            meetings = [[s, s + rng.randint(1, 10)] for s in starts]
            self.assertEqual(most_booked_room(n, meetings), brute_most_booked(n, meetings))


class TestAdversarialReview(unittest.TestCase):
    """Added in the adversarial review: ties, boundaries and large inputs."""

    def test_identical_and_touching_chain(self):
        # Ten identical meetings need ten rooms. A touching chain needs one.
        self.assertEqual(min_meeting_rooms([[3, 7]] * 10), 10)
        chain = [[i, i + 1] for i in range(1000)]
        self.assertEqual(min_meeting_rooms(chain), 1)
        self.assertEqual(peak_concurrency(chain), 1)
        rooms, ids = assign_rooms(chain)
        self.assertEqual((rooms, set(ids)), (1, {0}))

    def test_gate_lc2534_and_same_tick(self):
        self.assertEqual(gate_times([0, 1, 1, 2, 4], [0, 1, 0, 0, 1]), [0, 3, 1, 2, 4])
        # Everyone at t=0: idle start gives exit priority, lower index first.
        self.assertEqual(gate_times([0, 0, 0], [1, 0, 1]), [0, 2, 1])

    def test_cyclic_full_day_and_wrap(self):
        self.assertEqual(min_rooms_cyclic([(22, 2), (1, 3)]), 2)
        self.assertEqual(min_rooms_cyclic([(0, 0), (5, 6)]), 2)
        self.assertEqual(min_servers_daily([("a", 20, 30), ("b", 3, 1)]), 2)

    def test_large_inputs_fast(self):
        rng = random.Random(99)
        n = 200_000
        meetings = []
        for _ in range(n):
            s = rng.randint(0, 10**9 - 1)
            meetings.append([s, s + rng.randint(1, 10**6)])
        a = min_meeting_rooms(meetings)
        self.assertEqual(a, peak_concurrency(meetings))
        self.assertEqual(a, min_rooms_sharded([meetings[:n // 2], meetings[n // 2:]]))
        self.assertEqual(exact_concurrency(meetings, 1)[0], a)
        starts = [rng.randint(0, 10**9) for _ in range(100_000)]
        self.assertGreater(cpu_completion_time(starts, 10**9, 100_000), 10**9)


if __name__ == "__main__":
    unittest.main()
