import random
import tracemalloc
import unittest
from itertools import combinations

from solution import (
    min_refuel_stops,
    min_refuel_stops_reordering,
    min_refuel_stops_with_capacity,
    refuel_plan,
    solve,
)

EXAMPLES = [
    (50, 15, [(10, 20), (15, 5), (30, 25), (40, 10)], 2),
    (12, 12, [(3, 9)], 0),
    (20, 5, [(6, 30)], -1),
    (10, 4, [(4, 6)], 1),
    (5, 0, [(1, 10)], -1),
    (7, 6, [], -1),
]


def plan_works(target, start_fuel, stations, chosen, capacity=None):
    """Drive the road and stop exactly at the chosen positions."""
    left, here = start_fuel, 0
    for position, fuel in list(stations) + [(target, 0)]:
        left -= position - here
        here = position
        if left < 0:
            return False
        if position in chosen:
            left += fuel
            if capacity is not None:
                left = min(left, capacity)
    return True


def brute_force(target, start_fuel, stations, capacity=None):
    """Try every subset of stations, smallest first."""
    positions = [position for position, _ in stations]
    for count in range(len(positions) + 1):
        for chosen in combinations(positions, count):
            if plan_works(target, start_fuel, stations, set(chosen), capacity):
                return count
    return -1


def random_case(rng):
    target = rng.randint(1, 30)
    count = rng.randint(0, min(8, target - 1))
    positions = sorted(rng.sample(range(1, target), count))
    top = rng.choice([3, 6, 12])
    stations = [(position, rng.randint(1, top)) for position in positions]
    return target, rng.randint(0, 12), stations


class BaseProblem(unittest.TestCase):
    def test_examples(self):
        for target, start, stations, expected in EXAMPLES:
            with self.subTest(target=target, start=start):
                self.assertEqual(min_refuel_stops(target, start, stations), expected)

    def test_target_one_short_and_exact(self):
        self.assertEqual(min_refuel_stops(10, 4, [(4, 5)]), -1)
        self.assertEqual(min_refuel_stops(10, 4, [(4, 6)]), 1)

    def test_no_stop_when_start_fuel_is_more_than_enough(self):
        self.assertEqual(min_refuel_stops(5, 100, [(1, 1), (2, 9)]), 0)

    def test_every_station_needed(self):
        n = 50
        stations = [(i, 2) for i in range(1, n + 1)]
        self.assertEqual(min_refuel_stops(3 * n, n, stations), n)
        self.assertEqual(min_refuel_stops(3 * n + 1, n, stations), -1)

    def test_several_stops_before_the_next_station(self):
        self.assertEqual(min_refuel_stops(20, 3, [(1, 4), (2, 5), (3, 6), (18, 2)]), 4)

    def test_input_is_not_modified(self):
        stations = [(10, 20), (15, 5), (30, 25), (40, 10)]
        copy = list(stations)
        min_refuel_stops(50, 15, stations)
        refuel_plan(50, 15, stations)
        self.assertEqual(stations, copy)

    def test_random_against_brute_force(self):
        rng = random.Random(37)
        seen = set()
        for _ in range(3000):
            target, start, stations = random_case(rng)
            expected = brute_force(target, start, stations)
            seen.add(expected)
            self.assertEqual(
                min_refuel_stops(target, start, stations),
                expected,
                (target, start, stations),
            )
        self.assertTrue({-1, 0, 1, 2, 3, 4} <= seen)

    def test_large_input(self):
        n = 100_000
        rng = random.Random(871)
        stations = [(i * 10, rng.randint(1, 10**9)) for i in range(1, n + 1)]
        self.assertEqual(min_refuel_stops(10**9, 10**9, stations), 0)
        dense = [(i, 2) for i in range(1, n + 1)]
        self.assertEqual(min_refuel_stops(3 * n, n, dense), n)


class InvalidInput(unittest.TestCase):
    CASES = [
        (0, 5, []),
        (-3, 5, []),
        (10, -1, []),
        (10, 5, [(0, 3)]),
        (10, 5, [(-2, 3)]),
        (10, 5, [(10, 3)]),
        (10, 5, [(11, 3)]),
        (10, 5, [(4, 0)]),
        (10, 5, [(4, -1)]),
        (10, 5, [(4, 1), (4, 2)]),
        (10, 5, [(4, 1), (3, 2)]),
        (10, 50, [(4, 1), (3, 2)]),
    ]

    def test_all_functions_reject(self):
        for target, start, stations in self.CASES:
            with self.subTest(target=target, start=start, stations=stations):
                original = list(stations)
                with self.assertRaises(ValueError):
                    min_refuel_stops(target, start, stations)
                with self.assertRaises(ValueError):
                    min_refuel_stops_reordering(target, start, stations)
                with self.assertRaises(ValueError):
                    refuel_plan(target, start, stations)
                with self.assertRaises(ValueError):
                    min_refuel_stops_with_capacity(target, start, stations, 100)
                self.assertEqual(stations, original)


