"""Tests for the linear regression training loop."""

import copy
import itertools
import math
import random
import unittest
from fractions import Fraction

from solution import (
    compute_gradients,
    mean_squared_error,
    train_linear,
    train_linear_batches,
    update_parameters,
)


def exact_mse(rows, targets, params):
    """Mean squared error in exact arithmetic. The last parameter is the bias."""
    total = Fraction(0)
    for row, target in zip(rows, targets):
        guess = params[-1] + sum(w * x for w, x in zip(params, row))
        total += (guess - target) ** 2
    return total / len(rows)


def slopes(rows, targets, params):
    """Central differences, which are exact for a quadratic loss with Fractions."""
    result = []
    for j in range(len(params)):
        up, down = list(params), list(params)
        up[j] += 1
        down[j] -= 1
        result.append(
            (exact_mse(rows, targets, up) - exact_mse(rows, targets, down)) / 2
        )
    return result


def brute_train(rows, targets, rate, orders, size, factor=1, l2=0, fit_bias=True):
    """Train with exact difference quotients, visiting rows in the given orders."""
    params = [Fraction(0)] * (len(rows[0]) + 1)
    losses = []
    for order in orders:
        losses.append(factor * exact_mse(rows, targets, params))
        left = list(order)
        while left:
            now, left = left[:size], left[size:]
            grad = slopes([rows[i] for i in now], [targets[i] for i in now], params)
            grad = [factor * g for g in grad]
            for j in range(len(params) - 1):
                grad[j] += 2 * l2 * params[j]
            if not fit_bias:
                grad[-1] = 0
            params = [p - rate * g for p, g in zip(params, grad)]
    return params, losses


class Base(unittest.TestCase):
    def assert_list(self, got, want, tol=1e-9):
        self.assertEqual(len(got), len(want))
        for a, b in zip(got, want):
            self.assertTrue(
                math.isclose(a, b, rel_tol=tol, abs_tol=tol), f"{got} != {want}"
            )

    def assert_fit(self, fit, params, losses, tol=1e-9):
        self.assert_list([*fit.weights, fit.bias], params, tol)
        self.assert_list(fit.losses, losses, tol)


class Examples(Base):
    ROWS = [[1], [2]]
    TARGETS = [2, 4]

    def test_example_1_loss_and_derivatives(self):
        self.assertAlmostEqual(mean_squared_error(self.ROWS, self.TARGETS, [0], 0), 10)
        weights, bias = compute_gradients(self.ROWS, self.TARGETS, [0], 0)
        self.assert_list([*weights, bias], [-10, -6])

    def test_example_2_one_step(self):
        weights, bias = update_parameters([0], 0, [-10], -6, 0.1)
        self.assert_list([*weights, bias], [1.0, 0.6])

    def test_example_3_one_epoch(self):
        fit = train_linear(self.ROWS, self.TARGETS, 0.1, 1)
        self.assert_fit(fit, [1.0, 0.6], [10])

    def test_example_4_two_epochs(self):
        fit = train_linear(self.ROWS, self.TARGETS, 0.1, 2)
        self.assert_fit(fit, [1.32, 0.78], [10, 1.06])

    def test_example_5_two_features(self):
        rows, targets = [[1, 0], [0, 2]], [1, 2]
        self.assertAlmostEqual(mean_squared_error(rows, targets, [0, 0], 0), 2.5)
        weights, bias = compute_gradients(rows, targets, [0, 0], 0)
        self.assert_list([*weights, bias], [-1, -4, -3])

    def test_variant_loss_factor(self):
        fit = train_linear(self.ROWS, self.TARGETS, 0.1, 1, loss_factor=0.5)
        self.assert_fit(fit, [0.5, 0.3], [5])
        weights, bias = compute_gradients(self.ROWS, self.TARGETS, [0], 0, 0.5)
        self.assert_list([*weights, bias], [-5, -3])

    def test_variant_no_bias(self):
        fit = train_linear(self.ROWS, self.TARGETS, 0.1, 2, fit_bias=False)
        self.assert_fit(fit, [1.5, 0.0], [10, 2.5])

    def test_variant_l2(self):
        fit = train_linear(self.ROWS, self.TARGETS, 0.1, 2, l2=0.5)
        self.assert_fit(fit, [1.22, 0.78], [10, 1.06])

    def test_variant_batches(self):
        fit = train_linear_batches(self.ROWS, self.TARGETS, 0.1, 1, 1, shuffle=False)
        self.assert_fit(fit, [1.52, 0.96], [10])

    def test_short_last_batch(self):
        fit = train_linear_batches([[1], [2], [3]], [2, 4, 6], 0.1, 1, 2, shuffle=False)
        self.assert_fit(fit, [2.44, 1.08], [56 / 3])


