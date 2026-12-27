"""Tests for k034. The brute forces below move one unit at a time."""

import random
import unittest

from solution import (
    FLIGHT_RANGE,
    least_walking_distance,
    parse_delivery,
    total_distance,
    walking_distance,
    walking_distances,
)

# (target, stations, carried, carried plus flown). The first row is from the source.
EXAMPLES = [
    (25, [0, 7, 15], 5, 25),
    (8, [3], 3, 13),
    (30, [12], 20, 30),
    (10, [], 10, 10),
    (5, [9], 5, 5),
    (19, [9, 0], 9, 19),
]


def brute_process(target, stations, reach):
    """Follow the fixed process unit by unit and return (carried, flown)."""
    present = set(stations)
    position = carried = flown = 0
    while position < target:
        if position in present:
            position += reach
            flown += reach
        else:
            position += 1
            carried += 1
    return carried, flown


def brute_least(target, stations, reach):
    """Try every landing point, filling the table from the target backwards."""
    present = set(stations)
    best = [0] * (target + reach + 1)
    for position in range(target - 1, -1, -1):
        options = [1 + best[position + 1]]
        if position in present:
            options += [best[position + step] for step in range(1, reach + 1)]
        best[position] = min(options)
    return best[0]


class ExampleTests(unittest.TestCase):
    def test_examples(self):
        for target, stations, carried, total in EXAMPLES:
            with self.subTest(target=target, stations=stations):
                self.assertEqual(walking_distance(target, stations), carried)
                self.assertEqual(total_distance(target, stations), total)

    def test_source_raw_input(self):
        target, stations = parse_delivery("25\n3\n0 7 15\n")
        self.assertEqual((target, stations), (25, [0, 7, 15]))
        self.assertEqual(walking_distance(target, stations), 5)

    def test_default_range_is_ten(self):
        self.assertEqual(FLIGHT_RANGE, 10)


class EdgeTests(unittest.TestCase):
    def test_station_at_landing_point_is_used(self):
        self.assertEqual(walking_distance(30, [0, 10, 20]), 0)
        self.assertEqual(total_distance(30, [0, 10, 20]), 30)

    def test_station_one_short_of_landing_is_skipped(self):
        self.assertEqual(walking_distance(20, [0, 9]), 10)

    def test_station_at_target_starts_no_flight(self):
        self.assertEqual(walking_distance(10, [10]), 10)
        self.assertEqual(total_distance(10, [10]), 10)

    def test_station_just_before_target(self):
        self.assertEqual(walking_distance(10, [9]), 9)
        self.assertEqual(total_distance(10, [9]), 19)

    def test_landing_on_target_ends_delivery(self):
        self.assertEqual(total_distance(10, [0, 10]), 10)

    def test_smallest_target(self):
        self.assertEqual(walking_distance(1, [0]), 0)
        self.assertEqual(total_distance(1, [0]), 10)
        self.assertEqual(walking_distance(1, []), 1)

    def test_duplicates_count_once(self):
        self.assertEqual(total_distance(25, [0, 0, 15, 15]), 25)

    def test_input_is_not_modified(self):
        stations = [15, 0, 7]
        walking_distance(25, stations)
        least_walking_distance(25, stations)
        walking_distances([25], stations)
        self.assertEqual(stations, [15, 0, 7])

    def test_huge_target(self):
        big = 10**18
        self.assertEqual(walking_distance(big, [0, 500]), big - 20)
        self.assertEqual(total_distance(big, [0, 500]), big)
        self.assertEqual(least_walking_distance(big, [0, 500]), big - 20)

    def test_other_flight_range(self):
        self.assertEqual(walking_distance(12, [0, 4], flight_range=3), 6)
        self.assertEqual(total_distance(12, [0, 4], flight_range=3), 12)


class LeastWalkingTests(unittest.TestCase):
    def test_full_flights_are_not_always_best(self):
        self.assertEqual(walking_distance(19, [0, 9]), 9)
        self.assertEqual(least_walking_distance(19, [0, 9]), 0)

    def test_source_stations_need_no_carrying(self):
        self.assertEqual(least_walking_distance(25, [0, 7, 15]), 0)

    def test_gap_and_clipping(self):
        self.assertEqual(least_walking_distance(40, [25, 2]), 20)
        self.assertEqual(least_walking_distance(8, [3]), 3)
        self.assertEqual(least_walking_distance(10, [10]), 10)
        self.assertEqual(least_walking_distance(7, []), 7)


class ManyTargetTests(unittest.TestCase):
    def test_keeps_order_and_repeats(self):
        self.assertEqual(
            walking_distances([25, 1, 15, 16, 25, 100], [0, 7, 15]),
            [5, 0, 5, 5, 5, 80],
        )

    def test_empty(self):
        self.assertEqual(walking_distances([], [1, 2]), [])
        self.assertEqual(walking_distances([4, 9], []), [4, 9])


class ValidationTests(unittest.TestCase):
    BAD = [
        (0, [], 10),
        (-5, [], 10),
        (True, [], 10),
        (2.5, [], 10),
        (10, [-1], 10),
        (10, [1.5], 10),
        (10, [False], 10),
        (10, [0], 0),
        (10, [0], -3),
    ]

    def test_bad_values(self):
        for target, stations, reach in self.BAD:
            with self.subTest(args=(target, stations, reach)):
                for function in (walking_distance, total_distance, least_walking_distance):
                    with self.assertRaises(ValueError):
                        function(target, stations, reach)
                with self.assertRaises(ValueError):
                    walking_distances([target], stations, reach)

    def test_bad_station_past_target_is_still_rejected(self):
        with self.assertRaises(ValueError):
            walking_distance(5, [100, -1])

    def test_parser(self):
        self.assertEqual(parse_delivery("7 0"), (7, []))
        self.assertEqual(parse_delivery("7\n0\n\n"), (7, []))
        bad = [
            "",
            "7",
            "0 0",
            "7 2 1",
            "7 1 1 2",
            "7 1 -1",
            "7.0 0",
            "7 1 x",
            "\u0662\u0665 0",  # Arabic-Indic digits
            "25 1 \u00b2",  # superscript two
        ]
        for text in bad:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_delivery(text)


class RandomTests(unittest.TestCase):
    def test_against_unit_steps(self):
        rng = random.Random(34)
        for _ in range(3000):
            reach = rng.choice([1, 2, 3, 5, 10])
            stations = [rng.randint(0, 60) for _ in range(rng.randint(0, 9))]
            targets = [rng.randint(1, 70) for _ in range(5)]
            expected = []
            for target in targets:
                carried, flown = brute_process(target, stations, reach)
                expected.append(carried)
                self.assertEqual(walking_distance(target, stations, reach), carried)
                self.assertEqual(total_distance(target, stations, reach), carried + flown)
                self.assertEqual(
                    least_walking_distance(target, stations, reach),
                    brute_least(target, stations, reach),
                )
            self.assertEqual(walking_distances(targets, stations, reach), expected)


class AdversarialTests(unittest.TestCase):
    def test_long_reversed_list_with_far_stations(self):
        stations = list(range(200_000, -1, -1)) + [10**30]
        self.assertEqual(walking_distance(200_000, stations), 0)
        self.assertEqual(total_distance(200_001, stations), 200_010)
        self.assertEqual(least_walking_distance(200_001, stations), 0)

    def test_fullwidth_digits_and_zero_padding(self):
        with self.assertRaises(ValueError):
            parse_delivery("\uff12\uff15 0")
        self.assertEqual(parse_delivery("007 01 00"), (7, [0]))


if __name__ == "__main__":
    unittest.main()
