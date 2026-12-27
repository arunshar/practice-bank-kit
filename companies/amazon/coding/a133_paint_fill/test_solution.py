"""Tests for a133, paint fill."""

import copy
import random
import unittest

from solution import (
    cells_to_paint,
    paint_fill,
    paint_fill_with_corners,
    paint_fill_with_tolerance,
)


def slow_area(image, row, col, tolerance=0, corners=False):
    """Grow the area by sweeping the whole image until a sweep adds nothing."""
    rows, cols = len(image), len(image[0])
    base = image[row][col]
    area = {(row, col)}
    changed = True
    while changed:
        changed = False
        for r in range(rows):
            for c in range(cols):
                if (r, c) in area or abs(image[r][c] - base) > tolerance:
                    continue
                for ar, ac in list(area):
                    dr, dc = abs(ar - r), abs(ac - c)
                    if dr + dc == 1 or (corners and dr == 1 and dc == 1):
                        area.add((r, c))
                        changed = True
                        break
    return area


def recolor(image, area, color):
    """Return a copy of image in which the cells of area have the given color."""
    return [
        [color if (r, c) in area else value for c, value in enumerate(line)]
        for r, line in enumerate(image)
    ]


class ExampleTests(unittest.TestCase):
    def test_example_1_corner_touch_is_not_painted(self):
        image = [[1, 1, 1], [1, 1, 0], [1, 0, 1]]
        self.assertEqual(paint_fill(image, 1, 1, 2), [[2, 2, 2], [2, 2, 0], [2, 0, 1]])

    def test_example_2_same_color(self):
        image = [[0, 0, 0], [0, 1, 1]]
        self.assertEqual(paint_fill(image, 0, 0, 0), [[0, 0, 0], [0, 1, 1]])

    def test_example_3_separate_area_stays(self):
        self.assertEqual(paint_fill([[5, 3, 5]], 0, 0, 7), [[7, 3, 5]])

    def test_example_4_area_touches_new_color(self):
        image = [[4, 9, 9], [4, 4, 9], [9, 4, 9]]
        self.assertEqual(paint_fill(image, 0, 2, 4), [[4, 4, 4], [4, 4, 4], [9, 4, 4]])


class PaintFillTests(unittest.TestCase):
    def test_changes_the_given_grid_and_returns_it(self):
        image = [[1, 1], [0, 1]]
        self.assertIs(paint_fill(image, 0, 0, 3), image)
        self.assertEqual(image, [[3, 3], [0, 3]])

    def test_same_color_returns_the_same_object(self):
        image = [[1]]
        self.assertIs(paint_fill(image, 0, 0, 1), image)

    def test_single_cell(self):
        self.assertEqual(paint_fill([[1]], 0, 0, 2), [[2]])

    def test_single_row_and_single_column(self):
        self.assertEqual(paint_fill([[1, 1, 2, 1]], 0, 1, 9), [[9, 9, 2, 1]])
        self.assertEqual(paint_fill([[1], [1], [2]], 1, 0, 9), [[9], [9], [2]])

    def test_each_direction_from_the_center(self):
        image = [[0, 1, 0], [1, 1, 1], [0, 1, 0]]
        self.assertEqual(paint_fill(image, 1, 1, 5), [[0, 5, 0], [5, 5, 5], [0, 5, 0]])

    def test_edges_do_not_wrap(self):
        image = [[1, 0, 1], [0, 0, 0], [1, 0, 1]]
        self.assertEqual(paint_fill(image, 0, 0, 5), [[5, 0, 1], [0, 0, 0], [1, 0, 1]])

    def test_click_on_last_cell(self):
        self.assertEqual(paint_fill([[0, 1], [1, 1]], 1, 1, 6), [[0, 6], [6, 6]])

    def test_zero_and_negative_colors(self):
        self.assertEqual(paint_fill([[0, 0, -1]], 0, 0, -1), [[-1, -1, -1]])
        self.assertEqual(paint_fill([[-1, -1, 0]], 0, 0, 0), [[0, 0, 0]])

    def test_area_around_a_hole(self):
        image = [[1, 1, 1], [1, 0, 1], [1, 1, 1]]
        self.assertEqual(paint_fill(image, 0, 0, 2), [[2, 2, 2], [2, 0, 2], [2, 2, 2]])

    def test_large_picture_of_one_color(self):
        image = [[1] * 300 for _ in range(300)]
        paint_fill(image, 150, 150, 2)
        self.assertEqual(image, [[2] * 300 for _ in range(300)])

    def test_long_line(self):
        self.assertEqual(paint_fill([[1] * 50_000], 0, 0, 2), [[2] * 50_000])


class CornerTests(unittest.TestCase):
    def test_corner_touch_connects(self):
        image = [[1, 0, 0], [0, 1, 0], [1, 0, 1]]
        self.assertEqual(
            paint_fill_with_corners(image, 0, 0, 2), [[2, 0, 0], [0, 2, 0], [2, 0, 2]]
        )

    def test_same_color_and_same_object(self):
        image = [[1, 0], [0, 1]]
        self.assertIs(paint_fill_with_corners(image, 0, 0, 1), image)
        self.assertEqual(image, [[1, 0], [0, 1]])


