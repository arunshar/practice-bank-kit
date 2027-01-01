import math
import random
import unittest
import warnings
from fractions import Fraction

import numpy as np

from solution import (
    LinearRegressionGD,
    LogisticRegressionGD,
    fit_linear,
    fit_linear_gd,
    fit_linear_stream,
    fit_logistic,
    fit_normal_equations,
    fit_ridge,
    logistic_loss,
    predict,
    predict_label,
    predict_proba,
    safe_learning_rate,
    sigmoid,
)

LINE_X, LINE_Y = [[0], [1], [2]], [1, 3, 5]


def exact_fit(X, y, penalty=0):
    """Reference: exact normal equations with a ones column. Return None when not unique."""
    d = len(X[0])
    rows = [[Fraction(v) for v in row] + [Fraction(1)] for row in X]
    targets = [Fraction(t) for t in y]
    size = d + 1
    a = [[sum(r[i] * r[j] for r in rows) for j in range(size)]
         + [sum(r[i] * t for r, t in zip(rows, targets))] for i in range(size)]
    for i in range(d):
        a[i][i] += Fraction(penalty)
    for k in range(size):
        pivot = next((i for i in range(k, size) if a[i][k] != 0), None)
        if pivot is None:
            return None
        a[k], a[pivot] = a[pivot], a[k]
        a[k] = [v / a[k][k] for v in a[k]]
        for i in range(size):
            if i != k:
                factor = a[i][k]
                a[i] = [v - factor * p for v, p in zip(a[i], a[k])]
    answer = [float(row[-1]) for row in a]
    return answer[:d], answer[d]


def slow_logistic(X, y, lr, steps, l2):
    """Reference: textbook formulas and explicit loops, good only for moderate scores."""
    n, d = len(X), len(X[0])
    w, b, losses = [0.0] * d, 0.0, []
    for step in range(steps + 1):
        probs = []
        for i in range(n):
            score = b
            for j in range(d):
                score += X[i][j] * w[j]
            probs.append(1 / (1 + math.exp(-score)))
        loss = sum(-math.log(p) if t == 1 else -math.log(1 - p) for p, t in zip(probs, y)) / n
        losses.append(loss + l2 / 2 * sum(v * v for v in w))
        if step == steps:
            return w, b, losses
        grad = [l2 * w[j] + sum((probs[i] - y[i]) * X[i][j] for i in range(n)) / n
                for j in range(d)]
        grad_b = sum(probs[i] - y[i] for i in range(n)) / n
        w, b = [v - lr * g for v, g in zip(w, grad)], b - lr * grad_b


class Base(unittest.TestCase):
    def close(self, actual, expected, tol=1e-9):
        self.assertEqual(len(actual), len(expected))
        for a, e in zip(actual, expected):
            self.assertLessEqual(abs(a - e), tol * max(1.0, abs(e)), f"{actual} != {expected}")

    def model(self, actual, weights, intercept, tol=1e-9):
        self.close(actual[0], weights, tol)
        self.close([actual[1]], [intercept], tol)


def slow_train(kind, X, y, lr, epochs, l2):
    """Reference: explicit loops over rows and features, with every row in each update."""
    n, d = len(X), len(X[0])
    w, b, history = [0.0] * d, 0.0, []
    for epoch in range(epochs + 1):
        total, grad_w, grad_b = 0.0, [0.0] * d, 0.0
        for i in range(n):
            score = b + sum(X[i][j] * w[j] for j in range(d))
            if kind == "linear":
                total += (score - y[i]) ** 2
                slope = 2 * (score - y[i])
            else:
                p = 1 / (1 + math.exp(-score))
                total += -math.log(p if y[i] == 1 else 1 - p)
                slope = p - y[i]
            grad_b += slope
            for j in range(d):
                grad_w[j] += slope * X[i][j]
        history.append(total / n + l2 / 2 * sum(v * v for v in w))
        if epoch < epochs:
            w = [v - lr * (g / n + l2 * v) for v, g in zip(w, grad_w)]
            b -= lr * grad_b / n
    return w, b, history


