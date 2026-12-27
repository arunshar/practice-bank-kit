"""Tests for w064. They import only from the module `solution`."""

import random
import time
import unittest

import numpy as np

from solution import (
    conv2d_backward,
    conv2d_cost,
    conv2d_forward,
    conv2d_forward_fast,
    conv_output_shape,
)

FORWARDS = (conv2d_forward, conv2d_forward_fast)


def arr(values):
    return np.array(values, dtype=float)


def one(grid):
    """Wrap one 2D grid as a (1, 1, H, W) array."""
    return arr([[grid]])


def brute(x, w, b, stride, pad):
    """Plain Python sums. Positions come from walking each axis, without the size formula."""
    height, width = len(x[0][0]), len(x[0][0][0])
    filter_h, filter_w = len(w[0][0]), len(w[0][0][0])

    def starts(size, length):
        found, start = [], -pad
        while start + length <= size + pad:
            found.append(start)
            start += stride
        return found

    def cell(plane, i, j):
        return plane[i][j] if 0 <= i < height and 0 <= j < width else 0

    return [[[[b[f] + sum(cell(image[c], top + i, left + j) * w[f][c][i][j]
                          for c in range(len(image))
                          for i in range(filter_h)
                          for j in range(filter_w))
               for left in starts(width, filter_w)]
              for top in starts(height, filter_h)]
             for f in range(len(w))]
            for image in x]


def random_case(rng):
    n, c, f = rng.randint(1, 3), rng.randint(1, 3), rng.randint(1, 3)
    filter_h, filter_w = rng.randint(1, 3), rng.randint(1, 3)
    stride, pad = rng.randint(1, 3), rng.randint(0, 3)
    height = rng.randint(max(1, filter_h - 2 * pad), 6)
    width = rng.randint(max(1, filter_w - 2 * pad), 6)

    def values(*shape):
        flat = [rng.randint(-4, 4) for _ in range(int(np.prod(shape)))]
        return arr(flat).reshape(shape)

    return (values(n, c, height, width), values(f, c, filter_h, filter_w), values(f), stride, pad)


class ShapeTests(unittest.TestCase):
    def test_formula(self):
        self.assertEqual(conv_output_shape(7, 7, 3, 3, 2, 1), (4, 4))
        self.assertEqual(conv_output_shape(8, 8, 3, 3, 2), (3, 3))
        self.assertEqual(conv_output_shape(10, 6, 3, 1), (8, 6))
        self.assertEqual(conv_output_shape(224, 224, 7, 7, 2, 3), (112, 112))

    def test_exact_fit_is_one_position(self):
        self.assertEqual(conv_output_shape(3, 3, 3, 3, 5), (1, 1))
        self.assertEqual(conv_output_shape(1, 1, 3, 3, 1, 1), (1, 1))

    def test_filter_one_too_large(self):
        for args in ((2, 3, 3, 3), (3, 2, 3, 3), (2, 2, 3, 3, 5), (1, 1, 4, 4, 1, 1)):
            with self.assertRaises(ValueError):
                conv_output_shape(*args)

    def test_bad_settings(self):
        for stride, pad in ((0, 0), (-1, 0), (1, -1), (1.0, 0), (1, 1.0), (True, 0), (1, False)):
            with self.assertRaises(ValueError):
                conv_output_shape(5, 5, 3, 3, stride, pad)
        with self.assertRaises(ValueError):
            conv_output_shape(0, 5, 1, 1, 1, 1)


