import math
import random
import unittest
from fractions import Fraction

import numpy as np

from solution import (
    MAX_COUNT,
    RunningMoments,
    mean_and_variance,
    normal_log_likelihood,
    normal_log_likelihood_gradient,
    solve,
)


def exact_moments(sample, ddof=0):
    """Exact mean and variance. The variance comes from all ordered pairs, with no mean."""
    numbers = [Fraction(x) for x in sample]
    n = len(numbers)
    pair_total = sum((a - b) ** 2 for a in numbers for b in numbers)
    return sum(numbers) / n, pair_total / (2 * n * (n - ddof))


def running(sample):
    moments = RunningMoments()
    for value in sample:
        moments.add(value)
    return moments


class MeanAndVarianceTest(unittest.TestCase):
    def check(self, got, mean, variance):
        np.testing.assert_allclose(got[0], mean, rtol=1e-12, atol=1e-12)
        np.testing.assert_allclose(got[1], variance, rtol=1e-12, atol=1e-12)
        self.assertEqual(np.shape(got[0]), np.shape(mean))
        self.assertEqual(np.shape(got[1]), np.shape(variance))

    def test_vector_both_divisors(self):
        self.check(mean_and_variance([1, 2, 3, 4]), 2.5, 1.25)
        self.check(mean_and_variance([1, 2, 3, 4], ddof=1), 2.5, 5 / 3)

    def test_axis_none_returns_floats(self):
        mean, variance = mean_and_variance([[1, 2, 3], [4, 5, 9]])
        self.assertIsInstance(mean, float)
        self.assertIsInstance(variance, float)
        self.check((mean, variance), 4.0, 40 / 6)

    def test_matrix_by_axis(self):
        table = [[1, 2, 3], [4, 5, 9]]
        self.check(mean_and_variance(table, axis=0), [2.5, 3.5, 6], [2.25, 2.25, 9])
        self.check(mean_and_variance(table, axis=1), [2, 6], [2 / 3, 14 / 3])
        self.check(mean_and_variance(table, axis=1, ddof=1), [2, 6], [1, 7])

    def test_square_matrix_rows(self):
        self.check(mean_and_variance([[1, 2], [3, 7]], axis=1), [1.5, 5], [0.25, 4])

    def test_negative_axis_counts_from_the_end(self):
        cube = np.arange(24).reshape(2, 3, 4) ** 2
        for axis in range(3):
            first = mean_and_variance(cube, axis=axis)
            second = mean_and_variance(cube, axis=axis - 3)
            self.check(second, first[0], first[1])
            self.check(first, cube.mean(axis=axis), cube.var(axis=axis))

    def test_one_dimensional_axis_zero(self):
        self.check(mean_and_variance([2, 4], axis=0), 3.0, 1.0)

    def test_single_value(self):
        self.check(mean_and_variance([7]), 7.0, 0.0)
        with self.assertRaises(ValueError):
            mean_and_variance([7], ddof=1)
        with self.assertRaises(ValueError):
            mean_and_variance([[1, 2, 3]], axis=0, ddof=1)

    def test_two_values_with_ddof_one(self):
        self.check(mean_and_variance([1, 3], ddof=1), 2.0, 2.0)

    def test_small_integer_type_does_not_overflow(self):
        self.check(mean_and_variance(np.array([100, 120], dtype=np.int8)), 110.0, 100.0)

    def test_unsigned_type_does_not_wrap(self):
        self.check(mean_and_variance(np.array([0, 4], dtype=np.uint8)), 2.0, 4.0)

    def test_half_precision_is_widened(self):
        self.check(mean_and_variance(np.array([1000, 3000], dtype=np.float16)), 2000.0, 1e6)

    def test_booleans_count_as_zero_and_one(self):
        self.check(mean_and_variance([True, False, True, True]), 0.75, 0.1875)

    def test_large_offset(self):
        sample = [1e9 + 4, 1e9 + 7, 1e9 + 13, 1e9 + 16]
        self.check(mean_and_variance(sample), 1e9 + 10, 22.5)
        self.check(mean_and_variance(sample, ddof=1), 1e9 + 10, 30.0)

    def test_input_is_not_changed(self):
        data = np.array([[1.0, 5.0], [2.0, 9.0]])
        before = data.copy()
        mean_and_variance(data, axis=0)
        np.testing.assert_array_equal(data, before)

    def test_empty_groups(self):
        for values, axis in (([], None), ([], 0), (np.zeros((0, 3)), 0), (np.zeros((3, 0)), 1)):
            with self.subTest(axis=axis), self.assertRaises(ValueError):
                mean_and_variance(values, axis=axis)

    def test_no_groups_gives_empty_results(self):
        mean, variance = mean_and_variance(np.zeros((0, 3)), axis=1)
        self.assertEqual((mean.shape, variance.shape), ((0,), (0,)))

    def test_bad_axis(self):
        for axis in (2, -3, True, 1.0, "0"):
            with self.subTest(axis=axis), self.assertRaises(ValueError):
                mean_and_variance([[1, 2], [3, 4]], axis=axis)

    def test_bad_ddof(self):
        for ddof in (-1, 2, True, 0.5, None):
            with self.subTest(ddof=ddof), self.assertRaises(ValueError):
                mean_and_variance([1, 2, 3, 4], ddof=ddof)

    def test_bad_values(self):
        bad = ([1, math.nan], [1, math.inf], [-math.inf], ["1", "2"], [1j], [None], [[1], [1, 2]], 5)
        for values in bad:
            with self.subTest(values=values), self.assertRaises(ValueError):
                mean_and_variance(values)

    def test_integers_beyond_64_bits_are_rejected(self):
        self.check(mean_and_variance([2**62, 2**62]), float(2**62), 0.0)
        for values in ([2**70], [10**400, 1]):
            with self.assertRaises(ValueError):
                mean_and_variance(values)

    def test_random_against_exact_pairs(self):
        rng = random.Random(59)
        for _ in range(300):
            rows, columns = rng.randint(1, 5), rng.randint(1, 5)
            table = [[rng.randint(-40, 40) / 8 for _ in range(columns)] for _ in range(rows)]
            groups = {
                None: [sum(table, [])],
                0: [list(column) for column in zip(*table)],
                1: table,
            }
            for axis, samples in groups.items():
                for ddof in (0, 1):
                    if len(samples[0]) <= ddof:
                        continue
                    exact = [exact_moments(sample, ddof) for sample in samples]
                    means = [float(pair[0]) for pair in exact]
                    variances = [float(pair[1]) for pair in exact]
                    if axis is None:
                        means, variances = means[0], variances[0]
                    self.check(mean_and_variance(table, axis, ddof), means, variances)