class EdgeCases(Base):
    def test_zero_epochs(self):
        self.assertEqual(tuple(train_linear([[1, 2]], [1], 0.1, 0)), ([0, 0], 0, []))
        self.assertEqual(
            tuple(train_linear_batches([[1, 2]], [1], 0.1, 0, 1)), ([0, 0], 0, [])
        )

    def test_perfect_start_does_not_move(self):
        fit = train_linear([[1], [2]], [0, 0], 0.1, 3)
        self.assertEqual(tuple(fit), ([0.0], 0.0, [0.0, 0.0, 0.0]))

    def test_single_row(self):
        # The error is -3, so the slopes are -12 and -6.
        self.assert_fit(train_linear([[2]], [3], 0.1, 1), [1.2, 0.6], [9])

    def test_positive_derivative_lowers_the_parameter(self):
        weights, bias = update_parameters([1, -1], 2, [4, -2], 6, 0.5)
        self.assert_list([*weights, bias], [-1, 0, -1])

    def test_group_of_all_rows_equals_plain_training(self):
        rows, targets = [[1], [2], [4]], [1, 0, 3]
        plain = train_linear(rows, targets, 0.01, 5)
        for size in (3, 4, 100):
            fit = train_linear_batches(rows, targets, 0.01, 5, size, shuffle=False)
            self.assert_fit(fit, [*plain.weights, plain.bias], plain.losses)

    def test_loss_factor_acts_like_a_learning_rate_change(self):
        rows, targets = [[1, 2], [0, 1], [3, 1]], [1, 2, 0]
        full = train_linear(rows, targets, 0.02, 20)
        half = train_linear(rows, targets, 0.04, 20, loss_factor=0.5)
        self.assert_fit(
            half, [*full.weights, full.bias], [loss / 2 for loss in full.losses]
        )

    def test_l2_never_touches_the_bias(self):
        plain = train_linear([[0], [0]], [3, 5], 0.1, 4)
        self.assertEqual(plain, train_linear([[0], [0]], [3, 5], 0.1, 4, l2=2))

    def test_inputs_are_not_changed(self):
        rows, targets = [[1, 2], [3, 4], [5, 6]], [1, 0, 1]
        weights, grads = [1, 2], [3, 4]
        before = copy.deepcopy((rows, targets, weights, grads))
        train_linear(rows, targets, 0.001, 3, l2=0.1)
        train_linear_batches(rows, targets, 0.001, 3, 2)
        compute_gradients(rows, targets, weights, 0)
        update_parameters(weights, 0, grads, 1, 0.1)
        self.assertEqual((rows, targets, weights, grads), before)

    def test_divergence_raises(self):
        with self.assertRaises(ValueError):
            train_linear([[10], [20]], [1, 2], 10, 1000)
        with self.assertRaises(ValueError):
            train_linear_batches([[10], [20]], [1, 2], 10, 1000, 1)

    def test_single_steps_do_not_raise_on_overflow(self):
        self.assertEqual(mean_squared_error([[1]], [1e200], [0], 0), math.inf)
        weights, bias = compute_gradients([[1e200]], [1e200], [0], 0)
        self.assertEqual((weights, bias), ([-math.inf], -2e200))
        self.assertEqual(
            update_parameters([1e308], 0, [-1e308], 0, 10), ([math.inf], 0)
        )

    def test_duplicate_columns_share_the_weight(self):
        # The two weights start equal and get equal derivatives forever.
        rows, targets = [[1, 1], [2, 2], [-3, -3]], [2, 4, -6]
        fit = train_linear(rows, targets, 0.05, 500)
        self.assertEqual(fit.weights[0], fit.weights[1])
        self.assert_list([*fit.weights, fit.bias], [1, 1, 0], tol=1e-8)

    def test_overflow_in_the_first_loss_raises(self):
        # The target is finite, but its square is not.
        with self.assertRaises(ValueError):
            train_linear([[1]], [1e200], 0.1, 1)
        with self.assertRaises(ValueError):
            train_linear_batches([[1]], [1e200], 0.1, 1, 1)

    def test_overflow_in_the_last_update_raises(self):
        # The only loss is 1e200, and the step of 1e300 * 2e100 overflows.
        with self.assertRaises(ValueError):
            train_linear([[1]], [1e100], 1e300, 1)
        with self.assertRaises(ValueError):
            train_linear_batches([[1]], [1e100], 1e300, 1, 1)


