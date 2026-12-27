"""Tests for w033. Run with: practicebank test w033 --target solution"""
import random
import unittest
from fractions import Fraction

import numpy as np

from solution import (
    fit_in_batches,
    fit_linear_regression,
    fit_ridge,
    fit_second_way,
    fit_smallest_weights,
    predict,
)


def exact_fit(X, y, penalty=0, fit_intercept=True):
    """Brute force: exact fractions and Gauss-Jordan elimination on integer data.

    Returns (weights, intercept) as fractions, or None when the answer is not unique.
    The intercept is an extra column of ones, so nothing is centered here.
    """
    rows = [[Fraction(v) for v in row] + ([Fraction(1)] if fit_intercept else []) for row in X]
    d, size = len(X[0]), len(rows[0])
    table = []
    for i in range(size):
        line = [sum(r[i] * r[j] for r in rows) for j in range(size)]
        if i < d:
            line[i] += Fraction(penalty)
        line.append(sum(r[i] * Fraction(t) for r, t in zip(rows, y)))
        table.append(line)
    for col in range(size):
        pivot = next((r for r in range(col, size) if table[r][col] != 0), None)
        if pivot is None:
            return None
        table[col], table[pivot] = table[pivot], table[col]
        head = table[col][col]
        table[col] = [v / head for v in table[col]]
        for r in range(size):
            if r != col and table[r][col] != 0:
                factor = table[r][col]
                table[r] = [a - factor * b for a, b in zip(table[r], table[col])]
    answer = [line[-1] for line in table]
    return answer[:d], (answer[d] if fit_intercept else Fraction(0))


def loss(X, y, weights, intercept, penalty=0.0):
    error = np.asarray(y, float) - np.asarray(X, float) @ weights - intercept
    return float(error @ error + penalty * np.dot(weights, weights))


class Base(unittest.TestCase):
    def check(self, result, weights, intercept, places=9):
        got_weights, got_intercept = result
        self.assertEqual(np.shape(got_weights), (len(weights),))
        self.assertIsInstance(got_intercept, float)
        for got, want in zip(got_weights, weights):
            self.assertAlmostEqual(got, float(want), places=places)
        self.assertAlmostEqual(got_intercept, float(intercept), places=places)


FITS = (fit_linear_regression, fit_second_way)


class TestExamples(Base):
    def test_example_1_exact_line(self):
        for fit in FITS:
            self.check(fit([[0], [1], [2]], [1, 3, 5]), [2], 1)

    def test_example_2_noisy_line(self):
        for fit in FITS:
            self.check(fit([[1], [2], [3]], [1, 2, 2]), [0.5], 2 / 3)

    def test_example_3_no_intercept(self):
        for fit in FITS:
            self.check(fit([[1], [2], [3]], [1, 2, 2], fit_intercept=False), [11 / 14], 0)

    def test_example_4_two_features(self):
        X, y = [[0, 0], [1, 0], [0, 1], [1, 1]], [1, 3, 0, 2]
        for fit in FITS:
            self.check(fit(X, y), [2, -1], 1)

    def test_example_5_repeated_feature(self):
        for fit in FITS:
            with self.assertRaises(ValueError):
                fit([[1, 1], [2, 2], [3, 3]], [2, 4, 6])

    def test_variant_ridge(self):
        self.check(fit_ridge([[0], [1], [2]], [1, 3, 5], 2), [1], 2)

    def test_variant_smallest_weights(self):
        self.check(fit_smallest_weights([[1, 1], [2, 2], [3, 3]], [2, 4, 6]), [1, 1], 0)

    def test_variant_batches(self):
        self.check(fit_in_batches([([[0]], [1]), ([[1], [2]], [3, 5])]), [2], 1)

    def test_predict(self):
        got = predict([[1, 2], [3, 4]], [10, 1], 0.5)
        self.assertEqual(got.shape, (2,))
        self.assertEqual(got.tolist(), [12.5, 34.5])


