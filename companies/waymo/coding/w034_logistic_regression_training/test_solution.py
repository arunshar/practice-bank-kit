"""Tests for w034. The reference model below uses plain Python loops and the math module."""
import math
import random
import unittest

import numpy as np

from solution import (
    fit_logistic, fit_minibatch, fit_softmax, logistic_gradient, logistic_loss,
    predict_class, predict_label, predict_proba, safe_learning_rate, sigmoid,
)

LN2 = math.log(2.0)


# ------------------------------------------------ brute force, one number at a time

def slow_score(row, w, b):
    return sum(x * c for x, c in zip(row, w)) + b


def slow_loss(X, y, w, b, l2):
    total = 0.0
    for row, label in zip(X, y):
        p = 1.0 / (1.0 + math.exp(-slow_score(row, w, b)))
        total -= math.log(p if label == 1 else 1.0 - p)
    return total / len(X) + l2 / 2 * sum(c * c for c in w)


def slow_gradient(X, y, w, b, l2):
    dw, db = [l2 * c for c in w], 0.0
    for row, label in zip(X, y):
        r = 1.0 / (1.0 + math.exp(-slow_score(row, w, b))) - label
        for j, x in enumerate(row):
            dw[j] += r * x / len(X)
        db += r / len(X)
    return dw, db


def slow_fit(X, y, lr, n_iter, l2):
    w, b = [0.0] * len(X[0]), 0.0
    losses = [slow_loss(X, y, w, b, l2)]
    for _ in range(n_iter):
        dw, db = slow_gradient(X, y, w, b, l2)
        w = [c - lr * g for c, g in zip(w, dw)]
        b -= lr * db
        losses.append(slow_loss(X, y, w, b, l2))
    return w, b, losses


def slow_softmax_fit(X, y, K, lr, n_iter, l2):
    n, d = len(X), len(X[0])
    W, b = [[0.0] * K for _ in range(d)], [0.0] * K

    def probs(row):
        e = [math.exp(sum(row[j] * W[j][k] for j in range(d)) + b[k]) for k in range(K)]
        return [v / sum(e) for v in e]

    def loss():
        data = -sum(math.log(probs(row)[label]) for row, label in zip(X, y)) / n
        return data + l2 / 2 * sum(c * c for line in W for c in line)

    losses = [loss()]
    for _ in range(n_iter):
        P = [probs(row) for row in X]
        R = [[P[i][k] - (y[i] == k) for k in range(K)] for i in range(n)]
        W = [[W[j][k] - lr * (sum(R[i][k] * X[i][j] for i in range(n)) / n + l2 * W[j][k])
              for k in range(K)] for j in range(d)]
        b = [b[k] - lr * sum(R[i][k] for i in range(n)) / n for k in range(K)]
        losses.append(loss())
    return W, b, losses


def random_problem(rng, n_classes=2):
    n, d = rng.randint(1, 9), rng.randint(1, 4)
    X = [[rng.uniform(-3, 3) for _ in range(d)] for _ in range(n)]
    return X, [rng.randrange(n_classes) for _ in range(n)]


