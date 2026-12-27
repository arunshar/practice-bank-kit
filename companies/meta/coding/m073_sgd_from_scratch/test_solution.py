"""Tests for the gradient descent exercise."""

import copy
import itertools
import math
import random
import unittest
from fractions import Fraction

from solution import (
    mean_squared_error,
    mse_gradient,
    train_linear,
    train_logistic,
)


def exact_mse(rows, targets, params):
    """Mean squared error in exact arithmetic. The last parameter is the bias."""
    total = Fraction(0)
    for row, target in zip(rows, targets):
        guess = params[-1] + sum(w * x for w, x in zip(params, row))
        total += (guess - target) ** 2
    return total / len(rows)


def float_log_loss(rows, labels, params):
    """Mean negative log-likelihood for moderate scores."""
    total = 0.0
    for row, label in zip(rows, labels):
        score = params[-1] + sum(w * x for w, x in zip(params, row))
        p = 1 / (1 + math.exp(-score))
        total -= math.log(p if label else 1 - p)
    return total / len(rows)


def slopes(loss, rows, targets, params, h):
    """Central differences. They are exact for a quadratic loss with Fractions."""
    result = []
    for j in range(len(params)):
        up, down = list(params), list(params)
        up[j] += h
        down[j] -= h
        high, low = loss(rows, targets, up), loss(rows, targets, down)
        result.append((high - low) / (2 * h))
    return result


def brute_train(loss, rows, targets, rate, orders, size, zero, h, momentum=0, l2=0):
    """Train with difference quotients, visiting rows in the given orders."""
    params = [zero] * (len(rows[0]) + 1)
    velocity = [zero] * len(params)
    losses = []
    for order in orders:
        left = list(order)
        while left:
            now, left = left[:size], left[size:]
            grad = slopes(
                loss, [rows[i] for i in now], [targets[i] for i in now], params, h
            )
            for j in range(len(params) - 1):
                grad[j] += 2 * l2 * params[j]
            velocity = [momentum * v + g for v, g in zip(velocity, grad)]
            params = [p - rate * v for p, v in zip(params, velocity)]
        losses.append(loss(rows, targets, params))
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
    def test_single_row_groups(self):
        fit = train_linear([[1], [2]], [2, 4], 0.1, 1, 1, shuffle=False)
        self.assert_fit(fit, [1.52, 0.96], [0.1152])

    def test_full_group(self):
        fit = train_linear([[1], [2]], [2, 4], 0.1, 1, 2, shuffle=False)
        self.assert_fit(fit, [1.0, 0.6], [1.06])

    def test_short_last_group(self):
        fit = train_linear([[1], [2], [3]], [2, 4, 6], 0.1, 1, 2, shuffle=False)
        self.assert_fit(fit, [2.44, 1.08], [11.912 / 3])

    def test_loss_and_gradient(self):
        self.assertAlmostEqual(mean_squared_error([[1], [2]], [2, 4], [0], 0), 10)
        weights, bias = mse_gradient([[1], [2]], [2, 4], [0], 0)
        self.assert_list([*weights, bias], [-10, -6])

    def test_momentum(self):
        fit = train_linear([[1], [2]], [2, 4], 0.1, 1, 1, shuffle=False, momentum=0.9)
        self.assert_list([*fit.weights, fit.bias], [1.88, 1.32])

    def test_l2(self):
        fit = train_linear([[1], [2]], [2, 4], 0.1, 2, 2, shuffle=False, l2=0.5)
        self.assert_fit(fit, [1.22, 0.78], [1.06, 0.3042])

    def test_logistic(self):
        fit = train_logistic([[1], [-1]], [1, 0], 1, 1, 2)
        self.assert_fit(fit, [0.5, 0.0], [math.log(1 + math.exp(-0.5))])