class RandomOrder(Base):
    ROWS = [[1], [2], [3]]
    TARGETS = [1, 0, 3]
    ORDERS = list(itertools.permutations(range(3)))

    def outcome(self, orders):
        params, _ = brute_train(self.ROWS, self.TARGETS, Fraction(1, 16), orders, 1)
        return tuple(round(float(p), 9) for p in params)

    def run_seed(self, epochs, seed):
        fit = train_linear_batches(self.ROWS, self.TARGETS, 1 / 16, epochs, 1, seed=seed)
        return tuple(round(p, 9) for p in [*fit.weights, fit.bias])

    def test_every_order_appears(self):
        allowed = {self.outcome([order]) for order in self.ORDERS}
        self.assertEqual(len(allowed), 6)
        self.assertEqual({self.run_seed(1, s) for s in range(200)}, allowed)

    def test_each_epoch_gets_a_fresh_order(self):
        allowed = {self.outcome(p) for p in itertools.product(self.ORDERS, repeat=2)}
        repeated = {self.outcome([p, p]) for p in self.ORDERS}
        seen = {self.run_seed(2, s) for s in range(200)}
        self.assertLessEqual(seen, allowed)
        self.assertGreater(len(seen - repeated), 6)

    def test_same_seed_same_result(self):
        random.seed(1)
        first = self.run_seed(4, 7)
        random.seed(2)
        self.assertEqual(first, self.run_seed(4, 7))


class Validation(Base):
    def test_bad_data(self):
        bad = [
            ([], []),
            ([[]], [1]),
            ([[1], [2, 3]], [1, 0]),
            ([[1], [2]], [1]),
            ([[1]], [1, 0]),
            ([[math.nan]], [1]),
            ([[math.inf]], [1]),
            ([[True]], [1]),
            ([["1"]], [1]),
            ([[10**400]], [1]),
            ([[1]], [math.nan]),
            ([[1]], [None]),
        ]
        for rows, targets in bad:
            width = len(rows[0]) if rows else 1
            with self.subTest(rows=rows, targets=targets):
                with self.assertRaises(ValueError):
                    train_linear(rows, targets, 0.1, 1)
                with self.assertRaises(ValueError):
                    train_linear_batches(rows, targets, 0.1, 1, 1)
                for function in (mean_squared_error, compute_gradients):
                    with self.assertRaises(ValueError):
                        function(rows, targets, [0] * width, 0)

    def test_bad_parameters(self):
        for weights, bias in [([], 0), ([1, 2], 0), ([math.nan], 0), ([1], math.inf)]:
            for function in (mean_squared_error, compute_gradients):
                with self.subTest(weights=weights, bias=bias):
                    with self.assertRaises(ValueError):
                        function([[1]], [1], weights, bias)

    def test_bad_update(self):
        bad = [
            ([], 0, [], 0, 0.1),
            ([1], 0, [1, 2], 0, 0.1),
            ([1, 2], 0, [1], 0, 0.1),
            ([math.nan], 0, [1], 0, 0.1),
            ([1], math.inf, [1], 0, 0.1),
            ([1], 0, [math.inf], 0, 0.1),
            ([1], 0, [1], math.nan, 0.1),
            ([1], 0, [1], 0, 0),
            ([1], 0, [1], 0, -0.1),
        ]
        for case in bad:
            with self.subTest(case=case), self.assertRaises(ValueError):
                update_parameters(*case)

    def test_bad_settings(self):
        shared = [
            {"learning_rate": 0},
            {"learning_rate": -0.1},
            {"learning_rate": math.nan},
            {"epochs": -1},
            {"epochs": 1.0},
            {"epochs": True},
        ]
        plain = [{"loss_factor": 0}, {"loss_factor": -1}, {"l2": -0.1}]
        batches = [
            {"batch_size": 0},
            {"batch_size": -1},
            {"batch_size": 1.5},
            {"seed": None},
        ]
        good = {"learning_rate": 0.1, "epochs": 1}
        for change in shared + plain:
            with self.subTest(change=change), self.assertRaises(ValueError):
                train_linear([[1]], [1], **{**good, **change})
        for change in shared + batches:
            with self.subTest(change=change), self.assertRaises(ValueError):
                train_linear_batches([[1]], [1], **{**good, "batch_size": 1, **change})
        with self.assertRaises(ValueError):
            compute_gradients([[1]], [1], [0], 0, loss_factor=0)


