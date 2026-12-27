import itertools
import random
import unittest

from solution import (
    fewest_experiences,
    fewest_experiences_long_total,
    fewest_experiences_plan,
    fullest_booking,
)

COUNTERS = (fewest_experiences, fewest_experiences_long_total)
ALL = COUNTERS + (fewest_experiences_plan, fullest_booking)


def brute(tenths, target):
    """Try every multiset, smallest size first. Return its size or None."""
    if target == 0:
        return 0
    if not tenths:
        return None
    for size in range(1, target // min(tenths) + 1):
        for chosen in itertools.combinations_with_replacement(tenths, size):
            if sum(chosen) == target:
                return size
    return None


class DurationInputTests(unittest.TestCase):
    """Every check goes through the public functions."""

    def test_every_one_decimal_value(self):
        for tenths in range(1, 20001):
            hours = tenths / 10
            self.assertEqual(fewest_experiences_long_total([hours], hours), 1, hours)
            self.assertEqual(fewest_experiences_long_total([0.1], hours), tenths, hours)

    def test_float_noise_and_ints(self):
        for function in COUNTERS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function([0.1], 0.1 + 0.2), 3)
                self.assertEqual(function([0.1], 0.7 + 0.1), 8)  # just below 0.8
                self.assertEqual(function([0.1 + 0.2], 0.9), 3)
                self.assertEqual(function([0.7], 7), 10)
                self.assertEqual(function([7], 7.0), 1)

    def test_very_large_whole_hours(self):
        call = fewest_experiences_long_total
        self.assertEqual(call([0.1], 10 ** 400), 10 ** 401)
        self.assertEqual(call([10 ** 400], 10 ** 400), 1)
        self.assertEqual(call([0.1], 1e308), int(1e308) * 10)

    def test_negative_zero_is_an_empty_layover(self):
        for function in COUNTERS:
            self.assertEqual(function([2.0], -0.0), 0)

    def test_invalid(self):
        bad = [-(10 ** 400), 10 ** 9 + 0.25,
               -0.1, -1, 0.05, 2.25, 3.99, float("nan"), float("inf"),
               float("-inf"), True, False, None, "7.0"]
        for function in ALL:
            for value in bad:
                with self.subTest(function=function.__name__, value=value):
                    with self.assertRaises(ValueError):
                        function([value], 1.0)
                    with self.assertRaises(ValueError):
                        function([1.0], value)


class CountTests(unittest.TestCase):
    def check(self, experiences, total, expected):
        for function in COUNTERS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(experiences, total), expected)

    def test_source_examples(self):
        self.check([3.0, 2.0], 7.0, 3)
        self.check([3.6, 2.0], 7.5, 0)

    def test_one_experience_repeated(self):
        self.check([1.5], 6.0, 4)
        self.check([1.5], 1.5, 1)
        self.check([1.5], 6.1, 0)

    def test_zero_total_and_empty_list(self):
        self.check([3.0, 2.0], 0.0, 0)
        self.check([], 0.0, 0)
        self.check([], 5.0, 0)

    def test_longest_first_is_not_enough(self):
        self.check([4.0, 3.0, 1.0], 6.0, 2)
        self.check([4.0, 3.0], 6.0, 2)

    def test_near_miss_is_not_a_fill(self):
        self.check([2.0], 7.0, 0)
        self.check([7.1], 7.0, 0)

    def test_smallest_unit(self):
        self.check([0.1], 0.1, 1)
        self.check([0.1], 0.3, 3)
        self.check([0.1], 2.0, 20)

    def test_duplicates_and_order(self):
        self.check([2.0, 3.0, 2.0, 3.0, 3.0], 7.0, 3)
        self.check((2.0, 3.0), 7.0, 3)

    def test_input_is_not_changed(self):
        experiences = [3.0, 2.0, 3.0]
        for function in ALL:
            function(experiences, 7.0)
        self.assertEqual(experiences, [3.0, 2.0, 3.0])

    def test_invalid_input(self):
        bad = [([0.0], 1.0), ([2.0, 0.0], 0.0), ([-1.0, 2.0], 3.0),
               ([1.25], 5.0), ([1.0], -1.0), ([1.0], 2.55), ([True], 1.0),
               (["1.0"], 1.0), ([1.0], None), ([], -0.1)]
        for function in ALL:
            for experiences, total in bad:
                with self.subTest(function=function.__name__, case=(experiences, total)):
                    with self.assertRaises(ValueError):
                        function(experiences, total)

    def test_layover_of_a_thousand_hours(self):
        self.assertEqual(fewest_experiences([0.7, 1.1, 2.5], 1000.0), 400)
        self.assertEqual(len(fewest_experiences_plan([0.1], 1000.0)), 10000)


class PlanTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(fewest_experiences_plan([3.0, 2.0], 7.0), [3.0, 2.0, 2.0])
        self.assertEqual(fewest_experiences_plan([3.6, 2.0], 7.5), [])
        self.assertEqual(fewest_experiences_plan([4.0, 3.0, 1.0], 6.0), [3.0, 3.0])

    def test_edges(self):
        self.assertEqual(fewest_experiences_plan([2.0], 0.0), [])
        self.assertEqual(fewest_experiences_plan([], 2.0), [])
        self.assertEqual(fewest_experiences_plan([2.5], 2.5), [2.5])


class FullestTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(fullest_booking([3.6, 2.0], 7.5), (7.2, 2))
        self.assertEqual(fullest_booking([3.0, 2.0], 7.0), (7.0, 3))

    def test_edges(self):
        self.assertEqual(fullest_booking([5.0], 4.9), (0.0, 0))
        self.assertEqual(fullest_booking([5.0], 5.0), (5.0, 1))
        self.assertEqual(fullest_booking([], 4.0), (0.0, 0))
        self.assertEqual(fullest_booking([1.0], 0.0), (0.0, 0))


class LongTotalTests(unittest.TestCase):
    def test_huge_totals(self):
        call = fewest_experiences_long_total
        self.assertEqual(call([3.0, 2.0], 3_000_000_001.0), 1_000_000_001)
        self.assertEqual(call([0.5], 1_000_000_000.0), 2_000_000_000)
        self.assertEqual(call([0.5], 1_000_000_000.1), 0)
        self.assertEqual(call([0.4, 0.6], 1_000_000_000.1), 0)
        self.assertEqual(call([0.5], 1e308), int(1e308) * 2)

    def test_many_short_experiences_are_needed_beside_the_longest(self):
        # In tenths the target ends in 1, and only nine 9s give that last digit.
        # So the plan holds nine 0.9s, the most that a smallest plan can hold.
        self.assertEqual(
            fewest_experiences_long_total([1.0, 0.9], 1_000_000_000.1), 1_000_000_001)

    def test_matches_the_base_function_around_its_threshold(self):
        for tenths in ([9, 8], [7, 5, 3], [10, 4], [6], [11, 10, 1], [12, 9, 6]):
            experiences = [t / 10 for t in tenths]
            for target in range(0, 260):
                self.assertEqual(
                    fewest_experiences_long_total(experiences, target / 10),
                    fewest_experiences(experiences, target / 10),
                    (tenths, target),
                )


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(9)
        solved = unsolved = 0
        for _ in range(1500):
            tenths = [rng.randint(3, 18) for _ in range(rng.randint(1, 4))]
            target = rng.randint(0, 34)
            experiences = [t / 10 for t in tenths]
            total = target / 10
            expected = brute(tenths, target)
            solved += expected is not None
            unsolved += expected is None
            for function in COUNTERS:
                self.assertEqual(function(experiences, total), expected or 0,
                                 (tenths, target))

            plan = fewest_experiences_plan(experiences, total)
            self.assertEqual(len(plan), expected or 0)
            self.assertEqual(plan, sorted(plan, reverse=True))
            self.assertLessEqual(set(plan), set(experiences))
            if plan:
                self.assertEqual(sum(round(h * 10) for h in plan), target)

            reached = next(t for t in range(target, -1, -1)
                           if brute(tenths, t) is not None)
            self.assertEqual(fullest_booking(experiences, total),
                             (reached / 10, brute(tenths, reached)))
        self.assertGreater(solved, 200)
        self.assertGreater(unsolved, 200)


if __name__ == "__main__":
    unittest.main()
