import math
import random
import unittest
from fractions import Fraction

from solution import (
    RunningAverage,
    average,
    average_from_line,
    combine_averages,
    precise_average,
)


def brute_mean(values):
    """Exact mean by repeated addition of fractions."""
    if not values:
        return 0
    total = Fraction(0)
    for value in values:
        total += Fraction(value)
    return float(total / len(values))


class AverageTest(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(average([1, 2, 3]), 2.0)
        self.assertIsInstance(average([1, 2, 3]), float)
        self.assertEqual(average([]), 0)
        self.assertIs(type(average([])), int)

    def test_edges(self):
        self.assertEqual(average([7]), 7.0)
        self.assertIsInstance(average([7]), float)
        self.assertEqual(average([1, 2]), 1.5)
        self.assertEqual(average([-5, 5]), 0.0)
        self.assertIsInstance(average([-5, 5]), float)
        self.assertEqual(average([0]), 0.0)
        self.assertEqual(average([-3, -4]), -3.5)
        self.assertEqual(average([0.5, 0.25]), 0.375)

    def test_large_integers_stay_exact_until_division(self):
        self.assertEqual(average([2**53, 1, -(2**53)]), 1 / 3)

    def test_nan_propagates(self):
        result = average([1.0, math.nan])
        self.assertNotEqual(result, result)  # only NaN differs from itself

    def test_input_unchanged(self):
        data = [3, 1, 2]
        average(data)
        self.assertEqual(data, [3, 1, 2])

    def test_random_against_brute(self):
        rng = random.Random(58)
        for _ in range(500):
            values = [rng.randint(-10**6, 10**6) for _ in range(rng.randint(0, 40))]
            self.assertEqual(average(values), brute_mean(values))


class LineTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(average_from_line("1 2 3"), "2.0")
        self.assertEqual(average_from_line(""), "0")
        self.assertEqual(average_from_line(" \t\n"), "0")

    def test_number_forms(self):
        self.assertEqual(average_from_line("  -1.5\t+2.5  \n"), "0.5")
        self.assertEqual(average_from_line(".5 1."), "0.75")
        self.assertEqual(average_from_line("1e2 3E+2"), "200.0")

    def test_bad_tokens(self):
        for line in ["1,2", "a", "nan", "inf", "1_000", "1e999", ".", "-",
                     "\u0661 2", "\uff11", "\u0661.5", "\u00b2", "1.2.3", "1 x"]:
            with self.subTest(line=line), self.assertRaises(ValueError):
                average_from_line(line)


class OverflowTest(unittest.TestCase):
    def test_line_with_a_mean_too_large_for_a_float(self):
        huge = "1" + "0" * 400
        for line in [huge, huge + " 1.5"]:
            with self.assertRaises(ValueError):
                average_from_line(line)
        self.assertEqual(average_from_line(huge + " -" + huge), "0.0")

    def test_running_add_that_overflows_leaves_state(self):
        running = RunningAverage()
        running.add(4)
        with self.assertRaises(OverflowError):
            running.add(10**400)
        self.assertEqual((running.value(), running.count), (4.0, 1))


class PreciseTest(unittest.TestCase):
    def test_basics(self):
        self.assertEqual(precise_average([]), 0)
        self.assertIs(type(precise_average([])), int)
        self.assertEqual(precise_average([1, 2, 3]), 2.0)

    def test_extremes(self):
        self.assertEqual(precise_average([1e16, 1.0, -1e16]), 1 / 3)
        self.assertEqual(precise_average([1e308, 1e308]), 1e308)

    def test_non_finite(self):
        for bad in [math.nan, math.inf, -math.inf]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                precise_average([1.0, bad])

    def test_random_against_brute(self):
        rng = random.Random(59)
        for _ in range(300):
            values = [rng.uniform(-1, 1) * 10.0 ** rng.randint(-20, 20)
                      for _ in range(rng.randint(0, 20))]
            self.assertEqual(precise_average(values), brute_mean(values))


class RunningTest(unittest.TestCase):
    def test_sequence(self):
        running = RunningAverage()
        self.assertEqual((running.value(), running.count), (0, 0))
        self.assertIs(type(running.value()), int)
        for value, expected in [(1, 1.0), (2, 1.5), (3, 2.0)]:
            running.add(value)
            self.assertEqual(running.value(), expected)
        self.assertEqual(running.count, 3)

    def test_opposite_huge_values(self):
        running = RunningAverage()
        running.add(1e308)
        running.add(-1e308)
        self.assertEqual(running.value(), 0.0)

    def test_rejected_value_leaves_state(self):
        running = RunningAverage()
        running.add(4)
        for bad in [math.nan, math.inf]:
            with self.assertRaises(ValueError):
                running.add(bad)
        self.assertEqual((running.value(), running.count), (4.0, 1))

    def test_random_against_brute(self):
        rng = random.Random(60)
        running, seen = RunningAverage(), []
        for _ in range(500):
            seen.append(rng.randint(-1000, 1000))
            running.add(seen[-1])
            self.assertAlmostEqual(running.value(), brute_mean(seen), places=9)


class CombineTest(unittest.TestCase):
    def test_weighting(self):
        self.assertAlmostEqual(combine_averages([(1.0, 3), (5.0, 1)]), 2.0)

    def test_empty_and_zero_counts(self):
        for parts in [[], [(0, 0)], [(math.nan, 0)]]:
            self.assertEqual(combine_averages(parts), 0)
            self.assertIs(type(combine_averages(parts)), int)
        self.assertEqual(combine_averages([(99.0, 0), (4.0, 2), (99.0, 0)]), 4.0)

    def test_huge_means(self):
        self.assertAlmostEqual(
            combine_averages([(1e308, 5), (1e308, 5)]) / 1e308, 1.0)

    def test_bad_input(self):
        for parts in [[(1.0, -1)], [(1.0, 2), (1.0, -1)], [(1.0, 1.5)],
                      [(math.inf, 1)], [(math.nan, 2)]]:
            with self.subTest(parts=parts), self.assertRaises(ValueError):
                combine_averages(parts)

    def test_random_against_brute(self):
        rng = random.Random(61)
        for _ in range(300):
            batches = [[rng.randint(-100, 100) for _ in range(rng.randint(0, 8))]
                       for _ in range(rng.randint(0, 6))]
            parts = [(brute_mean(batch), len(batch)) for batch in batches]
            flat = [value for batch in batches for value in batch]
            self.assertAlmostEqual(combine_averages(parts), brute_mean(flat),
                                   places=9)


if __name__ == "__main__":
    unittest.main()
