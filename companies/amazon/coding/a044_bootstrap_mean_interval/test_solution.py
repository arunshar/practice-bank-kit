import itertools
import math
import random
import tracemalloc
import unittest
from collections import Counter

import numpy as np

from solution import (
    INTERVAL_METHODS,
    bootstrap_mean_interval,
    bootstrap_means_limited_memory,
    bootstrap_means_loop,
    bootstrap_means_vectorized,
    bootstrap_statistic,
    percentile_interval,
)

MEAN_VERSIONS = (
    bootstrap_means_loop,
    bootstrap_means_vectorized,
    bootstrap_means_limited_memory,
)


def exact_distribution(sample, statistic):
    """Enumerate all n**n equally likely resamples of a tiny sample."""
    n = len(sample)
    counts = Counter(
        round(statistic(row), 9) for row in itertools.product(sample, repeat=n)
    )
    return {value: count / n**n for value, count in counts.items()}


def plain_mean(row):
    return sum(row) / len(row)


def plain_quantile(values, q):
    """Linear interpolation at position q * (m - 1), written by hand."""
    ordered = sorted(values)
    position = q * (len(ordered) - 1)
    below = math.floor(position)
    above = min(below + 1, len(ordered) - 1)
    return ordered[below] + (position - below) * (ordered[above] - ordered[below])


class DistributionTests(unittest.TestCase):
    def assert_matches_exact(self, values, exact):
        """Each observed frequency is within 5 standard errors of the exact one."""
        draws = len(values)
        seen = Counter(round(float(v), 9) for v in values)
        self.assertLessEqual(set(seen), set(exact))
        for value, p in exact.items():
            slack = 5 * math.sqrt(p * (1 - p) / draws) + 1e-12
            self.assertAlmostEqual(seen[value] / draws, p, delta=slack)

    def test_two_value_example(self):
        exact = exact_distribution([0, 1], plain_mean)
        self.assertEqual(exact, {0.0: 0.25, 0.5: 0.5, 1.0: 0.25})
        for version in MEAN_VERSIONS:
            with self.subTest(version=version.__name__):
                self.assert_matches_exact(version([0, 1], 20_000, seed=1), exact)

    def test_random_tiny_samples_against_enumeration(self):
        rand = random.Random(44)
        for trial in range(8):
            sample = [rand.randint(-9, 9) for _ in range(rand.randint(1, 4))]
            exact = exact_distribution(sample, plain_mean)
            for version in MEAN_VERSIONS:
                with self.subTest(sample=sample, version=version.__name__):
                    self.assert_matches_exact(
                        version(sample, 6_000, seed=trial), exact
                    )

    def test_center_and_spread_match_theory(self):
        rand = random.Random(7)
        sample = [rand.expovariate(1.0) for _ in range(40)]
        center = plain_mean(sample)
        spread = math.sqrt(sum((x - center) ** 2 for x in sample) / 40 / 40)
        for version in MEAN_VERSIONS:
            with self.subTest(version=version.__name__):
                means = version(sample, 5_000, seed=3)
                self.assertAlmostEqual(
                    means.mean(), center, delta=5 * spread / math.sqrt(5_000)
                )
                self.assertAlmostEqual(means.std() / spread, 1.0, delta=0.06)

    def test_versions_have_comparable_quantiles(self):
        sample = [2.0, 3.5, 3.9, 4.4, 5.0, 6.1, 7.7, 9.2, 12.5, 20.0]
        results = [version(sample, 20_000, seed=11) for version in MEAN_VERSIONS]
        for q in (0.025, 0.25, 0.5, 0.75, 0.975):
            points = [float(np.quantile(r, q)) for r in results]
            self.assertLess(max(points) - min(points), 0.2)

    def test_maximum_repeats_the_sample_maximum(self):
        sample = list(range(20))
        values = bootstrap_statistic(sample, np.max, 20_000, seed=5)
        expected = 1 - (1 - 1 / 20) ** 20
        self.assertAlmostEqual(np.mean(values == 19), expected, delta=0.02)

    def test_median_against_enumeration(self):
        sample = [1, 4, 10]
        exact = exact_distribution(sample, lambda row: sorted(row)[1])
        self.assert_matches_exact(
            bootstrap_statistic(sample, np.median, 10_000, seed=2), exact
        )


