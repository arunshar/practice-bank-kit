import math
import random
import unittest

import numpy as np

from solution import (
    PROBABILITY_FLOOR,
    binary_cross_entropy,
    binary_cross_entropy_from_logits,
    compute_cost,
    compute_gradient,
    compute_gradient_with_bias,
    fit,
    numerical_gradient,
    predict_probabilities,
    sigmoid,
    sigmoid_derivative,
    sigmoid_derivative_from_activation,
    solve,
)

X3 = [[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]]
Y3 = [0, 1, 1]


# ---- Plain Python reference, one sample at a time ------------------------

def slow_sigmoid(z):
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    return math.exp(z) / (1.0 + math.exp(z))


def slow_model(X, y, w, b=0.0):
    """Return (cost, dL/dw, dL/db) with explicit loops."""
    m, d = len(X), len(w)
    losses, grad, grad_b = [], [[] for _ in range(d)], []
    for row, label in zip(X, y):
        h = slow_sigmoid(math.fsum(a * c for a, c in zip(row, w)) + b)
        p = min(max(h, 1e-15), 1 - 1e-15)
        losses.append(-math.log(p) if label == 1 else -math.log(1 - p))
        for j in range(d):
            grad[j].append((h - label) * row[j])
        grad_b.append(h - label)
    return (
        math.fsum(losses) / m,
        [math.fsum(column) / m for column in grad],
        math.fsum(grad_b) / m,
    )


class Examples(unittest.TestCase):
    def test_example_1_zero_weights(self):
        self.assertAlmostEqual(compute_cost(X3, Y3, [0, 0]), math.log(2), places=12)
        np.testing.assert_allclose(
            compute_gradient(X3, Y3, [0, 0]), [-7 / 6, -4 / 3], rtol=1e-12
        )
        text = "3 2\n1 2\n3 4\n5 6\n0 1 1\n0 0\n"
        self.assertEqual(solve(text), "0.693147\n-1.166667 -1.333333")

    def test_example_2_saturated(self):
        text = "2 1\n100\n100\n1 0\n-100\n"
        self.assertEqual(solve(text), "17.269388\n-50.000000")

    def test_example_3_derivative(self):
        np.testing.assert_allclose(
            sigmoid_derivative([0.0, 2.0, -2.0]),
            [0.25, 0.104993585, 0.104993585],
            atol=1e-9,
        )


class Sigmoid(unittest.TestCase):
    def test_known_values_and_symmetry(self):
        self.assertEqual(float(sigmoid(0.0)), 0.5)
        z = np.linspace(-30, 30, 61)
        np.testing.assert_allclose(sigmoid(z) + sigmoid(-z), 1.0, rtol=1e-14)
        np.testing.assert_allclose(sigmoid(z), [slow_sigmoid(v) for v in z], rtol=1e-14)

    def test_extreme_logits_do_not_overflow(self):
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            np.testing.assert_array_equal(sigmoid([-1e6, 1e6]), [0.0, 1.0])
            np.testing.assert_array_equal(sigmoid_derivative([-1e6, 1e6]), [0.0, 0.0])
            # e^710 is the first whole power that overflows, and e^-710 is still above 0.
            np.testing.assert_allclose(sigmoid([-710.0]), [math.exp(-710)], rtol=1e-9)

    def test_two_contracts_agree_on_three_logits(self):
        z = np.array([-1.5, 0.0, 2.0])
        np.testing.assert_allclose(
            sigmoid_derivative(z),
            sigmoid_derivative_from_activation(sigmoid(z)),
            rtol=1e-13,
        )

    def test_derivative_matches_slope(self):
        z, step = np.array([-3.0, -0.2, 0.0, 0.7, 4.0]), 1e-5
        slope = (sigmoid(z + step) - sigmoid(z - step)) / (2 * step)
        np.testing.assert_allclose(sigmoid_derivative(z), slope, atol=1e-9)

    def test_derivative_keeps_precision_in_both_tails(self):
        expected = math.exp(-40)
        np.testing.assert_allclose(
            sigmoid_derivative([-40.0, 40.0]), [expected, expected], rtol=1e-12
        )

    def test_activation_contract_rejects_logits(self):
        np.testing.assert_array_equal(
            sigmoid_derivative_from_activation([0.0, 0.5, 1.0]), [0.0, 0.25, 0.0]
        )
        for bad in ([2.0], [-0.1], [1.0000001]):
            with self.assertRaises(ValueError):
                sigmoid_derivative_from_activation(bad)