class Examples(unittest.TestCase):
    def test_example_1_one_step(self):
        w, b, losses = fit_logistic([[0], [2]], [0, 1], lr=1.0, n_iter=1)
        np.testing.assert_allclose(w, [0.5], atol=1e-15)
        self.assertAlmostEqual(b, 0.0, places=15)
        np.testing.assert_allclose(losses, [LN2, (LN2 + math.log1p(math.exp(-1))) / 2])

    def test_example_2_base_rate(self):
        w, b, _ = fit_logistic([[0], [0], [0], [0]], [1, 0, 0, 0], lr=1.0, n_iter=1000)
        np.testing.assert_allclose(w, [0.0])
        self.assertAlmostEqual(b, -math.log(3), places=12)
        np.testing.assert_allclose(predict_proba([[7]], w, b), [0.25])

    def test_example_3_large_scores(self):
        X = [[1000], [-1000]]
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            self.assertEqual(logistic_loss(X, [1, 0], [1], 0), 0.0)
            self.assertEqual(logistic_loss(X, [0, 1], [1], 0), 1000.0)
            np.testing.assert_array_equal(sigmoid(np.array([-1000.0, 0.0, 1000.0])), [0, 0.5, 1])

    def test_variant_2_example(self):
        W, b, losses = fit_softmax([[0]], [2], 3, lr=1.0, n_iter=1)
        np.testing.assert_allclose(W, np.zeros((1, 3)))
        np.testing.assert_allclose(b, [-1 / 3, -1 / 3, 2 / 3])
        self.assertAlmostEqual(losses[0], math.log(3))
        self.assertEqual(len(losses), 2)

    def test_follow_up_1_example(self):
        self.assertAlmostEqual(safe_learning_rate([[0]]), 4.0)
        self.assertAlmostEqual(safe_learning_rate([[1], [-1]]), 4.0)
        self.assertAlmostEqual(safe_learning_rate([[1], [-1]], l2=0.75), 1.0)
        # A^T A / n is [[9, 3], [3, 1]], whose largest eigenvalue is 10.
        self.assertAlmostEqual(safe_learning_rate([[3], [3]]), 0.4)


class Core(unittest.TestCase):
    def test_sigmoid_keeps_the_small_tail(self):
        got = sigmoid(np.array([[-700.0, -30.0], [1.0, 30.0]]))
        want = [[math.exp(-700), 1 / (1 + math.exp(30))], [1 / (1 + math.exp(-1)), 1 / (1 + math.exp(-30))]]
        np.testing.assert_allclose(got, want, rtol=1e-12)

    def test_loss_keeps_the_small_tail(self):
        for x, label in ((40.0, 1), (-40.0, 0)):
            got = logistic_loss([[x]], [label], [1.0], 0.0)
            self.assertAlmostEqual(got / math.exp(-40), 1.0, places=9)

    def test_huge_weights_without_a_penalty(self):
        # The sum of squares overflows here, and 0 times infinity would be NaN.
        with np.errstate(over="raise", invalid="raise"):
            self.assertEqual(logistic_loss([[1]], [1], [1e200], 0), 0.0)
            self.assertEqual(logistic_loss([[1]], [0], [1e200], 0), 1e200)
            losses = fit_logistic([[1], [2]], [0, 1], lr=1e160, n_iter=1)[2]
            self.assertTrue(all(math.isfinite(v) for v in losses))
            losses = fit_softmax([[1], [2]], [0, 1], 2, lr=1e160, n_iter=1)[2]
            self.assertTrue(all(math.isfinite(v) for v in losses))

    def test_contradicting_copies_of_one_row(self):
        # Two equal rows with opposite labels are best served by probability 0.5.
        w, b, losses = fit_logistic([[3], [3]], [0, 1], lr=0.1, n_iter=50)
        np.testing.assert_allclose([w[0], b], [0, 0], atol=1e-15)
        np.testing.assert_allclose(losses[-1], LN2)

    def test_loss_and_gradient_match_brute_force(self):
        rng = random.Random(34)
        for _ in range(300):
            X, y = random_problem(rng)
            w, b = [rng.uniform(-2, 2) for _ in X[0]], rng.uniform(-2, 2)
            l2 = rng.choice([0.0, 0.3, 2.0])
            self.assertAlmostEqual(logistic_loss(X, y, w, b, l2), slow_loss(X, y, w, b, l2), places=8)
            dw, db = logistic_gradient(X, y, w, b, l2)
            want_dw, want_db = slow_gradient(X, y, w, b, l2)
            np.testing.assert_allclose(dw, want_dw, atol=1e-10)
            self.assertAlmostEqual(db, want_db, places=10)

    def test_gradient_matches_central_differences(self):
        rng = random.Random(5)
        h = 1e-5
        for _ in range(50):
            X, y = random_problem(rng)
            w, b, l2 = [rng.uniform(-1, 1) for _ in X[0]], rng.uniform(-1, 1), 0.4
            dw, db = logistic_gradient(X, y, w, b, l2)
            for j in range(len(w)):
                up, down = list(w), list(w)
                up[j] += h
                down[j] -= h
                slope = (logistic_loss(X, y, up, b, l2) - logistic_loss(X, y, down, b, l2)) / (2 * h)
                self.assertAlmostEqual(dw[j], slope, places=7)
            slope = (logistic_loss(X, y, w, b + h, l2) - logistic_loss(X, y, w, b - h, l2)) / (2 * h)
            self.assertAlmostEqual(db, slope, places=7)


