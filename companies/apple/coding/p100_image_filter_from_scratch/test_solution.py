"""Tests for p100. The reference here uses plain Python loops and its own border rule."""
import math
import random
import unittest

import numpy as np

from solution import (
    BOX_3,
    GAUSSIAN_1D,
    GAUSSIAN_3,
    SHARPEN,
    SOBEL_X,
    SOBEL_Y,
    apply_filter,
    convolve2d,
    filter2d,
    filter2d_large,
    filter2d_loops,
    filter_outer,
    patch_matrix,
    sobel_magnitude,
)

MODES = ("zero", "reflect", "replicate", "valid")
NINE = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
RIGHT = [[0, 0, 0], [0, 0, 1], [0, 0, 0]]  # picks the right-hand neighbour
DOWN = [[0, 0, 0], [0, 0, 0], [0, 1, 0]]   # picks the neighbour below


def source_index(i, n, mode):
    """Map an index that may be outside 0..n-1 to a real index, or None for a zero."""
    if 0 <= i < n:
        return i
    if mode == "zero":
        return None
    if mode == "replicate":
        return 0 if i < 0 else n - 1
    if n == 1:
        return 0
    period = 2 * (n - 1)
    i %= period
    return i if i < n else period - i


def slow_filter(img, ker, mode="zero", stride=1):
    h, w, kh, kw = len(img), len(img[0]), len(ker), len(ker[0])
    ph, pw = (0, 0) if mode == "valid" else (kh // 2, kw // 2)
    out = []
    for top in range(-ph, h + ph - kh + 1, stride):
        row = []
        for left in range(-pw, w + pw - kw + 1, stride):
            total = 0.0
            for a in range(kh):
                for b in range(kw):
                    i = source_index(top + a, h, mode)
                    j = source_index(left + b, w, mode)
                    if i is not None and j is not None:
                        total += img[i][j] * ker[a][b]
            row.append(total)
        out.append(row)
    return out


def grid(rng, h, w):
    return [[rng.randint(-9, 9) for _ in range(w)] for _ in range(h)]


class Kernels(unittest.TestCase):
    def test_source_values(self):
        np.testing.assert_allclose(BOX_3, [[1 / 9] * 3] * 3)
        np.testing.assert_array_equal(GAUSSIAN_3 * 16, [[1, 2, 1], [2, 4, 2], [1, 2, 1]])
        np.testing.assert_array_equal(GAUSSIAN_1D * 4, [1, 2, 1])
        np.testing.assert_array_equal(SOBEL_X, [[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]])
        np.testing.assert_array_equal(SOBEL_Y, [[-1, -2, -1], [0, 0, 0], [1, 2, 1]])
        np.testing.assert_array_equal(SHARPEN, [[0, -1, 0], [-1, 5, -1], [0, -1, 0]])


class Base(unittest.TestCase):
    def test_box_on_three_by_three(self):
        want = [[12 / 9, 21 / 9, 16 / 9], [27 / 9, 5, 33 / 9], [24 / 9, 39 / 9, 28 / 9]]
        np.testing.assert_allclose(filter2d(NINE, BOX_3), want)

    def test_kernel_is_not_flipped(self):
        np.testing.assert_array_equal(filter2d(NINE, RIGHT), [[2, 3, 0], [5, 6, 0], [8, 9, 0]])
        np.testing.assert_array_equal(filter2d(NINE, DOWN), [[4, 5, 6], [7, 8, 9], [0, 0, 0]])

    def test_borders(self):
        line = [[1, 2, 3]]
        left = [[1, 0, 0]]
        np.testing.assert_array_equal(filter2d(line, left), [[0, 1, 2]])
        np.testing.assert_array_equal(filter2d(line, left, padding="replicate"), [[1, 1, 2]])
        np.testing.assert_array_equal(filter2d(line, left, padding="reflect"), [[2, 1, 2]])
        np.testing.assert_array_equal(filter2d(line, left, padding="valid"), [[1]])

    def test_stride_starts_at_the_first_position(self):
        np.testing.assert_array_equal(filter2d(NINE, [[1]], stride=2), [[1, 3], [7, 9]])
        np.testing.assert_array_equal(filter2d(NINE, [[1]], stride=3), [[1]])
        np.testing.assert_array_equal(filter2d(NINE, [[1]], stride=50), [[1]])

    def test_rectangular_shapes(self):
        img = [[0] * 7 for _ in range(5)]
        ker = [[1] * 5]
        self.assertEqual(filter2d(img, ker).shape, (5, 7))
        self.assertEqual(filter2d(img, ker, padding="valid").shape, (5, 3))
        self.assertEqual(filter2d(img, ker, stride=3).shape, (2, 3))

    def test_kernel_larger_than_image(self):
        ker = [[1] * 5 for _ in range(5)]
        np.testing.assert_array_equal(filter2d([[3]], ker), [[3]])
        np.testing.assert_array_equal(filter2d([[3]], ker, padding="replicate"), [[75]])
        np.testing.assert_array_equal(filter2d([[3]], ker, padding="reflect"), [[75]])
        with self.assertRaises(ValueError):
            filter2d([[3]], ker, padding="valid")

    def test_valid_kernel_equal_to_image(self):
        np.testing.assert_array_equal(filter2d(NINE, [[1] * 3] * 3, padding="valid"), [[45]])
        for ker in ([[1] * 5], [[1]] * 5):
            with self.assertRaises(ValueError):
                filter2d(NINE, ker, padding="valid")

    def test_valid_kernel_one_larger_than_image(self):
        even = [[1] * 4 for _ in range(4)]
        for ker in ([[1] * 5], [[1]] * 5):
            for function in (filter2d, filter2d_loops, filter2d_large):
                with self.assertRaises(ValueError):
                    function(even, ker, padding="valid")

    def test_uint8_does_not_wrap_and_input_is_unchanged(self):
        img = np.full((3, 3), 200, dtype=np.uint8)
        before = img.copy()
        out = filter2d(img, [[2]])
        self.assertEqual(out.dtype, np.float64)
        np.testing.assert_array_equal(out, np.full((3, 3), 400.0))
        np.testing.assert_array_equal(img, before)

    def test_uint8_kernel_and_image_do_not_wrap(self):
        img = np.full((1, 1), 200, dtype=np.uint8)
        ker = np.full((1, 1), 2, dtype=np.uint8)
        for function in (filter2d, filter2d_loops, filter2d_large):
            np.testing.assert_allclose(function(img, ker), [[400.0]])
        np.testing.assert_array_equal(patch_matrix(img, (1, 1)) * 2, [[400.0]])

    def test_bad_input(self):
        bad = [
            (NINE, [[1, 1], [1, 1]], {}),
            (NINE, [[1, 1, 1], [1, 1, 1]], {}),
            (NINE, [[1, 1]], {}),
            (NINE, [1, 2, 1], {}),
            (NINE, np.empty((0, 0)), {}),
            (np.empty((0, 3)), [[1]], {}),
            ([1, 2, 3], [[1]], {}),
            ([[float("nan")]], [[1]], {}),
            (NINE, [[float("inf")]], {}),
            ([[1j]], [[1]], {}),
            ([["1"]], [[1]], {}),
            (NINE, [[1]], {"padding": "same"}),
            (NINE, [[1]], {"stride": 0}),
            (NINE, [[1]], {"stride": -1}),
            (NINE, [[1]], {"stride": 1.5}),
            (NINE, [[1]], {"stride": True}),
        ]
        for function in (filter2d, filter2d_loops, convolve2d):
            for img, ker, options in bad:
                with self.subTest(function=function.__name__, ker=ker, options=options):
                    with self.assertRaises(ValueError):
                        function(img, ker, **options)

    def test_random_against_plain_loops(self):
        rng = random.Random(100)
        for _ in range(400):
            h, w = rng.randint(1, 6), rng.randint(1, 6)
            kh, kw = rng.choice((1, 3, 5)), rng.choice((1, 3, 5))
            mode, stride = rng.choice(MODES), rng.randint(1, 3)
            if mode == "valid":
                h, w = max(h, kh), max(w, kw)
            img, ker = grid(rng, h, w), grid(rng, kh, kw)
            want = slow_filter(img, ker, mode, stride)
            with self.subTest(img=img, ker=ker, mode=mode, stride=stride):
                for function in (filter2d, filter2d_loops):
                    got = function(img, ker, padding=mode, stride=stride)
                    self.assertEqual(got.shape, (len(want), len(want[0])))
                    np.testing.assert_allclose(got, want, atol=1e-9)


class Variants(unittest.TestCase):
    def test_convolution_flips_both_axes(self):
        np.testing.assert_array_equal(convolve2d(NINE, RIGHT), [[0, 1, 2], [0, 4, 5], [0, 7, 8]])
        np.testing.assert_array_equal(convolve2d(NINE, DOWN), [[0, 0, 0], [1, 2, 3], [4, 5, 6]])

    def test_convolution_of_an_impulse_returns_the_kernel(self):
        impulse = [[0, 0, 0], [0, 1, 0], [0, 0, 0]]
        np.testing.assert_array_equal(convolve2d(impulse, NINE), NINE)
        np.testing.assert_array_equal(filter2d(impulse, NINE), [[9, 8, 7], [6, 5, 4], [3, 2, 1]])

    def test_each_channel_is_filtered_alone(self):
        rng = random.Random(3)
        planes = [grid(rng, 4, 5) for _ in range(3)]
        img = [[[planes[c][i][j] for c in range(3)] for j in range(5)] for i in range(4)]
        sharpen = [[0, -1, 0], [-1, 5, -1], [0, -1, 0]]
        out = apply_filter(img, sharpen)
        self.assertEqual(out.shape, (4, 5, 3))
        for c in range(3):
            np.testing.assert_allclose(out[..., c], slow_filter(planes[c], sharpen))

    def test_uint8_clips_and_rounds(self):
        img = np.array([[10, 250, 5]], dtype=np.uint8)
        out = apply_filter(img, [[2]])
        self.assertEqual(out.dtype, np.uint8)
        np.testing.assert_array_equal(out, [[20, 255, 10]])
        np.testing.assert_array_equal(apply_filter(img, [[-1]]), [[0, 0, 0]])
        np.testing.assert_array_equal(apply_filter(img, [[0.25]]), [[3, 63, 1]])  # 2.5, 62.5, 1.25

    def test_uint8_box_blur_keeps_a_flat_image(self):
        for value in range(256):
            img = np.full((3, 3), value, dtype=np.uint8)
            out = apply_filter(img, BOX_3, padding="replicate")
            np.testing.assert_array_equal(out, img)

    def test_float_images_keep_negative_values(self):
        np.testing.assert_array_equal(apply_filter([[1.0, 2.0]], [[-1]]), [[-1.0, -2.0]])

    def test_apply_filter_bad_shape(self):
        for img in ([1, 2, 3], np.zeros((2, 2, 0)), np.zeros((2, 2, 2, 2))):
            with self.assertRaises(ValueError):
                apply_filter(img, [[1]])

    def test_sobel_magnitude(self):
        step = [[0, 0, 10, 10]] * 4
        out = sobel_magnitude(step, padding="replicate")
        np.testing.assert_allclose(out, [[0, 40, 40, 0]] * 4)
        corner = [[0, 0, 0], [0, 0, 0], [0, 0, 1]]
        self.assertAlmostEqual(sobel_magnitude(corner)[1, 1], math.sqrt(2))

    def test_two_vectors_match_the_full_kernel(self):
        rng = random.Random(7)
        for _ in range(150):
            h, w = rng.randint(1, 7), rng.randint(1, 7)
            column = [rng.randint(-3, 3) for _ in range(rng.choice((1, 3, 5)))]
            row = [rng.randint(-3, 3) for _ in range(rng.choice((1, 3, 5)))]
            mode = rng.choice(MODES)
            if mode == "valid":
                h, w = max(h, len(column)), max(w, len(row))
            img = grid(rng, h, w)
            full = [[a * b for b in row] for a in column]
            got = filter_outer(img, column, row, padding=mode)
            want = slow_filter(img, full, mode)
            self.assertEqual(got.shape, (len(want), len(want[0])))
            np.testing.assert_allclose(got, want)

    def test_two_vectors_bad_input(self):
        for column, row in (([1, 1], [1]), ([1], [1, 1]), ([[1]], [1]), ([], [1])):
            with self.assertRaises(ValueError):
                filter_outer(NINE, column, row)


class FollowUps(unittest.TestCase):
    def test_patch_rows(self):
        rows = patch_matrix([[1, 2], [3, 4]], (1, 3))
        np.testing.assert_array_equal(rows, [[0, 1, 2], [1, 2, 0], [0, 3, 4], [3, 4, 0]])

    def test_patch_rows_times_kernel(self):
        rng = random.Random(11)
        for mode in MODES:
            for stride in (1, 2, 3):
                img, ker = grid(rng, 6, 5), grid(rng, 3, 5)
                flat = [v for row in ker for v in row]
                got = patch_matrix(img, (3, 5), padding=mode, stride=stride) @ np.array(flat)
                want = [v for row in slow_filter(img, ker, mode, stride) for v in row]
                np.testing.assert_allclose(got, want)

    def test_patch_rows_never_share_memory_with_the_input(self):
        img = np.ones((2, 2))
        rows = patch_matrix(img, (1, 1), padding="valid")
        rows[0, 0] = 99.0
        self.assertEqual(img[0, 0], 1.0)

    def test_patch_rows_bad_input(self):
        for shape in ((2, 3), (3, 2), (0, 1), (-1, 1), (1.0, 1)):
            with self.assertRaises(ValueError):
                patch_matrix(NINE, shape)
        with self.assertRaises(ValueError):
            patch_matrix(NINE, (1, 1), stride=-1)

    def test_large_kernel_version_matches(self):
        rng = random.Random(13)
        for _ in range(150):
            h, w = rng.randint(1, 8), rng.randint(1, 8)
            kh, kw = rng.choice((1, 3, 7)), rng.choice((1, 5, 9))
            mode = rng.choice(MODES)
            if mode == "valid":
                h, w = max(h, kh), max(w, kw)
            img, ker = grid(rng, h, w), grid(rng, kh, kw)
            got = filter2d_large(img, ker, padding=mode)
            want = slow_filter(img, ker, mode)
            self.assertEqual(got.shape, (len(want), len(want[0])))
            np.testing.assert_allclose(got, want, atol=1e-8)


class Adversarial(unittest.TestCase):
    def test_reflection_wider_than_a_short_side(self):
        # The border is 3 cells on a side of length 2, so it reflects back and forth.
        for offset, want in ((0, [[2, 1]]), (5, [[1, 2]])):
            ker = [[1 if i == offset else 0 for i in range(7)]]
            for function in (filter2d, filter2d_loops, filter2d_large):
                got = function([[1, 2]], ker, padding="reflect")
                np.testing.assert_allclose(got, want, atol=1e-12)

    def test_reversed_view_as_input(self):
        img = np.arange(12, dtype=np.float64).reshape(3, 4)
        view = img[::-1, ::-1]
        want = slow_filter(view.tolist(), RIGHT, "replicate", 2)
        for function in (filter2d, filter2d_loops):
            np.testing.assert_allclose(function(view, RIGHT, padding="replicate", stride=2), want)
        np.testing.assert_array_equal(img, np.arange(12).reshape(3, 4))


if __name__ == "__main__":
    unittest.main()