class EdgeCases(Base):
    def test_zero_epochs(self):
        for train in (train_linear, train_logistic):
            fit = train([[1, 2]], [1], 0.1, 0, 1)
            self.assertEqual(tuple(fit), ([0.0, 0.0], 0.0, []))

    def test_oversized_group_equals_full_group(self):
        rows, targets = [[1], [2], [4]], [1, 0, 3]
        self.assertEqual(
            train_linear(rows, targets, 0.01, 5, 3, shuffle=False),
            train_linear(rows, targets, 0.01, 5, 100, shuffle=False),
        )

    def test_perfect_start_does_not_move(self):
        fit = train_linear([[1], [2]], [0, 0], 0.1, 3, 1)
        self.assertEqual(tuple(fit), ([0.0], 0.0, [0.0, 0.0, 0.0]))

    def test_inputs_are_not_changed(self):
        rows, targets = [[1, 2], [3, 4], [5, 6]], [1, 0, 1]
        before = copy.deepcopy((rows, targets))
        train_linear(rows, targets, 0.001, 3, 2)
        train_logistic(rows, targets, 0.001, 3, 2)
        weights = [1, 2]
        mse_gradient(rows, targets, weights, 0)
        self.assertEqual((rows, targets), before)
        self.assertEqual(weights, [1, 2])

    def test_large_logistic_scores_stay_finite(self):
        fit = train_logistic([[1000], [-1000]], [1, 0], 10, 3, 1, shuffle=False)
        self.assertLess(fit.losses[-1], 1e-9)
        # One row fits label 1, and then the second row is badly wrong.
        fit = train_logistic([[1000], [1000]], [1, 0], 1, 1, 1, shuffle=False)
        self.assertTrue(math.isfinite(fit.losses[0]))

    def test_velocity_carries_over_between_epochs(self):
        # One row x = 0, y = 1: only the bias moves, so the steps are easy by hand.
        # Slopes are -2 and -1.6, velocities are -2 and -2.6, so b is 0.2 and then 0.46.
        fit = train_linear([[0]], [1], 0.1, 2, 1, momentum=0.5)
        self.assert_fit(fit, [0.0, 0.46], [0.64, 0.2916])

    def test_l2_never_touches_the_bias(self):
        # The feature is 0, so the penalty has no weight to shrink.
        plain = train_linear([[0], [0]], [3, 5], 0.1, 4, 1, shuffle=False)
        heavy = train_linear([[0], [0]], [3, 5], 0.1, 4, 1, shuffle=False, l2=2)
        self.assertEqual(plain, heavy)

    def test_one_overflowing_row_is_reported_as_value_error(self):
        # The products overflow to inf and then nan inside the first epoch.
        for train, target in ((train_linear, 1e200), (train_logistic, 1)):
            with self.subTest(train=train.__name__), self.assertRaises(ValueError):
                train([[1e200], [-1e200]], [target, 0], 1e200, 2, 1, shuffle=False)

    def test_very_negative_logistic_score(self):
        # The first step gives b = -750, and exp(750) would overflow a float.
        fit = train_logistic([[0], [0]], [0, 1], 1500, 1, 1, shuffle=False)
        self.assert_fit(fit, [0.0, 750.0], [375.0])

    def test_divergence_raises(self):
        with self.assertRaises(ValueError):
            train_linear([[10], [20]], [1, 2], 10, 1000, 1)
        # The parameters are finite here, but the squared error is not.
        with self.assertRaises(ValueError):
            train_linear([[1]], [1e150], 1e20, 1, 1)


class RandomOrder(Base):
    ROWS = [[1], [2], [3]]
    TARGETS = [1, 0, 3]
    RATE = 0.0625

    def outcome(self, orders):
        params, _ = brute_train(
            exact_mse, self.ROWS, self.TARGETS, Fraction(1, 16), orders, 1,
            Fraction(0), Fraction(1),
        )  # fmt: skip
        return tuple(round(float(p), 9) for p in params)

    def run_seed(self, epochs, seed):
        fit = train_linear(self.ROWS, self.TARGETS, self.RATE, epochs, 1, seed=seed)
        return tuple(round(p, 9) for p in [*fit.weights, fit.bias])

    def test_every_order_appears(self):
        orders = list(itertools.permutations(range(3)))
        allowed = {self.outcome([order]) for order in orders}
        self.assertEqual(len(allowed), 6)
        self.assertEqual({self.run_seed(1, s) for s in range(200)}, allowed)

    def test_each_epoch_gets_a_fresh_order(self):
        orders = list(itertools.permutations(range(3)))
        allowed = {self.outcome(p) for p in itertools.product(orders, repeat=2)}
        repeated = {self.outcome([p, p]) for p in orders}
        seen = {self.run_seed(2, s) for s in range(200)}
        self.assertLessEqual(seen, allowed)
        self.assertGreater(len(seen - repeated), 6)

    def test_same_seed_same_result(self):
        random.seed(1)
        first = train_linear(self.ROWS, self.TARGETS, 0.05, 4, 2, seed=7)
        random.seed(2)
        self.assertEqual(
            first, train_linear(self.ROWS, self.TARGETS, 0.05, 4, 2, seed=7)
        )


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
                for train in (train_linear, train_logistic):
                    with self.assertRaises(ValueError):
                        train(rows, targets, 0.1, 1, 1)
                for function in (mean_squared_error, mse_gradient):
                    with self.assertRaises(ValueError):
                        function(rows, targets, [0] * width, 0)

    def test_bad_parameters(self):
        for weights, bias in [([], 0), ([1, 2], 0), ([math.nan], 0), ([1], math.inf)]:
            for function in (mean_squared_error, mse_gradient):
                with self.subTest(weights=weights, bias=bias):
                    with self.assertRaises(ValueError):
                        function([[1]], [1], weights, bias)

    def test_bad_settings(self):
        bad = [
            {"learning_rate": 0},
            {"learning_rate": -0.1},
            {"learning_rate": math.nan},
            {"epochs": -1},
            {"epochs": 1.0},
            {"epochs": True},
            {"batch_size": 0},
            {"batch_size": -1},
            {"batch_size": 1.5},
            {"momentum": -0.1},
            {"momentum": 1},
            {"l2": -0.1},
            {"seed": None},
        ]
        good = {"learning_rate": 0.1, "epochs": 1, "batch_size": 1}
        for change in bad:
            for train in (train_linear, train_logistic):
                with self.subTest(change=change), self.assertRaises(ValueError):
                    train([[1]], [1], **{**good, **change})

    def test_bad_labels(self):
        for label in (-1, 2, 0.5):
            with self.subTest(label=label), self.assertRaises(ValueError):
                train_logistic([[1], [2]], [1, label], 0.1, 1, 1)


