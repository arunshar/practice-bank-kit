"""Tests for i016. They import only from the module named solution."""

import random
import unittest
from itertools import combinations

from solution import (
    minimize_largest_sum_any_sign,
    minimize_longest_hike,
    minimize_longest_hike_up_to,
    place_rest_stops,
    solve_text,
)

EXACT = [minimize_longest_hike, place_rest_stops, minimize_largest_sum_any_sign]
POSITIVE = [minimize_longest_hike, place_rest_stops, minimize_longest_hike_up_to]


def longest(values, stops):
    """Largest part sum for the given cut positions."""
    edges = [0, *stops, len(values)]
    return max(sum(values[a:b]) for a, b in zip(edges, edges[1:]))


def brute(values, k):
    """Try every set of exactly k cut positions."""
    return min(longest(values, c) for c in combinations(range(1, len(values)), k))


class SourceExamples(unittest.TestCase):
    def test_first(self):
        self.assertEqual(minimize_longest_hike([7, 2, 5, 10, 8], 2), 14)

    def test_second(self):
        self.assertEqual(minimize_longest_hike([1, 2, 3, 4], 1), 6)

    def test_text(self):
        self.assertEqual(solve_text("5 2\n7 2 5 10 8"), "14")
        self.assertEqual(solve_text("4 1\n1 2 3 4\n"), "6")


class BaseProblem(unittest.TestCase):
    def test_own_examples(self):
        self.assertEqual(minimize_longest_hike([4, 9, 3], 0), 16)
        self.assertEqual(minimize_longest_hike([4, 9, 3], 2), 9)
        self.assertEqual(minimize_longest_hike([1, 1, 1, 9], 2), 9)

    def test_single_segment(self):
        self.assertEqual(minimize_longest_hike([5], 0), 5)

    def test_sum_equal_to_limit_fits(self):
        self.assertEqual(minimize_longest_hike([3, 3, 3, 3], 1), 6)

    def test_random_against_brute_force(self):
        rng = random.Random(16)
        for _ in range(600):
            n = rng.randint(1, 9)
            times = [rng.randint(1, rng.choice([2, 10, 50])) for _ in range(n)]
            k = rng.randrange(n)
            with self.subTest(times=times, k=k):
                self.assertEqual(minimize_longest_hike(times, k), brute(times, k))

    def test_large_input(self):
        n = 100_000
        big = 1_000_000_000
        self.assertEqual(minimize_longest_hike([big] * n, 0), big * n)
        self.assertEqual(minimize_longest_hike([big] * n, 999), big * 100)
        self.assertEqual(minimize_longest_hike([big] * n, n - 1), big)

    def test_input_unchanged(self):
        times = [7, 2, 5, 10, 8]
        for function in EXACT + [minimize_longest_hike_up_to]:
            function(times, 2)
            self.assertEqual(times, [7, 2, 5, 10, 8])


class TextFormat(unittest.TestCase):
    def test_any_whitespace(self):
        self.assertEqual(solve_text("  3   0\n4 9\n3 "), "16")

    def test_malformed(self):
        bad = ["", "3", "3 1\n1 2", "3 1\n1 2 3 4", "2 1\n1 x", "2 1\n1 -2",
               "2 1\n1 1_0", "2 1\n1 \u0663", "2 1\n1 \u00b2", "2 1\n1 2.0",
               "2 2\n1 2", "2 1\n0 2", "0 0"]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve_text(text)


class Stops(unittest.TestCase):
    def check(self, times, k):
        stops = place_rest_stops(times, k)
        self.assertEqual(len(stops), k)
        self.assertEqual(list(stops), sorted(set(stops)))
        self.assertTrue(all(1 <= stop < len(times) for stop in stops))
        self.assertEqual(longest(times, stops), brute(times, k))

    def test_example_has_one_best_plan(self):
        self.assertEqual(list(place_rest_stops([7, 2, 5, 10, 8], 2)), [3, 4])

    def test_zero_and_all_stops(self):
        self.assertEqual(list(place_rest_stops([4, 9, 3], 0)), [])
        self.assertEqual(list(place_rest_stops([4, 9, 3], 2)), [1, 2])

    def test_spare_stops_are_still_placed(self):
        # A limit of 9 needs one stop, but the plan must hold two.
        self.check([1, 1, 1, 9], 2)
        self.check([9, 1, 1, 1], 2)

    def test_random_plans(self):
        rng = random.Random(161)
        for _ in range(600):
            n = rng.randint(1, 9)
            times = [rng.randint(1, rng.choice([2, 10, 50])) for _ in range(n)]
            k = rng.randrange(n)
            with self.subTest(times=times, k=k):
                self.check(times, k)


