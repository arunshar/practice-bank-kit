import random
import unittest
from fractions import Fraction

from solution import (
    Point,
    Segment,
    intersection_details,
    intersection_points,
    intersection_points_sparse,
)


def seg(x1, y1, x2, y2):
    return Segment(Point(x1, y1), Point(x2, y2))


def pts(*pairs):
    return [Point(x, y) for x, y in pairs]


def brute_pair(a, b):
    """Independent check: solve the two line equations, then test the boxes.

    a and b are (x1, y1, x2, y2) integer tuples. Return None, a point tuple, or
    the string "overlap".
    """

    def line(s):
        x1, y1, x2, y2 = s
        return y2 - y1, x1 - x2, (y2 - y1) * x1 + (x1 - x2) * y1

    def on(s, x, y):
        a1, b1, c1 = line(s)
        return (
            a1 * x + b1 * y == c1
            and min(s[0], s[2]) <= x <= max(s[0], s[2])
            and min(s[1], s[3]) <= y <= max(s[1], s[3])
        )

    a1, b1, c1 = line(a)
    a2, b2, c2 = line(b)
    det = a1 * b2 - a2 * b1
    if det:
        x, y = Fraction(c1 * b2 - c2 * b1, det), Fraction(a1 * c2 - a2 * c1, det)
        return (x, y) if on(a, x, y) and on(b, x, y) else None
    # Parallel or zero-length: any shared stretch ends at given endpoints.
    shared = {(s[i], s[i + 1]) for s in (a, b) for i in (0, 2)
              if on(a, s[i], s[i + 1]) and on(b, s[i], s[i + 1])}
    if len(shared) > 1:
        return "overlap"
    return shared.pop() if shared else None


def brute_points(raw):
    out = set()
    for i in range(len(raw)):
        for j in range(i):
            r = brute_pair(raw[i], raw[j])
            if isinstance(r, tuple):
                out.add(r)
    return pts(*sorted(out))


class Base(unittest.TestCase):
    def check(self, segments, expected):
        self.assertEqual(intersection_points(segments), expected)
        self.assertEqual(intersection_points_sparse(segments), expected)


class TestExamples(Base):
    def test_example_1_three_segments(self):
        self.check([seg(0, 0, 4, 4), seg(0, 4, 4, 0), seg(3, 0, 3, 5)],
                   pts((2, 2), (3, 1), (3, 3)))

    def test_example_2_fraction(self):
        self.check([seg(0, 0, 3, 1), seg(0, 1, 1, 0)],
                   [Point(Fraction(3, 4), Fraction(1, 4))])

    def test_example_3_overlap_and_touch(self):
        s = [seg(0, 0, 4, 0), seg(2, 0, 6, 0), seg(6, 0, 6, 3)]
        self.check(s, pts((6, 0)))
        self.assertEqual(intersection_details(s),
                         [(0, 1, seg(2, 0, 4, 0)), (1, 2, Point(6, 0))])

    def test_example_4_shared_point_once(self):
        self.check([seg(-1, 0, 1, 0), seg(0, -1, 0, 1), seg(-1, -1, 1, 1)],
                   pts((0, 0)))