class Randomized(Base):
    def test_linear_matches_exact_differences(self):
        rng = random.Random(73)
        for _ in range(150):
            n, d = rng.randint(1, 6), rng.randint(1, 3)
            rows = [[rng.randint(-3, 3) for _ in range(d)] for _ in range(n)]
            targets = [rng.randint(-5, 5) for _ in range(n)]
            size, epochs = rng.randint(1, n + 1), rng.randint(1, 3)
            momentum, l2 = rng.choice([(0, 0), (0.5, 0), (0, 0.25), (0.75, 0.5)])
            params, losses = brute_train(
                exact_mse, rows, targets, Fraction(1, 64), [range(n)] * epochs,
                size, Fraction(0), Fraction(1), Fraction(momentum), Fraction(l2),
            )  # fmt: skip
            fit = train_linear(
                rows, targets, 1 / 64, epochs, size,
                shuffle=False, momentum=momentum, l2=l2,
            )  # fmt: skip
            self.assert_fit(fit, params, losses)

    def test_gradient_matches_exact_differences(self):
        rng = random.Random(74)
        for _ in range(200):
            n, d = rng.randint(1, 6), rng.randint(1, 4)
            rows = [[rng.randint(-9, 9) for _ in range(d)] for _ in range(n)]
            targets = [rng.randint(-9, 9) for _ in range(n)]
            params = [Fraction(rng.randint(-20, 20), 4) for _ in range(d + 1)]
            floats = [float(p) for p in params]
            weights, bias = mse_gradient(rows, targets, floats[:-1], floats[-1])
            want = slopes(exact_mse, rows, targets, params, Fraction(1))
            self.assert_list([*weights, bias], want)
            loss = mean_squared_error(rows, targets, floats[:-1], floats[-1])
            self.assert_list([loss], [exact_mse(rows, targets, params)])

    def test_logistic_matches_differences(self):
        rng = random.Random(75)
        for _ in range(100):
            n, d = rng.randint(1, 6), rng.randint(1, 3)
            rows = [[rng.uniform(-2, 2) for _ in range(d)] for _ in range(n)]
            labels = [rng.randint(0, 1) for _ in range(n)]
            size, epochs = rng.randint(1, n + 1), rng.randint(1, 3)
            momentum, l2 = rng.choice([(0, 0), (0.5, 0.1)])
            params, losses = brute_train(
                float_log_loss, rows, labels, 0.2, [range(n)] * epochs,
                size, 0.0, 1e-5, momentum, l2,
            )  # fmt: skip
            fit = train_logistic(
                rows, labels, 0.2, epochs, size,
                shuffle=False, momentum=momentum, l2=l2,
            )  # fmt: skip
            self.assert_fit(fit, params, losses, tol=1e-6)


class Convergence(Base):
    def test_recovers_known_line(self):
        rng = random.Random(76)
        rows = [[rng.uniform(-1, 1), rng.uniform(-1, 1)] for _ in range(80)]
        targets = [3 * a - 2 * b + 0.5 for a, b in rows]
        for momentum in (0.0, 0.5):
            fit = train_linear(rows, targets, 0.1, 100, 8, momentum=momentum)
            self.assert_list([*fit.weights, fit.bias], [3, -2, 0.5], tol=1e-6)
            self.assertLess(fit.losses[-1], fit.losses[0])

    def test_noisy_line_reaches_least_squares(self):
        # The closed-form fit of these four points is y = 1.4 x + 0.9.
        rows, targets = [[0], [1], [2], [3]], [1, 2, 4, 5]
        fit = train_linear(rows, targets, 0.1, 2000, 4)
        self.assert_list([*fit.weights, fit.bias], [1.4, 0.9], tol=1e-8)

    def test_logistic_separates_classes(self):
        rows = [[-3], [-2], [-1], [1], [2], [3]]
        labels = [0, 0, 0, 1, 1, 1]
        fit = train_logistic(rows, labels, 0.5, 50, 2)
        guesses = [int(fit.weights[0] * x + fit.bias > 0) for [x] in rows]
        self.assertEqual(guesses, labels)


if __name__ == "__main__":
    unittest.main()
