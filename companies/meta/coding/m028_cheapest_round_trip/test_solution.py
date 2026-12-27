"""Tests for m028: cheapest round trip."""

import random
import unittest

from solution import (
    cheapest_round_trip,
    cheapest_round_trip_baseline,
    cheapest_round_trip_cost,
    cheapest_round_trip_with_stay,
)

SOURCE_D = [10, 7, 8, 3, 6]
SOURCE_R = [5, 4, 10, 7, 5]


def brute_force(departure, homeward, low=1, high=None):
    """List every legal pair, then sort by total, departure and later return."""
    n = len(departure)
    pairs = [
        (departure[i] + homeward[j], i, -j)
        for i in range(n)
        for j in range(n)
        if j - i >= low and (high is None or j - i <= high)
    ]
    if not pairs:
        return None, None
    total, i, negative_j = min(pairs)
    return total, (i, -negative_j)


class BaseProblemTests(unittest.TestCase):
    """Both versions of the base problem share one contract."""

    versions = (cheapest_round_trip_baseline, cheapest_round_trip)

    def check(self, departure, homeward, expected):
        for function in self.versions:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(departure, homeward), expected)

    def test_source_example(self):
        self.check(SOURCE_D, SOURCE_R, (3, 4))

    def test_lowest_prices_in_the_wrong_order(self):
        self.check([8, 6, 1], [2, 9, 7], (1, 2))

    def test_same_day_is_not_allowed(self):
        self.check([9, 1, 9], [9, 1, 9], (0, 1))

    def test_tie_takes_earliest_departure(self):
        self.check([3, 3, 9], [9, 9, 2], (0, 2))

    def test_tie_takes_latest_return(self):
        self.check([1, 9, 9], [9, 4, 4], (0, 2))

    def test_departure_rule_goes_before_return_rule(self):
        self.check([5, 2, 9], [9, 1, 4], (0, 1))

    def test_all_prices_equal(self):
        self.check([4, 4, 4, 4], [4, 4, 4, 4], (0, 3))

    def test_repeated_minimum_after_a_worse_day(self):
        self.check([2, 7, 2, 7], [9, 3, 8, 3], (0, 3))

    def test_last_departure_and_first_return_cannot_be_used(self):
        # The cheapest departure is on the last day and the cheapest return on day 0.
        self.check([5, 6, -100], [-100, 7, 9], (0, 1))

    def test_new_minimum_ties_the_best_total_and_then_beats_it(self):
        # Day 1 ties at first and must lose. It wins only with the cheaper last return.
        self.check([5, 2, 9, 9], [9, 1, 4, 9], (0, 1))
        self.check([5, 2, 9, 9], [9, 1, 4, 3], (1, 3))

    def test_exact_totals_beyond_64_bits(self):
        big = 10 ** 30
        self.check([big, big + 1, 0], [0, big + 1, big], (0, 2))

    def test_two_days(self):
        self.check([4, 9], [9, 6], (0, 1))

    def test_too_few_days(self):
        self.check([], [], None)
        self.check([4], [6], None)

    def test_zero_and_negative_prices(self):
        self.check([0, -5, 0], [0, 0, -1], (1, 2))

    def test_different_lengths(self):
        for function in self.versions:
            for departure, homeward in (([1, 2], [1]), ([1], [1, 2]), ([], [1])):
                with self.subTest(function=function.__name__, departure=departure):
                    with self.assertRaises(ValueError):
                        function(departure, homeward)

    def test_prices_must_be_integers(self):
        for function in self.versions:
            for bad in (1.5, float("nan"), "3", None, True):
                with self.subTest(function=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function([1, bad], [1, 2])
                    with self.assertRaises(ValueError):
                        function([1, 2], [bad, 2])

    def test_inputs_are_not_changed(self):
        for function in self.versions:
            departure, homeward = list(SOURCE_D), list(SOURCE_R)
            function(departure, homeward)
            self.assertEqual(departure, SOURCE_D)
            self.assertEqual(homeward, SOURCE_R)

    def test_random_against_brute_force(self):
        rng = random.Random(28)
        for _ in range(3000):
            n = rng.randint(0, 9)
            top = rng.choice([1, 3, 20])  # a small range creates many ties
            departure = [rng.randint(0, top) for _ in range(n)]
            homeward = [rng.randint(0, top) for _ in range(n)]
            _, expected = brute_force(departure, homeward)
            self.assertEqual(cheapest_round_trip_baseline(departure, homeward), expected)
            self.assertEqual(cheapest_round_trip(departure, homeward), expected)

    def test_long_input(self):
        # A quadratic version needs many seconds here.
        n = 20_000
        departure = list(range(n, 0, -1))
        homeward = list(range(n, 0, -1))
        self.assertEqual(cheapest_round_trip(departure, homeward), (n - 2, n - 1))


class CostTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(cheapest_round_trip_cost(SOURCE_D, SOURCE_R), 8)
        self.assertEqual(cheapest_round_trip_cost([8, 6, 1], [2, 9, 7]), 13)
        self.assertEqual(
            cheapest_round_trip_cost([8, 6, 1], [2, 9, 7], same_day_allowed=True), 8
        )

    def test_few_days(self):
        self.assertIsNone(cheapest_round_trip_cost([], []))
        self.assertIsNone(cheapest_round_trip_cost([], [], same_day_allowed=True))
        self.assertIsNone(cheapest_round_trip_cost([4], [6]))
        self.assertEqual(cheapest_round_trip_cost([4], [6], same_day_allowed=True), 10)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            cheapest_round_trip_cost([1], [1, 2])
        with self.assertRaises(ValueError):
            cheapest_round_trip_cost([1, 2.0], [1, 2])

    def test_random_against_brute_force(self):
        rng = random.Random(29)
        for _ in range(2000):
            n = rng.randint(0, 8)
            departure = [rng.randint(-5, 9) for _ in range(n)]
            homeward = [rng.randint(-5, 9) for _ in range(n)]
            for same_day, low in ((False, 1), (True, 0)):
                self.assertEqual(
                    cheapest_round_trip_cost(departure, homeward, same_day_allowed=same_day),
                    brute_force(departure, homeward, low)[0],
                )


class StayTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(cheapest_round_trip_with_stay(SOURCE_D, SOURCE_R, 2, 3), (1, 4))

    def test_defaults_match_base_problem(self):
        self.assertEqual(cheapest_round_trip_with_stay(SOURCE_D, SOURCE_R), (3, 4))

    def test_both_limits_are_included(self):
        # Day 0 is the only cheap departure and day 3 the only cheap return.
        departure, homeward = [0, 50, 50, 50], [50, 50, 50, 0]
        self.assertEqual(cheapest_round_trip_with_stay(departure, homeward, 3), (0, 3))
        self.assertEqual(cheapest_round_trip_with_stay(departure, homeward, 1, 3), (0, 3))
        self.assertEqual(cheapest_round_trip_with_stay(departure, homeward, 1, 2), (0, 2))

    def test_same_day_only(self):
        self.assertEqual(cheapest_round_trip_with_stay([5, 1, 1], [1, 9, 5], 0, 0), (0, 0))

    def test_no_legal_trip(self):
        self.assertIsNone(cheapest_round_trip_with_stay([1, 2], [1, 2], 2))
        self.assertIsNone(cheapest_round_trip_with_stay([1, 2], [1, 2], 5, 9))
        self.assertIsNone(cheapest_round_trip_with_stay([], [], 0))

    def test_ties(self):
        same = [4] * 6
        self.assertEqual(cheapest_round_trip_with_stay(same, same, 1, 2), (0, 2))
        self.assertEqual(cheapest_round_trip_with_stay(same, same, 0), (0, 5))

    def test_equal_departures_expire_one_by_one(self):
        self.assertEqual(
            cheapest_round_trip_with_stay([1, 1, 1, 9], [9, 9, 9, 0], 1, 2), (1, 3)
        )

    def test_bad_limits(self):
        for low, high in ((-1, None), (-1, 2), (2, 1), (0, -1), (1.0, None), (1, 2.0), (True, None)):
            with self.subTest(low=low, high=high):
                with self.assertRaises(ValueError):
                    cheapest_round_trip_with_stay([1, 2, 3], [1, 2, 3], low, high)

    def test_bad_prices(self):
        with self.assertRaises(ValueError):
            cheapest_round_trip_with_stay([1, 2], [1])
        with self.assertRaises(ValueError):
            cheapest_round_trip_with_stay([1, None], [1, 2])

    def test_random_against_brute_force(self):
        rng = random.Random(30)
        for _ in range(4000):
            n = rng.randint(0, 9)
            top = rng.choice([1, 3, 20])
            departure = [rng.randint(0, top) for _ in range(n)]
            homeward = [rng.randint(0, top) for _ in range(n)]
            low = rng.randint(0, 4)
            high = rng.choice([None, low, low + 1, low + 3])
            self.assertEqual(
                cheapest_round_trip_with_stay(departure, homeward, low, high),
                brute_force(departure, homeward, low, high)[1],
            )

    def test_long_input(self):
        # Rescanning every allowed departure needs many seconds here.
        n = 20_000
        rising = list(range(n))
        self.assertEqual(
            cheapest_round_trip_with_stay(rising, [0] * n, 1, n // 2), (0, n // 2)
        )


if __name__ == "__main__":
    unittest.main()