class TestEdges(Base):
    def test_empty_and_single(self):
        self.check([], [])
        self.check([seg(0, 0, 1, 1)], [])

    def test_lines_cross_but_segments_do_not(self):
        self.check([seg(0, 0, 1, 1), seg(3, 0, 0, 3)], [])
        self.check([seg(0, 0, 4, 0), seg(2, 1, 2, 5)], [])

    def test_touch_at_endpoint(self):
        self.check([seg(0, 0, 1, 1), seg(1, 1, 2, 0)], pts((1, 1)))

    def test_t_junction(self):
        self.check([seg(0, 0, 4, 0), seg(2, 0, 2, 5)], pts((2, 0)))

    def test_just_past_the_end(self):
        eps = Fraction(1, 10**30)
        self.check([seg(0, 0, 4, 0), seg(2, eps, 2, 5)], [])

    def test_parallel(self):
        self.check([seg(0, 0, 4, 4), seg(0, 1, 4, 5)], [])

    def test_collinear_cases(self):
        self.check([seg(0, 0, 1, 1), seg(2, 2, 3, 3)], [])
        self.check([seg(0, 0, 1, 1), seg(3, 3, 1, 1)], pts((1, 1)))
        self.check([seg(0, 0, 3, 3), seg(1, 1, 2, 2)], [])
        self.check([seg(0, 0, 3, 3), seg(3, 3, 0, 0)], [])

    def test_vertical_collinear(self):
        self.check([seg(1, 0, 1, 2), seg(1, 5, 1, 2)], pts((1, 2)))
        self.assertEqual(seg(1, 0, 1, 4).intersection(seg(1, 9, 1, 3)),
                         seg(1, 3, 1, 4))

    def test_touch_hidden_under_overlap(self):
        # 0 and 1 touch at x=1, and segment 2 overlaps both of them.
        self.check([seg(0, 0, 1, 0), seg(1, 0, 2, 0), seg(0, 0, 2, 0)],
                   pts((1, 0)))

    def test_crossing_an_overlap(self):
        self.check([seg(0, 0, 4, 0), seg(1, 0, 5, 0), seg(2, -1, 2, 1)],
                   pts((2, 0)))

    def test_zero_length(self):
        self.check([seg(1, 1, 1, 1), seg(0, 0, 2, 2)], pts((1, 1)))
        self.check([seg(2, 2, 2, 2), seg(0, 0, 2, 2)], pts((2, 2)))
        self.check([seg(1, 2, 1, 2), seg(0, 0, 2, 2)], [])
        self.check([seg(3, 3, 3, 3), seg(0, 0, 2, 2)], [])
        self.check([seg(1, 1, 1, 1), seg(1, 1, 1, 1)], pts((1, 1)))
        self.check([seg(1, 1, 1, 1), seg(1, 2, 1, 2)], [])

    def test_direction_does_not_matter(self):
        for a in (seg(0, 0, 4, 4), seg(4, 4, 0, 0)):
            for b in (seg(0, 4, 4, 0), seg(4, 0, 0, 4)):
                self.check([a, b], pts((2, 2)))

    def test_float_coordinates_are_exact(self):
        self.check([seg(0.5, 0, 0.5, 1), seg(0, 0.25, 1, 0.25)],
                   [Point(Fraction(1, 2), Fraction(1, 4))])

    def test_huge_coordinates(self):
        big = 10**20
        self.check([seg(0, 0, big, big + 1), seg(0, 1, big, big)],
                   [Point(Fraction(big, 2), Fraction(big + 1, 2))])

    def test_accepts_a_generator_and_keeps_input(self):
        items = [seg(4, 4, 0, 0), seg(0, 4, 4, 0)]
        copy = list(items)
        self.assertEqual(intersection_points(s for s in items), pts((2, 2)))
        self.assertEqual(intersection_points_sparse(s for s in items), pts((2, 2)))
        self.assertEqual(items, copy)

    def test_bad_input(self):
        for bad in (float("nan"), float("inf"), "1", None, True):
            with self.assertRaises(ValueError):
                Point(bad, 0)
            with self.assertRaises(ValueError):
                Point(0, bad)
        with self.assertRaises(ValueError):
            Segment((0, 0), Point(1, 1))
        with self.assertRaises(ValueError):
            Segment(Point(0, 0), (1, 1))
        with self.assertRaises(ValueError):
            seg(0, 0, 1, 1).intersection("x")
        for solve in (intersection_points, intersection_points_sparse,
                      intersection_details):
            with self.assertRaises(ValueError):
                solve([seg(0, 0, 1, 1), (0, 0, 1, 1)])

    def test_near_miss_and_near_parallel_with_large_integers(self):
        # The slopes differ by about 1e-30, which a float cannot see.
        big = 10**15
        self.check([seg(0, 0, big, big - 1), seg(0, 0, big + 1, big)], pts((0, 0)))
        self.check([seg(0, 1, big, big), seg(0, 0, big + 1, big)], [])

    def test_star_with_ends_at_the_shared_point(self):
        # Some segments start, end, pass or lie entirely at the origin.
        self.check([seg(0, 0, 0, 3), seg(0, -3, 0, 0), seg(-2, 1, 2, -1),
                    seg(-1, -1, 0, 0), seg(0, 0, 5, 1), seg(0, 0, 0, 0),
                    seg(-4, 0, -1, 0)], pts((0, 0)))


class TestRandom(Base):
    def test_small_grids(self):
        rng = random.Random(116)
        for _ in range(1500):
            size = rng.randint(1, 7)
            raw = [tuple(rng.randint(0, size) for _ in range(4))
                   for _ in range(rng.randint(0, 9))]
            with self.subTest(raw=raw):
                self.check([seg(*r) for r in raw], brute_points(raw))

    def test_details(self):
        rng = random.Random(7)
        for _ in range(400):
            raw = [tuple(rng.randint(0, 4) for _ in range(4)) for _ in range(6)]
            got = intersection_details([seg(*r) for r in raw])
            expected = {}
            for i in range(6):
                for j in range(i + 1, 6):
                    r = brute_pair(raw[i], raw[j])
                    if r is not None:
                        expected[i, j] = r
            self.assertEqual([(i, j) for i, j, _ in got], sorted(expected))
            for i, j, shared in got:
                if expected[i, j] == "overlap":
                    self.assertIsInstance(shared, Segment)
                    self.assertLess(shared.start, shared.end)
                else:
                    self.assertEqual(shared, Point(*expected[i, j]))

    def test_general_position(self):
        rng = random.Random(8)
        for _ in range(15):
            raw = [tuple(rng.randint(-10**6, 10**6) for _ in range(4))
                   for _ in range(25)]
            self.check([seg(*r) for r in raw], brute_points(raw))

    def test_many_short_segments(self):
        # Plus signs on a grid: each one has a single crossing at its center.
        segments, centers = [], []
        for x in range(0, 100, 4):
            for y in range(0, 100, 4):
                segments += [seg(x - 1, y, x + 1, y), seg(x, y - 1, x, y + 1)]
                centers.append((x, y))
        random.Random(9).shuffle(segments)
        self.assertEqual(intersection_points_sparse(segments), pts(*centers))


if __name__ == "__main__":
    unittest.main()