class Fit(unittest.TestCase):
    def test_matches_brute_force(self):
        rng = random.Random(7)
        for _ in range(80):
            X, y = random_problem(rng)
            lr, l2, steps = rng.choice([0.05, 0.5]), rng.choice([0.0, 0.2]), rng.randint(0, 15)
            w, b, losses = fit_logistic(X, y, lr, steps, l2)
            want_w, want_b, want_losses = slow_fit(X, y, lr, steps, l2)
            np.testing.assert_allclose(w, want_w, atol=1e-9)
            self.assertAlmostEqual(b, want_b, places=9)
            np.testing.assert_allclose(losses, want_losses, atol=1e-9)

    def test_zero_steps(self):
        w, b, losses = fit_logistic([[1, 2]], [1], n_iter=0)
        np.testing.assert_array_equal(w, [0, 0])
        self.assertEqual(b, 0)
        np.testing.assert_allclose(losses, [LN2])

    def test_tolerance_touching_rule(self):
        # The first gradient is exactly dw = -0.5 and db = 0.
        self.assertEqual(len(fit_logistic([[0], [2]], [0, 1], 1.0, 3, tol=0.5)[2]), 1)
        self.assertEqual(len(fit_logistic([[0], [2]], [0, 1], 1.0, 1, tol=0.499)[2]), 2)

    def test_tolerance_looks_at_the_intercept_too(self):
        # Here dw = 0 and db = -0.5, so a test on dw alone would stop at once.
        self.assertEqual(len(fit_logistic([[0]], [1], 1.0, 1, tol=0.4)[2]), 2)

    def test_tolerance_reaches_a_flat_point(self):
        X, y = [[0], [1], [2], [3]], [0, 1, 0, 1]
        w, b, losses = fit_logistic(X, y, lr=0.5, n_iter=20000, tol=1e-8)
        self.assertLess(len(losses), 20001)
        dw, db = logistic_gradient(X, y, w, b)
        self.assertLessEqual(max(abs(dw[0]), abs(db)), 1e-8)

    def test_penalty_leaves_the_intercept_free(self):
        # A huge penalty pins w near 0, and b still reaches the base rate log(3).
        w, b, _ = fit_logistic([[1], [2], [3], [4]], [0, 1, 1, 1], lr=0.001, n_iter=60000, l2=1000.0)
        self.assertLess(abs(w[0]), 1e-3)
        self.assertAlmostEqual(b, math.log(3), places=2)

    def test_separable_data_keeps_growing_without_penalty(self):
        X, y = [[-1], [1]], [0, 1]
        short, long = fit_logistic(X, y, 1.0, 100)[0][0], fit_logistic(X, y, 1.0, 10000)[0][0]
        self.assertGreater(long, short + 3)
        a, c = fit_logistic(X, y, 1.0, 1000, l2=0.1)[0][0], fit_logistic(X, y, 1.0, 5000, l2=0.1)[0][0]
        self.assertAlmostEqual(a, c, places=10)

    def test_safe_rate_never_raises_the_loss(self):
        rng = random.Random(11)
        for _ in range(60):
            X, y = random_problem(rng)
            X = [[10 * x for x in row] for row in X]
            l2 = rng.choice([0.0, 1.0])
            losses = fit_logistic(X, y, safe_learning_rate(X, l2), 60, l2)[2]
            for before, after in zip(losses, losses[1:]):
                self.assertLessEqual(after, before + 1e-12)

    def test_divergence_is_reported(self):
        with self.assertRaises(FloatingPointError):
            fit_logistic([[0], [2]], [0, 1], lr=1000.0, n_iter=500, l2=1.0)
        with self.assertRaises(FloatingPointError):
            fit_minibatch([[0], [2]], [0, 1], 1000.0, 500, 1, l2=1.0, seed=0)
        with self.assertRaises(FloatingPointError):
            fit_softmax([[0], [2]], [0, 1], 2, lr=1000.0, n_iter=500, l2=1.0)

    def test_inputs_are_not_changed(self):
        X, y = np.array([[0.0], [2.0]]), np.array([0.0, 1.0])
        fit_logistic(X, y, 1.0, 5)
        fit_minibatch(X, y, 1.0, 5, 1, seed=1)
        fit_softmax(X, y.astype(int), 2, 1.0, 5)
        np.testing.assert_array_equal(X, [[0], [2]])
        np.testing.assert_array_equal(y, [0, 1])