class SolveTest(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(solve("4\n1 2 3 4\n"), "2.500000 1.250000")
        self.assertEqual(solve("3\n5 5 5\n"), "5.000000 0.000000")

    def test_other_inputs(self):
        self.assertEqual(solve("1\n-2.5"), "-2.500000 0.000000")
        self.assertEqual(solve("3\n1e3 -1E3\n  +0.0"), "0.000000 666666.666667")
        self.assertEqual(solve("3\n0.1 0.1 0.1"), "0.100000 0.000000")

    def test_tiny_negative_mean_keeps_its_sign(self):
        self.assertEqual(solve("1\n-0.0000001"), "-0.000000 0.000000")

    def test_count_limits(self):
        self.assertEqual(MAX_COUNT, 200_000)
        half = MAX_COUNT // 2
        self.assertEqual(solve(f"{MAX_COUNT}\n" + "1 3 " * half), "2.000000 1.000000")
        with self.assertRaises(ValueError):
            solve(f"{MAX_COUNT + 1}\n" + "1 " * (MAX_COUNT + 1))

    def test_malformed_inputs(self):
        bad = (
            "", " \n", "0\n", "-1\n5", "2\n1", "2\n1 2 3", "x\n1", "1.0\n1", "1\nabc", "1\nnan",
            "1\ninf", "1\n1_0", "\u0661\n5", "1\n\u0665",
        )
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)


