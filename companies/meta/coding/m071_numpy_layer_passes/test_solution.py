"""Tests for m071. Run: practicebank test m071 --target solution"""

import math
import random
import unittest

import numpy as np

from solution import (
    DenseLayer,
    ReluLayer,
    dense_gradient_error,
    numerical_gradient,
    softmax_cross_entropy,
)

W = [[1, 2, 0], [0, -1, 3]]
B = [1, 0, -1]
X = [[1, 2], [3, -1]]
G = [[1, 0, -1], [2, 1, 0]]


def close(actual, expected, atol=1e-10):
    """Check shape and values, with no silent broadcasting."""
    actual, expected = np.asarray(actual), np.asarray(expected, dtype=float)
    assert actual.shape == expected.shape, f"shape {actual.shape} != {expected.shape}"
    np.testing.assert_allclose(actual, expected, rtol=1e-10, atol=atol)


def loop_forward(x, w, b):
    """Brute force on nested lists: one output entry at a time."""
    return [
        [sum(row[i] * w[i][j] for i in range(len(w))) + b[j] for j in range(len(b))] for row in x
    ]


def loop_backward(x, w, g):
    """Brute force chain rule: visit every (row, input, output) triple."""
    n, d, m = len(x), len(w), len(w[0])
    gx = [[0.0] * d for _ in range(n)]
    gw = [[0.0] * m for _ in range(d)]
    gb = [0.0] * m
    for r in range(n):
        for j in range(m):
            gb[j] += g[r][j]
            for i in range(d):
                gx[r][i] += g[r][j] * w[i][j]
                gw[i][j] += g[r][j] * x[r][i]
    return gx, gw, gb


def random_matrix(rng, rows, cols):
    return [[rng.uniform(-3, 3) for _ in range(cols)] for _ in range(rows)]


class DenseTests(unittest.TestCase):
    def test_example_1(self):
        layer = DenseLayer(W, B)
        close(layer.forward(X), [[2, 0, 5], [4, 7, -4]])
        gx, gw, gb = layer.backward(G)
        close(gx, [[1, -3], [4, -1]])
        close(gw, [[7, 3, -1], [0, -1, -2]])
        close(gb, [3, 1, -1])

    def test_random_against_loops(self):
        rng = random.Random(71)
        for _ in range(200):
            n, d, m = rng.randint(1, 5), rng.randint(1, 5), rng.randint(1, 5)
            x, w, g = random_matrix(rng, n, d), random_matrix(rng, d, m), random_matrix(rng, n, m)
            b = [rng.uniform(-3, 3) for _ in range(m)]
            layer = DenseLayer(w, b)
            close(layer.forward(x), loop_forward(x, w, b))
            for actual, expected in zip(layer.backward(g), loop_backward(x, w, g), strict=True):
                close(actual, expected)

    def test_single_row_keeps_two_axes(self):
        layer = DenseLayer([[2.0]], [1.0])
        close(layer.forward([[3.0]]), [[7.0]])
        gx, gw, gb = layer.backward([[5.0]])
        close(gx, [[10.0]])
        close(gw, [[15.0]])
        close(gb, [5.0])

    def test_empty_batch(self):
        layer = DenseLayer(W, B)
        self.assertEqual(layer.forward(np.zeros((0, 2))).shape, (0, 3))
        gx, gw, gb = layer.backward(np.zeros((0, 3)))
        self.assertEqual(gx.shape, (0, 2))
        close(gw, np.zeros((2, 3)))
        close(gb, np.zeros(3))

    def test_sequence_input_matches_flat_rows(self):
        rng = np.random.default_rng(3)
        for lead in [(2, 4), (3, 1, 2), (2, 0)]:
            x, g = rng.normal(size=lead + (2,)), rng.normal(size=lead + (3,))
            layer = DenseLayer(W, B)
            y = layer.forward(x)
            gx, gw, gb = layer.backward(g)
            rows = math.prod(lead)
            fx, fg = x.reshape(rows, 2).tolist(), g.reshape(rows, 3).tolist()
            ex, ew, eb = loop_backward(fx, W, fg)
            close(y, np.array(loop_forward(fx, W, B)).reshape(lead + (3,)))
            close(gx, np.array(ex).reshape(lead + (2,)))
            close(gw, ew)
            close(gb, eb)

    def test_flattened_gradient_is_rejected(self):
        # The entry count matches, but the shape is not the shape of the last output.
        layer = DenseLayer(W, B)
        layer.forward(np.ones((2, 4, 2)))
        for shape in [(8, 3), (4, 2, 3)]:
            with self.subTest(shape=shape), self.assertRaises(ValueError):
                layer.backward(np.ones(shape))

    def test_integer_arrays_become_floats(self):
        layer = DenseLayer(np.array(W), np.array(B))
        self.assertEqual(layer.weights.dtype, np.float64)
        self.assertEqual(layer.forward(np.array(X)).dtype, np.float64)
        layer.weights -= 0.5  # an in-place update must not fail or round
        close(layer.weights, np.array(W) - 0.5)

    def test_caller_changes_have_no_effect(self):
        w, b, x = np.array(W, float), np.array(B, float), np.array(X, float)
        layer = DenseLayer(w, b)
        w[:] = 99
        b[:] = 99
        close(layer.forward(x), [[2, 0, 5], [4, 7, -4]])
        x[:] = 99
        close(layer.backward(G)[1], [[7, 3, -1], [0, -1, -2]])

    def test_backward_uses_latest_forward_and_does_not_accumulate(self):
        layer = DenseLayer(W, B)
        layer.forward([[10, 10], [10, 10], [10, 10]])
        layer.forward(X)
        first = layer.backward(G)
        second = layer.backward(G)
        for a, b in zip(first, second, strict=True):
            close(a, b)
        close(second[2], [3, 1, -1])
        close(layer.weights, W)
        close(layer.bias, B)

    def test_backward_before_forward(self):
        with self.assertRaises(RuntimeError):
            DenseLayer(W, B).backward(G)

    def test_bad_parameter_shapes(self):
        for w, b in [
            ([1, 2], [0, 0]),
            (np.zeros((0, 3)), np.zeros(3)),
            (np.zeros((2, 0)), np.zeros(0)),
            (W, [0]),
            (W, [0, 0]),
            (W, [[0, 0, 0]]),
            (W, 0.0),
        ]:
            with self.subTest(w=w, b=b), self.assertRaises(ValueError):
                DenseLayer(w, b)

    def test_bad_input_and_gradient_shapes(self):
        layer = DenseLayer(W, B)
        for x in [[1, 2], [[1, 2, 3]], [[1]], 5.0]:
            with self.subTest(x=x), self.assertRaises(ValueError):
                layer.forward(x)
        layer.forward(X)
        for g in [1.0, [1, 0, -1], [[1, 0, -1]], [[1], [2]], [[1, 2], [3, 4]]]:
            with self.subTest(g=g), self.assertRaises(ValueError):
                layer.backward(g)


