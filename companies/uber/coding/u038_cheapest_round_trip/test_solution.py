"""Tests for u038: cheapest round trip with a minimum stay."""

import random
import unittest

from solution import (
    cheapest_round_trip,
    cheapest_round_trip_baseline,
    cheapest_trip_days,
    solve_text,
)

SOURCE_A = [5, 4, 8, 3, 7]
SOURCE_B = [6, 8, 9, 7, 9]


def brute_force(outbound, inbound, low=1, high=None):
    """List every legal pair, then pick by total, departure and later return."""
    n = len(outbound)
    pairs = [
        (outbound[i] + inbound[j], i, -j)
        for i in range(n)
        for j in range(n)
        if j - i >= low and (high is None or j - i <= high)
    ]
    if not pairs:
        return -1, None
    total, i, negative_j = min(pairs)
    return total, (i, -negative_j)


class CostTests(unittest.TestCase):
    """Both versions of the base problem share one contract."""

    versions = (cheapest_round_trip_baseline, cheapest_round_trip)

    def check(self, outbound, inbound, gap, expected):
        for function in self.versions:
            with self.subTest(function=function.__name__, gap=gap):
                self.assertEqual(function(outbound, inbound, gap), expected)

    def test_source_example(self):
        self.check(SOURCE_A, SOURCE_B, 1, 11)

    def test_gap_defaults_to_one(self):
        for function in self.versions:
            self.assertEqual(function(SOURCE_A, SOURCE_B), 11)

    def test_three_day_follow_up(self):
        self.check(SOURCE_A, SOURCE_B, 3, 12)

    def test_longest_legal_gap_leaves_one_pair(self):
        self.check(SOURCE_A, SOURCE_B, 4, 14)

    def test_no_pair_qualifies(self):
        self.check(SOURCE_A, SOURCE_B, 5, -1)
        self.check(SOURCE_A, SOURCE_B, 50, -1)
        self.check([4], [6], 1, -1)
        self.check([], [], 1, -1)

    def test_same_day_is_not_allowed(self):
        self.check([9, 1, 9], [9, 1, 9], 1, 10)

    def test_lowest_prices_in_the_wrong_order(self):
        self.check([8, 6, 1], [2, 9, 7], 1, 13)

    def test_a_stay_of_exactly_gap_days_counts(self):
        # Day 1 and day 3 hold the only cheap prices, and they are 2 days apart.
        outbound, inbound = [50, 1, 50, 50, 50], [50, 50, 50, 1, 50]
        self.check(outbound, inbound, 2, 2)
        self.check(outbound, inbound, 3, 51)

    def test_first_departure_and_last_return_are_used(self):
        self.check([1, 9, 9, 9], [9, 9, 9, 1], 1, 2)
        self.check([1, 9, 9, 9], [9, 9, 9, 1], 3, 2)

    def test_two_days(self):
        self.check([4, 9], [9, 6], 1, 10)

    def test_all_prices_equal(self):
        self.check([4] * 5, [4] * 5, 2, 8)

    def test_largest_prices(self):
        top = 10 ** 9
        self.check([top] * 3, [top] * 3, 1, 2 * top)

    def test_different_lengths(self):
        for function in self.versions:
            for outbound, inbound in (([1, 2], [1]), ([1], [1, 2]), ([], [1])):
                with self.subTest(function=function.__name__, outbound=outbound):
                    with self.assertRaises(ValueError):
                        function(outbound, inbound, 1)

    def test_bad_prices(self):
        for function in self.versions:
            for bad in (0, -1, 1.5, float("nan"), "3", None, True):
                with self.subTest(function=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function([1, bad], [1, 2], 1)
                    with self.assertRaises(ValueError):
                        function([1, 2], [bad, 2], 1)

    def test_bad_gap(self):
        for function in self.versions:
            for bad in (0, -1, 1.0, "1", None, True):
                with self.subTest(function=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function([1, 2, 3], [1, 2, 3], bad)

    def test_inputs_are_not_changed(self):
        for function in self.versions:
            outbound, inbound = list(SOURCE_A), list(SOURCE_B)
            function(outbound, inbound, 2)
            self.assertEqual(outbound, SOURCE_A)
            self.assertEqual(inbound, SOURCE_B)

    def test_random_against_brute_force(self):
        rng = random.Random(38)
        for _ in range(4000):
            n = rng.randint(0, 9)
            top = rng.choice([2, 5, 40])
            outbound = [rng.randint(1, top) for _ in range(n)]
            inbound = [rng.randint(1, top) for _ in range(n)]
            gap = rng.randint(1, 10)
            expected, _ = brute_force(outbound, inbound, gap)
            self.assertEqual(cheapest_round_trip_baseline(outbound, inbound, gap), expected)
            self.assertEqual(cheapest_round_trip(outbound, inbound, gap), expected)

    def test_cheap_prices_on_unusable_days(self):
        # The first `gap` returns and the last `gap` departures are never legal.
        self.check([5, 6, 1, 1], [1, 1, 8, 9], 2, 13)
        self.check([5, 1, 1, 1], [1, 1, 1, 9], 3, 14)

    def test_every_gap_against_brute_force_on_monotone_prices(self):
        rising, falling = list(range(1, 13)), list(range(12, 0, -1))
        for outbound in (rising, falling):
            for inbound in (rising, falling):
                for gap in range(1, 14):
                    self.check(outbound, inbound, gap, brute_force(outbound, inbound, gap)[0])

    def test_largest_input(self):
        # A quadratic version does not finish in a reasonable time here.
        n = 200_000
        falling = list(range(n, 0, -1))
        self.assertEqual(cheapest_round_trip(falling, falling, 1), 3)
        self.assertEqual(cheapest_round_trip(falling, falling, 1000), 1002)


class TextTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(solve_text("5 1\n5 4 8 3 7\n6 8 9 7 9\n"), "11")

    def test_three_day_follow_up(self):
        self.assertEqual(solve_text("5 3\n5 4 8 3 7\n6 8 9 7 9"), "12")

    def test_no_pair(self):
        self.assertEqual(solve_text("2 2\n1 1\n1 1"), "-1")

    def test_bad_text(self):
        bad_texts = (
            "", "5", "2 1\n1 2\n3", "2 1\n1 2\n3 4 5", "2 0\n1 2\n3 4",
            "2 -1\n1 2\n3 4", "2 1\n1 x\n3 4", "2 1\n1 0\n3 4",
            "2 1\n1 \u0662\n3 4", "2 1\n1 1_0\n3 4",
        )
        for text in bad_texts:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve_text(text)


class TripDaysTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(cheapest_trip_days(SOURCE_A, SOURCE_B), (1, 3))
        self.assertEqual(cheapest_trip_days(SOURCE_A, SOURCE_B, 3), (0, 3))
        self.assertEqual(cheapest_trip_days(SOURCE_A, SOURCE_B, 1, 1), (3, 4))

    def test_both_limits_are_included(self):
        outbound, inbound = [1, 50, 50, 50], [50, 50, 50, 1]
        self.assertEqual(cheapest_trip_days(outbound, inbound, 3), (0, 3))
        self.assertEqual(cheapest_trip_days(outbound, inbound, 1, 3), (0, 3))
        self.assertEqual(cheapest_trip_days(outbound, inbound, 1, 2), (0, 2))

    def test_tie_takes_earliest_departure(self):
        self.assertEqual(cheapest_trip_days([3, 3, 9], [9, 9, 2]), (0, 2))

    def test_tie_takes_latest_return(self):
        self.assertEqual(cheapest_trip_days([1, 9, 9], [9, 4, 4]), (0, 2))

    def test_departure_rule_goes_before_return_rule(self):
        self.assertEqual(cheapest_trip_days([5, 2, 9], [9, 1, 4]), (0, 1))

    def test_equal_departures_expire_one_by_one(self):
        self.assertEqual(cheapest_trip_days([1, 1, 1, 9], [9, 9, 9, 1], 1, 2), (1, 3))

    def test_no_legal_trip(self):
        self.assertIsNone(cheapest_trip_days([1, 2], [1, 2], 2))
        self.assertIsNone(cheapest_trip_days([1, 2], [1, 2], 5, 9))
        self.assertIsNone(cheapest_trip_days([4], [6]))
        self.assertIsNone(cheapest_trip_days([], []))

    def test_bad_input(self):
        limits = ((0, None), (-1, 2), (2, 1), (1.0, None), (1, 2.0), (True, None))
        for low, high in limits:
            with self.subTest(low=low, high=high):
                with self.assertRaises(ValueError):
                    cheapest_trip_days([1, 2, 3], [1, 2, 3], low, high)
        with self.assertRaises(ValueError):
            cheapest_trip_days([1, 2], [1])
        with self.assertRaises(ValueError):
            cheapest_trip_days([1, 0], [1, 2])

    def test_random_against_brute_force(self):
        rng = random.Random(39)
        for _ in range(4000):
            n = rng.randint(0, 9)
            top = rng.choice([2, 4, 20])  # a small range creates many ties
            outbound = [rng.randint(1, top) for _ in range(n)]
            inbound = [rng.randint(1, top) for _ in range(n)]
            low = rng.randint(1, 4)
            high = rng.choice([None, low, low + 1, low + 3])
            self.assertEqual(
                cheapest_trip_days(outbound, inbound, low, high),
                brute_force(outbound, inbound, low, high)[1],
            )

    def test_long_input(self):
        # Rescanning every allowed departure needs many seconds here.
        n = 20_000
        rising = list(range(1, n + 1))
        self.assertEqual(cheapest_trip_days(rising, [1] * n, 1, n // 2), (0, n // 2))


if __name__ == "__main__":
    unittest.main()