class ShapeSeedAndMemoryTests(unittest.TestCase):
    def test_length_for_many_draw_counts(self):
        for version in MEAN_VERSIONS:
            for draws in (1, 2, 7, 10):
                with self.subTest(version=version.__name__, draws=draws):
                    self.assertEqual(version([1, 2, 3], draws, seed=0).shape, (draws,))

    def test_seed_repeats_and_different_seeds_differ(self):
        sample = [0.1 * i * i for i in range(12)]
        for version in MEAN_VERSIONS:
            with self.subTest(version=version.__name__):
                first = version(sample, 50, seed=9)
                np.testing.assert_array_equal(first, version(sample, 50, seed=9))
                self.assertFalse(np.array_equal(first, version(sample, 50, seed=10)))

    def test_global_random_state_is_untouched(self):
        np.random.seed(123)
        expected = np.random.random()
        np.random.seed(123)
        for version in MEAN_VERSIONS:
            version([1, 2, 3], 5, seed=1)
        self.assertEqual(np.random.random(), expected)

    def test_input_is_not_changed(self):
        sample = np.array([3.0, 1.0, 2.0])
        for version in MEAN_VERSIONS:
            version(sample, 20, seed=1)
        bootstrap_mean_interval(sample, draws=20, seed=1)
        np.testing.assert_array_equal(sample, [3.0, 1.0, 2.0])

    def test_block_sizes_give_valid_independent_means(self):
        rand = random.Random(2)
        sample = [rand.random() for _ in range(30)]
        for max_cells in (30, 59, 60, 61, 200, 10_000):
            with self.subTest(max_cells=max_cells):
                means = bootstrap_means_limited_memory(sample, 103, 4, max_cells)
                self.assertEqual(means.shape, (103,))
                self.assertGreaterEqual(means.min(), min(sample))
                self.assertLessEqual(means.max(), max(sample))
                # Repeated blocks would show up as repeated means.
                self.assertEqual(len(set(means.tolist())), 103)

    def test_memory_limit_is_respected(self):
        sample = [float(i % 17) for i in range(500)]
        tracemalloc.start()
        try:
            bootstrap_means_limited_memory(sample, 5_000, seed=1, max_cells=20_000)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        # All 2.5 million values at once would need 20 MB for the values alone.
        self.assertLess(peak, 4_000_000)


class PercentileTests(unittest.TestCase):
    def test_example_zero_to_one_hundred(self):
        low, high = percentile_interval(list(range(101)), 0.95)
        self.assertAlmostEqual(low, 2.5)
        self.assertAlmostEqual(high, 97.5)

    def test_example_interpolation_and_order(self):
        low, high = percentile_interval([40, 10, 30, 20], 0.5)
        self.assertAlmostEqual(low, 17.5)
        self.assertAlmostEqual(high, 32.5)

    def test_single_value_and_ties(self):
        self.assertEqual(percentile_interval([7], 0.9), (7.0, 7.0))
        self.assertEqual(percentile_interval([2, 2, 2, 2], 0.9), (2.0, 2.0))

    def test_random_against_hand_written_quantile(self):
        rand = random.Random(5)
        for _ in range(200):
            values = [rand.uniform(-5, 5) for _ in range(rand.randint(1, 30))]
            confidence = rand.uniform(0.01, 0.99)
            low, high = percentile_interval(values, confidence)
            tail = (1 - confidence) / 2
            self.assertAlmostEqual(low, plain_quantile(values, tail))
            self.assertAlmostEqual(high, plain_quantile(values, 1 - tail))


class IntervalTests(unittest.TestCase):
    SAMPLE = [2, 4, 4, 5, 7, 9, 11, 14]

    def test_constant_sample(self):
        for method in INTERVAL_METHODS:
            result = bootstrap_mean_interval([5, 5, 5], 100, 0.95, 0, method)
            self.assertEqual(tuple(result), (5.0, 0.0, 5.0, 5.0))

    def test_worked_example(self):
        result = bootstrap_mean_interval(self.SAMPLE, draws=20_000, seed=0)
        self.assertEqual(result.mean, 7.0)
        # Plug-in standard error: sqrt(14.5 / 8), about 1.346.
        self.assertAlmostEqual(result.standard_error, math.sqrt(14.5 / 8), delta=0.04)
        self.assertAlmostEqual(result.low, 4.5, delta=0.2)
        self.assertAlmostEqual(result.high, 9.75, delta=0.2)

    def test_basic_reflects_percentile(self):
        sample = [1, 1, 2, 3, 30]
        a = bootstrap_mean_interval(sample, 2_000, 0.9, 6, "percentile")
        b = bootstrap_mean_interval(sample, 2_000, 0.9, 6, "basic")
        self.assertAlmostEqual(b.low, 2 * a.mean - a.high)
        self.assertAlmostEqual(b.high, 2 * a.mean - a.low)
        self.assertLess(b.low, b.high)

    def test_higher_confidence_is_wider(self):
        narrow = bootstrap_mean_interval(self.SAMPLE, 2_000, 0.8, 1)
        wide = bootstrap_mean_interval(self.SAMPLE, 2_000, 0.99, 1)
        self.assertLess(wide.low, narrow.low)
        self.assertGreater(wide.high, narrow.high)

    def test_standard_error_divides_by_draws_minus_one(self):
        # With two draws, both ends and the standard error come from two means.
        for seed in range(5):
            r = bootstrap_mean_interval(self.SAMPLE, 2, 0.5, seed)
            # The 25% and 75% points are half of the gap between the means apart.
            gap = 2 * (r.high - r.low)
            self.assertAlmostEqual(r.standard_error, gap / math.sqrt(2))