class ReluTests(unittest.TestCase):
    def test_example_and_zero_tie(self):
        layer = ReluLayer()
        close(layer.forward([[-2, 0, 3]]), [[0, 0, 3]])
        close(layer.backward([[5, 5, 5]]), [[0, 0, 5]])

    def test_errors(self):
        layer = ReluLayer()
        with self.assertRaises(RuntimeError):
            layer.backward([[1.0]])
        layer.forward([[1, 2], [3, 4]])
        for g in [[[1, 1]], 1.0]:
            with self.subTest(g=g), self.assertRaises(ValueError):
                layer.backward(g)


class LossTests(unittest.TestCase):
    def test_example(self):
        loss, grad = softmax_cross_entropy([[0, 0]], [0])
        self.assertAlmostEqual(loss, math.log(2), places=12)
        close(grad, [[-0.5, 0.5]])

    def test_random_against_loops_and_differences(self):
        rng = random.Random(5)
        for _ in range(40):
            n, c = rng.randint(1, 4), rng.randint(1, 5)
            z = random_matrix(rng, n, c)
            y = [rng.randrange(c) for _ in range(n)]
            total = 0.0
            for row, label in zip(z, y):
                total -= math.log(math.exp(row[label]) / sum(math.exp(v) for v in row))
            loss, grad = softmax_cross_entropy(z, y)
            self.assertAlmostEqual(loss, total / n, places=10)
            estimate = numerical_gradient(lambda v: softmax_cross_entropy(v, y)[0], np.array(z))
            close(grad, estimate, atol=1e-8)

    def test_large_logits_stay_finite(self):
        loss, grad = softmax_cross_entropy([[1000.0, 0.0], [-1000.0, 0.0]], [1, 0])
        self.assertAlmostEqual(loss, 1000.0)
        close(grad, [[0.5, -0.5], [-0.5, 0.5]])

    def test_bad_labels_and_shapes(self):
        z = [[1.0, 2.0, 3.0], [0.0, 0.0, 0.0]]
        for y in [[0, -1], [0, 3], [0], [[0, 1]], [0.0, 1.0], [True, False]]:
            with self.subTest(y=y), self.assertRaises(ValueError):
                softmax_cross_entropy(z, y)
        for bad, y in [([1.0, 2.0], [0, 1]), (np.zeros((0, 3)), []), (np.zeros((2, 0)), [0, 0])]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                softmax_cross_entropy(bad, np.array(y, dtype=int))
        self.assertGreater(softmax_cross_entropy(z, [0, 2])[0], 0)  # the last class is legal


