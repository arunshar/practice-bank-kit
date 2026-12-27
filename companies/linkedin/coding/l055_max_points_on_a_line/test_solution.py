"""Tests for l055. Run with: practicebank test l055 --target solution"""

import random
import time
import unittest
from itertools import combinations

from solution import (
    LineTracker,
    indices_on_best_line,
    max_points_on_line,
    max_points_with_repeats,
)

EXAMPLES = [
    ([(0, 0), (2, 1), (4, 2), (1, 3)], 3),
    ([(1, 5), (1, -2), (3, 0), (1, 9), (4, 4)], 3),
    ([(0, 3), (1, 2), (2, 1), (3, 0), (0, 0), (1, 1)], 4),
    ([(0, 0), (1, 0), (0, 1), (1, 1)], 2),
    ([(7, -7)], 1),
    ([], 0),
]

BAD_POINTS = [(1,), (1, 2, 3), (1.0, 2), (True, 2), (1, None), "12", 5, None]


def on_line(p, q, r):
    """Exact collinearity test by the cross product."""
    return (q[0] - p[0]) * (r[1] - p[1]) == (q[1] - p[1]) * (r[0] - p[0])


def brute_index_lists(points):
    """All largest index lists for distinct points, in dictionary order."""
    n = len(points)
    if n < 2:
        return [list(range(n))]
    lists = {
        tuple(k for k in range(n) if on_line(points[i], points[j], points[k]))
        for i, j in combinations(range(n), 2)
    }
    size = max(map(len, lists))
    return sorted(list(t) for t in lists if len(t) == size)


def brute_with_repeats(points):
    """Largest count when copies are allowed."""
    best = max((points.count(p) for p in points), default=0)
    for p, q in combinations(points, 2):
        if p != q:
            best = max(best, sum(on_line(p, q, r) for r in points))
    return best


def tracked(points):
    tracker = LineTracker()
    for p in points:
        tracker.add(p)
    return tracker.best()


class TestBase(unittest.TestCase):
    def test_examples(self):
        for points, expected in EXAMPLES:
            with self.subTest(points=points):
                self.assertEqual(max_points_on_line(points), expected)
                self.assertEqual(tracked(points), expected)
                self.assertEqual(max_points_with_repeats(points), expected)
                self.assertEqual(len(indices_on_best_line(points)), expected)

    def test_two_points(self):
        self.assertEqual(max_points_on_line([(3, 4), (-9, 100)]), 2)

    def test_axis_and_diagonal_lines_in_mixed_order(self):
        order = [0, 3, -2, 5, -7, 1]
        lines = {
            "horizontal": [(t, 4) for t in order],
            "vertical": [(4, t) for t in order],
            "rising": [(t, t) for t in order],
            "falling": [(t, -t) for t in order],
            "steep": [(2 * t, -3 * t + 1) for t in order],
        }
        for name, line in lines.items():
            with self.subTest(name=name):
                points = line + [(50, 1), (51, 77)]
                self.assertEqual(max_points_on_line(points), 6)
                self.assertEqual(tracked(points), 6)

    def test_mirrored_slopes_are_different_lines(self):
        points = [(0, 0), (1, 2), (1, -2), (2, 1), (-1, 2)]
        self.assertEqual(max_points_on_line(points), 3)
        self.assertEqual(max_points_on_line([(0, 0), (1, 2), (1, -2)]), 2)

    def test_parallel_lines_are_not_merged(self):
        points = [(0, 0), (1, 1), (2, 2), (0, 1), (1, 2), (2, 3)]
        self.assertEqual(max_points_on_line(points), 3)

    def test_best_line_avoids_the_first_points(self):
        points = [(0, 1), (0, 7), (5, 90), (1, 0), (2, 0), (3, 0), (4, 0)]
        self.assertEqual(max_points_on_line(points), 4)
        self.assertEqual(tracked(points), 4)

    def test_large_coordinates_are_exact(self):
        near = [(0, 0), (94911151, 94911150), (94911152, 94911151)]
        # The two float slopes are equal here, but the points are not in line.
        self.assertEqual(94911150 / 94911151, 94911151 / 94911152)
        self.assertEqual(max_points_on_line(near), 2)
        self.assertEqual(tracked(near), 2)
        # These coordinates differ by 1, which a float cannot hold at this size.
        huge = [(0, 0), (2 ** 60, 1), (2 ** 60 + 1, 1)]
        self.assertEqual(max_points_on_line(huge), 2)
        self.assertEqual(tracked(huge), 2)
        big = 10 ** 40
        self.assertEqual(
            max_points_on_line([(0, 0), (big, 3 * big), (-big, -3 * big)]), 3)

    def test_input_is_unchanged_and_lists_are_accepted(self):
        points = [[2, 2], [0, 0], [1, 1]]
        self.assertEqual(max_points_on_line(points), 3)
        self.assertEqual(points, [[2, 2], [0, 0], [1, 1]])

    def test_random_against_brute_force(self):
        rng = random.Random(55)
        for _ in range(1500):
            side = rng.randint(1, 5)
            grid = [(x, y) for x in range(-side, side + 1)
                    for y in range(-side, side + 1)]
            points = rng.sample(grid, rng.randint(0, 9))
            expected = brute_index_lists(points)
            with self.subTest(points=points):
                self.assertEqual(max_points_on_line(points), len(expected[0]))
                self.assertEqual(indices_on_best_line(points), expected[0])
                self.assertEqual(tracked(points), len(expected[0]))

    def test_thousand_points(self):
        # On the curve y = x**3, three points with x >= 1 are never in line,
        # because their x values would have to sum to 0.
        points = [(x, x ** 3) for x in range(1, 1001)]
        start = time.perf_counter()
        self.assertEqual(max_points_on_line(points), 2)
        self.assertLess(time.perf_counter() - start, 5)


