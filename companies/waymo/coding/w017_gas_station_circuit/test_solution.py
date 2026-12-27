"""Tests for the gas station circuit."""

import random
import unittest

from solution import (
    NO_START,
    all_start_stations,
    find_start_station,
    find_start_station_with_capacity,
    min_starting_fuel,
    solve_text,
)

SOURCE_GAS = [1, 2, 3, 4, 5]
SOURCE_COST = [3, 4, 5, 1, 2]


def loop_works(gas, cost, start, spare=0, capacity=None):
    """Drive the loop one station at a time and report whether it works."""
    n = len(gas)
    tank = spare
    for step in range(n):
        i = (start + step) % n
        tank += gas[i]
        if capacity is not None and tank > capacity:
            tank = capacity
        tank -= cost[i]
        if tank < 0:
            return False
    return True


def brute_starts(gas, cost, capacity=None):
    return [s for s in range(len(gas)) if loop_works(gas, cost, s, 0, capacity)]


def random_case(rng):
    n = rng.randint(1, 8)
    high = rng.choice([1, 3, 10])
    gas = [rng.randint(0, high) for _ in range(n)]
    if rng.random() < 0.4:
        # A shuffled copy makes the total exactly zero, which is the tie case.
        cost = gas[:]
        rng.shuffle(cost)
    else:
        cost = [rng.randint(0, high) for _ in range(n)]
    return gas, cost


class BaseTests(unittest.TestCase):
    def test_no_start_value(self):
        self.assertEqual(NO_START, -1)

    def test_source_example(self):
        self.assertEqual(find_start_station(SOURCE_GAS, SOURCE_COST), 3)

    def test_total_too_small(self):
        self.assertEqual(find_start_station([2, 3, 4], [3, 4, 3]), -1)

    def test_single_station(self):
        self.assertEqual(find_start_station([5], [5]), 0)
        self.assertEqual(find_start_station([4], [5]), -1)

    def test_last_station_ends_empty(self):
        self.assertEqual(find_start_station([0, 0, 5], [1, 1, 3]), 2)

    def test_arriving_empty_midway_is_allowed(self):
        # From station 0 the tank is 0 after the first drive.
        self.assertEqual(find_start_station([2, 1], [2, 1]), 0)

    def test_several_valid_returns_smallest(self):
        self.assertEqual(find_start_station([0, 0, 0], [0, 0, 0]), 0)
        # Stations 1 and 2 both work here.
        self.assertEqual(find_start_station([1, 1, 3], [2, 1, 1]), 1)

    def test_inputs_are_not_changed(self):
        gas, cost = SOURCE_GAS[:], SOURCE_COST[:]
        find_start_station(gas, cost)
        all_start_stations(gas, cost)
        self.assertEqual((gas, cost), (SOURCE_GAS, SOURCE_COST))

    def test_invalid_input(self):
        bad = [
            ([], []),
            ([1], [1, 2]),
            ([1, 2], [1]),
            ([-1, 5], [1, 1]),
            ([1, 5], [1, -1]),
            ([1.5], [1]),
            ([1], ["1"]),
            ([True], [0]),
        ]
        functions = [
            find_start_station,
            all_start_stations,
            lambda g, c: find_start_station_with_capacity(g, c, 5),
            lambda g, c: min_starting_fuel(g, c, 0),
        ]
        for function in functions:
            for gas, cost in bad:
                with self.subTest(gas=gas, cost=cost):
                    with self.assertRaises(ValueError):
                        function(gas, cost)

    def test_random_against_brute_force(self):
        rng = random.Random(17)
        found = missing = 0
        for _ in range(4000):
            gas, cost = random_case(rng)
            starts = brute_starts(gas, cost)
            expected = starts[0] if starts else -1
            found += bool(starts)
            missing += not starts
            self.assertEqual(find_start_station(gas, cost), expected, (gas, cost))
        self.assertGreater(found, 500)
        self.assertGreater(missing, 500)

    def test_largest_source_size(self):
        n = 100_000
        gas = [0] * (n - 1) + [10_000]
        cost = [0] * (n - 1) + [10_000]
        cost[n - 2] = 1
        self.assertEqual(find_start_station(gas, cost), -1)
        cost[n - 1] = 9_999
        self.assertEqual(find_start_station(gas, cost), n - 1)