class ToleranceTests(unittest.TestCase):
    def test_difference_equal_to_tolerance_matches(self):
        self.assertEqual(
            paint_fill_with_tolerance([[8, 10, 12, 13]], 0, 1, 99, 2), [[99, 99, 99, 13]]
        )
        self.assertEqual(
            paint_fill_with_tolerance([[7, 10, 13]], 0, 1, 99, 2), [[7, 99, 13]]
        )

    def test_match_does_not_drift_along_a_gradient(self):
        self.assertEqual(
            paint_fill_with_tolerance([[1, 2, 3, 4]], 0, 0, 50, 1), [[50, 50, 3, 4]]
        )

    def test_new_color_inside_the_tolerance(self):
        image = [[10, 11, 12], [30, 10, 9]]
        self.assertEqual(
            paint_fill_with_tolerance(image, 0, 0, 11, 2), [[11, 11, 11], [30, 11, 11]]
        )

    def test_new_color_equal_to_clicked_color(self):
        self.assertEqual(
            paint_fill_with_tolerance([[10, 11, 12]], 0, 0, 10, 1), [[10, 10, 12]]
        )

    def test_negative_colors(self):
        # -2 and 2 have the same size but differ by 4.
        self.assertEqual(
            paint_fill_with_tolerance([[-4, -3, -2, 2]], 0, 2, 0, 1), [[-4, 0, 0, 2]]
        )

    def test_returns_the_same_object(self):
        image = [[1, 2]]
        self.assertIs(paint_fill_with_tolerance(image, 0, 0, 5, 0), image)
        self.assertEqual(image, [[5, 2]])

    def test_negative_tolerance(self):
        image = [[1, 1]]
        with self.assertRaises(ValueError):
            paint_fill_with_tolerance(image, 0, 0, 2, -1)
        self.assertEqual(image, [[1, 1]])


class PreviewTests(unittest.TestCase):
    def test_sorted_cells_and_unchanged_image(self):
        image = [[0, 1, 1], [1, 1, 0], [0, 0, 1]]
        before = copy.deepcopy(image)
        self.assertEqual(
            cells_to_paint(image, 1, 0, 3), [(0, 1), (0, 2), (1, 0), (1, 1)]
        )
        self.assertEqual(image, before)

    def test_same_color_gives_empty_list(self):
        self.assertEqual(cells_to_paint([[1, 1]], 0, 0, 1), [])


class BadInputTests(unittest.TestCase):
    CALLS = (
        ("paint_fill", lambda im, r, c: paint_fill(im, r, c, 9)),
        ("corners", lambda im, r, c: paint_fill_with_corners(im, r, c, 9)),
        ("tolerance", lambda im, r, c: paint_fill_with_tolerance(im, r, c, 9, 0)),
        ("preview", lambda im, r, c: cells_to_paint(im, r, c, 9)),
    )

    def test_click_outside(self):
        for name, call in self.CALLS:
            for row, col in ((-1, 0), (0, -1), (2, 0), (0, 3)):
                with self.subTest(name=name, row=row, col=col):
                    image = [[1, 1, 1], [1, 1, 1]]
                    with self.assertRaises(ValueError):
                        call(image, row, col)
                    self.assertEqual(image, [[1, 1, 1], [1, 1, 1]])

    def test_bad_shapes(self):
        for name, call in self.CALLS:
            for image in ([], [[]], [[], [1]], [[1, 1], [1]], [[1], [1, 1]]):
                with self.subTest(name=name, image=image):
                    before = copy.deepcopy(image)
                    with self.assertRaises(ValueError):
                        call(image, 0, 0)
                    self.assertEqual(image, before)


class RandomTests(unittest.TestCase):
    def test_against_slow_sweeps(self):
        rng = random.Random(133)
        for _ in range(1500):
            rows, cols = rng.randint(1, 6), rng.randint(1, 6)
            colors = rng.randint(1, 4)
            image = [[rng.randrange(colors) for _ in range(cols)] for _ in range(rows)]
            row, col = rng.randrange(rows), rng.randrange(cols)
            new = rng.randrange(colors + 1)
            tolerance = rng.randint(0, 2)
            side = slow_area(image, row, col)
            corner = slow_area(image, row, col, corners=True)
            near = slow_area(image, row, col, tolerance=tolerance)
            with self.subTest(image=image, row=row, col=col, new=new, tol=tolerance):
                preview = sorted(side) if image[row][col] != new else []
                self.assertEqual(cells_to_paint(image, row, col, new), preview)
                self.assertEqual(
                    paint_fill(copy.deepcopy(image), row, col, new),
                    recolor(image, side, new),
                )
                self.assertEqual(
                    paint_fill_with_corners(copy.deepcopy(image), row, col, new),
                    recolor(image, corner, new),
                )
                self.assertEqual(
                    paint_fill_with_tolerance(
                        copy.deepcopy(image), row, col, new, tolerance
                    ),
                    recolor(image, near, new),
                )

    def test_negative_colors_against_slow_sweeps(self):
        rng = random.Random(331)
        for _ in range(800):
            rows, cols = rng.randint(1, 9), rng.randint(1, 9)
            image = [[rng.randint(-3, 2) for _ in range(cols)] for _ in range(rows)]
            row, col = rng.randrange(rows), rng.randrange(cols)
            new, tolerance = rng.randint(-3, 2), rng.randint(0, 3)
            near = slow_area(image, row, col, tolerance=tolerance)
            with self.subTest(image=image, row=row, col=col, new=new, tol=tolerance):
                self.assertEqual(
                    paint_fill_with_tolerance(
                        copy.deepcopy(image), row, col, new, tolerance
                    ),
                    recolor(image, near, new),
                )
                self.assertEqual(
                    paint_fill(copy.deepcopy(image), row, col, new),
                    recolor(image, slow_area(image, row, col), new),
                )


if __name__ == "__main__":
    unittest.main()