class TestEdges(Base):
    def test_fewest_rows_with_intercept(self):
        for fit in FITS:
            self.check(fit([[1], [3]], [5, 9]), [2], 3)  # n = d + 1
            with self.assertRaises(ValueError):
                fit([[1]], [5])  # n = d

    def test_fewest_rows_without_intercept(self):
        for fit in FITS:
            self.check(fit([[2, 0], [0, 4]], [6, 4], fit_intercept=False), [3, 1], 0)  # n = d
            with self.assertRaises(ValueError):
                fit([[2, 1]], [6], fit_intercept=False)

    def test_constant_column(self):
        # 0.1 has no exact binary form, so a rounded mean would leave tiny residues.
        X = [[0.1, i] for i in range(10)]
        y = [3 * i + 1 for i in range(10)]
        for fit in FITS:
            with self.assertRaises(ValueError):
                fit(X, y)
            weights, intercept = fit(X, y, fit_intercept=False)
            self.check((weights, intercept), [10, 3], 0, places=8)
        self.check(fit_smallest_weights(X, y), [0, 3], 1)
        self.check(fit_ridge(X, y, 1e-9), [0, 3], 1, places=6)
        with self.assertRaises(ValueError):
            fit_in_batches([(X[:4], y[:4]), (X[4:], y[4:])])

    def test_sum_column_is_not_unique(self):
        X = [[a, b, a + b] for a, b in [(1, 2), (2, 0), (5, 1), (3, 3), (0, 7)]]
        for fit in FITS:
            with self.assertRaises(ValueError):
                fit(X, [1, 2, 3, 4, 5])

    def test_constant_target(self):
        for fit in FITS:
            self.check(fit([[1], [5], [6]], [4, 4, 4]), [0], 4)

    def test_large_offset(self):
        X = [[1e8 + i] for i in range(10)]
        y = [3.0 * i + 2 for i in range(10)]
        batches = [(X[:3], y[:3]), (X[3:], y[3:])]
        for result in [fit(X, y) for fit in FITS] + [fit_in_batches(batches)]:
            self.assertAlmostEqual(result[0][0], 3.0, places=9)
            np.testing.assert_allclose(predict(X, *result), y, atol=1e-5)

    def test_very_different_units(self):
        rng = np.random.default_rng(1)
        X = rng.normal(size=(50, 3)) * [1e7, 1.0, 1e-7]
        want = np.array([2e-7, -3.0, 5e7])
        for fit in FITS:
            weights, intercept = fit(X, X @ want + 4)
            np.testing.assert_allclose(weights, want, rtol=1e-8)
            self.assertAlmostEqual(intercept, 4.0, places=7)

    def test_close_to_dependent_is_still_solved(self):
        X = [[i, i + 0.001 * (i % 2)] for i in range(10)]
        y = [2 * a - b + 1 for a, b in X]
        for fit in FITS:
            self.check(fit(X, y), [2, -1], 1, places=4)

    def test_all_zero_features(self):
        X, y = [[0, 0], [0, 0], [0, 0]], [1, 2, 6]
        for fit in FITS:
            for with_intercept in (True, False):
                with self.assertRaises(ValueError):
                    fit(X, y, with_intercept)
        self.check(fit_smallest_weights(X, y), [0, 0], 3)
        self.check(fit_ridge(X, y, 1), [0, 0], 3)

    def test_repeated_rows_count_once_per_copy(self):
        # Two copies of the last row pull the line toward it.
        X, y = [[1], [2], [3], [3]], [1, 2, 2, 2]
        want = exact_fit(X, y)
        for fit in FITS:
            self.check(fit(X, y), *want)

    def test_batches_that_are_singular_alone(self):
        # Every batch has a constant feature, so only the gaps between batches carry the slope.
        batches = [([[5], [5]], [1, 3]), ([[7]], [6]), ([[9], [9], [9]], [9, 10, 11])]
        want = exact_fit([[5], [5], [7], [9], [9], [9]], [1, 3, 6, 9, 10, 11])
        self.check(fit_in_batches(batches), *want)

    def test_input_is_not_changed(self):
        X, y = np.array([[1.0], [2.0], [4.0]]), np.array([1.0, 2.0, 2.0])
        keep_X, keep_y = X.copy(), y.copy()
        for fit in FITS + (fit_smallest_weights,):
            fit(X, y)
        fit_ridge(X, y, 1)
        fit_in_batches([(X, y), (X, y)])
        self.assertTrue((X == keep_X).all() and (y == keep_y).all())