class ValidationTests(unittest.TestCase):
    def test_bad_samples(self):
        bad = ([], [[1, 2], [3, 4]], [1.0, math.nan], [1.0, math.inf])
        for sample in bad:
            for version in MEAN_VERSIONS + (bootstrap_mean_interval,):
                with self.subTest(sample=sample, version=version.__name__):
                    with self.assertRaises(ValueError):
                        version(sample, 10)
            with self.assertRaises(ValueError):
                bootstrap_statistic(sample, np.mean, 10)
            with self.assertRaises(ValueError):
                percentile_interval(sample)

    def test_bad_draws(self):
        for draws in (0, -1, 2.5, True):
            for version in MEAN_VERSIONS + (bootstrap_mean_interval,):
                with self.subTest(draws=draws, version=version.__name__):
                    with self.assertRaises(ValueError):
                        version([1, 2], draws)

    def test_bad_confidence(self):
        for confidence in (0, 1, -0.1, 95, math.nan):
            with self.assertRaises(ValueError):
                percentile_interval([1, 2], confidence)
            with self.assertRaises(ValueError):
                bootstrap_mean_interval([1, 2], 10, confidence)

    def test_interval_minimum_sizes(self):
        with self.assertRaises(ValueError):
            bootstrap_mean_interval([3], 10)
        with self.assertRaises(ValueError):
            bootstrap_mean_interval([1, 2], 1)
        for version in MEAN_VERSIONS:
            self.assertEqual(version([3], 4).tolist(), [3.0] * 4)

    def test_bad_method_memory_limit_and_statistic(self):
        with self.assertRaises(ValueError):
            bootstrap_mean_interval([1, 2], 10, method="magic")
        with self.assertRaises(ValueError):
            bootstrap_means_limited_memory([1, 2, 3], 10, max_cells=2)
        with self.assertRaises(ValueError):
            bootstrap_statistic([1, 2, 3], lambda rows, axis: rows, 10)


class AdversarialTests(unittest.TestCase):
    def test_interval_does_not_hold_the_full_matrix(self):
        sample = [float(i % 13) for i in range(2_000)]
        tracemalloc.start()
        try:
            result = bootstrap_mean_interval(sample, draws=3_000, seed=1)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        # The full matrix has 6 million cells, or 96 MB with its indices.
        self.assertLess(peak, 40_000_000)
        self.assertLess(result.low, result.mean)
        self.assertLess(result.mean, result.high)

    def test_every_item_can_be_picked_including_both_ends(self):
        # One large item at a time shows up in some mean unless it is never drawn.
        for position in (0, 1, 2, 3):
            sample = [0.0] * 4
            sample[position] = 1.0
            for version in MEAN_VERSIONS:
                means = version(sample, 4_000, seed=8)
                self.assertAlmostEqual(means.mean(), 0.25, delta=0.02)

    def test_sample_order_and_shift_do_not_matter(self):
        rand = random.Random(9)
        sample = [rand.expovariate(1.0) for _ in range(25)]
        shifted = [x - 100.0 for x in sample]
        a = bootstrap_mean_interval(sample, 2_000, 0.9, 3)
        b = bootstrap_mean_interval(shifted, 2_000, 0.9, 3)
        self.assertAlmostEqual(a.low - 100.0, b.low)
        self.assertAlmostEqual(a.high - 100.0, b.high)
        self.assertAlmostEqual(a.standard_error, b.standard_error)
        c = bootstrap_mean_interval(sample[::-1], 20_000, 0.9, 4)
        d = bootstrap_mean_interval(sample, 20_000, 0.9, 5)
        self.assertAlmostEqual(c.low, d.low, delta=0.03)
        self.assertAlmostEqual(c.high, d.high, delta=0.03)


if __name__ == "__main__":
    unittest.main()