class Loss(unittest.TestCase):
    def test_both_terms_count(self):
        self.assertAlmostEqual(binary_cross_entropy([0.8], [1]), -math.log(0.8))
        self.assertAlmostEqual(binary_cross_entropy([0.8], [0]), -math.log(0.2))
        self.assertAlmostEqual(
            binary_cross_entropy([0.8, 0.3], [1, 0]),
            -(math.log(0.8) + math.log(0.7)) / 2,
        )

    def test_probability_limits(self):
        self.assertEqual(PROBABILITY_FLOOR, 1e-15)
        with np.errstate(all="raise"):
            worst_positive = binary_cross_entropy([0.0], [1])
            worst_negative = binary_cross_entropy([1.0], [0])
            best = binary_cross_entropy([0.0, 1.0], [0, 1])
        self.assertAlmostEqual(worst_positive, -math.log(1e-15), places=9)
        self.assertAlmostEqual(worst_negative, -math.log(1 - (1 - 1e-15)), places=9)
        self.assertAlmostEqual(best, 0.0, places=12)

    def test_logits_loss_agrees_in_the_normal_range(self):
        rng = random.Random(5)
        z = [rng.uniform(-15, 15) for _ in range(200)]
        y = [rng.randint(0, 1) for _ in z]
        self.assertAlmostEqual(
            binary_cross_entropy_from_logits(z, y),
            binary_cross_entropy(sigmoid(z), y),
            places=8,
        )

    def test_logits_loss_is_not_limited(self):
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            self.assertEqual(binary_cross_entropy_from_logits([1000.0], [0]), 1000.0)
            self.assertEqual(binary_cross_entropy_from_logits([-1000.0], [1]), 1000.0)
            self.assertEqual(binary_cross_entropy_from_logits([1000.0], [1]), 0.0)
        self.assertAlmostEqual(
            binary_cross_entropy_from_logits([0.0], [1]), math.log(2), places=14
        )

    def test_bad_arguments(self):
        for h, y in (([0.5], [2]), ([0.5], [-1]), ([0.5], [0.5]), ([], []),
                     ([0.5, 0.5], [1]), ([1.5], [1]), ([-0.5], [1]),
                     ([math.nan], [1])):
            with self.subTest(h=h, y=y), self.assertRaises(ValueError):
                binary_cross_entropy(h, y)
        for z, y in (([0.5], [-1]), ([0.5, 1.0], [1]), ([math.inf], [1])):
            with self.subTest(z=z, y=y), self.assertRaises(ValueError):
                binary_cross_entropy_from_logits(z, y)


