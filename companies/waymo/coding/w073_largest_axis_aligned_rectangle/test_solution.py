"""Tests for w073. They import only public names from the solution module."""

import random
import unittest
from itertools import combinations, permutations

from solution import (
    largest_rectangle,
    max_rectangle_area,
    max_rectangle_area_fast,
    max_tilted_rectangle_area,
    min_rectangle_area,
)


def brute_boxes(points):
    """Every axis-aligned rectangle, from each pair of opposite corners."""
    unique = {tuple(p) for p in points}
    boxes = set()
    for (x1, y1), (x2, y2) in combinations(unique, 2):
        if x1 != x2 and y1 != y2 and (x1, y2) in unique and (x2, y1) in unique:
            boxes.add((min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)))
    return boxes


def area(box):
    return (box[2] - box[0]) * (box[3] - box[1])


def brute_tilted(points):
    """Try every ordered corner triple with a right angle at the first corner."""
    unique = {tuple(p) for p in points}
    best = 0
    for p, q, r in permutations(unique, 3):
        ux, uy, vx, vy = q[0] - p[0], q[1] - p[1], r[0] - p[0], r[1] - p[1]
        if ux * vx + uy * vy == 0 and (q[0] + vx, q[1] + vy) in unique:
            best = max(best, abs(ux * vy - uy * vx))
    return best


SQUARE_AND_WIDE = [(0, 0), (0, 2), (1, 0), (1, 2), (5, 0), (5, 1), (0, 1)]
# points, largest box, largest area, smallest area
EXAMPLES = [
    ([(0, 0), (0, 3), (4, 0), (4, 3)], (0, 0, 4, 3), 12, 12),
    (SQUARE_AND_WIDE, (0, 0, 5, 1), 5, 2),
    ([(1, 1), (1, 5), (1, 9), (3, 1), (3, 9), (6, 5), (6, 9)], (1, 5, 6, 9), 20, 16),
    ([(1, 1), (1, 3), (3, 1), (3, 2)], None, 0, 0),
    ([(0, 1), (1, 0), (2, 1), (1, 2)], None, 0, 0),
    ([(0, 0), (0, 5), (0, 9)], None, 0, 0),
    ([], None, 0, 0),
]


class ExampleTests(unittest.TestCase):
    def test_examples(self):
        for points, box, largest, smallest in EXAMPLES:
            with self.subTest(points=points):
                self.assertEqual(largest_rectangle(points), box)
                self.assertEqual(max_rectangle_area(points), largest)
                self.assertEqual(max_rectangle_area_fast(points), largest)
                self.assertEqual(min_rectangle_area(points), smallest)

    def test_tilted_example(self):
        diamond = [(0, 1), (1, 0), (2, 1), (1, 2)]
        self.assertEqual(max_tilted_rectangle_area(diamond), 2)
        self.assertEqual(max_tilted_rectangle_area([(0, 0), (2, 1), (1, 3), (-1, 2)]), 5)

    def test_all_functions_agree_that_zero_means_none(self):
        for points in ([], [(0, 0)], [(0, 0), (1, 1)], [(0, 0), (1, 0), (0, 1)]):
            with self.subTest(points=points):
                for func in (max_rectangle_area, max_rectangle_area_fast,
                             min_rectangle_area, max_tilted_rectangle_area):
                    self.assertEqual(func(points), 0)