class TestBadInput(unittest.TestCase):
    def test_shapes_and_values(self):
        good_X, good_y = [[1.0], [2.0], [4.0]], [1.0, 2.0, 3.0]
        bad = [
            ([1.0, 2.0, 4.0], good_y),
            ([], []),
            ([[], [], []], good_y),
            (good_X, [1.0, 2.0]),
            (good_X, [[1.0], [2.0], [3.0]]),
            ([[1.0], [float("nan")], [4.0]], good_y),
            (good_X, [1.0, float("inf"), 3.0]),
        ]
        fits = FITS + (
            fit_smallest_weights,
            lambda X, y: fit_ridge(X, y, 1.0),
            lambda X, y: fit_in_batches([(X, y)]),
        )
        for fit in fits:
            for X, y in bad:
                with self.assertRaises(ValueError):
                    fit(X, y)

    def test_penalty(self):
        for penalty in (-1, -1e-12, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                fit_ridge([[1], [2], [4]], [1, 2, 3], penalty)

    def test_batches(self):
        with self.assertRaises(ValueError):
            fit_in_batches([])
        with self.assertRaises(ValueError):
            fit_in_batches([([[1], [2]], [1, 2]), ([[1, 2]], [3])])

    def test_predict(self):
        with self.assertRaises(ValueError):
            predict([[1, 2]], [1], 0)
        for intercept in (float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                predict([[1]], [1], intercept)


class TestRidge(Base):
    def test_zero_penalty_matches_plain_fit(self):
        X, y = [[1, 2], [2, 0], [5, 1], [3, 3]], [1, 0, 2, 5]
        self.check(fit_ridge(X, y, 0), *fit_linear_regression(X, y))
        with self.assertRaises(ValueError):
            fit_ridge([[1, 1], [2, 2], [3, 3]], [2, 4, 6], 0)

    def test_repeated_feature_shares_the_weight(self):
        # Centered data: gram entries 2, cross entries 4, so w = 4 / (2 + 2 + 1).
        self.check(fit_ridge([[1, 1], [2, 2], [3, 3]], [2, 4, 6], 1), [0.8, 0.8], 0.8)

    def test_tiny_relative_penalty_is_refused_for_repeated_features(self):
        X = [[1e6 * i, 1e6 * i] for i in range(10)]
        y = [2 * i for i in range(10)]
        with self.assertRaises(ValueError):
            fit_ridge(X, y, 1)
        weights, _ = fit_ridge(X, y, 1e6)
        np.testing.assert_allclose(weights, [1e-6, 1e-6], rtol=1e-6)

    def test_huge_penalty_leaves_the_mean(self):
        weights, intercept = fit_ridge([[1], [2], [6]], [10, 20, 60], 1e12)
        self.assertAlmostEqual(weights[0], 0, places=6)
        self.assertAlmostEqual(intercept, 30, places=6)

    def test_shifting_the_target_moves_only_the_intercept(self):
        X, y = [[1, 2], [2, 0], [5, 1], [3, 3]], [1, 0, 2, 5]
        weights, intercept = fit_ridge(X, y, 3)
        self.check(fit_ridge(X, [v + 1000 for v in y], 3), weights, intercept + 1000)

    def test_more_features_than_rows(self):
        X, y = [[1, 0, 2, 1], [0, 3, 1, 1]], [1, 2]
        want = exact_fit(X, y, 1)
        self.check(fit_ridge(X, y, 1), *want)


class TestRandom(Base):
    def test_against_exact_fractions(self):
        rng = random.Random(33)
        unique = repeated = 0
        for _ in range(400):
            d, n = rng.randint(1, 4), rng.randint(1, 9)
            X = [[rng.randint(-3, 3) for _ in range(d)] for _ in range(n)]
            y = [rng.randint(-9, 9) for _ in range(n)]
            for with_intercept in (True, False):
                want = exact_fit(X, y, 0, with_intercept)
                for fit in FITS:
                    if want is None:
                        with self.assertRaises(ValueError):
                            fit(X, y, with_intercept)
                    else:
                        self.check(fit(X, y, with_intercept), *want, places=7)
                if want is None:
                    repeated += 1
                else:
                    unique += 1
                    self.check(fit_smallest_weights(X, y, with_intercept), *want, places=7)
                penalty = rng.randint(1, 5)
                want = exact_fit(X, y, penalty, with_intercept)
                self.check(fit_ridge(X, y, penalty, with_intercept), *want, places=7)
        self.assertGreater(unique, 100)
        self.assertGreater(repeated, 100)

    def test_smallest_weights_when_not_unique(self):
        # As the penalty shrinks, the exact ridge answer approaches the smallest weights.
        rng = random.Random(34)
        for _ in range(60):
            n = rng.randint(1, 3)
            X = [[rng.randint(-3, 3) for _ in range(4)] for _ in range(n)]
            y = [rng.randint(-9, 9) for _ in range(n)]
            for with_intercept in (True, False):
                want = exact_fit(X, y, Fraction(1, 10**12), with_intercept)
                self.check(fit_smallest_weights(X, y, with_intercept), *want, places=6)

    def test_batches_match_one_fit(self):
        rng = np.random.default_rng(35)
        for _ in range(60):
            X = rng.normal(size=(40, 3)) + 50
            y = rng.normal(size=40)
            cuts = sorted(rng.choice(np.arange(1, 40), size=4, replace=False))
            pieces = zip(np.split(X, cuts), np.split(y, cuts))  # can be read only once
            self.check(fit_in_batches(pieces), *fit_linear_regression(X, y), places=8)

    def test_no_small_step_lowers_the_loss(self):
        rng = np.random.default_rng(36)
        X, y = rng.normal(size=(30, 4)), rng.normal(size=30)
        for penalty in (0.0, 2.5):
            weights, intercept = fit_ridge(X, y, penalty)
            best = loss(X, y, weights, intercept, penalty)
            for _ in range(200):
                step = rng.normal(size=5) * 0.01
                self.assertGreater(
                    loss(X, y, weights + step[:4], intercept + step[4], penalty), best
                )


if __name__ == "__main__":
    unittest.main()