class Reordering(unittest.TestCase):
    def test_examples(self):
        for target, start, stations, expected in EXAMPLES:
            with self.subTest(target=target, start=start):
                self.assertEqual(
                    min_refuel_stops_reordering(target, start, list(stations)), expected
                )

    def test_random_and_keeps_every_station(self):
        rng = random.Random(38)
        for _ in range(3000):
            target, start, stations = random_case(rng)
            work = list(stations)
            self.assertEqual(
                min_refuel_stops_reordering(target, start, work),
                brute_force(target, start, stations),
                (target, start, stations),
            )
            self.assertEqual(sorted(work), stations)

    def test_larger_random_matches_base(self):
        rng = random.Random(39)
        for _ in range(30):
            positions = sorted(rng.sample(range(1, 100_000), 1000))
            stations = [(p, rng.randint(1, 1000)) for p in positions]
            start = rng.randint(100, 3000)
            self.assertEqual(
                min_refuel_stops_reordering(100_000, start, list(stations)),
                min_refuel_stops(100_000, start, stations),
            )

    def test_extra_memory_does_not_grow(self):
        n = 20_000
        stations = [(i, 2) for i in range(1, n + 1)]
        tracemalloc.start()
        try:
            before = tracemalloc.get_traced_memory()[0]
            tracemalloc.reset_peak()
            self.assertEqual(min_refuel_stops_reordering(3 * n, n, stations), n)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertLess(peak - before, 20_000)  # one pointer per station is 160 KB


class Plan(unittest.TestCase):
    def test_known_plans(self):
        self.assertEqual(refuel_plan(*EXAMPLES[0][:3]), [10, 30])
        self.assertEqual(refuel_plan(12, 12, [(3, 9)]), [])
        self.assertIsNone(refuel_plan(20, 5, [(6, 30)]))

    def test_random_plans_work_and_are_shortest(self):
        rng = random.Random(40)
        for _ in range(2000):
            target, start, stations = random_case(rng)
            expected = brute_force(target, start, stations)
            plan = refuel_plan(target, start, stations)
            if expected == -1:
                self.assertIsNone(plan)
                continue
            self.assertEqual(len(plan), expected)
            self.assertEqual(plan, sorted(set(plan)))
            self.assertTrue(set(plan) <= {p for p, _ in stations})
            self.assertTrue(plan_works(target, start, stations, set(plan)))


class Capacity(unittest.TestCase):
    STATIONS = [(5, 20), (15, 10), (20, 10)]

    def test_example(self):
        self.assertEqual(min_refuel_stops_with_capacity(30, 10, self.STATIONS, 10), 3)
        self.assertEqual(min_refuel_stops_with_capacity(30, 10, self.STATIONS, 100), 1)

    def test_gap_equal_to_capacity(self):
        self.assertEqual(min_refuel_stops_with_capacity(20, 10, [(10, 99)], 10), 1)
        self.assertEqual(min_refuel_stops_with_capacity(21, 10, [(10, 99)], 10), -1)

    def test_no_stations(self):
        self.assertEqual(min_refuel_stops_with_capacity(5, 5, [], 5), 0)
        self.assertEqual(min_refuel_stops_with_capacity(6, 5, [], 5), -1)

    def test_invalid_capacity(self):
        with self.assertRaises(ValueError):
            min_refuel_stops_with_capacity(5, 0, [], 0)
        with self.assertRaises(ValueError):
            min_refuel_stops_with_capacity(5, 6, [], 5)

    def test_random_against_brute_force(self):
        rng = random.Random(41)
        for _ in range(3000):
            target, start, stations = random_case(rng)
            capacity = max(1, start) + rng.randint(0, 8)
            self.assertEqual(
                min_refuel_stops_with_capacity(target, start, stations, capacity),
                brute_force(target, start, stations, capacity),
                (target, start, stations, capacity),
            )

    def test_huge_capacity_matches_base(self):
        rng = random.Random(42)
        for _ in range(500):
            target, start, stations = random_case(rng)
            self.assertEqual(
                min_refuel_stops_with_capacity(target, start, stations, 10**12),
                min_refuel_stops(target, start, stations),
            )


class TextFormat(unittest.TestCase):
    def test_examples(self):
        for target, start, stations, expected in EXAMPLES:
            lines = [f"{target} {start}", str(len(stations))]
            lines += [f"{position} {fuel}" for position, fuel in stations]
            self.assertEqual(solve("\n".join(lines) + "\n"), str(expected))

    def test_bad_text(self):
        for text in [
            "",
            "10",
            "10 5",
            "10 5\n1",
            "10 5\n1\n4",
            "10 5\n0\n4 1",
            "10 -5\n0",
            "10 5\n1\n4 x",
            "10 \u0665\n0",
            "1\u00b2 5\n0",
        ]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)


class Adversarial(unittest.TestCase):
    ALL = (
        min_refuel_stops,
        lambda t, s, st: min_refuel_stops_reordering(t, s, list(st)),
        lambda t, s, st: min_refuel_stops_with_capacity(t, s, st, 10**12),
        lambda t, s, st: -1 if refuel_plan(t, s, st) is None else len(refuel_plan(t, s, st)),
    )

    def check(self, target, start, stations, expected):
        for number, function in enumerate(self.ALL):
            with self.subTest(function=number):
                self.assertEqual(function(target, start, stations), expected)

    def test_every_arrival_has_an_empty_tank(self):
        stations = [(i, 1) for i in range(1, 40)]
        self.check(40, 1, stations, 39)
        self.check(40, 1, stations[:20] + stations[21:], -1)

    def test_equal_fuel_everywhere(self):
        self.check(20, 5, [(1, 5), (2, 5), (3, 5), (4, 5), (5, 5)], 3)

    def test_largest_station_is_one_unit_out_of_reach(self):
        self.check(100, 5, [(1, 2), (2, 3), (11, 1000)], -1)
        self.check(100, 5, [(1, 2), (2, 3), (10, 1000)], 3)

    def test_a_late_small_fill_beats_an_early_large_one(self):
        # A full tank wastes the large station, so only the late stop helps.
        self.assertEqual(
            min_refuel_stops_with_capacity(14, 10, [(1, 99), (9, 4)], 10), 1
        )


if __name__ == "__main__":
    unittest.main()
