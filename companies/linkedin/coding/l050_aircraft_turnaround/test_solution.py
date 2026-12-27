import random
import unittest

from solution import (
    assign_runways,
    schedule_trip_by_trip,
    schedule_turnarounds,
    schedule_with_gate_sizes,
)


def pick(free, allowed, ready, duration):
    """Scan every allowed resource, book the right one, return (id, start)."""
    best = None
    for rid in allowed:
        if best is None or free[rid] < free[best] or (free[rid] == free[best] and rid < best):
            best = rid
    start = ready if ready > free[best] else free[best]
    free[best] = start + duration
    return best, start


def brute_runways(aircraft, runway_ids):
    free = {r: 0 for r in runway_ids}
    left, rows = list(aircraft), {}
    while left:
        row = min(left, key=lambda a: (a[1], a[0]))
        left.remove(row)
        rid, start = pick(free, runway_ids, row[1], row[2] + row[3])
        rows[row[0]] = (row[0], rid, start, start + row[2] + row[3])
    return [rows[a[0]] for a in aircraft]


def brute_visits(aircraft, runway_ids, gates, whole_trip=False):
    """aircraft rows carry a size, gates are (id, size)."""
    runway_free = {r: 0 for r in runway_ids}
    gate_free = {g: 0 for g, _ in gates}
    ready = {a[0]: a[1] for a in aircraft}
    stage = {a[0]: 0 for a in aircraft}
    rows = {a[0]: [a[0]] for a in aircraft}
    info = {a[0]: a for a in aircraft}
    while any(s < 3 for s in stage.values()):
        waiting = [i for i in stage if stage[i] < 3]
        if whole_trip:
            who = min(waiting, key=lambda i: (info[i][1], i))
        else:
            who = min(waiting, key=lambda i: (ready[i], i))
        _, _, landing, departure, taxi, turn, size = info[who]
        if stage[who] == 1:
            allowed = [g for g, gate_size in gates if gate_size >= size]
            rid, start = pick(gate_free, allowed, ready[who], turn)
            ready[who] = start + turn + taxi
        else:
            length = landing if stage[who] == 0 else departure
            rid, start = pick(runway_free, runway_ids, ready[who], length)
            ready[who] = start + length + taxi
        rows[who] += [rid, start]
        stage[who] += 1
    return [tuple(rows[a[0]]) + (rows[a[0]][-1] + a[3],) for a in aircraft]


class PartOne(unittest.TestCase):
    def test_example_1_waiting_and_tie(self):
        got = assign_runways([(1, 0, 3, 2), (2, 1, 2, 2), (3, 2, 4, 1), (4, 5, 1, 1)], [1, 2])
        self.assertEqual(got, [(1, 1, 0, 5), (2, 2, 1, 5), (3, 1, 5, 10), (4, 2, 5, 7)])

    def test_example_2_earliest_free_beats_smaller_id(self):
        got = assign_runways([(1, 0, 4, 2), (2, 1, 1, 1), (3, 10, 1, 1)], [1, 2])
        self.assertEqual(got, [(1, 1, 0, 6), (2, 2, 1, 3), (3, 2, 10, 12)])

    def test_same_arrival_uses_smaller_aircraft_id_and_keeps_input_order(self):
        got = assign_runways([(9, 0, 1, 1), (2, 0, 2, 2)], [5])
        self.assertEqual(got, [(9, 5, 4, 6), (2, 5, 0, 4)])

    def test_touching_uses_do_not_wait(self):
        got = assign_runways([(1, 0, 2, 3), (2, 5, 1, 0)], [0])
        self.assertEqual(got, [(1, 0, 0, 5), (2, 0, 5, 6)])

    def test_runway_list_order_does_not_matter(self):
        rows = [(1, 0, 1, 1), (2, 0, 1, 1), (3, 0, 1, 1)]
        self.assertEqual(assign_runways(rows, [7, 3, 5]), assign_runways(rows, [3, 5, 7]))
        self.assertEqual([r[1] for r in assign_runways(rows, [7, 3, 5])], [3, 5, 7])

    def test_zero_length_use_still_waits_and_updates_free_time(self):
        got = assign_runways([(1, 0, 3, 0), (2, 1, 0, 0)], [0])
        self.assertEqual(got, [(1, 0, 0, 3), (2, 0, 3, 3)])
        # Aircraft 1 uses runway 1 for no time at 4, so runway 1 is free since 4
        # and runway 2 is free since 0.
        got = assign_runways([(1, 4, 0, 0), (2, 5, 1, 0)], [1, 2])
        self.assertEqual(got, [(1, 1, 4, 4), (2, 2, 5, 6)])

    def test_empty(self):
        self.assertEqual(assign_runways([], [1]), [])

    def test_input_is_not_changed(self):
        rows, runways = [(2, 5, 1, 1), (1, 0, 1, 1)], [2, 1]
        assign_runways(rows, runways)
        self.assertEqual((rows, runways), ([(2, 5, 1, 1), (1, 0, 1, 1)], [2, 1]))

    def test_bad_input(self):
        good = [(1, 0, 1, 1)]
        for rows, runways in [
            (good, []),
            ([], []),
            (good, [1, 1]),
            (good, [-1]),
            (good, [True]),
            ([(-1, 0, 1, 1)], [1]),
            ([(1, -1, 1, 1)], [1]),
            ([(1, 0, -1, 1)], [1]),
            ([(1, 0, 1, -1)], [1]),
            ([(1, 0, 1.5, 1)], [1]),
            ([(1, 0, 1, 1), (1, 2, 1, 1)], [1]),
            ([(1, 0, 1)], [1]),
        ]:
            with self.subTest(rows=rows, runways=runways), self.assertRaises(ValueError):
                assign_runways(rows, runways)

    def test_random_against_scan(self):
        rng = random.Random(50)
        for _ in range(1500):
            n = rng.randint(0, 9)
            rows = [
                (i, rng.randint(0, 8), rng.randint(0, 4), rng.randint(0, 4))
                for i in rng.sample(range(20), n)
            ]
            runways = rng.sample(range(10), rng.randint(1, 4))
            self.assertEqual(assign_runways(rows, runways), brute_runways(rows, runways))