class Gradient(unittest.TestCase):
    def test_three_row_check_within_1e_5(self):
        X = [[0.5, -1.2], [1.5, 0.3], [-0.7, 2.0]]
        y, w = [1, 0, 1], [0.4, -0.6]
        analytic = compute_gradient(X, y, w, 0.2)
        np.testing.assert_allclose(
            analytic, numerical_gradient(X, y, w, 0.2), rtol=0, atol=1e-5
        )
        # The reported wrong form must fail the same check.
        h = predict_probabilities(X, w, 0.2)
        wrong = np.array(X).T @ h / 3
        self.assertGreater(np.max(np.abs(wrong - numerical_gradient(X, y, w, 0.2))), 0.1)

    def test_check_works_for_a_saturated_sample(self):
        np.testing.assert_allclose(numerical_gradient([[1.0]], [0], [50.0]), [1.0], atol=1e-6)
        np.testing.assert_allclose(compute_gradient([[1.0]], [0], [50.0]), [1.0], atol=1e-12)

    def test_raw_probability_is_used(self):
        # With h limited to 1e-15 the result would be about 1e-15.
        gradient = compute_gradient([[1.0]], [0], [-50.0])
        self.assertAlmostEqual(gradient[0] / math.exp(-50), 1.0, places=9)

    def test_labels_matter(self):
        ones = compute_gradient(X3, [1, 1, 1], [0.1, 0.1])
        zeros = compute_gradient(X3, [0, 0, 0], [0.1, 0.1])
        # Flipping every label moves the gradient by the column means.
        np.testing.assert_allclose(zeros - ones, [3.0, 4.0], rtol=1e-12)

    def test_bias_gradient(self):
        grad_w, grad_b = compute_gradient_with_bias(X3, Y3, [0, 0], 0.0)
        np.testing.assert_allclose(grad_w, [-7 / 6, -4 / 3])
        self.assertAlmostEqual(grad_b, -1 / 6, places=14)
        # The bias equals the weight of a column of ones.
        w, b = [0.3, -0.2], 0.7
        widened = [row + [1.0] for row in X3]
        grad_w, grad_b = compute_gradient_with_bias(X3, Y3, w, b)
        np.testing.assert_allclose(
            compute_gradient(widened, Y3, w + [b]), list(grad_w) + [grad_b], rtol=1e-12
        )

    def test_shapes_and_unchanged_inputs(self):
        X, y, w = np.array(X3), np.array(Y3), np.array([0.5, -0.5])
        copies = X.copy(), y.copy(), w.copy()
        self.assertEqual(compute_gradient(X, y, w).shape, (2,))
        self.assertEqual(numerical_gradient(X, y, w).shape, (2,))
        self.assertEqual(predict_probabilities(X, w).shape, (3,))
        for before, after in zip(copies, (X, y, w)):
            np.testing.assert_array_equal(before, after)

    def test_bad_arguments(self):
        bad = [
            (X3, [0, 1], [0, 0]),            # one label short
            (X3, [1], [0, 0]),               # one label would broadcast
            (X3, [[0], [1], [1]], [0, 0]),   # label column
            (X3, [0, 1, 2], [0, 0]),
            (X3, [0, 1, -1], [0, 0]),
            (X3, Y3, [0]),
            (X3, Y3, [[0], [0]]),
            ([1.0, 2.0], [0, 1], [0]),
            ([], [], []),
            ([[], []], [0, 1], []),
            ([[math.nan]], [0], [0]),
            ([[1.0]], [0], [math.inf]),
            ([[1e308]], [0], [100.0]),
        ]
        for function in (compute_cost, compute_gradient, numerical_gradient):
            for X, y, w in bad:
                with self.subTest(f=function.__name__, X=X, y=y, w=w):
                    with self.assertRaises(ValueError):
                        function(X, y, w)
        with self.assertRaises(ValueError):
            compute_cost(X3, Y3, [0, 0], [0, 0, 0])
        for step in (0.0, -1e-5, math.nan):
            with self.assertRaises(ValueError):
                numerical_gradient(X3, Y3, [0, 0], step=step)

    def test_random_against_plain_python(self):
        rng = random.Random(13)
        for case in range(400):
            m, d = rng.randint(1, 8), rng.randint(1, 5)
            scale = rng.choice([0.5, 3.0, 100.0])
            X = [[rng.uniform(-scale, scale) for _ in range(d)] for _ in range(m)]
            y = [rng.randint(0, 1) for _ in range(m)]
            w = [rng.uniform(-scale, scale) for _ in range(d)]
            b = rng.choice([0.0, rng.uniform(-2, 2)])
            cost, grad_w, grad_b = slow_model(X, y, w, b)
            with self.subTest(case=case):
                # Near saturation 1 - h loses digits, so the cost is looser.
                self.assertAlmostEqual(compute_cost(X, y, w, b), cost, delta=2e-1 if scale == 100.0 else 1e-7)
                got_w, got_b = compute_gradient_with_bias(X, y, w, b)
                np.testing.assert_allclose(got_w, grad_w, rtol=0, atol=1e-9)
                self.assertAlmostEqual(got_b, grad_b, places=11)

    def test_many_samples(self):
        rng = np.random.default_rng(3)
        X = rng.uniform(-100, 100, size=(100_000, 20))
        y = rng.integers(0, 2, size=100_000)
        w = rng.uniform(-100, 100, size=20)
        gradient = compute_gradient(X, y, w)
        h = (X @ w > 0).astype(float)  # nearly every sample is saturated
        np.testing.assert_allclose(gradient, X.T @ (h - y) / 100_000, atol=0.05)
        self.assertTrue(math.isfinite(compute_cost(X, y, w)))