class Predict(unittest.TestCase):
    def test_threshold_touching_rule(self):
        np.testing.assert_array_equal(predict_label([[-1], [0], [1]], [1], 0), [0, 1, 1])
        np.testing.assert_array_equal(predict_label([[-1], [0], [1]], [1], 0, threshold=0.6), [0, 0, 1])
        np.testing.assert_array_equal(predict_label([[-1000]], [1], 0, threshold=0), [1])

    def test_class_tie_takes_the_lower_index(self):
        got = predict_class([[0], [1]], [[0, 0, 5]], [1, 1, 0])
        np.testing.assert_array_equal(got, [0, 2])


class Minibatch(unittest.TestCase):
    def test_one_batch_equals_full_data(self):
        rng = random.Random(3)
        for _ in range(30):
            X, y = random_problem(rng)
            for size in (len(X), len(X) + 5):
                w, b, losses = fit_minibatch(X, y, 0.3, 8, size, 0.1, seed=2)
                w2, b2, losses2 = fit_logistic(X, y, 0.3, 8, 0.1)
                np.testing.assert_allclose(w, w2, atol=1e-10)
                self.assertAlmostEqual(b, b2, places=10)
                np.testing.assert_allclose(losses, losses2, atol=1e-10)

    def test_short_last_batch_is_a_full_step(self):
        # With equal rows, every batch has the same gradient. Five rows in twos make 3 steps.
        w, b, losses = fit_minibatch([[2]] * 5, [1] * 5, 0.1, 4, 2, 0.1, seed=0)
        w2, b2, losses2 = fit_logistic([[2]] * 5, [1] * 5, 0.1, 12, 0.1)
        np.testing.assert_allclose(w, w2)
        self.assertAlmostEqual(b, b2)
        np.testing.assert_allclose(losses, losses2[::3])

    def test_each_pass_uses_every_row_once(self):
        # For a tiny lr, one pass of single rows moves w by the sum of the row gradients.
        X, y = np.eye(6), [0, 1, 1, 0, 1, 0]
        for seed in range(5):
            w, _, _ = fit_minibatch(X, y, 1e-6, 1, 1, seed=seed)
            np.testing.assert_allclose(w / 1e-6, [-0.5, 0.5, 0.5, -0.5, 0.5, -0.5], atol=1e-4)

    def test_seed_repeats_and_order_changes(self):
        X, y = [[0], [1], [2], [3]], [0, 1, 0, 1]
        runs = [fit_minibatch(X, y, 0.5, 3, 1, seed=s)[0][0] for s in (4, 4, 5, 6, 7)]
        self.assertEqual(runs[0], runs[1])
        self.assertGreater(len(set(runs)), 1)