class LikelihoodTest(unittest.TestCase):
    def test_known_values(self):
        self.assertAlmostEqual(normal_log_likelihood([0], 0, 1), -0.5 * math.log(2 * math.pi))
        expected = -math.log(2 * math.pi * 4) - (1 + 9) / 8
        self.assertAlmostEqual(normal_log_likelihood([1, 3], 0, 4), expected)

    def test_known_gradient(self):
        by_mean, by_variance = normal_log_likelihood_gradient([1, 3], 0, 4)
        self.assertAlmostEqual(by_mean, 1.0)
        self.assertAlmostEqual(by_variance, -2 / 8 + 10 / 32)

    def test_estimates_beat_other_parameters(self):
        rng = random.Random(7)
        for _ in range(100):
            sample = [rng.gauss(3, 2) for _ in range(rng.randint(2, 12))]
            mean, variance = mean_and_variance(sample)
            best = normal_log_likelihood(sample, mean, variance)
            for slope in normal_log_likelihood_gradient(sample, mean, variance):
                self.assertAlmostEqual(slope, 0.0, places=6)
            for shift in (-1.0, -0.1, 0.0, 0.1, 1.0):
                for scale in (0.2, 0.9, 1.0, 1.1, 5.0):
                    if (shift, scale) != (0.0, 1.0):
                        other = normal_log_likelihood(sample, mean + shift, variance * scale)
                        self.assertLess(other, best)

    def test_gradient_matches_finite_differences(self):
        rng = random.Random(8)
        step = 1e-5
        for _ in range(100):
            sample = [rng.uniform(-3, 3) for _ in range(rng.randint(1, 8))]
            mean, variance = rng.uniform(-2, 2), rng.uniform(0.5, 4)
            by_mean, by_variance = normal_log_likelihood_gradient(sample, mean, variance)
            up = normal_log_likelihood(sample, mean + step, variance)
            down = normal_log_likelihood(sample, mean - step, variance)
            self.assertAlmostEqual(by_mean, (up - down) / (2 * step), places=4)
            up = normal_log_likelihood(sample, mean, variance + step)
            down = normal_log_likelihood(sample, mean, variance - step)
            self.assertAlmostEqual(by_variance, (up - down) / (2 * step), places=4)

    def test_very_small_variance(self):
        # variance * variance is 0 in float64 here, but both derivatives are finite.
        by_mean, by_variance = normal_log_likelihood_gradient([0, 0], 0, 1e-200)
        self.assertEqual(by_mean, 0.0)
        self.assertAlmostEqual(by_variance / -1e200, 1.0)

    def test_constant_sample_has_no_maximum(self):
        scores = [normal_log_likelihood([5, 5, 5], 5, v) for v in (1, 1e-3, 1e-6, 1e-9)]
        self.assertEqual(scores, sorted(scores))
        self.assertGreater(scores[-1], scores[0] + 20)

    def test_bad_arguments(self):
        for function in (normal_log_likelihood, normal_log_likelihood_gradient):
            for args in (
                ([1, 2], 0, 0), ([1, 2], 0, -1), ([1, 2], 0, math.nan), ([1, 2], 0, math.inf),
                ([1, 2], math.nan, 1), ([], 0, 1), ([[1, 2]], 0, 1), ([math.nan], 0, 1),
                ([1, 2], 10**400, 1), ([1, 2], 0, 10**400), ([1, 2], "0", 1), ([1, 2], 0, None),
            ):
                with self.subTest(args=args), self.assertRaises(ValueError):
                    function(*args)


class RunningMomentsTest(unittest.TestCase):
    def check(self, moments, sample):
        self.assertEqual(moments.count(), len(sample))
        for ddof in (0, 1):
            if len(sample) > ddof:
                mean, variance = exact_moments(sample, ddof)
                self.assertAlmostEqual(moments.mean(), float(mean), places=9)
                self.assertAlmostEqual(moments.variance(ddof), float(variance), places=9)

    def test_small_stream_after_each_value(self):
        moments, seen = RunningMoments(), []
        for value in (4, 7, 13, 16):
            moments.add(value)
            seen.append(value)
            self.check(moments, seen)

    def test_empty_and_single(self):
        moments = RunningMoments()
        self.assertEqual(moments.count(), 0)
        with self.assertRaises(ValueError):
            moments.mean()
        with self.assertRaises(ValueError):
            moments.variance()
        moments.add(np.float32(2.5))
        self.assertEqual((moments.mean(), moments.variance()), (2.5, 0.0))
        with self.assertRaises(ValueError):
            moments.variance(ddof=1)

    def test_rejected_value_changes_nothing(self):
        moments = running([1, 2])
        for value in (math.nan, math.inf, "3", None, 1j, 10**400):
            with self.subTest(value=value), self.assertRaises(ValueError):
                moments.add(value)
        self.check(moments, [1, 2])
        with self.assertRaises(ValueError):
            moments.variance(ddof=2)

    def test_large_offset(self):
        moments = running([1e9 + 4, 1e9 + 7, 1e9 + 13, 1e9 + 16])
        self.assertAlmostEqual(moments.variance(), 22.5, places=6)

    def test_merge_random_splits(self):
        rng = random.Random(60)
        for _ in range(300):
            left = [rng.randint(-50, 50) / 4 for _ in range(rng.randint(0, 6))]
            right = [rng.randint(-50, 50) / 4 for _ in range(rng.randint(0, 6))]
            a, b = running(left), running(right)
            self.check(a.merge(b), left + right)
            self.check(a, left)
            self.check(b, right)

    def test_merge_with_very_different_sizes(self):
        many, one = running([2] * 999), running([1002])
        for joined in (many.merge(one), one.merge(many)):
            self.assertEqual(joined.count(), 1000)
            self.assertAlmostEqual(joined.mean(), 3.0)
            # 999 values are 1 below the mean, and one value is 999 above it.
            self.assertAlmostEqual(joined.variance(), 999.0)
            self.assertAlmostEqual(joined.variance(ddof=1), 1000.0)

    def test_merge_with_itself_and_later_adds(self):
        a = running([1, 5])
        double = a.merge(a)
        self.check(double, [1, 5, 1, 5])
        double.add(9)
        self.check(double, [1, 5, 1, 5, 9])
        self.check(a, [1, 5])


if __name__ == "__main__":
    unittest.main()