class TestRepeats(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            max_points_with_repeats([(1, 1), (1, 1), (2, 2), (5, 0)]), 3)

    def test_all_equal(self):
        self.assertEqual(max_points_with_repeats([(2, 3)] * 4), 4)

    def test_heavy_point_arrives_last(self):
        points = [(0, 0), (1, 0), (2, 0)] + [(9, 9)] * 5
        self.assertEqual(max_points_with_repeats(points), 6)

    def test_random_against_brute_force(self):
        rng = random.Random(149)
        for _ in range(1500):
            points = [(rng.randint(-2, 2), rng.randint(-2, 2))
                      for _ in range(rng.randint(0, 9))]
            with self.subTest(points=points):
                self.assertEqual(max_points_with_repeats(points),
                                 brute_with_repeats(points))


class TestIndices(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            indices_on_best_line([(5, 0), (0, 0), (1, 1), (2, 2)]), [1, 2, 3])

    def test_small_inputs(self):
        self.assertEqual(indices_on_best_line([]), [])
        self.assertEqual(indices_on_best_line([(4, 4)]), [0])
        self.assertEqual(indices_on_best_line([(4, 4), (0, 1)]), [0, 1])

    def test_tie_at_one_shared_point(self):
        points = [(0, 0), (1, 0), (0, 1), (0, 2), (2, 0)]
        self.assertEqual(indices_on_best_line(points), [0, 1, 4])

    def test_tie_between_separate_lines(self):
        points = [(0, 0), (0, 5), (1, 5), (1, 0), (2, 0), (2, 5)]
        self.assertEqual(indices_on_best_line(points), [0, 3, 4])


class TestTracker(unittest.TestCase):
    def test_answer_after_each_arrival(self):
        tracker = LineTracker()
        self.assertEqual(tracker.best(), 0)
        seen = []
        for p in [(0, 0), (5, 1), (2, 2), (1, 1), (9, 0), (-3, -3)]:
            tracker.add(p)
            seen.append(tracker.best())
        self.assertEqual(seen, [1, 2, 2, 3, 3, 4])

    def test_rejected_arrival_changes_nothing(self):
        tracker = LineTracker()
        tracker.add((0, 0))
        tracker.add((1, 1))
        for bad in [(1, 1), [0, 0], (2,), (2.0, 2)]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                tracker.add(bad)
        self.assertEqual(tracker.best(), 2)
        tracker.add((2, 2))
        self.assertEqual(tracker.best(), 3)


class TestValidation(unittest.TestCase):
    def test_malformed_points(self):
        for function in (max_points_on_line, max_points_with_repeats,
                         indices_on_best_line, tracked):
            for bad in BAD_POINTS:
                with self.subTest(function=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function([(0, 0), bad])

    def test_repeated_points(self):
        for function in (max_points_on_line, indices_on_best_line, tracked):
            with self.subTest(function=function.__name__):
                with self.assertRaises(ValueError):
                    function([(0, 0), (1, 2), (0, 0)])
                with self.assertRaises(ValueError):
                    function([(0, 0), [0, 0]])


class TestAdversarial(unittest.TestCase):
    def test_answer_survives_reordering_and_exact_maps(self):
        # An invertible integer map keeps lines as lines, at any size.
        rng = random.Random(550)
        for _ in range(200):
            grid = [(x, y) for x in range(-2, 3) for y in range(-2, 3)]
            points = rng.sample(grid, rng.randint(2, 10))
            expected = len(brute_index_lists(points)[0])
            big = 10 ** 18
            moved = [(big * x + y - big, x - 3 * y + 7) for x, y in points]
            rng.shuffle(moved)
            with self.subTest(points=points):
                self.assertEqual(max_points_on_line(moved), expected)
                self.assertEqual(tracked(moved), expected)

    def test_early_stop_boundary(self):
        # After anchor 0 the best is 2, and exactly 3 later points form a line.
        points = [(0, 1), (0, 0), (1, 0), (2, 0)]
        self.assertEqual(max_points_on_line(points), 3)
        self.assertEqual(indices_on_best_line(points), [1, 2, 3])

    def test_heavy_copies_join_a_line_through_another_point(self):
        # The four copies plus (-6, -9) and (4, 6) share the line 2y = 3x.
        points = [(4, 6), (1, 0), (2, 3), (2, 3), (-6, -9), (2, 3), (0, 5), (2, 3)]
        self.assertEqual(max_points_with_repeats(points), 6)


if __name__ == "__main__":
    unittest.main()
