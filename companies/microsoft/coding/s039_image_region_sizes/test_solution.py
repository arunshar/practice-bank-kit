"""Tests for s039: sizes of connected foreground regions in a binary image."""
import copy
import random
import unittest

from solution import (
    SMALL_IMAGE_PIXELS,
    get_region_sizes,
    get_region_sizes_from_rows,
    get_region_sizes_small,
    get_region_sizes_with_corners,
)


def rows_version(image):
    """Feed the rows through a one-pass iterator."""
    return get_region_sizes_from_rows(iter(image))


SIDE_VERSIONS = (get_region_sizes, get_region_sizes_small, rows_version)
ALL_VERSIONS = SIDE_VERSIONS + (get_region_sizes_with_corners,)


def img(*rows):
    return [[int(ch) for ch in row] for row in rows]


def brute(image, corners=False):
    """Give each pixel its reading index, then spread the smallest index.

    At the end, each region holds the index of its first pixel.
    """
    cols = len(image[0]) if image else 0
    label = {
        (r, c): r * cols + c
        for r, row in enumerate(image)
        for c, v in enumerate(row)
        if v == 1
    }
    changed = True
    while changed:
        changed = False
        for (r, c) in label:
            for (r2, c2) in label:
                dr, dc = abs(r - r2), abs(c - c2)
                near = dr + dc == 1 or (corners and max(dr, dc) == 1)
                if near and label[r2, c2] < label[r, c]:
                    label[r, c] = label[r2, c2]
                    changed = True
    values = list(label.values())
    return [values.count(first) for first in sorted(set(values))]


class Examples(unittest.TestCase):
    CASES = (
        (img("001", "101", "101", "110"), [3, 4]),
        (img("101", "111"), [5]),
        (img("10", "01"), [1, 1]),
        (img("111", "111"), [6]),
        (img("00", "00"), []),
        ([], []),
    )

    def test_examples(self):
        for image, expected in self.CASES:
            for version in SIDE_VERSIONS:
                with self.subTest(image=image, version=version.__name__):
                    self.assertEqual(version(image), expected)

    def test_corner_example(self):
        self.assertEqual(get_region_sizes_with_corners(img("10", "01")), [2])
        self.assertEqual(get_region_sizes_with_corners(img("01", "10")), [2])


class EdgeCases(unittest.TestCase):
    def check(self, image, expected):
        for version in SIDE_VERSIONS:
            with self.subTest(version=version.__name__):
                self.assertEqual(version(image), expected)

    def test_single_pixels_and_empty_rows(self):
        self.check(img("1"), [1])
        self.check(img("0"), [])
        self.check([[], []], [])

    def test_one_row_and_one_column(self):
        self.check(img("1101110"), [2, 3])
        self.check(img("1", "1", "0", "1"), [2, 1])

    def test_order_is_not_by_size_or_column(self):
        self.check(img("00010", "11010", "11000", "00001"), [2, 4, 1])

    def test_equal_sizes_repeat(self):
        self.check(img("101", "000", "101"), [1, 1, 1, 1])

    def test_opposite_edges_do_not_connect(self):
        self.check(img("101"), [1, 1])
        self.check(img("1", "0", "1"), [1, 1])
        self.check(img("010", "101", "010"), [1, 1, 1, 1])

    def test_ring_with_center(self):
        self.check(img("11111", "10001", "10101", "10001", "11111"), [16, 1])

    def test_late_joins_keep_the_first_position(self):
        # The right arm joins in row 2 and the left arm joins in row 4.
        self.check(img("10101", "00101", "10111", "10100", "11100"), [1, 13])

    def test_spiral_and_comb(self):
        spiral = img("1111111", "0000001", "1111101", "1000101",
                     "1011101", "1000001", "1111111")
        self.check(spiral, [sum(map(sum, spiral))])
        # Five teeth start as separate groups, and only the last row joins them.
        self.check(img("101010101", "101010101", "111111111"), [19])
        # The later tooth joins an earlier region, and a single pixel sits between.
        self.check(img("1000001", "1001001", "1000001", "1111111"), [13, 1])

    def test_same_row_object_repeated(self):
        row = [1, 0, 1]
        self.check([row] * 4, [4, 4])

    def test_input_is_not_changed(self):
        image = img("110", "011")
        before = copy.deepcopy(image)
        for version in ALL_VERSIONS:
            version(image)
            self.assertEqual(image, before)

    def test_tuples_are_accepted(self):
        self.check(((1, 0), (1, 1)), [3])


class BadInput(unittest.TestCase):
    def test_bad_images(self):
        bad = (
            [[1, 0], [1]],
            [[1], [1, 0]],
            [[], [1]],
            [[0, 2]],
            [[-1, 0]],
            [[0, 0], [0, True]],
            [[1.0]],
            [["1"]],
            ["10"],
            [[None]],
        )
        for image in bad:
            for version in ALL_VERSIONS:
                with self.subTest(image=image, version=version.__name__):
                    with self.assertRaises(ValueError):
                        version(image)

    def test_small_version_limit(self):
        self.assertEqual(SMALL_IMAGE_PIXELS, 400)
        self.assertEqual(get_region_sizes_small([[1] * 20 for _ in range(20)]), [400])
        self.assertEqual(get_region_sizes_small([[1] * 400]), [400])
        with self.assertRaises(ValueError):
            get_region_sizes_small([[0] * 401])


class LargeImages(unittest.TestCase):
    LARGE_VERSIONS = (get_region_sizes, rows_version, get_region_sizes_with_corners)

    def test_all_foreground(self):
        image = [[1] * 300 for _ in range(300)]
        for version in self.LARGE_VERSIONS:
            self.assertEqual(version(image), [90000])

    def test_long_winding_path(self):
        # Full rows are linked at alternating ends, so the region is one path.
        side = 201
        image = [[1] * side for _ in range(side)]
        for r in range(1, side, 2):
            image[r] = [0] * side
            image[r][side - 1 if r % 4 == 1 else 0] = 1
        expected = [101 * side + 100]
        for version in self.LARGE_VERSIONS:
            self.assertEqual(version(image), expected)


class RandomImages(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(39)
        for _ in range(1500):
            rows, cols = rng.randint(1, 6), rng.randint(1, 6)
            density = rng.choice((0.3, 0.5, 0.65, 0.8))
            image = [
                [int(rng.random() < density) for _ in range(cols)]
                for _ in range(rows)
            ]
            expected = brute(image)
            for version in SIDE_VERSIONS:
                self.assertEqual(version(image), expected, image)
            self.assertEqual(
                get_region_sizes_with_corners(image), brute(image, True), image
            )

    def test_versions_agree_on_larger_images(self):
        rng = random.Random(1039)
        for _ in range(20):
            image = [[int(rng.random() < 0.6) for _ in range(50)] for _ in range(40)]
            sizes = get_region_sizes(image)
            self.assertEqual(rows_version(image), sizes)
            self.assertEqual(sum(sizes), sum(map(sum, image)))


if __name__ == "__main__":
    unittest.main()
