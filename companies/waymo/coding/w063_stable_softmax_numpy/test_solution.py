"""Tests for w063. They import only from the module `solution`."""

import itertools
import math
import random
import unittest
import warnings
from decimal import Decimal, localcontext

import numpy as np

from solution import cross_entropy, log_softmax, softmax, softmax_backward

BIG = 1.7e308


def slow_row(row):
    """Return (weights, log weights) of one list, using 60-digit decimals."""
    with localcontext() as ctx:
        ctx.prec = 60
        values = [Decimal(float(v)) for v in row]
        exps = [v.exp() for v in values]
        total = sum(exps)
        return ([float(e / total) for e in exps],
                [float(v - total.ln()) for v in values])


def slow(x, axis):
    """Apply slow_row to every slice, one slice at a time."""
    a = np.array(x, dtype=float)
    p, lp = np.empty_like(a), np.empty_like(a)
    k = axis % a.ndim
    for rest in itertools.product(*map(range, a.shape[:k] + a.shape[k + 1:])):
        index = rest[:k] + (slice(None),) + rest[k:]
        p[index], lp[index] = slow_row(a[index])
    return p, lp


def random_nested(rng, shape, scale):
    if not shape:
        return rng.uniform(-scale, scale)
    return [random_nested(rng, shape[1:], scale) for _ in range(shape[0])]


def differences(function, point, step=1e-5):
    """Central finite differences of a scalar function of a 2-d nested list."""
    base = np.array(point, dtype=float)
    out = np.empty_like(base)
    for index in np.ndindex(base.shape):
        up, down = base.copy(), base.copy()
        up[index] += step
        down[index] -= step
        out[index] = (function(up.tolist()) - function(down.tolist())) / (2 * step)
    return out


class Base(unittest.TestCase):
    def setUp(self):
        # Any NumPy warning (overflow, divide by zero, invalid) fails the test.
        catcher = warnings.catch_warnings()
        catcher.__enter__()
        self.addCleanup(catcher.__exit__, None, None, None)
        warnings.simplefilter("error")
        state = np.seterr(all="warn")
        self.addCleanup(np.seterr, **state)

    def close(self, got, want, tol=1e-6):
        got, want = np.asarray(got), np.asarray(want, dtype=float)
        self.assertEqual(got.shape, want.shape)
        np.testing.assert_allclose(got, want, rtol=0, atol=tol)


class SoftmaxTests(Base):
    def test_examples(self):
        self.close(softmax([0, 0]), [0.5, 0.5])
        self.close(softmax([1000, 1000]), [0.5, 0.5])
        self.close(softmax([1, 2, 3]), [0.090031, 0.244728, 0.665241])
        self.close(softmax([-1000, -1001]), [0.731059, 0.268941])
        self.close(softmax([[1, 2], [3, 3]], axis=0),
                   [[0.119203, 0.268941], [0.880797, 0.731059]])

    def test_default_axis_is_last(self):
        self.close(softmax([[0, 0], [0, math.log(3)]]), [[0.5, 0.5], [0.25, 0.75]])

    def test_each_slice_uses_its_own_maximum(self):
        self.close(softmax([[1000, 1000], [-1000, -1000]]), [[0.5, 0.5], [0.5, 0.5]])

    def test_extremes(self):
        self.close(softmax([BIG, -BIG]), [1, 0])
        self.close(softmax([BIG, BIG]), [0.5, 0.5])
        self.close(softmax([-BIG, -BIG]), [0.5, 0.5])
        self.close(softmax([0, -800]), [1, 0])
        self.close(softmax([7]), [1])

    def test_small_integer_types_do_not_wrap(self):
        self.close(softmax(np.array([0, 200], dtype=np.uint8)), [0, 1])
        self.close(softmax(np.array([100, -100], dtype=np.int8)), [1, 0])

    def test_float16_input_gives_float64(self):
        out = softmax(np.array([1, 2], dtype=np.float16))
        self.assertEqual(out.dtype, np.float64)
        self.close(out, [0.268941, 0.731059])

    def test_input_is_not_changed(self):
        x = np.array([[1.0, 5.0], [2.0, 3.0]])
        before = x.copy()
        softmax(x), log_softmax(x), softmax_backward(x, x), cross_entropy(x, [0, 1])
        np.testing.assert_array_equal(x, before)

    def test_empty_other_axis_is_valid(self):
        self.assertEqual(softmax(np.zeros((0, 3))).shape, (0, 3))
        self.assertEqual(log_softmax(np.zeros((3, 0)), axis=0).shape, (3, 0))

    def test_bad_input(self):
        bad = [3.0, [], np.zeros((2, 0)), [1.0, math.nan], [math.inf, 0],
               [-math.inf, 0], [True, False], ["1", "2"], [1j, 0]]
        for function in (softmax, log_softmax):
            for x in bad:
                with self.subTest(x=x), self.assertRaises(ValueError):
                    function(x)
            for axis in (2, -3, 1.0, True, None):
                with self.subTest(axis=axis), self.assertRaises(ValueError):
                    function([[1, 2], [3, 4]], axis=axis)

    def test_random_against_decimal(self):
        rng = random.Random(63)
        for trial in range(120):
            shape = [rng.randint(1, 4) for _ in range(rng.randint(1, 3))]
            x = random_nested(rng, shape, rng.choice([1, 30, 2000]))
            axis = rng.randrange(-len(shape), len(shape))
            with self.subTest(trial=trial):
                p, lp = slow(x, axis)
                got = softmax(x, axis=axis)
                self.close(got, p, 1e-12)
                self.close(got.sum(axis=axis), np.ones(got.sum(axis=axis).shape), 1e-12)
                self.close(log_softmax(x, axis=axis), lp, 1e-9)


