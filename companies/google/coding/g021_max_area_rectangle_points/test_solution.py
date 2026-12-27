"""Tests for g021. Run: practicebank test g021 --target solution"""

import itertools
import random
import unittest

from solution import (
    count_rectangles,
    max_area_axis_aligned,
    max_area_rectangle,
    max_area_rectangle_corners,
    max_area_rectangle_cubic,
    max_area_rectangle_twice,
    min_area_rectangle,
)


def _is_rect(a, b, c, d):
    """Return twice the area if a, b, c, d (in this cyclic order) is a rectangle."""
    def sub(u, v):
        return (u[0] - v[0], u[1] - v[1])
    ab, bc, cd, da = sub(b, a), sub(c, b), sub(d, c), sub(a, d)
    if ab == (0, 0) or bc == (0, 0):
        return 0
    if (ab[0] + cd[0], ab[1] + cd[1]) != (0, 0):
        return 0
    if (bc[0] + da[0], bc[1] + da[1]) != (0, 0):
        return 0
    if ab[0] * bc[0] + ab[1] * bc[1] != 0:
        return 0
    return 2 * abs(ab[0] * bc[1] - ab[1] * bc[0])


def brute(points):
    """Return (max twice-area, min positive twice-area or None, count)."""
    pts = sorted(set(map(tuple, points)))
    best, low, cnt = 0, None, 0
    for quad in itertools.combinations(pts, 4):
        a = quad[0]
        found = 0
        for b, c, d in itertools.permutations(quad[1:]):
            found = _is_rect(a, b, c, d)
            if found:
                break
        if found:
            cnt += 1
            best = max(best, found)
            low = found if low is None else min(low, found)
    return best, low, cnt


class TestExamples(unittest.TestCase):
    def test_rotated_square_45_degrees(self):
        pts = [(1, 2), (2, 1), (1, 0), (0, 1)]
        self.assertEqual(max_area_rectangle(pts), 2.0)
        self.assertEqual(min_area_rectangle(pts), 2.0)

    def test_unit_square_with_extra_points(self):
        pts = [(0, 1), (2, 1), (1, 1), (1, 0), (2, 0)]
        self.assertEqual(max_area_rectangle(pts), 1.0)

    def test_no_rectangle(self):
        pts = [(0, 3), (1, 2), (3, 1), (1, 3), (2, 1)]
        self.assertEqual(max_area_rectangle(pts), 0.0)
        self.assertIsNone(max_area_rectangle_corners(pts))

    def test_max_differs_from_min(self):
        # Axis square of area 4 plus a rotated rectangle of area 8 sharing the region.
        pts = [(0, 0), (2, 0), (2, 2), (0, 2), (1, -1), (3, 1), (-1, 1), (1, 3)]
        self.assertEqual(max_area_rectangle(pts), 8.0)
        self.assertEqual(min_area_rectangle(pts), 4.0)

    def test_rotated_non_square(self):
        # Sides (2,1) and (-1,2): area 5.
        pts = [(0, 0), (2, 1), (1, 3), (-1, 2)]
        self.assertEqual(max_area_rectangle(pts), 5.0)


class TestEdges(unittest.TestCase):
    def test_empty_and_small(self):
        for pts in ([], [(0, 0)], [(0, 0), (1, 1)], [(0, 0), (1, 0), (0, 1)]):
            self.assertEqual(max_area_rectangle(pts), 0.0)
            self.assertEqual(min_area_rectangle(pts), 0.0)
            self.assertEqual(count_rectangles(pts), 0)
            self.assertEqual(max_area_axis_aligned(pts), 0)

    def test_duplicates_ignored(self):
        pts = [(0, 0), (0, 0), (1, 0), (1, 1), (0, 1), (1, 1)]
        self.assertEqual(max_area_rectangle(pts), 1.0)
        self.assertEqual(count_rectangles(pts), 1)

    def test_collinear_points(self):
        pts = [(i, 0) for i in range(6)]
        self.assertEqual(max_area_rectangle(pts), 0.0)

    def test_ties_return_one_area(self):
        pts = [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1)]
        # Two unit squares and one 2x1 rectangle.
        self.assertEqual(max_area_rectangle(pts), 2.0)
        self.assertEqual(min_area_rectangle(pts), 1.0)
        self.assertEqual(count_rectangles(pts), 3)

    def test_large_values_exact(self):
        big = 10 ** 9
        pts = [(-big, -big), (big, -big), (big, big), (-big, big)]
        self.assertEqual(max_area_rectangle_twice(pts), 2 * (2 * big) ** 2)
        self.assertEqual(max_area_axis_aligned(pts), (2 * big) ** 2)

    def test_corners_form_the_rectangle(self):
        pts = [(0, 0), (2, 1), (1, 3), (-1, 2), (5, 5)]
        area, corners = max_area_rectangle_corners(pts)
        self.assertEqual(area, 5.0)
        self.assertEqual(_is_rect(*corners), 10)

    def test_axis_aligned_ignores_rotated(self):
        pts = [(1, 2), (2, 1), (1, 0), (0, 1)]
        self.assertEqual(max_area_axis_aligned(pts), 0)


class TestRandomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(963)
        for _ in range(250):
            span = rng.choice([2, 3, 4])
            n = rng.randint(0, 11)
            pts = [(rng.randint(-span, span), rng.randint(-span, span)) for _ in range(n)]
            b_max, b_min, b_cnt = brute(pts)
            self.assertEqual(max_area_rectangle_twice(pts), b_max, pts)
            self.assertEqual(int(2 * max_area_rectangle_cubic(pts)), b_max, pts)
            self.assertEqual(count_rectangles(pts), b_cnt, pts)
            exp_min = 0.0 if b_min is None else b_min / 2
            self.assertEqual(min_area_rectangle(pts), exp_min, pts)
            res = max_area_rectangle_corners(pts)
            if b_max == 0:
                self.assertIsNone(res)
            else:
                self.assertEqual(_is_rect(*res[1]), b_max, pts)

    def test_axis_against_brute_force(self):
        rng = random.Random(939)
        for _ in range(200):
            n = rng.randint(0, 14)
            pts = [(rng.randint(0, 4), rng.randint(0, 4)) for _ in range(n)]
            s = set(pts)
            exp = 0
            for (x1, y1), (x2, y2) in itertools.combinations(s, 2):
                if x1 != x2 and y1 != y2 and (x1, y2) in s and (x2, y1) in s:
                    exp = max(exp, abs(x1 - x2) * abs(y1 - y2))
            self.assertEqual(max_area_axis_aligned(pts), exp, pts)

    def test_circle_heavy_bucket(self):
        # Many points on one circle put many diagonals in one bucket.
        pts = [(5, 0), (-5, 0), (0, 5), (0, -5), (3, 4), (-3, -4), (4, 3), (-4, -3),
               (3, -4), (-3, 4), (4, -3), (-4, 3)]
        b_max, _, b_cnt = brute(pts)
        self.assertEqual(max_area_rectangle_twice(pts), b_max)
        self.assertEqual(count_rectangles(pts), b_cnt)


class TestAdversarial(unittest.TestCase):
    def test_twice_area_exact_beyond_float_precision(self):
        w = 2 ** 53 + 1
        pts = [(0, 0), (w, 0), (0, 1), (w, 1)]
        self.assertEqual(max_area_rectangle_twice(pts), 2 * w)
        self.assertEqual(max_area_axis_aligned(pts), w)

    def test_tilted_beats_many_axis_rectangles(self):
        # A 4x4 grid has many axis rectangles. Adding a far tilted square wins.
        grid = [(x, y) for x in range(4) for y in range(4)]
        tilted = [(10, 0), (20, 10), (10, 20), (0, 10)]
        self.assertEqual(max_area_rectangle(grid), 9.0)
        self.assertEqual(max_area_rectangle(grid + tilted), 200.0)
        self.assertEqual(count_rectangles(grid), brute(grid)[2])

    def test_parallelogram_is_not_a_rectangle(self):
        # Same midpoint, different diagonal lengths: a rhombus, not a rectangle.
        pts = [(0, 0), (2, 1), (4, 0), (2, -1)]
        self.assertEqual(max_area_rectangle(pts), 0.0)
        self.assertEqual(count_rectangles(pts), 0)

    def test_circle_bucket_many_diagonals(self):
        # 12 lattice points on the circle of radius 5 form one large bucket.
        pts = [(5, 0), (-5, 0), (0, 5), (0, -5), (3, 4), (-3, -4), (4, 3), (-4, -3),
               (3, -4), (-3, 4), (4, -3), (-4, 3)]
        b_max, b_min, _ = brute(pts)
        self.assertEqual(max_area_rectangle_twice(pts), b_max)
        self.assertEqual(min_area_rectangle(pts), b_min / 2)


if __name__ == "__main__":
    unittest.main()