class TestReportedClasses(Base):
    X = np.array([[1.0], [2.0], [3.0]])
    y = np.array([2.0, 4.0, 6.0])

    def test_source_sanity_check(self):
        model = LinearRegressionGD(epochs=5000)
        self.assertIsNone(model.fit(self.X, self.y))
        self.model((model.w, model.b), [2], 0, 1e-4)
        self.close(model.predict(self.X), self.y, 1e-4)
        self.assertLess(model.loss(self.X, self.y), 1e-9)
        # The default 1000 epochs are close, and they are not enough for three digits.
        short = LinearRegressionGD()
        short.fit(self.X, self.y)
        self.assertEqual(len(short.history), 1001)
        self.close([short.w[0], short.b], [1.97078, 0.06642], 1e-4)

    def test_one_epoch_by_hand(self):
        model = LinearRegressionGD(epochs=1)
        model.fit(self.X, self.y)
        self.model((model.w, model.b), [0.56 / 3], 0.08)
        self.close(model.history[:1], [56 / 3])
        logistic = LogisticRegressionGD(lr=1, epochs=1)
        logistic.fit(np.array([[0.0], [2.0]]), np.array([0, 1]))
        self.model((logistic.w, logistic.b), [0.5], 0)
        self.close(logistic.history, [math.log(2), 0.5032044340390841])
        self.close(logistic.predict_proba(np.array([[0.0], [2.0]])), [0.5, 0.7310585786300049])

    def test_random_against_slow_loops(self):
        rng = random.Random(415)
        for _ in range(60):
            n, d = rng.randint(1, 8), rng.randint(1, 3)
            X = [[rng.uniform(-2, 2) for _ in range(d)] for _ in range(n)]
            lr, l2 = rng.choice([0.01, 0.05]), rng.choice([0.0, 0.3])
            for kind, cls in (("linear", LinearRegressionGD), ("logistic", LogisticRegressionGD)):
                y = [rng.uniform(-3, 3) if kind == "linear" else rng.randint(0, 1) for _ in X]
                model = cls(lr=lr, epochs=12, l2=l2)
                model.fit(np.array(X), np.array(y))
                w, b, history = slow_train(kind, X, y, lr, 12, l2)
                self.model((model.w, model.b), w, b)
                self.close(model.history, history)
                penalty = l2 / 2 * sum(v * v for v in w)
                self.close([model.loss(np.array(X), np.array(y)) + penalty], history[-1:])

    def test_shapes(self):
        X = np.arange(12.0).reshape(4, 3) / 10
        for model, y in [(LinearRegressionGD(), np.ones(4)), (LogisticRegressionGD(), np.ones(4))]:
            model.fit(X, y)
            self.assertEqual(model.w.shape, (3,))
            self.assertIsInstance(model.b, float)
            self.assertEqual(model.predict(X).shape, (4,))
            self.assertIsInstance(model.loss(X, y), float)
        self.assertEqual(model.predict(X).dtype.kind, "i")

    def test_sigmoid_and_loss_stay_finite(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error")  # an overflow warning would fail the test
            values = LogisticRegressionGD.sigmoid(np.array([-1e6, -500.0, 0.0, 500.0, 1e6]))
            self.assertEqual(values[2:].tolist(), [0.5, 1.0, 1.0])
            for low in values[:2].tolist():  # exactly 0 is also a correct rounding here
                self.assertTrue(0 <= low < 1e-200, low)
            model = LogisticRegressionGD(lr=1000, epochs=1)
            X, y = np.array([[-10.0], [10.0]]), np.array([0, 1])
            model.fit(X, y)
            self.assertLess(model.loss(X, y), 1e-11)
            # Every label is wrong here, so the loss is the largest value that question.md allows.
            self.close([model.loss(X, 1 - y)], [-math.log(1e-12)], 1e-4)

    def test_threshold(self):
        model = LogisticRegressionGD(epochs=0)
        model.fit(np.array([[1.0]]), np.array([1]))
        X = np.array([[4.0], [-4.0]])  # zero parameters give the probability 0.5
        self.assertEqual(model.predict(X).tolist(), [1, 1])
        self.assertEqual(model.predict(X, threshold=0.51).tolist(), [0, 0])
        for bad in (-0.1, 1.1, math.nan):
            with self.assertRaises(ValueError):
                model.predict(X, threshold=bad)

    def test_batches_cover_every_row_once(self):
        # Five equal rows: an epoch with batches of 2, 2 and 1 rows is three equal updates.
        X, y = np.ones((5, 1)), np.full(5, 3.0)
        model = LinearRegressionGD(lr=0.1, epochs=1, batch_size=2)
        model.fit(X, y)
        w, b, _ = slow_train("linear", [[1.0]], [3.0], 0.1, 3, 0)
        self.model((model.w, model.b), w, b)
        # A batch as large as the data, or larger, is a full update.
        full = LinearRegressionGD(lr=0.1, epochs=7)
        full.fit(self.X, self.y)
        for size in (3, 50):
            same = LinearRegressionGD(lr=0.1, epochs=7, batch_size=size)
            same.fit(self.X, self.y)
            self.assertEqual(same.w.tolist(), full.w.tolist())

    def test_mini_batches_learn_and_repeat_with_the_seed(self):
        rng = np.random.default_rng(3)
        X = rng.normal(size=(200, 2))
        y = (X @ np.array([2.0, -1.0]) + 0.5 > 0).astype(int)
        results = []
        for seed in (0, 0, 1):
            model = LogisticRegressionGD(lr=0.1, epochs=40, batch_size=16, l2=0.01, seed=seed)
            model.fit(X, y)
            results.append(model.w.tolist())
            self.assertGreater((model.predict(X) == y).mean(), 0.95)
            self.assertLess(model.history[-1], model.history[0] / 2)
        self.assertEqual(results[0], results[1])
        self.assertNotEqual(results[0], results[2])

    def test_stop_on_small_change_of_the_loss(self):
        model = LinearRegressionGD(epochs=100_000, tol=1e-10)
        model.fit(self.X, self.y)
        changes = [a - b for a, b in zip(model.history, model.history[1:])]
        self.assertLess(len(changes), 10_000)
        self.assertLessEqual(changes[-1], 1e-10)
        self.assertGreater(min(changes[:-1]), 1e-10)
        # A change exactly equal to tol stops: the objective goes 1, 0.25, 0.0625.
        tie = LinearRegressionGD(lr=0.125, epochs=9, tol=0.75)
        tie.fit(np.array([[1.0]]), np.array([1.0]))
        self.assertEqual(len(tie.history), 2)
        # Without tol, training runs every epoch even when nothing changes any more.
        flat = LinearRegressionGD(epochs=9)
        flat.fit(self.X, np.zeros(3))
        self.assertEqual(flat.history, [0.0] * 10)

    def test_overfit_one_small_batch(self):
        rng = np.random.default_rng(8)
        X, y = rng.normal(size=(4, 6)), np.array([0, 1, 1, 0])
        model = LogisticRegressionGD(lr=0.5, epochs=5000)
        model.fit(X, y)
        self.assertEqual(model.predict(X).tolist(), y.tolist())
        self.assertLess(model.loss(X, y), 0.01)

    def test_gradient_against_central_differences(self):
        # One epoch moves w by -lr times the gradient, so the step gives the gradient back.
        rng = np.random.default_rng(5)
        X = rng.normal(size=(6, 2))
        for cls, y in [(LinearRegressionGD, rng.normal(size=6)),
                       (LogisticRegressionGD, np.array([0, 1, 1, 0, 1, 0]))]:
            model = cls(lr=1.0, epochs=1)
            model.fit(X, y)
            gradient = [-model.w[0], -model.w[1], -model.b]
            probe = cls(epochs=0)
            probe.fit(X, y)
            for k in range(3):
                values = []
                for step in (1e-5, -1e-5):
                    probe.w, probe.b = np.zeros(2), 0.0
                    if k < 2:
                        probe.w[k] = step
                    else:
                        probe.b = step
                    values.append(probe.loss(X, y))
                self.close([(values[0] - values[1]) / 2e-5], [gradient[k]], 1e-6)

    def test_divergence_keeps_the_old_model(self):
        model = LinearRegressionGD(lr=10, epochs=2000)
        with self.assertRaises(FloatingPointError):
            model.fit(self.X, self.y)
        with self.assertRaises(RuntimeError):
            model.predict(self.X)

    def test_bad_input(self):
        bad = [
            (np.zeros(3), np.zeros(3)), (np.zeros((3, 1)), np.zeros((3, 1))),
            (np.zeros((3, 1)), np.zeros(2)), (np.zeros((0, 1)), np.zeros(0)),
            (np.zeros((2, 0)), np.zeros(2)), (np.array([[math.nan]]), np.zeros(1)),
            (np.zeros((1, 1)), np.array([math.inf])), ([[1], [2, 3]], [0, 1]),
            ([["a"]], [0]), ([[1]], ["a"]),
        ]
        for X, y in bad:
            for cls in (LinearRegressionGD, LogisticRegressionGD):
                with self.subTest(X=str(X), cls=cls.__name__), self.assertRaises(ValueError):
                    cls().fit(X, y)
            with self.assertRaises(ValueError):
                fit_normal_equations(X, y)
        for y in ([-1, 1], [0, 2], [0, 0.5]):
            with self.assertRaises(ValueError):
                LogisticRegressionGD().fit([[0], [1]], y)
        model = LinearRegressionGD(epochs=1)
        with self.assertRaises(RuntimeError):
            model.predict([[1]])
        model.fit([[1, 2]], [3])
        with self.assertRaises(ValueError):
            model.predict([[1]])
        # Targets of shape (n, 1) must not broadcast against predictions of shape (n,).
        for cls in (LinearRegressionGD, LogisticRegressionGD):
            fitted = cls(epochs=1)
            fitted.fit([[0], [1]], [0, 1])
            with self.assertRaises(ValueError):
                fitted.loss([[0], [1]], [[0], [1]])
        for name, values in {
            "lr": (0, -1, math.nan, math.inf), "epochs": (-1, 1.5, True),
            "batch_size": (0, -1, 2.0, True), "l2": (-1, math.nan), "tol": (-1, math.inf),
        }.items():
            for value in values:
                for cls in (LinearRegressionGD, LogisticRegressionGD):
                    with self.subTest(name=name, value=value), self.assertRaises(ValueError):
                        cls(**{name: value})

    def test_penalty_with_a_short_last_batch(self):
        # Equal rows make each batch the same update, and the penalty counts fully in each one.
        for kind, cls, target in (("linear", LinearRegressionGD, 3.0), ("logistic", LogisticRegressionGD, 1)):
            model = cls(lr=0.1, epochs=2, batch_size=3, l2=0.5)
            model.fit(np.full((7, 1), 0.5), np.full(7, target))
            w, b, history = slow_train(kind, [[0.5]], [target], 0.1, 6, 0.5)
            self.model((model.w, model.b), w, b)
            self.close(model.history, [history[0], history[3], history[6]])

    def test_second_fit_starts_again_and_keeps_the_input(self):
        X, y = np.array([[1, 5], [2, 1], [3, 4], [4, 0]]), np.array([0, 1, 1, 0])
        for cls in (LinearRegressionGD, LogisticRegressionGD):
            model, fresh = cls(epochs=20, batch_size=3), cls(epochs=20, batch_size=3)
            model.fit(X[:, ::-1] * 2, 1 - y)
            model.fit(X, y)
            fresh.fit(X, y)
            self.assertEqual((model.w.tolist(), model.b), (fresh.w.tolist(), fresh.b))
            self.assertEqual(model.history, fresh.history)
        self.assertEqual(X.tolist(), [[1, 5], [2, 1], [3, 4], [4, 0]])
        self.assertEqual(y.tolist(), [0, 1, 1, 0])


class TestNormalEquations(Base):
    def test_examples(self):
        self.model(fit_normal_equations([[1], [2], [3]], [2, 4, 6]), [2], 0)
        self.model(fit_normal_equations([[1], [2], [3]], [1, 2, 2]), [0.5], 2 / 3)

    def test_random_against_exact_reference(self):
        rng = random.Random(67)
        for _ in range(300):
            n, d = rng.randint(1, 7), rng.randint(1, 3)
            X = [[rng.randint(-3, 3) for _ in range(d)] for _ in range(n)]
            y = [rng.randint(-5, 5) for _ in range(n)]
            expected = exact_fit(X, y)
            if expected is None:
                with self.assertRaises(ValueError):
                    fit_normal_equations(X, y)
            else:
                self.model(fit_normal_equations(X, y), *expected, tol=1e-7)
            # l2 / 2 on the mean squared error is n * l2 / 2 on the sum of squared errors.
            self.model(fit_normal_equations(X, y, 0.5), *exact_fit(X, y, Fraction(n, 4)), tol=1e-7)

    def test_constant_columns_and_offsets(self):
        for value in (0, 0.1, 1 / 3, 1e8 + 0.1):
            with self.subTest(value=value), self.assertRaises(ValueError):
                fit_normal_equations([[i, value] for i in range(12)], range(12))
        X = [[1e8 + i] for i in range(10)]
        w, _ = fit_normal_equations(X, [3 * i + 2 for i in range(10)])
        self.close(w, [3], 1e-6)

    def test_units_do_not_change_the_fit(self):
        rng = np.random.default_rng(66)
        X = rng.normal(size=(20, 2))
        y = X @ np.array([2.0, -3.0]) + 1
        w, b = fit_normal_equations(X * np.array([1e-6, 1e6]), y)
        self.model((w * np.array([1e-6, 1e6]), b), [2, -3], 1, 1e-8)

    def test_gradient_descent_reaches_the_same_point(self):
        rng = np.random.default_rng(1)
        X, y = rng.normal(size=(30, 3)), rng.normal(size=30)
        for l2 in (0.0, 0.4):
            model = LinearRegressionGD(lr=0.1, epochs=2000, l2=l2)
            model.fit(X, y)
            self.model((model.w, model.b), *fit_normal_equations(X, y, l2), tol=1e-7)

    def test_bad_penalty(self):
        for bad in (-1, math.nan, math.inf):
            with self.assertRaises(ValueError):
                fit_normal_equations([[1], [2]], [1, 2], bad)


class TestDirectFit(Base):
    def test_examples(self):
        self.model(fit_linear(LINE_X, LINE_Y), [2], 1)
        self.model(fit_linear([[1], [2], [3]], [1, 2, 2]), [0.5], 2 / 3)
        self.model(fit_linear([[0, 0], [1, 0], [0, 1], [1, 1]], [1, 3, 0, 2]), [2, -1], 1)
        with self.assertRaises(ValueError):
            fit_linear([[1, 1], [2, 2], [3, 3]], [2, 4, 6])

    def test_row_count_boundary(self):
        self.model(fit_linear([[1], [3]], [2, 8]), [3], -1)  # exactly d + 1 rows
        for X, y in [([[1]], [2]), ([[1, 0], [0, 1]], [1, 2])]:
            with self.assertRaises(ValueError):
                fit_linear(X, y)

    def test_constant_column_ties_with_the_intercept(self):
        # The rounded mean of 3, 6 or 12 copies of 0.1 or 0.7 is not the same number.
        for value in (0, 0.1, 0.7, 7):
            for n in (3, 6, 7, 12):
                X = [[value, i] for i in range(n)]
                with self.subTest(value=value, n=n):
                    with self.assertRaises(ValueError):
                        fit_linear(X, list(range(n)))
                    with self.assertRaises(ValueError):
                        fit_linear_stream(zip(X, range(n)))

    def test_near_tie_limit(self):
        # The second feature is the first one plus gap * (a pattern orthogonal to it), so the
        # unexplained share is about gap squared.
        def data(gap):
            pattern = [1, -1, -1, 1]
            return [[i, i + gap * p] for i, p in enumerate(pattern)]
        y = [0, 1, 3, 2]
        self.assertEqual(len(fit_linear(data(1e-3), y)[0]), 2)
        with self.assertRaises(ValueError):
            fit_linear(data(1e-6), y)

    def test_large_offset(self):
        X = [[1e8 + i] for i in range(10)]
        y = [3 * i + 2 for i in range(10)]
        for fit in (fit_linear(X, y), fit_linear_stream(zip(X, y))):
            self.close(fit[0], [3], 1e-6)
            self.close(predict(X, *fit), y, 1e-5)

    def test_very_different_units(self):
        X = [[1e-6 * (i % 4), 1e6 * (i % 3)] for i in range(12)]
        y = [2e6 * a - 3e-6 * b + 4 for a, b in X]
        for fit in (fit_linear(X, y), fit_linear_stream(zip(X, y))):
            self.close([fit[0][0] / 2e6, fit[0][1] / -3e-6, fit[1]], [1, 1, 4])

    def test_random_against_exact_reference(self):
        rng = random.Random(66)
        unique = tied = 0
        for _ in range(500):
            n, d = rng.randint(1, 7), rng.randint(1, 3)
            X = [[rng.randint(-3, 3) for _ in range(d)] for _ in range(n)]
            y = [rng.randint(-5, 5) for _ in range(n)]
            expected = exact_fit(X, y)
            if expected is None:
                tied += 1
                with self.assertRaises(ValueError):
                    fit_linear(X, y)
                with self.assertRaises(ValueError):
                    fit_linear_stream(zip(X, y))
            else:
                unique += 1
                self.model(fit_linear(X, y), *expected, tol=1e-7)
                self.model(fit_linear_stream(zip(X, y)), *expected, tol=1e-7)
            penalty = rng.choice([0.25, 1, 5])
            self.model(fit_ridge(X, y, penalty), *exact_fit(X, y, penalty), tol=1e-7)
        self.assertGreater(unique, 100)
        self.assertGreater(tied, 50)


class TestGradientDescent(Base):
    def test_one_step_example(self):
        w, b, losses = fit_linear_gd(LINE_X, LINE_Y, lr=0.1, n_iter=1)
        self.model((w, b), [13 / 15], 0.6)
        self.close(losses, [35 / 3, 433 / 135])

    def test_two_steps_use_old_parameters(self):
        # One row x = 1, y = 1, lr = 1/8. The score goes 0, 1/2, 3/4.
        w, b, losses = fit_linear_gd([[1]], [1], lr=0.125, n_iter=2)
        self.model((w, b), [0.375], 0.375)
        self.close(losses, [1, 0.25, 0.0625])

    def test_zero_steps(self):
        self.assertEqual(fit_linear_gd([[1, 2]], [3], n_iter=0), ([0, 0], 0, [9]))

    def test_stopping_rule(self):
        # The first gradient is (-2, -2), so tol = 2 stops at once and a smaller tol does not.
        self.assertEqual(len(fit_linear_gd([[1]], [1], n_iter=5, tol=2)[2]), 1)
        self.assertGreater(len(fit_linear_gd([[1]], [1], n_iter=5, tol=1.999)[2]), 1)
        # Only the intercept has a gradient here, and it must keep the run going.
        w, b, _ = fit_linear_gd([[1], [-1]], [3, 3], lr=0.1, n_iter=1000, tol=1e-9)
        self.model((w, b), [0], 3, 1e-8)
        # An exactly zero gradient stops a run with tol = 0.
        self.assertEqual(fit_linear_gd([[1], [2]], [0, 0], n_iter=50), ([0], 0, [0]))

    def test_agrees_with_the_direct_fit_and_never_rises(self):
        rng = random.Random(5)
        for _ in range(15):
            d = rng.randint(1, 3)
            X = [[rng.uniform(-1, 1) for _ in range(d)] for _ in range(20)]
            y = [rng.uniform(-2, 2) for _ in X]
            w, b, losses = fit_linear_gd(X, y, lr=safe_learning_rate(X), n_iter=3000, tol=1e-10)
            self.model((w, b), *fit_linear(X, y), tol=1e-6)
            for before, after in zip(losses, losses[1:]):
                self.assertLessEqual(after, before + 1e-12)

    def test_feature_scaling_story(self):
        X = [[i / 10, 1000 * (7 * i % 10)] for i in range(10)]
        y = [2 * a + 0.003 * b + 1 for a, b in X]
        with self.assertRaises(FloatingPointError):
            fit_linear_gd(X, y)
        slow = fit_linear_gd(X, y, lr=safe_learning_rate(X), n_iter=2000)[0][0]
        self.assertLess(abs(slow), 1e-3)
        columns = []
        for column in zip(*X):
            mean = sum(column) / 10
            spread = math.sqrt(sum((v - mean) ** 2 for v in column) / 10)
            columns.append([(v - mean) / spread for v in column])
        Z = [list(row) for row in zip(*columns)]
        w, b, losses = fit_linear_gd(Z, y, tol=1e-10)
        self.assertLess(abs(len(losses) - 1 - 158), 5)
        self.close(predict(Z, w, b), y, 1e-8)

    def test_divergence(self):
        with self.assertRaises(FloatingPointError):
            fit_linear_gd([[100], [-100]], [1, 0], lr=1, n_iter=1000)
        with self.assertRaises(FloatingPointError):
            fit_linear_gd([[1e200]], [1e200], n_iter=1)

    def test_safe_learning_rate(self):
        self.assertEqual(safe_learning_rate([[1], [-1]]), 0.25)
        self.close([safe_learning_rate([[1, 2], [0, 1]])], [1 / 8])
        with self.assertRaises(ValueError):
            safe_learning_rate([[1e200]])


class TestPredict(Base):
    def test_predict(self):
        self.assertEqual(predict([[3], [10]], [2], 1), [7, 21])
        self.assertEqual(predict([[1, 2]], [3, -1], 0.5), [1.5])

    def test_bad_model(self):
        for w, b in [([1, 2], 0), ([], 0), ([math.nan], 0), ([1], math.inf)]:
            with self.subTest(w=w, b=b), self.assertRaises(ValueError):
                predict([[1]], w, b)


class TestLogistic(Base):
    def test_one_step_example(self):
        w, b, losses = fit_logistic([[0], [2]], [0, 1], lr=1, n_iter=1)
        self.model((w, b), [0.5], 0)
        self.close(losses, [math.log(2), 0.5032044340390841])

    def test_extreme_scores(self):
        X = [[1000], [-1000]]
        self.assertEqual(logistic_loss(X, [1, 0], [1], 0), 0)
        self.assertEqual(logistic_loss(X, [0, 1], [1], 0), 1000)
        self.assertEqual([sigmoid(-1000), sigmoid(0), sigmoid(1000)], [0, 0.5, 1])
        self.close([sigmoid(-700) / math.exp(-700)], [1])

    def test_uninformative_feature_gives_the_base_rate(self):
        w, b, _ = fit_logistic([[0]] * 4, [1, 0, 0, 0], lr=1, n_iter=1000)
        self.model((w, b), [0], -math.log(3))
        self.close(predict_proba([[5]], w, b), [0.25])

    def test_random_against_slow_reference(self):
        rng = random.Random(7)
        for _ in range(60):
            n, d = rng.randint(1, 8), rng.randint(1, 3)
            X = [[rng.uniform(-2, 2) for _ in range(d)] for _ in range(n)]
            y = [rng.randint(0, 1) for _ in range(n)]
            lr, l2 = rng.choice([0.1, 0.5]), rng.choice([0, 0.3])
            w, b, losses = fit_logistic(X, y, lr=lr, n_iter=15, l2=l2)
            slow_w, slow_b, slow_losses = slow_logistic(X, y, lr, 15, l2)
            self.model((w, b), slow_w, slow_b)
            self.close(losses, slow_losses)
            self.close([logistic_loss(X, y, w, b, l2)], losses[-1:])

    def test_penalized_optimum(self):
        # The classes are separable, so only the penalty makes the answer finite.
        X, y = [[-1], [0], [1], [3]], [0, 0, 1, 1]
        w, b, losses = fit_logistic(X, y, lr=0.5, n_iter=5000, l2=0.1, tol=1e-9)
        self.assertLess(len(losses), 5001)
        best = logistic_loss(X, y, w, b, 0.1)
        for step in (-1e-3, 1e-3):
            self.assertGreater(logistic_loss(X, y, [w[0] + step], b, 0.1), best)
            self.assertGreater(logistic_loss(X, y, w, b + step, 0.1), best)
        short = fit_logistic(X, y, lr=0.5, n_iter=500)[0][0]
        long = fit_logistic(X, y, lr=0.5, n_iter=5000)[0][0]
        self.assertGreater(long, short + 1)

    def test_threshold_tie(self):
        self.assertEqual(predict_label([[-1], [0], [1]], [1], 0), [0, 1, 1])
        self.assertEqual(predict_label([[-1], [0], [1]], [1], 0, threshold=0.6), [0, 0, 1])
        self.assertEqual(predict_label([[-1000]], [1], 0, threshold=0), [1])
        for bad in (-0.1, 1.1, math.nan):
            with self.assertRaises(ValueError):
                predict_label([[1]], [1], 0, threshold=bad)

    def test_bad_labels(self):
        for y in ([-1, 1], [0, 2], [0, 0.5], [True, False], ["0", "1"]):
            with self.subTest(y=y):
                with self.assertRaises(ValueError):
                    fit_logistic([[0], [1]], y)
                with self.assertRaises(ValueError):
                    logistic_loss([[0], [1]], y, [0], 0)
        self.assertLess(fit_logistic([[0], [1]], [0.0, 0.0], n_iter=5)[1], 0)  # one class is fine


class TestRidgeAndStream(Base):
    def test_ridge_example_and_ties(self):
        self.model(fit_ridge(LINE_X, LINE_Y, 2), [1], 2)
        self.model(fit_ridge(LINE_X, LINE_Y, 0), [2], 1)
        w, b = fit_ridge([[1, 1], [2, 2], [3, 3]], [2, 4, 6], 1)  # unique with a penalty
        self.close([w[0]], [w[1]])
        with self.assertRaises(ValueError):
            fit_ridge([[1, 1], [2, 2], [3, 3]], [2, 4, 6], 0)
        for bad in (-1, math.nan, math.inf):
            with self.assertRaises(ValueError):
                fit_ridge(LINE_X, LINE_Y, bad)

    def test_features_without_spread(self):
        # A penalty makes a constant or zero column solvable, and its weight is 0.
        self.model(fit_ridge([[5, 0], [5, 0]], [1, 3], 2), [0, 0], 2)
        # One row has no spread at all, so the penalized fit is the target itself.
        self.model(fit_ridge([[4]], [-7], 1), [0], -7)
        # A constant with rounding error in its running mean must still count as a tie.
        for value in (1 / 3, 1e8 + 0.1, 1e15 + 0.3):
            for fit in (fit_linear, lambda X, y: fit_linear_stream(zip(X, y))):
                with self.subTest(value=value), self.assertRaises(ValueError):
                    fit([[i, value] for i in range(50)], range(50))

    def test_repeated_rows_act_as_weights(self):
        # Duplicate rows with different targets: the fit goes through both group means.
        X, y = [[-2], [-2], [-2], [4]], [-3, 0, -6, 9]
        self.model(fit_linear(X, y), [2], 1)
        self.model(fit_linear_stream(zip(X, y)), [2], 1)

    def test_intercept_is_not_penalized(self):
        w, b = fit_ridge(LINE_X, LINE_Y, 2)
        shifted_w, shifted_b = fit_ridge(LINE_X, [t + 1000 for t in LINE_Y], 2)
        self.model((shifted_w, shifted_b), w, b + 1000)

    def test_stream_is_read_once(self):
        reads = []

        def pairs():
            for row, target in zip(LINE_X, LINE_Y):
                reads.append(target)
                yield row, target

        self.model(fit_linear_stream(pairs()), [2], 1)
        self.assertEqual(reads, LINE_Y)

    def test_stream_bad_input(self):
        for pairs in ([], [([1], 1)], [([1], 1), ([1, 2], 2)], [([1], 1), ([2], math.nan)]):
            with self.subTest(pairs=pairs), self.assertRaises(ValueError):
                fit_linear_stream(iter(pairs))


class TestInputChecks(Base):
    def test_bad_data(self):
        cases = [
            ([], []), ([[]], [1]), ([[1], [2]], [1]), ([[1, 2], [3]], [1, 2]), ([1, 2], [1, 2]),
            ([[1], [2]], [[1], [2]]), ([[1], [math.nan]], [1, 2]), ([[1], [2]], [1, math.inf]),
            ([["1"], ["2"]], [1, 2]), ([[True], [False]], [1, 2]), ([[1], [10**400]], [1, 2]),
            (3, [1]), ([[1]], 3),
        ]
        for X, y in cases:
            for fit in (fit_linear, fit_linear_gd):
                with self.subTest(fit=fit.__name__, X=str(X)[:30]), self.assertRaises(ValueError):
                    fit(X, y)

    def test_bad_settings(self):
        for name, values in {
            "lr": (0, -1, math.nan, math.inf),
            "n_iter": (-1, 1.5, True),
            "tol": (-1, math.nan),
        }.items():
            for value in values:
                with self.subTest(name=name, value=value):
                    with self.assertRaises(ValueError):
                        fit_linear_gd(LINE_X, LINE_Y, **{name: value})
                    with self.assertRaises(ValueError):
                        fit_logistic(LINE_X, [0, 1, 1], **{name: value})
        with self.assertRaises(ValueError):
            fit_logistic(LINE_X, [0, 1, 1], l2=-1)

    def test_inputs_are_not_changed(self):
        X, y = [[0, 1], [1, 0], [2, 2], [3, 1]], [0, 1, 1, 0]
        fit_linear(X, y)
        fit_linear_gd(X, y, n_iter=3)
        fit_logistic(X, y, n_iter=3)
        fit_linear_stream(zip(X, y))
        self.assertEqual((X, y), ([[0, 1], [1, 0], [2, 2], [3, 1]], [0, 1, 1, 0]))


if __name__ == "__main__":
    unittest.main()