class Training(unittest.TestCase):
    def test_cost_falls_and_classes_separate(self):
        X, y = [[-2.0], [-1.0], [1.0], [2.0]], [0, 0, 1, 1]
        w, b, costs = fit(X, y, learning_rate=0.5, steps=200)
        self.assertEqual(len(costs), 201)
        self.assertAlmostEqual(costs[0], math.log(2), places=12)
        self.assertTrue(all(a > c for a, c in zip(costs, costs[1:])))
        self.assertEqual(list(predict_probabilities(X, w, b) > 0.5), [False, False, True, True])
        self.assertAlmostEqual(costs[-1], compute_cost(X, y, w, b), places=14)

    def test_bias_reaches_the_log_odds(self):
        # With a constant zero feature the optimum is b = log(p / (1 - p)).
        w, b, _ = fit([[0.0]] * 4, [1, 1, 1, 0], learning_rate=1.0, steps=500)
        self.assertEqual(w[0], 0.0)
        self.assertAlmostEqual(b, math.log(3), places=9)

    def test_one_step_and_no_bias(self):
        w, b, costs = fit(X3, Y3, learning_rate=0.1, steps=1, use_bias=False)
        np.testing.assert_allclose(w, [7 / 60, 4 / 30], rtol=1e-12)
        self.assertEqual(b, 0.0)
        self.assertEqual(len(costs), 2)
        _, b, _ = fit(X3, Y3, learning_rate=0.1, steps=1)
        self.assertAlmostEqual(b, 1 / 60, places=14)

    def test_zero_steps_and_bad_settings(self):
        w, b, costs = fit(X3, Y3, learning_rate=0.1, steps=0)
        self.assertEqual((list(w), b, len(costs)), ([0.0, 0.0], 0.0, 1))
        for rate, steps in ((0.0, 1), (-1.0, 1), (math.nan, 1), (0.1, -1), (0.1, 1.5), (0.1, True)):
            with self.subTest(rate=rate, steps=steps), self.assertRaises(ValueError):
                fit(X3, Y3, learning_rate=rate, steps=steps)


class Program(unittest.TestCase):
    def test_no_negative_zero(self):
        # h - y is about -2e-9 here, which rounds to zero.
        self.assertEqual(solve("1 1\n1\n1\n20\n"), "0.000000\n0.000000")

    def test_one_class_and_repeated_rows(self):
        # Three equal rows must give the same mean as one row.
        one = solve("1 2\n0.5 -1.5\n0\n2 1\n")
        three = solve("3 2\n" + "0.5 -1.5\n" * 3 + "0 0 0\n2 1\n")
        self.assertEqual(one, three)
        h = slow_sigmoid(-0.5)
        self.assertEqual(one, f"{-math.log(1 - h):.6f}\n{0.5 * h:.6f} {-1.5 * h:.6f}")

    def test_largest_logits_in_both_directions(self):
        # z is 10**6 and then -10**6, and both samples are right, so the cost is 0.
        row, minus = " ".join(["100"] * 100), " ".join(["-100"] * 100)
        cost, gradient = solve(f"2 100\n{row}\n{minus}\n1 0\n{row}\n").split("\n")
        self.assertEqual(cost, "0.000000")
        self.assertEqual(gradient, " ".join(["0.000000"] * 100))

    def test_blank_lines_are_ignored(self):
        self.assertEqual(solve("\n1 1\n\n2\n1\n0\n\n"), "0.693147\n-1.000000")

    def test_malformed_text(self):
        cases = {
            "empty": "",
            "header": "1\n1\n1\n1\n",
            "zero samples": "0 1\n1\n1\n",
            "signed count": "+1 1\n1\n1\n1\n",
            "label 2": "1 1\n1\n2\n1\n",
            "label -1": "1 1\n1\n-1\n1\n",
            "label 1.0": "1 1\n1\n1.0\n1\n",
            "missing label": "2 1\n1\n1\n1\n1\n",
            "short row": "1 2\n1\n1\n1 1\n",
            "long row": "1 1\n1 2\n1\n1\n",
            "extra weight": "1 1\n1\n1\n1 1\n",
            "extra line": "1 1\n1\n1\n1\n1\n",
            "nan": "1 1\nnan\n1\n1\n",
            "word": "1 1\nx\n1\n1\n",
            "underscore": "1 1\n1_0\n1\n1\n",
            "non-ASCII digit": "1 1\n\u0661\n1\n1\n",
        }
        for name, text in cases.items():
            with self.subTest(name), self.assertRaises(ValueError):
                solve(text)


if __name__ == "__main__":
    unittest.main()