class VariantTests(Base):
    def test_log_softmax_example(self):
        self.close(log_softmax([0, 1000]), [-1000, 0])

    def test_log_softmax_wider_than_floats(self):
        self.assertEqual(log_softmax([BIG, -BIG]).tolist(), [0.0, -math.inf])

    def test_cross_entropy_example(self):
        loss, grad = cross_entropy([[0, 0]], [0])
        self.assertAlmostEqual(loss, math.log(2))
        self.close(grad, [[-0.5, 0.5]])

    def test_cross_entropy_confident_and_wrong(self):
        loss, grad = cross_entropy([[0, 1000]], [0])
        self.assertAlmostEqual(loss, 1000.0)
        self.close(grad, [[-1, 1]])

    def test_cross_entropy_huge_losses_do_not_overflow(self):
        loss, _ = cross_entropy([[0, 1e308], [0, 1e308]], [0, 0])
        self.assertEqual(loss, 1e308)

    def test_cross_entropy_bad_input(self):
        for logits, labels in [([[1, 2]], [-1]), ([[1, 2]], [2]), ([[1, 2]], [0.0]),
                               ([[1, 2]], [True]), ([[1, 2]], [0, 1]), ([1, 2], [0]),
                               (np.zeros((0, 2)), np.zeros(0, int)),
                               (np.zeros((2, 0)), [0, 0])]:
            with self.subTest(logits=logits, labels=labels), self.assertRaises(ValueError):
                cross_entropy(logits, labels)

    def test_cross_entropy_against_decimal_and_differences(self):
        rng = random.Random(6)
        for _ in range(30):
            n, c = rng.randint(1, 4), rng.randint(1, 4)
            z = random_nested(rng, [n, c], 3)
            y = [rng.randrange(c) for _ in range(n)]

            def value(point, y=y, n=n):
                return -sum(slow_row(point[i])[1][y[i]] for i in range(n)) / n

            loss, grad = cross_entropy(z, y)
            self.assertAlmostEqual(loss, value(z))
            self.close(grad, differences(value, z), 1e-5)

    def test_backward_example(self):
        self.close(softmax_backward([0, 0], [1, 0]), [0.25, -0.25])

    def test_backward_against_differences(self):
        rng = random.Random(7)
        for _ in range(30):
            shape = [rng.randint(1, 3), rng.randint(1, 3)]
            x, g = random_nested(rng, shape, 3), random_nested(rng, shape, 2)
            axis = rng.choice([0, 1, -1, -2])

            def value(point, g=g, axis=axis):
                return float((slow(point, axis)[0] * np.array(g)).sum())

            self.close(softmax_backward(x, g, axis=axis), differences(value, x), 1e-5)

    def test_backward_bad_upstream(self):
        for upstream in ([1.0], [[1.0, 2.0]], [1.0, math.nan]):
            with self.subTest(upstream=upstream), self.assertRaises(ValueError):
                softmax_backward([1.0, 2.0], upstream)


class AdversarialTests(Base):
    def test_backward_huge_upstream_with_a_zero_weight(self):
        got = softmax_backward([0, -1e9], [-BIG, BIG])
        self.assertEqual(got.tolist(), [0.0, 0.0])

    def test_backward_huge_upstream_with_equal_weights(self):
        got = softmax_backward([0, 0], [BIG, -BIG])
        np.testing.assert_allclose(got, [BIG / 2, -BIG / 2], rtol=1e-12)

    def test_zero_length_chosen_axis_with_other_entries(self):
        with self.assertRaises(ValueError):
            softmax(np.zeros((0, 3)), axis=0)


if __name__ == "__main__":
    unittest.main()