class ForwardTests(unittest.TestCase):
    def check(self, x, w, b, stride, pad, want):
        for forward in FORWARDS:
            got = forward(x, w, b, stride, pad)
            self.assertEqual(got.dtype, np.float64)
            np.testing.assert_array_equal(got, arr(want))

    def test_example_1_ones(self):
        self.check(np.ones((1, 1, 3, 3)), np.ones((1, 1, 2, 2)), [0], 1, 0, [[[[4, 4], [4, 4]]]])

    def test_example_2_no_flip(self):
        self.check(one([[1, 2, 3], [4, 5, 6], [7, 8, 9]]), one([[1, 2], [3, 4]]), [0], 1, 0,
                   [[[[37, 47], [67, 77]]]])

    def test_example_3_padding_stride_bias(self):
        self.check(one([[1, 2], [3, 4]]), np.ones((1, 1, 3, 3)), [0.5], 2, 1, [[[[10.5]]]])

    def test_example_4_channels_and_filters(self):
        x = arr([[[[1, 2], [3, 4]], [[10, 20], [30, 40]]]])
        w = arr([[[[1]], [[0]]], [[[-1]], [[1]]]])
        self.check(x, w, [0, 100], 1, 0, [[[[1, 2], [3, 4]], [[109, 118], [127, 136]]]])

    def test_rectangular_filter_and_image(self):
        self.check(one([[1, 2, 3, 4], [5, 6, 7, 8]]), one([[1, 10]]), [0], 1, 0,
                   [[[[21, 32, 43], [65, 76, 87]]]])

    def test_uneven_stride_drops_the_last_cells(self):
        x = one([[1, 2, 99], [3, 4, 99], [99, 99, 99]])
        self.check(x, np.ones((1, 1, 2, 2)), [0], 2, 0, [[[[10]]]])

    def test_wide_padding_gives_bias_only_cells(self):
        want = np.full((1, 1, 5, 5), 7.0)
        want[0, 0, 2, 2] = 10.0
        self.check(one([[3]]), one([[1]]), [7], 1, 2, want)

    def test_empty_batch(self):
        for forward in FORWARDS:
            out = forward(np.zeros((0, 2, 4, 4)), np.ones((3, 2, 3, 3)), np.zeros(3))
            self.assertEqual(out.shape, (0, 3, 2, 2))

    def test_small_integer_input_does_not_overflow(self):
        x = np.full((1, 1, 2, 2), 100, dtype=np.int8)
        for forward in FORWARDS:
            out = forward(x, x, np.zeros(1, dtype=np.int8))
            self.assertEqual(out[0, 0, 0, 0], 40000.0)

    def test_inputs_are_not_changed(self):
        x, w, b, _, _ = random_case(random.Random(3))
        copies = (x.copy(), w.copy(), b.copy())
        for forward in FORWARDS:
            forward(x, w, b, 1, 2)
        for before, after in zip(copies, (x, w, b)):
            np.testing.assert_array_equal(before, after)

    def test_invalid_arrays(self):
        x, w, b = np.ones((1, 2, 3, 3)), np.ones((2, 2, 2, 2)), np.zeros(2)
        bad = (
            (x[0], w, b), (x, w[0], b),
            (x, np.ones((2, 1, 2, 2)), b), (np.ones((1, 1, 3, 3)), w, b),
            (x, w, np.zeros(1)), (x, w, np.zeros((2, 1))), (x, w, 0.0),
            (np.ones((1, 0, 3, 3)), np.ones((2, 0, 2, 2)), b),
            (x, np.ones((0, 2, 2, 2)), np.zeros(0)),
            (x, np.ones((2, 2, 0, 2)), b),
            (x * 1j, w, b), (x, w * 1j, b), (x, w, b * 1j),
        )
        for forward in FORWARDS:
            for args in bad:
                with self.assertRaises(ValueError):
                    forward(*args)
            for stride, pad in ((0, 0), (1, -1)):
                with self.assertRaises(ValueError):
                    forward(x, w, b, stride, pad)

    def test_small_numpy_integer_settings(self):
        # np.int8 can hold the stride 100, but not the start index 200 of the third position.
        x = np.arange(90000).reshape(1, 1, 300, 300)
        want = [[[[r * 30000 + c * 100 for c in range(3)] for r in range(3)]]]
        for forward in FORWARDS:
            np.testing.assert_array_equal(forward(x, np.ones((1, 1, 1, 1)), [0], np.int8(100)), want)
        for pad in (np.int8(1), np.uint8(1)):
            for forward in FORWARDS:
                out = forward(x, np.ones((1, 1, 1, 1)), [0], np.uint8(1), pad)
                self.assertEqual(out.shape, (1, 1, 302, 302))
                self.assertEqual(out[0, 0, 300, 300], 89999.0)
        self.assertEqual(conv_output_shape(np.int8(127), np.int8(127), 1, 1, 1, np.int8(127)), (381, 381))

    def test_text_and_objects_are_rejected(self):
        good, b = np.ones((1, 1, 1, 1)), np.zeros(1)
        for bad in (np.array([[[["1"]]]]), np.array([[[["\u0661"]]]]), np.array([[[[None]]]])):
            for forward in FORWARDS:
                for args in ((bad, good, b), (good, bad, b), (good, good, bad.reshape(1))):
                    with self.assertRaises(ValueError):
                        forward(*args)

    def test_negative_weights_and_boolean_input(self):
        x = np.array([[[[True, False], [True, True]]]])
        for forward in FORWARDS:
            np.testing.assert_array_equal(forward(x, -np.ones((1, 1, 2, 2)), [-1]), [[[[-4]]]])

    def test_random_against_brute_force(self):
        rng = random.Random(64)
        for _ in range(250):
            x, w, b, stride, pad = random_case(rng)
            want = arr(brute(x.tolist(), w.tolist(), b.tolist(), stride, pad))
            self.assertEqual(conv_output_shape(*x.shape[2:], *w.shape[2:], stride, pad), want.shape[2:])
            for forward in FORWARDS:
                np.testing.assert_array_equal(forward(x, w, b, stride, pad), want)