class AdversarialTests(unittest.TestCase):
    def test_tie_for_the_lowest_point_keeps_the_first(self):
        # The running sum is -1 before station 1 and again before station 3.
        gas, cost = [0, 2, 0, 1], [1, 0, 2, 0]
        self.assertEqual(find_start_station(gas, cost), 1)
        self.assertEqual(all_start_stations(gas, cost), [1, 3])

    def test_values_above_the_source_limit(self):
        big = 10**18
        self.assertEqual(find_start_station([big - 1, big + 1], [big, big]), 1)
        self.assertEqual(find_start_station([big - 1, big], [big, big]), -1)
        self.assertEqual(min_starting_fuel([0, 0], [big, big], 1), 2 * big)

    def test_rotating_the_circle_rotates_the_answers(self):
        rng = random.Random(1717)
        for _ in range(500):
            gas, cost = random_case(rng)
            n = len(gas)
            turn = rng.randrange(n)
            moved = all_start_stations(
                gas[turn:] + gas[:turn], cost[turn:] + cost[:turn]
            )
            self.assertEqual(
                sorted((s + turn) % n for s in moved), all_start_stations(gas, cost)
            )

    def test_backward_mapping_from_the_follow_up(self):
        rng = random.Random(7171)
        for _ in range(500):
            gas, cost = random_case(rng)
            n = len(gas)
            valid = set()
            for s in range(n):
                tank, ok = 0, True
                for step in range(n):
                    i = (s - step) % n
                    tank += gas[i] - cost[i - 1]
                    ok = ok and tank >= 0
                if ok:
                    valid.add(s)
            gas2 = [gas[(n - j) % n] for j in range(n)]
            cost2 = [cost[(n - j - 1) % n] for j in range(n)]
            j = find_start_station(gas2, cost2)
            self.assertEqual(j == -1, not valid)
            self.assertEqual(j == -1, find_start_station(gas, cost) == -1)
            if j != -1:
                self.assertIn((n - j) % n, valid)


class TextTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(solve_text("5\n1 2 3 4 5\n3 4 5 1 2\n"), "3")

    def test_no_start(self):
        self.assertEqual(solve_text("1\n4\n5"), "-1")

    def test_invalid_text(self):
        bad = [
            "",
            "0",
            "2\n1 2\n1",
            "2\n1 2\n1 2 3",
            "1\n-1\n0",
            "1\n+1\n0",
            "1\n1_0\n0",
            "1\n1.0\n0",
            "1\n\u0663\n0",  # An Arabic-Indic digit three.
        ]
        for text in bad:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve_text(text)


class AllStartsTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(all_start_stations([3, 1, 1], [1, 2, 1]), [0, 2])
        self.assertEqual(all_start_stations([1, 1, 3], [2, 1, 1]), [1, 2])
        self.assertEqual(all_start_stations(SOURCE_GAS, SOURCE_COST), [3])
        self.assertEqual(all_start_stations([2, 3, 4], [3, 4, 3]), [])

    def test_all_zero(self):
        self.assertEqual(all_start_stations([0, 0], [0, 0]), [0, 1])

    def test_random_against_brute_force(self):
        rng = random.Random(170)
        for _ in range(4000):
            gas, cost = random_case(rng)
            self.assertEqual(
                all_start_stations(gas, cost), brute_starts(gas, cost), (gas, cost)
            )


class CapacityTests(unittest.TestCase):
    def test_example(self):
        # The car holds 3 + 5 = 8 units at station 4, and the loop needs all.
        for capacity, expected in [(100, 3), (8, 3), (7, -1), (0, -1)]:
            with self.subTest(capacity=capacity):
                self.assertEqual(
                    find_start_station_with_capacity(
                        SOURCE_GAS, SOURCE_COST, capacity
                    ),
                    expected,
                )

    def test_zero_capacity_with_free_roads(self):
        self.assertEqual(find_start_station_with_capacity([4, 0], [0, 0], 0), 0)

    def test_negative_capacity(self):
        with self.assertRaises(ValueError):
            find_start_station_with_capacity([1], [1], -1)

    def test_random_against_brute_force(self):
        rng = random.Random(1700)
        for _ in range(4000):
            gas, cost = random_case(rng)
            capacity = rng.randint(0, 12)
            starts = brute_starts(gas, cost, capacity)
            self.assertEqual(
                find_start_station_with_capacity(gas, cost, capacity),
                starts[0] if starts else -1,
                (gas, cost, capacity),
            )

    def test_large_input_with_many_failures(self):
        # Station 0 fails at once. The drive from station 1 fails only at the
        # last road, so restarting at every station would be very slow.
        n = 100_000
        gas = [0, 1] * (n // 2)
        cost = [1, 0] * (n // 2)
        cost[n - 1] = 10_000
        self.assertEqual(find_start_station_with_capacity(gas, cost, 100), -1)


class SpareFuelTests(unittest.TestCase):
    def test_examples(self):
        needs = [min_starting_fuel(SOURCE_GAS, SOURCE_COST, s) for s in range(5)]
        self.assertEqual(needs[0], 6)
        self.assertEqual(needs[3], 0)

    def test_total_deficit(self):
        self.assertEqual(min_starting_fuel([4], [5], 0), 1)

    def test_invalid_start(self):
        for start in (-1, 5, 6, True):
            with self.subTest(start=start):
                with self.assertRaises(ValueError):
                    min_starting_fuel(SOURCE_GAS, SOURCE_COST, start)

    def test_random_is_the_smallest_amount(self):
        rng = random.Random(71)
        for _ in range(2000):
            gas, cost = random_case(rng)
            start = rng.randrange(len(gas))
            spare = 0
            while not loop_works(gas, cost, start, spare):
                spare += 1
            self.assertEqual(
                min_starting_fuel(gas, cost, start), spare, (gas, cost, start)
            )


if __name__ == "__main__":
    unittest.main()
