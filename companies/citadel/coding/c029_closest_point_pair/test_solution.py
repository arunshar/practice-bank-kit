"""Tests for c029: closest two points in a plane."""
import itertools
import random
import time
import unittest

from solution import answer_from_text, closest_pair_indices, smallest_squared_distance

BILLION = 10**9

EXAMPLES = [
    ([(0, 0), (3, 4), (1, 1), (10, 10)], 2),  # source
    ([(1, 2), (1, 2), (5, 6)], 0),  # source
    ([(-BILLION, -BILLION), (BILLION, BILLION)], 8 * 10**18),
    ([(5, 0), (5, 9), (5, 4), (5, 20)], 16),
    ([(0, 0), (4, 100), (5, 0), (9, 100), (6, 3)], 10),
]


def squared(a, b):
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2


def brute_force(points):
    return min(
        squared(points[i], points[j])
        for i in range(len(points))
        for j in range(i + 1, len(points))
    )


def to_text(points):
    lines = [str(len(points))] + [f"{x} {y}" for x, y in points]
    return "\n".join(lines) + "\n"


class ClosestPairTest(unittest.TestCase):
    def check(self, points):
        """Compare both point functions with the brute force."""
        expected = brute_force(points)
        self.assertEqual(smallest_squared_distance(points), expected, points)
        i, j = closest_pair_indices(points)
        self.assertTrue(0 <= i < j < len(points), (i, j))
        self.assertEqual(squared(points[i], points[j]), expected, points)

    def test_examples(self):
        for points, expected in EXAMPLES:
            with self.subTest(points=points):
                self.assertEqual(smallest_squared_distance(points), expected)
                self.assertEqual(answer_from_text(to_text(points)), str(expected))
                self.check(points)

    def test_pair_when_only_one_pair_is_closest(self):
        self.assertEqual(closest_pair_indices([(0, 0), (3, 4), (1, 1), (10, 10)]), (0, 2))
        self.assertEqual(closest_pair_indices([(9, 9), (5, 6), (1, 2), (1, 2)]), (2, 3))
        # The later entry has the smaller x, and i < j must still hold.
        self.assertEqual(closest_pair_indices([(1, 0), (50, 50), (0, 0)]), (0, 2))

    def test_smallest_sizes(self):
        self.check([(0, 0), (0, 7)])
        self.check([(0, 0), (9, 0), (4, 0)])
        self.check([(0, 0), (9, 0), (4, 0), (20, 0)])
        self.check([(0, 0), (9, 0), (4, 0), (20, 0), (22, 0)])

    def test_equal_points(self):
        self.check([(7, -7)] * 2)
        self.check([(7, -7)] * 9)
        self.check([(0, 0), (100, 5), (50, 50), (-3, 8), (100, 5)])

    def test_closest_pair_crosses_the_middle(self):
        self.check([(-90, 0), (-60, 40), (-1, 5), (1, 6), (60, -40), (90, 0)])
        # The two x values are far apart compared with the y values.
        self.check([(-90, 0), (-60, 40), (-8, 5), (8, 5), (60, -40), (90, 0)])
        # The two y values are far apart compared with the x values.
        self.check([(-90, 0), (-60, 40), (0, -8), (0, 8), (60, -40), (90, 0)])

    def test_other_points_lie_between_the_closest_two(self):
        # Two other points have y values between those of the closest pair.
        points = [(-10, 0), (90, 20), (-90, 61), (5, 80)]
        self.assertEqual(smallest_squared_distance(points), 6625)
        self.assertEqual(closest_pair_indices(points), (0, 3))
        self.check([(y, x) for x, y in points])

    def test_duplicate_is_split_between_the_halves(self):
        # The equal points sit on both sides of the middle, with a full column around them.
        for copies in range(2, 5):
            self.check([(0, 7 * y) for y in range(-6, 7)] + [(0, 0)] * (copies - 1))
        self.check([(-9, 0), (-5, 3), (0, 0), (0, 0), (5, -3), (9, 0)])

    def test_every_small_input_on_a_grid(self):
        # All ordered choices of 4 and 5 points from small grids, with repeats.
        cells = [(x, y) for x in range(3) for y in range(3)]
        for points in itertools.product(cells, repeat=4):
            self.check(list(points))
        for points in itertools.product([(0, 0), (0, 2), (3, 0), (3, 1), (7, 2)], repeat=5):
            self.check(list(points))

    def test_same_distance_several_times(self):
        self.check([(x, y) for x in range(5) for y in range(5)])

    def test_input_is_not_changed_and_lists_work(self):
        points = [[5, 1], [0, 0], [9, 9], [2, 2]]
        self.assertEqual(smallest_squared_distance(points), 8)
        self.assertEqual(closest_pair_indices(points), (1, 3))
        self.assertEqual(points, [[5, 1], [0, 0], [9, 9], [2, 2]])

    def test_random_against_brute_force(self):
        rng = random.Random(29)
        for _ in range(2500):
            n = rng.randint(2, 24)
            width = rng.choice([1, 6, 40, 1000, BILLION])
            height = rng.choice([1, 6, 40, 1000, BILLION])
            self.check(
                [(rng.randint(-width, width), rng.randint(-height, height)) for _ in range(n)]
            )

    def test_random_spread_out_points(self):
        # Distinct lattice points with small shifts make many near ties.
        rng = random.Random(2029)
        for _ in range(250):
            cells = rng.sample([(x, y) for x in range(12) for y in range(12)], 60)
            self.check(
                [(10 * x + rng.randint(-2, 2), 10 * y + rng.randint(-2, 2)) for x, y in cells]
            )

    def test_large_lattice_is_fast(self):
        points = [(3 * x, 3 * y) for x in range(200) for y in range(200)]
        points.append((301, 301))  # Its nearest lattice point is (300, 300).
        random.Random(1).shuffle(points)
        start = time.perf_counter()
        self.assertEqual(smallest_squared_distance(points), 2)
        self.assertLess(time.perf_counter() - start, 3.0)

    def test_large_vertical_line_is_fast(self):
        points = [(5, 10 * y) for y in range(30000)] + [(5, 150007)]
        random.Random(2).shuffle(points)
        start = time.perf_counter()
        self.assertEqual(smallest_squared_distance(points), 9)
        self.assertLess(time.perf_counter() - start, 3.0)

    def test_many_equal_points_are_fast(self):
        start = time.perf_counter()
        self.assertEqual(smallest_squared_distance([(4, 4)] * 30000), 0)
        self.assertLess(time.perf_counter() - start, 3.0)

    def test_bad_points(self):
        bad_inputs = [
            [],
            [(1, 2)],
            [(1, 2), (3,)],
            [(1, 2), (3, 4, 5)],
            [(1, 2), (3, 4.0)],
            [(1, 2), (True, 4)],
            [(1, 2), ("3", 4)],
            [(1, 2), None],
            [(1, 2), "34"],
        ]
        for points in bad_inputs:
            for function in (smallest_squared_distance, closest_pair_indices):
                with self.subTest(points=points, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(points)


class TextTest(unittest.TestCase):
    def test_whitespace_and_minus_signs(self):
        self.assertEqual(answer_from_text("  2\n\n-3   0\n0 -4  "), "25")

    def test_bad_text(self):
        bad_texts = [
            "",
            "0",
            "1\n0 0",
            "-2\n0 0\n1 1",
            "2\n0 0\n1",  # a missing number
            "2\n0 0\n1 1 1",  # an extra number
            "3\n0 0\n1 1",  # a wrong count
            "2\n0 0\n1 x",
            "2\n0 0\n1 1.5",
            "2\n0 0\n1 -",
            "2\n0 0\n1 +1",
            "2\n0 0\n1 1_0",
            "2\n0 0\n1 \u0661",  # a non-ASCII digit
            "2\n0 0\n1 \u00b2",  # a superscript two
        ]
        for text in bad_texts:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    answer_from_text(text)


if __name__ == "__main__":
    unittest.main()