class GradientCheckTests(unittest.TestCase):
    def test_example_2(self):
        point = np.array([2.0, 5.0])
        close(numerical_gradient(lambda p: p[0] ** 2 + 3 * p[1], point), [4, 3], atol=1e-7)
        close(point, [2.0, 5.0])

    def test_step_error_is_second_order(self):
        # For p^3 at 1 the two-sided estimate is 3 + h^2, so h = 0.1 gives 3.01.
        close(numerical_gradient(lambda p: p[0] ** 3, [1.0], 0.1), [3.01])

    def test_integer_point_and_shape(self):
        close(numerical_gradient(lambda p: (p * p).sum(), [[1, 2], [3, 4]]), [[2, 4], [6, 8]], atol=1e-7)

    def test_bad_step(self):
        for step in [0, -1e-5, math.inf, math.nan]:
            with self.subTest(step=step), self.assertRaises(ValueError):
                numerical_gradient(lambda p: 0.0, [1.0], step)

    def test_example_3_and_empty_batch(self):
        self.assertLess(dense_gradient_error(DenseLayer(W, B), X, G), 1e-7)
        empty = dense_gradient_error(DenseLayer(W, B), np.zeros((0, 2)), np.zeros((0, 3)))
        self.assertEqual(empty, 0.0)

    def test_check_leaves_the_layer_alone(self):
        layer = DenseLayer(W, B)
        dense_gradient_error(layer, X, G)
        close(layer.weights, W)
        close(layer.bias, B)
        with self.assertRaises(RuntimeError):
            layer.backward(G)

    def test_check_catches_each_wrong_gradient(self):
        for part in range(3):

            class Broken(DenseLayer):
                def backward(self, grad_output):
                    grads = list(super().backward(grad_output))
                    grads[part] = grads[part] / 2  # as if one gradient were averaged over n = 2
                    return tuple(grads)

            with self.subTest(part=part):
                self.assertGreater(dense_gradient_error(Broken(W, B), X, G), 0.1)

    def test_check_rejects_gradients_that_are_not_finite(self):
        for bad in (math.nan, math.inf, -math.inf):
            for part in range(3):

                class Broken(DenseLayer):
                    def backward(self, grad_output):
                        grads = list(super().backward(grad_output))
                        grads[part].flat[0] = bad
                        return tuple(grads)

                with self.subTest(bad=bad, part=part):
                    self.assertEqual(dense_gradient_error(Broken(W, B), X, G), math.inf)

    def test_check_rejects_a_gradient_of_the_wrong_shape(self):
        class Broken(DenseLayer):
            def backward(self, grad_output):
                gx, gw, gb = super().backward(grad_output)
                return gx, gw, gb[None, :]  # shape (1, m) would broadcast silently

        with self.assertRaises(ValueError):
            dense_gradient_error(Broken(W, B), X, G)

    def test_relative_error_value(self):
        class Shifted(DenseLayer):
            def backward(self, grad_output):
                gx, gw, gb = super().backward(grad_output)
                return gx, gw, gb + np.array([0.5, 0.0, 0.0])

        # The bias gradient is 3 and the layer returns 3.5, so the error is 0.5 / 3.5.
        self.assertAlmostEqual(dense_gradient_error(Shifted(W, B), X, G), 0.5 / 3.5, places=6)

        # The bias gradient is 0.1 and the layer returns 0.6, so the scale is 1.
        self.assertAlmostEqual(
            dense_gradient_error(Shifted([[1.0, 0, 0]], [0, 0, 0]), [[1.0]], [[0.1, 0, 0]]), 0.5, places=6
        )


class NetworkTests(unittest.TestCase):
    def test_two_layer_network_learns_one_batch(self):
        rng = np.random.default_rng(0)
        x = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], dtype=float)
        y = [0, 1, 1, 0]  # XOR, which one dense layer cannot fit
        first = DenseLayer(rng.normal(size=(2, 16)), np.zeros(16))
        relu = ReluLayer()
        second = DenseLayer(rng.normal(size=(16, 2)) * 0.1, np.zeros(2))
        losses = []
        for _ in range(500):
            loss, grad = softmax_cross_entropy(second.forward(relu.forward(first.forward(x))), y)
            losses.append(loss)
            grad, gw2, gb2 = second.backward(grad)
            _, gw1, gb1 = first.backward(relu.backward(grad))
            for layer, gw, gb in [(first, gw1, gb1), (second, gw2, gb2)]:
                layer.weights -= 0.5 * gw
                layer.bias -= 0.5 * gb
        self.assertGreater(losses[0], 0.5)
        self.assertLess(losses[-1], 0.02)
        predictions = second.forward(relu.forward(first.forward(x))).argmax(axis=1)
        self.assertEqual(predictions.tolist(), y)


if __name__ == "__main__":
    unittest.main()