class Randomized(Base):
    def test_gradients_match_exact_differences(self):
        rng = random.Random(321)
        for _ in range(200):
            n, d = rng.randint(1, 6), rng.randint(1, 4)
            rows = [[rng.randint(-9, 9) for _ in range(d)] for _ in range(n)]
            targets = [rng.randint(-9, 9) for _ in range(n)]
            params = [Fraction(rng.randint(-20, 20), 4) for _ in range(d + 1)]
            floats = [float(p) for p in params]
            weights, bias = compute_gradients(rows, targets, floats[:-1], floats[-1])
            self.assert_list([*weights, bias], slopes(rows, targets, params))
            loss = mean_squared_error(rows, targets, floats[:-1], floats[-1])
            self.assert_list([loss], [exact_mse(rows, targets, params)])

    def test_training_matches_exact_differences(self):
        rng = random.Random(322)
        for _ in range(150):
            n, d = rng.randint(1, 6), rng.randint(1, 3)
            rows = [[rng.randint(-3, 3) for _ in range(d)] for _ in range(n)]
            targets = [rng.randint(-5, 5) for _ in range(n)]
            epochs = rng.randint(1, 4)
            factor, l2 = rng.choice([(1, 0), (0.5, 0), (1, 0.25), (0.5, 0.5)])
            fit_bias = rng.random() < 0.7
            params, losses = brute_train(
                rows, targets, Fraction(1, 64), [range(n)] * epochs, n,
                Fraction(factor), Fraction(l2), fit_bias,
            )  # fmt: skip
            fit = train_linear(rows, targets, 1 / 64, epochs, factor, l2, fit_bias)
            self.assert_fit(fit, params, losses)

    def test_batches_match_exact_differences(self):
        rng = random.Random(323)
        for _ in range(150):
            n, d = rng.randint(1, 6), rng.randint(1, 3)
            rows = [[rng.randint(-3, 3) for _ in range(d)] for _ in range(n)]
            targets = [rng.randint(-5, 5) for _ in range(n)]
            size, epochs = rng.randint(1, n + 1), rng.randint(1, 3)
            params, losses = brute_train(
                rows, targets, Fraction(1, 64), [range(n)] * epochs, size
            )
            fit = train_linear_batches(
                rows, targets, 1 / 64, epochs, size, shuffle=False
            )
            self.assert_fit(fit, params, losses)


class Convergence(Base):
    def test_noisy_line_reaches_least_squares(self):
        # The closed-form fit of these four points is y = 1.4 x + 0.9.
        fit = train_linear([[0], [1], [2], [3]], [1, 2, 4, 5], 0.1, 2000)
        self.assert_list([*fit.weights, fit.bias], [1.4, 0.9], tol=1e-8)

    def test_recovers_known_plane(self):
        rng = random.Random(324)
        rows = [[rng.uniform(-1, 1), rng.uniform(-1, 1)] for _ in range(60)]
        targets = [3 * a - 2 * b + 0.5 for a, b in rows]
        fit = train_linear(rows, targets, 0.3, 500)
        self.assert_list([*fit.weights, fit.bias], [3, -2, 0.5], tol=1e-6)
        fit = train_linear_batches(rows, targets, 0.1, 200, 8)
        self.assert_list([*fit.weights, fit.bias], [3, -2, 0.5], tol=1e-6)


if __name__ == "__main__":
    unittest.main()