class Softmax(unittest.TestCase):
    def test_matches_brute_force(self):
        rng = random.Random(9)
        for _ in range(40):
            X, y = random_problem(rng, 4)
            l2, steps = rng.choice([0.0, 0.2]), rng.randint(0, 6)
            W, b, losses = fit_softmax(X, y, 4, 0.3, steps, l2)
            want_W, want_b, want_losses = slow_softmax_fit(X, y, 4, 0.3, steps, l2)
            np.testing.assert_allclose(W, want_W, atol=1e-9)
            np.testing.assert_allclose(b, want_b, atol=1e-9)
            np.testing.assert_allclose(losses, want_losses, atol=1e-9)

    def test_two_classes_match_the_binary_model(self):
        # The score gap between the classes moves twice as fast, and the penalty halves.
        X, y = [[0, 1], [1, 3], [2, -1], [3, 0]], [0, 1, 0, 1]
        W, b, losses = fit_softmax(X, y, 2, 0.1, 50, 0.4)
        w2, b2, losses2 = fit_logistic(X, y, 0.2, 50, 0.2)
        np.testing.assert_allclose(W[:, 1] - W[:, 0], w2, atol=1e-10)
        self.assertAlmostEqual(b[1] - b[0], b2)
        np.testing.assert_allclose(losses, losses2)

    def test_large_scores_stay_finite(self):
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            _, _, losses = fit_softmax([[1000], [-1000], [900]], [0, 1, 2], 3, 1.0, 20)
        self.assertTrue(all(math.isfinite(v) for v in losses))

    def test_learns_three_groups(self):
        X = [[0, 0], [0, 1], [5, 0], [5, 1], [0, 5], [1, 5]]
        y = [0, 0, 1, 1, 2, 2]
        W, b, _ = fit_softmax(X, y, 3, 0.1, 500)
        np.testing.assert_array_equal(predict_class(X, W, b), y)


class BadInput(unittest.TestCase):
    def refuse(self, fn, *args, **kwargs):
        with self.subTest(fn=fn.__name__, args=args, kwargs=kwargs), self.assertRaises(ValueError):
            fn(*args, **kwargs)

    def test_binary_labels(self):
        for y in ([0, -1], [0, 2], [0, 0.5], [0, float("nan")], [0], [0, 1, 1], [[0], [1]]):
            self.refuse(fit_logistic, [[0], [2]], y)
            self.refuse(logistic_loss, [[0], [2]], y, [1], 0)
            self.refuse(logistic_gradient, [[0], [2]], y, [1], 0)
            self.refuse(fit_minibatch, [[0], [2]], y, 0.1, 1, 1)

    def test_class_labels(self):
        for y in ([0, -1], [0, 3], [0.0, 1.0], [True, False], [0], [[0], [1]]):
            self.refuse(fit_softmax, [[0], [2]], y, 3)
        self.refuse(fit_softmax, [[0], [2]], [0, 0], 1)

    def test_matrix(self):
        for X in ([], [[]], [1, 2], [[float("nan")], [1]], [[float("inf")], [1]]):
            self.refuse(fit_logistic, X, [0, 1])
            self.refuse(predict_proba, X, [1], 0)
            self.refuse(safe_learning_rate, X)

    def test_parameters(self):
        self.refuse(predict_proba, [[1, 2]], [1], 0)
        self.refuse(predict_proba, [[1]], [1], float("nan"))
        self.refuse(predict_class, [[1, 2]], [[1, 2]], [0, 0])
        for t in (-0.1, 1.1, float("nan")):
            self.refuse(predict_label, [[1]], [1], 0, t)

    def test_settings(self):
        X, y = [[0], [2]], [0, 1]
        for lr in (0, -1, float("nan"), float("inf")):
            self.refuse(fit_logistic, X, y, lr=lr)
            self.refuse(fit_minibatch, X, y, lr, 1, 1)
            self.refuse(fit_softmax, X, y, 2, lr=lr)
        for bad in (-1, 1.5, True):
            self.refuse(fit_logistic, X, y, n_iter=bad)
            self.refuse(fit_minibatch, X, y, 0.1, bad, 1)
            self.refuse(fit_softmax, X, y, 2, n_iter=bad)
        self.refuse(fit_minibatch, X, y, 0.1, 1, 0)
        for bad in (-0.1, float("nan"), float("inf")):
            self.refuse(fit_logistic, X, y, l2=bad)
            self.refuse(fit_logistic, X, y, tol=bad)
            self.refuse(logistic_loss, X, y, [1], 0, bad)
            self.refuse(safe_learning_rate, X, bad)


if __name__ == "__main__":
    unittest.main()