class UpTo(unittest.TestCase):
    def test_more_stops_than_gaps(self):
        self.assertEqual(minimize_longest_hike_up_to([4, 9, 3], 50), 9)
        self.assertEqual(minimize_longest_hike_up_to([4, 9, 3], 3), 9)
        self.assertEqual(minimize_longest_hike_up_to([5], 1), 5)

    def test_random(self):
        rng = random.Random(162)
        for _ in range(300):
            n = rng.randint(1, 8)
            times = [rng.randint(1, 20) for _ in range(n)]
            k = rng.randint(0, n + 2)
            expected = min(brute(times, j) for j in range(min(k, n - 1) + 1))
            with self.subTest(times=times, k=k):
                self.assertEqual(minimize_longest_hike_up_to(times, k), expected)


class AnySign(unittest.TestCase):
    def test_extra_cut_can_hurt(self):
        self.assertEqual(minimize_largest_sum_any_sign([5, -4], 0), 1)
        self.assertEqual(minimize_largest_sum_any_sign([5, -4], 1), 5)

    def test_all_negative_and_zero(self):
        self.assertEqual(minimize_largest_sum_any_sign([-3, -1, -2], 1), -3)
        self.assertEqual(minimize_largest_sum_any_sign([0, 0], 1), 0)

    def test_random(self):
        rng = random.Random(163)
        for _ in range(500):
            n = rng.randint(1, 8)
            values = [rng.randint(-10, 10) for _ in range(n)]
            k = rng.randrange(n)
            with self.subTest(values=values, k=k):
                self.assertEqual(
                    minimize_largest_sum_any_sign(values, k), brute(values, k))

    def test_agrees_on_positive_values(self):
        rng = random.Random(164)
        times = [rng.randint(1, 1000) for _ in range(60)]
        for k in (0, 1, 7, 30, 59):
            self.assertEqual(minimize_largest_sum_any_sign(times, k),
                             minimize_longest_hike(times, k))


class Adversarial(unittest.TestCase):
    def test_forced_stops_at_the_far_end(self):
        # The best limit needs no early stop, so all stops are owed late.
        for times, k in (([1, 1, 1, 1, 50], 3), ([50, 1, 1, 1, 1], 3),
                         ([1, 50, 1, 50, 1], 3), ([2, 2, 2, 2], 2)):
            with self.subTest(times=times, k=k):
                stops = place_rest_stops(times, k)
                self.assertEqual(len(set(stops)), k)
                self.assertTrue(all(0 < stop < len(times) for stop in stops))
                self.assertEqual(longest(times, stops), brute(times, k))

    def test_large_plan_with_one_huge_segment(self):
        n = 100_000
        times = [1] * n
        times[n // 2] = 10**9
        stops = place_rest_stops(times, n - 2)
        self.assertEqual(len(stops), n - 2)
        edges = [0, *stops, n]
        self.assertTrue(all(a < b for a, b in zip(edges, edges[1:])))
        self.assertEqual(longest(times, stops), 10**9)

    def test_medium_inputs_against_dynamic_programming(self):
        rng = random.Random(165)
        for _ in range(25):
            times = [rng.choice([1, 1, 2, 97, 1000]) for _ in range(40)]
            k = rng.randrange(40)
            expected = minimize_largest_sum_any_sign(times, k)
            self.assertEqual(minimize_longest_hike(times, k), expected)
            self.assertEqual(longest(times, place_rest_stops(times, k)), expected)

    def test_other_digit_shapes_are_rejected(self):
        for text in ("2 1\n1 \uff15", "\u0662 1\n1 5", "2 1\n1 +5"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve_text(text)


class Validation(unittest.TestCase):
    def test_exact_k_out_of_range(self):
        for function in EXACT:
            for k in (-1, 3, 4, 1.0, True, None):
                with self.subTest(function=function.__name__, k=k):
                    with self.assertRaises(ValueError):
                        function([1, 2, 3], k)

    def test_up_to_k(self):
        for k in (-1, 1.0, True, None):
            with self.subTest(k=k), self.assertRaises(ValueError):
                minimize_longest_hike_up_to([1, 2, 3], k)

    def test_bad_times(self):
        for function in POSITIVE:
            for times in ([], [1, 0], [1, -2], [1, 2.5], [1, True], [1, "2"]):
                with self.subTest(function=function.__name__, times=times):
                    with self.assertRaises(ValueError):
                        function(times, 0)

    def test_bad_values(self):
        for values in ([], [1, 2.5], [1, True], [1, "2"]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                minimize_largest_sum_any_sign(values, 0)


if __name__ == "__main__":
    unittest.main()