class SpeedTest(unittest.TestCase):
    def test_variant_1_large_image(self):
        x, w, b = np.ones((1, 1, 900, 900)), np.ones((1, 1, 3, 3)), np.zeros(1)
        start = time.perf_counter()
        out = conv2d_forward_fast(x, w, b)
        self.assertLess(time.perf_counter() - start, 0.8)
        self.assertEqual(out.shape, (1, 1, 898, 898))
        self.assertTrue((out == 9).all())


class CostTests(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(conv2d_cost((1, 3, 224, 224), (64, 3, 7, 7), 2, 3), (9472, 118013952))
        self.assertEqual(conv2d_cost((5, 2, 4, 6), (3, 2, 3, 1)), (21, 5 * 2 * 6 * 18))
        self.assertEqual(conv2d_cost((0, 1, 3, 3), (1, 1, 3, 3)), (10, 0))

    def test_invalid(self):
        for shape, filters in (((1, 2, 3, 3), (1, 1, 3, 3)), ((1, 1, 2, 2), (1, 1, 3, 3)),
                               ((-1, 1, 3, 3), (1, 1, 3, 3)), ((1, 1, 3), (1, 1, 3, 3)),
                               ((1, 1, 3, 3), (0, 1, 3, 3)), ((1.0, 1, 3, 3), (1, 1, 3, 3))):
            with self.assertRaises(ValueError):
                conv2d_cost(shape, filters)


class BackwardTests(unittest.TestCase):
    def test_overlap_adds_up(self):
        x, w = one([[1, 2, 3]]), one([[5, 7]])
        grad_x, grad_w, grad_b = conv2d_backward(one([[10, 100]]), x, w)
        np.testing.assert_array_equal(grad_x, one([[50, 570, 700]]))
        np.testing.assert_array_equal(grad_w, one([[210, 320]]))
        np.testing.assert_array_equal(grad_b, arr([110]))

    def test_random_against_finite_change(self):
        # The loss is linear in each of x, w and b alone, so a step of 1 gives the exact derivative.
        rng = random.Random(7)
        for _ in range(12):
            x, w, b, stride, pad = random_case(rng)

            def output():
                return arr(brute(x.tolist(), w.tolist(), b.tolist(), stride, pad))

            shape = output().shape
            seed = arr([rng.randint(-3, 3) for _ in range(int(np.prod(shape)))]).reshape(shape)
            base = (output() * seed).sum()
            grads = conv2d_backward(seed, x, w, stride, pad)
            for array, grad in zip((x, w, b), grads):
                self.assertEqual(grad.shape, array.shape)
                for index in np.ndindex(array.shape):
                    array[index] += 1
                    self.assertEqual(grad[index], (output() * seed).sum() - base)
                    array[index] -= 1

    def test_empty_batch_and_small_numpy_pad(self):
        grad_x, grad_w, grad_b = conv2d_backward(np.zeros((0, 2, 2, 2)), np.zeros((0, 1, 3, 3)),
                                                 np.ones((2, 1, 2, 2)))
        self.assertEqual(grad_x.shape, (0, 1, 3, 3))
        np.testing.assert_array_equal(grad_w, np.zeros((2, 1, 2, 2)))
        np.testing.assert_array_equal(grad_b, np.zeros(2))
        # A pad of np.int8(1) cannot be added to a width of 300 without widening it first.
        grad_x, _, _ = conv2d_backward(np.ones((1, 1, 302, 302)), np.ones((1, 1, 300, 300)),
                                       np.ones((1, 1, 1, 1)), np.uint8(1), np.int8(1))
        np.testing.assert_array_equal(grad_x, np.ones((1, 1, 300, 300)))

    def test_wrong_gradient_shape(self):
        with self.assertRaises(ValueError):
            conv2d_backward(np.ones((1, 1, 3, 3)), np.ones((1, 1, 3, 3)), np.ones((1, 1, 2, 2)))


if __name__ == "__main__":
    unittest.main()