class EdgeTests(unittest.TestCase):
    def test_duplicates(self):
        points = [(0, 0), (0, 0), (0, 3), (4, 0), (4, 3), (4, 3)]
        self.assertEqual(max_rectangle_area(points), 12)
        self.assertEqual(max_rectangle_area_fast(points), 12)
        self.assertEqual(min_rectangle_area(points), 12)
        self.assertEqual(max_tilted_rectangle_area(points), 12)
        self.assertEqual(max_rectangle_area([(0, 0), (0, 0), (0, 3), (4, 0)]), 0)

    def test_tie_returns_the_smallest_tuple(self):
        # Two rectangles of area 6: (0, 0, 2, 3) and (10, 0, 13, 2).
        tie = [(0, 0), (0, 3), (2, 0), (2, 3), (10, 0), (10, 2), (13, 0), (13, 2)]
        self.assertEqual(largest_rectangle(tie), (0, 0, 2, 3))
        mirrored = [(-x, y) for x, y in tie]
        self.assertEqual(largest_rectangle(mirrored), (-13, 0, -10, 2))

    def test_low_wide_rectangle_beats_tall_columns(self):
        # The tallest columns share two rows but are close together.
        points = [(0, 0), (0, 100), (1, 0), (1, 100), (-500, 40), (-500, 41), (500, 40), (500, 41)]
        self.assertEqual(largest_rectangle(points), (-500, 40, 500, 41))
        self.assertEqual(max_rectangle_area_fast(points), 1000)

    def test_huge_and_negative_values(self):
        big = 10**18
        corners = [(-big, -big), (-big, big), (big, -big), (big, big)]
        for func in (max_rectangle_area, max_rectangle_area_fast,
                     min_rectangle_area, max_tilted_rectangle_area):
            self.assertEqual(func(corners), 4 * big * big)

    def test_full_grid(self):
        grid = [(x, y) for x in range(12) for y in range(12)]
        self.assertEqual(max_rectangle_area(grid), 121)
        self.assertEqual(max_rectangle_area_fast(grid), 121)
        self.assertEqual(min_rectangle_area(grid), 1)

    def test_many_short_columns(self):
        # Every column has two points, and no two columns share both rows.
        points = [(x, 2 * x) for x in range(1500)] + [(x, 2 * x + 1) for x in range(1500)]
        self.assertEqual(max_rectangle_area_fast(points), 0)
        self.assertEqual(max_rectangle_area_fast(points + [(-7, 0), (-7, 1)]), 7)

    def test_lists_are_accepted_and_input_is_unchanged(self):
        points = [[0, 0], [0, 3], [4, 0], [4, 3]]
        self.assertEqual(max_rectangle_area(points), 12)
        self.assertEqual(points, [[0, 0], [0, 3], [4, 0], [4, 3]])
        self.assertEqual(max_rectangle_area(iter(points)), 12)

    def test_invalid_points(self):
        for bad in ((1,), (1, 2, 3), (1.0, 2), (True, 2), "ab", None, 5):
            for func in (largest_rectangle, max_rectangle_area, max_rectangle_area_fast,
                         min_rectangle_area, max_tilted_rectangle_area):
                with self.subTest(bad=bad, func=func.__name__):
                    with self.assertRaises(ValueError):
                        func([(0, 0), bad])


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(73)
        found = 0
        for _ in range(1200):
            width, height = rng.choice([(3, 9), (9, 3), (5, 5), (8, 8)])
            points = [
                (rng.randint(0, width) ** 2, rng.randint(-height, 0) * 3)
                for _ in range(rng.randint(0, 30))
            ]
            boxes = brute_boxes(points)
            areas = [area(box) for box in boxes]
            largest = max(areas, default=0)
            winner = min((b for b in boxes if area(b) == largest), default=None)
            self.assertEqual(largest_rectangle(points), winner)
            self.assertEqual(max_rectangle_area(points), largest)
            self.assertEqual(max_rectangle_area_fast(points), largest)
            self.assertEqual(min_rectangle_area(points), min(areas, default=0))
            found += bool(boxes)
        self.assertGreater(found, 400)

    def test_mixed_long_and_short_columns(self):
        rng = random.Random(7373)
        for _ in range(60):
            points = [(rng.randint(0, 3), rng.randint(0, 40)) for _ in range(60)]
            points += [(rng.randint(4, 60), rng.randint(0, 40)) for _ in range(40)]
            largest = max(map(area, brute_boxes(points)), default=0)
            self.assertEqual(max_rectangle_area_fast(points), largest)
            self.assertEqual(max_rectangle_area(points), largest)

    def test_tilted_against_brute_force(self):
        rng = random.Random(737373)
        for _ in range(250):
            span = rng.choice([2, 3, 4])
            points = [
                (rng.randint(-span, span), rng.randint(-span, span))
                for _ in range(rng.randint(0, 12))
            ]
            expected = brute_tilted(points)
            self.assertEqual(max_tilted_rectangle_area(points), expected)
            self.assertLessEqual(max_rectangle_area(points), expected)


class AdversarialTests(unittest.TestCase):
    def test_ties_in_late_pairs_of_columns(self):
        # Ten rectangles have area 12. The tall ones come first in any order by height.
        points = []
        for i, (width, height) in enumerate([(1, 12), (2, 6), (3, 4), (4, 3), (6, 2)]):
            for x, y in ((-100 * i, 0), (1000 - 100 * i, 50)):
                points += [(x, y), (x + width, y), (x, y + height), (x + width, y + height)]
        boxes = [box for box in brute_boxes(points) if area(box) == 12]
        self.assertEqual(len(boxes), 10)
        kept = [p for p in points if p[1] < 50]  # one row of boxes, far apart
        for sample in (kept, points):
            largest = max(map(area, brute_boxes(sample)))
            winner = min(b for b in brute_boxes(sample) if area(b) == largest)
            self.assertEqual(largest_rectangle(sample), winner)
            self.assertEqual(max_rectangle_area_fast(sample), largest)

    def test_column_sizes_around_the_square_root(self):
        # The fast version treats columns above the root of the point count in another way.
        for size in range(1, 9):
            points = [(x * x, y) for x in range(size) for y in range(size)]
            for extra in ([], [(-50, 0), (-50, size - 1)], [(-50, y) for y in range(2 * size)]):
                largest = max(map(area, brute_boxes(points + extra)), default=0)
                with self.subTest(size=size, extra=len(extra)):
                    self.assertEqual(max_rectangle_area_fast(points + extra), largest)
                    self.assertEqual(max_rectangle_area(points + extra), largest)


if __name__ == "__main__":
    unittest.main()