class PartTwo(unittest.TestCase):
    ROWS = [(1, 0, 2, 2, 1, 5), (2, 1, 2, 2, 1, 4)]

    def test_example_3(self):
        got = schedule_turnarounds(self.ROWS, [1], [1])
        self.assertEqual(got, [(1, 1, 0, 1, 3, 1, 9, 11), (2, 1, 2, 1, 8, 1, 13, 15)])

    def test_example_4_trip_by_trip(self):
        got = schedule_trip_by_trip(self.ROWS, [1], [1])
        self.assertEqual(got, [(1, 1, 0, 1, 3, 1, 9, 11), (2, 1, 11, 1, 14, 1, 19, 21)])

    def test_same_time_departure_and_landing(self):
        # Aircraft 5 asks to depart at 4 and aircraft 3 asks to land at 4.
        got = schedule_turnarounds([(5, 0, 1, 1, 1, 1), (3, 4, 2, 1, 0, 1)], [0], [0])
        self.assertEqual(got, [(5, 0, 0, 0, 2, 0, 6, 7), (3, 0, 4, 0, 6, 0, 7, 8)])

    def test_waits_pass_through_every_stage(self):
        # Three equal visits share one runway and one gate from time 0.
        rows = [(i, 0, 1, 1, 0, 5) for i in (2, 0, 1)]
        got = schedule_turnarounds(rows, [0], [0])
        self.assertEqual(got, [
            (2, 0, 2, 0, 11, 0, 16, 17), (0, 0, 0, 0, 1, 0, 6, 7), (1, 0, 1, 0, 6, 0, 11, 12),
        ])

    def test_departure_may_use_another_runway(self):
        got = schedule_turnarounds([(1, 0, 1, 1, 0, 1)], [1, 2], [4])
        self.assertEqual(got, [(1, 1, 0, 4, 1, 2, 2, 3)])

    def test_all_zero_durations(self):
        got = schedule_turnarounds([(2, 3, 0, 0, 0, 0), (1, 3, 0, 0, 0, 0)], [0], [0])
        self.assertEqual(got, [(2, 0, 3, 0, 3, 0, 3, 3), (1, 0, 3, 0, 3, 0, 3, 3)])

    def test_empty(self):
        self.assertEqual(schedule_turnarounds([], [1], [1]), [])
        self.assertEqual(schedule_trip_by_trip([], [1], [1]), [])
        self.assertEqual(schedule_with_gate_sizes([], [1], [(1, 1)]), [])

    def test_bad_input(self):
        good = [(1, 0, 1, 1, 1, 1)]
        for function in (schedule_turnarounds, schedule_trip_by_trip):
            for rows, runways, gates in [
                (good, [], [1]),
                (good, [1], []),
                (good, [1], [2, 2]),
                (good, [1], [-2]),
                ([(1, 0, 1, 1, -1, 1)], [1], [1]),
                ([(1, 0, 1, 1, 1, -1)], [1], [1]),
                ([(1, 0, 1, 1)], [1], [1]),
                (good + good, [1], [1]),
            ]:
                with self.subTest(f=function.__name__, rows=rows, r=runways, g=gates):
                    with self.assertRaises(ValueError):
                        function(rows, runways, gates)

    def test_random_against_scan(self):
        rng = random.Random(2026)
        for _ in range(1500):
            rows = [
                (i, rng.randint(0, 10)) + tuple(rng.randint(0, 4) for _ in range(4))
                for i in rng.sample(range(20), rng.randint(0, 7))
            ]
            runways = rng.sample(range(10), rng.randint(1, 3))
            gates = rng.sample(range(10), rng.randint(1, 3))
            sized = [row + (0,) for row in rows]
            pairs = [(g, 0) for g in gates]
            self.assertEqual(
                schedule_turnarounds(rows, runways, gates), brute_visits(sized, runways, pairs)
            )
            self.assertEqual(
                schedule_trip_by_trip(rows, runways, gates),
                brute_visits(sized, runways, pairs, whole_trip=True),
            )

    def test_no_resource_is_used_twice_at_once(self):
        rng = random.Random(7)
        rows = [
            (i, rng.randint(0, 200), rng.randint(1, 4), rng.randint(1, 4), 2, rng.randint(5, 30))
            for i in range(120)
        ]
        info = {row[0]: row for row in rows}
        for function in (schedule_turnarounds, schedule_trip_by_trip):
            uses = {}
            for who, r1, land, gate, park, r2, leave, end in function(rows, [0, 1], [0, 1, 2]):
                _, arrival, landing, departure, taxi, turn = info[who]
                self.assertGreaterEqual(land, arrival)
                self.assertGreaterEqual(park, land + landing + taxi)
                self.assertGreaterEqual(leave, park + turn + taxi)
                self.assertEqual(end, leave + departure)
                uses.setdefault(("runway", r1), []).append((land, land + landing))
                uses.setdefault(("gate", gate), []).append((park, park + turn))
                uses.setdefault(("runway", r2), []).append((leave, end))
            for spans in uses.values():
                spans.sort()
                for before, after in zip(spans, spans[1:]):
                    self.assertLessEqual(before[1], after[0])

    def test_large_input(self):
        rows = [(i, i // 2, 1, 1, 3, 40) for i in range(20000)]
        got = schedule_turnarounds(rows, list(range(20)), list(range(500)))
        self.assertEqual(len(got), 20000)


class GateSizes(unittest.TestCase):
    def test_example_5(self):
        rows = [(1, 0, 1, 1, 1, 10, 1), (2, 1, 1, 1, 1, 4, 2), (3, 2, 1, 1, 1, 3, 1)]
        got = schedule_with_gate_sizes(rows, [1, 2], [(1, 2), (2, 1)])
        self.assertEqual(
            got,
            [(1, 1, 0, 1, 2, 1, 13, 14), (2, 2, 1, 1, 12, 2, 17, 18), (3, 1, 2, 2, 4, 2, 8, 9)],
        )

    def test_equal_size_fits(self):
        got = schedule_with_gate_sizes([(1, 0, 1, 1, 0, 1, 3)], [0], [(8, 2), (9, 3)])
        self.assertEqual(got[0][3], 9)

    def test_equal_free_times_across_sizes_use_smaller_id(self):
        # Gate 3 is larger than gate 7, and both are unused.
        for gates in ([(7, 1), (3, 5)], [(3, 5), (7, 1)]):
            got = schedule_with_gate_sizes([(1, 0, 1, 1, 0, 1, 1)], [0], gates)
            self.assertEqual(got[0][3], 3)
        got = schedule_with_gate_sizes([(1, 0, 1, 1, 0, 1, 1)], [0], [(7, 5), (3, 1)])
        self.assertEqual(got[0][3], 3)

    def test_bad_input(self):
        good = [(1, 0, 1, 1, 1, 1, 2)]
        for rows, gates in [
            (good, []),
            (good, [(1, 1)]),
            (good, [(1, 2), (1, 3)]),
            (good, [(1, 2), (2, -1)]),
            (good, [(-1, 2)]),
            (good, [(1,)]),
            ([(1, 0, 1, 1, 1, 1, -2)], [(1, 2)]),
        ]:
            with self.subTest(rows=rows, gates=gates), self.assertRaises(ValueError):
                schedule_with_gate_sizes(rows, [1], gates)

    def test_random_against_scan(self):
        rng = random.Random(99)
        for _ in range(1500):
            gates = [(g, rng.randint(0, 3)) for g in rng.sample(range(10), rng.randint(1, 5))]
            top = max(size for _, size in gates)
            rows = [
                (i, rng.randint(0, 8))
                + tuple(rng.randint(0, 4) for _ in range(4))
                + (rng.randint(0, top),)
                for i in rng.sample(range(20), rng.randint(0, 7))
            ]
            runways = rng.sample(range(10), rng.randint(1, 3))
            self.assertEqual(
                schedule_with_gate_sizes(rows, runways, gates), brute_visits(rows, runways, gates)
            )


if __name__ == "__main__":
    unittest.main()
