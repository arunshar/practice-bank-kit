import json
import math
import random
import unittest

from solution import (
    BalancedPoints,
    LocationQuadTree,
    MovingPoints,
    QuadTree,
    Rect,
    solve,
)

CITY = [
    (1, 1, "a"),
    (4, 4, "b"),
    (6, 2, "c"),
    (8, 8, "d"),
    (3, 7, "e"),
    (4, 4, "f"),
]


def brute_force(points, box):
    """Check every point against (min_x, min_y, max_x, max_y)."""
    x1, y1, x2, y2 = box
    return sorted(p for p in points if x1 <= p[0] <= x2 and y1 <= p[1] <= y2)


def filled(tree, points):
    for x, y, data in points:
        assert tree.insert(x, y, data) is True
    return tree


def random_box(rng, low, high):
    x1, x2 = sorted(rng.randint(low, high) for _ in range(2))
    y1, y2 = sorted(rng.randint(low, high) for _ in range(2))
    return x1, y1, x2, y2


class RectTests(unittest.TestCase):
    def test_edges_and_corners_are_inside(self):
        box = Rect(0, 0, 4, 2)
        for x, y in [(0, 0), (4, 2), (0, 2), (4, 0), (2, 0), (4, 1), (2, 1)]:
            self.assertTrue(box.contains(x, y))
        for x, y in [(-0.1, 1), (4.1, 1), (2, -0.1), (2, 2.1)]:
            self.assertFalse(box.contains(x, y))

    def test_touching_rectangles_intersect(self):
        box = Rect(0, 0, 4, 4)
        for other in [(4, 0, 6, 4), (-2, 0, 0, 4), (0, 4, 4, 6), (0, -2, 4, 0)]:
            self.assertTrue(box.intersects(Rect(*other)))
            self.assertTrue(Rect(*other).intersects(box))
        for other in [(5, 0, 6, 4), (-2, 0, -1, 4), (0, 5, 4, 6), (0, -2, 4, -1)]:
            self.assertFalse(box.intersects(Rect(*other)))
        self.assertTrue(box.intersects(Rect(1, 1, 2, 2)))
        self.assertTrue(box.intersects(Rect(-1, 1, 9, 2)))

    def test_bad_rectangles(self):
        nan, inf = float("nan"), float("inf")
        for bad in [(1, 0, 0, 1), (0, 1, 1, 0), (nan, 0, 1, 1), (0, 0, inf, 1),
                    ("0", 0, 1, 1), (True, 0, 1, 1), (0, 0, 10**400, 1)]:
            with self.assertRaises(ValueError):
                Rect(*bad)


class QuadTreeTests(unittest.TestCase):
    def test_question_examples(self):
        tree = filled(QuadTree(Rect(0, 0, 8, 8), 2), CITY)
        self.assertEqual(len(tree), 6)
        for box, names in [
            ((0, 0, 4, 4), "abf"),
            ((4, 4, 8, 8), "bdf"),
            ((5, 0, 8, 2), "c"),
            ((4, 4, 4, 4), "bf"),
            ((5, 5, 7, 7), ""),
            ((-9, -9, 99, 99), "abcdef"),
        ]:
            got = sorted(tree.query(Rect(*box)), key=lambda p: p[2])
            self.assertEqual("".join(p[2] for p in got), names)
        self.assertEqual(tree.query(Rect(8, 8, 9, 9)), [(8, 8, "d")])

    def test_empty(self):
        tree = QuadTree(Rect(0, 0, 8, 8))
        self.assertEqual(tree.query(Rect(0, 0, 8, 8)), [])
        self.assertEqual((len(tree), tree.depth()), (0, 0))

    def test_capacity_is_the_last_size_that_does_not_split(self):
        tree = QuadTree(Rect(0, 0, 8, 8), 3)
        filled(tree, [(1, 1, 0), (7, 1, 1), (1, 7, 2)])
        self.assertEqual(tree.depth(), 0)
        tree.insert(7, 7, 3)
        self.assertEqual(tree.depth(), 1)

    def test_one_insert_can_split_several_times(self):
        tree = filled(QuadTree(Rect(0, 0, 16, 16), 1), [(1, 1, "a"), (3, 3, "b")])
        # The middle lines are 8, then 4, then 2.
        self.assertEqual(tree.depth(), 3)
        self.assertEqual(tree.query(Rect(2, 2, 4, 4)), [(3, 3, "b")])

    def test_points_on_shared_lines_appear_once(self):
        points = [(x, y, (x, y)) for x in range(9) for y in range(9)]
        tree = filled(QuadTree(Rect(0, 0, 8, 8), 1), points)
        self.assertEqual(sorted(tree.query(Rect(0, 0, 8, 8))), sorted(points))
        for x, y, data in points:
            self.assertEqual(tree.query(Rect(x, y, x, y)), [(x, y, data)])

    def test_middle_point_goes_left_and_down(self):
        # (4, 4) shares a cell with (1, 1), so one more split is needed.
        near = filled(QuadTree(Rect(0, 0, 8, 8), 1), [(4, 4, 0), (1, 1, 1)])
        far = filled(QuadTree(Rect(0, 0, 8, 8), 1), [(4, 4, 0), (7, 7, 1)])
        self.assertEqual((near.depth(), far.depth()), (2, 1))

    def test_identical_points_stop_at_the_depth_limit(self):
        points = [(1, 1, i) for i in range(50)]
        for limit in (0, 1, 7):
            tree = filled(QuadTree(Rect(0, 0, 8, 8), 4, limit), points)
            self.assertEqual(tree.depth(), limit)
            self.assertEqual(sorted(tree.query(Rect(1, 1, 1, 1))), points)

    def test_same_payload_is_kept_twice(self):
        tree = filled(QuadTree(Rect(0, 0, 8, 8)), [(1, 1, "a"), (1, 1, "a")])
        self.assertEqual(tree.query(Rect(0, 0, 8, 8)), [(1, 1, "a")] * 2)

    def test_outside_point_is_refused(self):
        tree = QuadTree(Rect(0, 0, 8, 8))
        self.assertIs(tree.insert(8.5, 1, "a"), False)
        self.assertIs(tree.insert(1, -0.5, "a"), False)
        self.assertEqual(len(tree), 0)
        self.assertIs(tree.insert(8, 0, "corner"), True)

    def test_zero_size_and_extreme_boundaries(self):
        dot = QuadTree(Rect(2, 2, 2, 2), 1, 5000)
        filled(dot, [(2, 2, i) for i in range(5)])
        self.assertEqual((len(dot.query(Rect(0, 0, 3, 3))), dot.depth()), (5, 0))
        line = filled(QuadTree(Rect(0, 5, 8, 5), 1), [(1, 5, 0), (7, 5, 1)])
        self.assertEqual(line.query(Rect(6, 0, 8, 9)), [(7, 5, 1)])
        big = 1.7e308
        wide = filled(QuadTree(Rect(-big, -big, big, big), 1),
                      [(-big, 0, 0), (big, 0, 1), (big, big, 2)])
        self.assertEqual(wide.query(Rect(1, -1, big, 1)), [(big, 0, 1)])
        # The middle lines are 0, then 0.5 * big, then 0.75 * big.
        pair = filled(QuadTree(Rect(-big, -big, big, big), 1),
                      [(0.6 * big, 1, 0), (0.9 * big, 1, 1)])
        self.assertEqual(pair.depth(), 3)

    def test_large_depth_limit(self):
        # Two very close points need about 1000 levels.
        tree = QuadTree(Rect(0, 0, 1, 1), 1, 5000)
        filled(tree, [(0, 0, "a"), (1e-300, 1e-300, "b")])
        self.assertGreater(tree.depth(), 900)
        self.assertEqual(tree.query(Rect(0, 0, 0, 0)), [(0, 0, "a")])
        self.assertTrue(tree.remove(0, 0, "a"))
        self.assertEqual(tree.depth(), 0)

    def test_neighbouring_floats(self):
        # No value lies between these numbers, so the split must stop by itself.
        for low in (1.0, -1.0, 0.0, -5e-324, 1e300):
            line = [low]
            for _ in range(4):
                line.append(math.nextafter(line[-1], math.inf))
            points = [(x, y, i * 5 + j) for i, x in enumerate(line) for j, y in enumerate(line)]
            for copies in (1, 3):
                tree = QuadTree(Rect(line[0], line[0], line[-1], line[-1]), 1, 5000)
                filled(tree, points * copies)
                self.assertLess(tree.depth(), 5)
                for x, y, data in points:
                    self.assertEqual(tree.query(Rect(x, y, x, y)), [(x, y, data)] * copies)

    def test_integers_beyond_float_precision(self):
        base = 2**60
        points = [(base + i, -base - i, i) for i in range(6)]
        tree = filled(QuadTree(Rect(0, -2 * base, 2 * base, 0), 1, 200), points)
        for x, y, data in points:
            self.assertEqual(tree.query(Rect(x, y, x, y)), [(x, y, data)])
            self.assertTrue(tree.remove(x, y, data))
        self.assertEqual((len(tree), tree.depth()), (0, 0))

    def test_validation(self):
        root = Rect(0, 0, 8, 8)
        for capacity in (0, -1, 1.5, True):
            with self.assertRaises(ValueError):
                QuadTree(root, capacity)
        for limit in (-1, 2.0, False):
            with self.assertRaises(ValueError):
                QuadTree(root, 1, limit)
        with self.assertRaises(ValueError):
            QuadTree((0, 0, 8, 8))
        tree = QuadTree(root)
        for bad in (float("nan"), float("inf"), "1", None, True):
            with self.assertRaises(ValueError):
                tree.insert(bad, 1, "a")
            with self.assertRaises(ValueError):
                tree.insert(1, bad, "a")
        with self.assertRaises(ValueError):
            tree.query((0, 0, 1, 1))
        self.assertEqual(len(tree), 0)

    def test_remove(self):
        tree = filled(QuadTree(Rect(0, 0, 8, 8), 2), CITY)
        self.assertIs(tree.remove(4, 4, "z"), False)
        self.assertIs(tree.remove(5, 5, "a"), False)
        self.assertIs(tree.remove(50, 5, "a"), False)
        self.assertEqual(len(tree), 6)
        self.assertIs(tree.remove(4, 4, "b"), True)
        self.assertIs(tree.remove(4, 4, "b"), False)
        self.assertEqual(tree.query(Rect(4, 4, 4, 4)), [(4, 4, "f")])
        self.assertEqual(len(tree), 5)

    def test_random_against_brute_force(self):
        rng = random.Random(54)
        for _ in range(150):
            size = rng.choice([4, 16, 100])
            kind = rng.choice([QuadTree, LocationQuadTree])
            args = Rect(-size, -size, size, size), rng.randint(1, 5), rng.randint(0, 9)
            tree, stored = kind(*args), []
            for step in range(120):
                if stored and rng.random() < 0.35:
                    gone = stored.pop(rng.randrange(len(stored)))
                    self.assertTrue(tree.remove(*gone))
                else:
                    point = (rng.randint(-size, size), rng.randint(-size, size), step)
                    self.assertTrue(tree.insert(*point))
                    stored.append(point)
                if step % 6 == 0:
                    box = random_box(rng, -size - 2, size + 2)
                    self.assertEqual(sorted(tree.query(Rect(*box))),
                                     brute_force(stored, box))
            # Removal leaves the same shape as a fresh tree.
            self.assertEqual(len(tree), len(stored))
            self.assertEqual(tree.depth(), filled(kind(*args), stored).depth())

    def test_random_floats(self):
        rng = random.Random(540)
        points = [(rng.gauss(0, 1) % 180, rng.gauss(40, 0.01), i) for i in range(3000)]
        tree = filled(QuadTree(Rect(-180, -90, 180, 90), 8), points)
        for _ in range(100):
            x, y, _data = rng.choice(points)
            box = (x, y - rng.random() / 50, x + rng.random(), y)
            self.assertEqual(sorted(tree.query(Rect(*box))), brute_force(points, box))


class SolveTests(unittest.TestCase):
    def test_question_example(self):
        text = """0 0 8 8 2
8
INSERT 1 1 a
INSERT 4 4 f
INSERT 6 2 c
QUERY 0 0 4 4
INSERT 4 4 b
INSERT 8 8 d
QUERY 4 4 8 8
QUERY 5 5 7 7
"""
        self.assertEqual(solve(text).split("\n"), [
            '[[1.0, 1.0, "a"], [4.0, 4.0, "f"]]',
            '[[4.0, 4.0, "b"], [8.0, 8.0, "d"], [4.0, 4.0, "f"]]',
            "[]",
        ])

    def test_ties_and_text_order(self):
        text = ("-1 -1 9 9 1\n5\nINSERT 5 1 9\nINSERT 2 3 9\nINSERT 2 1 9\n"
                "INSERT 1e0 -.5 10\nQUERY -1 -1 9 9")
        self.assertEqual(json.loads(solve(text)),
                         [[1, -0.5, "10"], [2, 1, "9"], [2, 3, "9"], [5, 1, "9"]])

    def test_payload_may_hold_spaces(self):
        self.assertEqual(solve("0 0 1 1 1\n2\nINSERT 0 0 red car\nQUERY 0 0 1 1"),
                         '[[0.0, 0.0, "red car"]]')

    def test_negative_zero_and_other_scripts(self):
        text = "-1 -1 1 1 1\n3\nINSERT -0 -0.0 b\nINSERT 0 0 \u00e9\nQUERY -0 0 0 -0"
        self.assertEqual(solve(text), '[[0.0, 0.0, "b"], [0.0, 0.0, "\\u00e9"]]')

    def test_no_query(self):
        self.assertEqual(solve("0 0 1 1 1\n1\nINSERT 0 0 a"), "")

    def test_malformed_input(self):
        for text in [
            "",
            "0 0 1 1 1",
            "0 0 1 1\n0",
            "0 0 1 1 0\n1\nQUERY 0 0 1 1",
            "0 0 1 1 1\n2\nQUERY 0 0 1 1",
            "0 0 1 1 1\n1\nQUERY 0 0 1 1\nQUERY 0 0 1 1",
            "0 0 1 1 1\n-1\nQUERY 0 0 1 1",
            "0 0 1 1 1\n1\nQUERY 0 0 1",
            "0 0 1 1 1\n1\nQUERY 0 0 1 1 1",
            "0 0 1 1 1\n1\nQUERY 1 0 0 1",
            "0 0 1 1 1\n1\nINSERT 0 0",
            "0 0 1 1 1\n1\nINSERT 5 0 a",
            "0 0 1 1 1\n1\nINSERT nan 0 a",
            "0 0 1 1 1\n1\nINSERT \u0661 0 a",
            "0 0 1 1 1\n1\nINSERT 0_0 0 a",
            "0 0 1 1 1\n1\nDELETE 0 0 a",
            "0 0 1 1 \u0661\n1\nQUERY 0 0 1 1",
        ]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)


class LocationQuadTreeTests(unittest.TestCase):
    def test_repeated_location_counts_once(self):
        points = [(1, 1, i) for i in range(50)]
        tree = filled(LocationQuadTree(Rect(0, 0, 8, 8), 1), points)
        self.assertEqual((tree.depth(), len(tree)), (0, 50))
        tree.insert(7, 7, "far")
        self.assertEqual(tree.depth(), 1)
        self.assertEqual(sorted(tree.query(Rect(0, 0, 4, 4))), points)
        self.assertTrue(tree.remove(7, 7, "far"))
        self.assertEqual((tree.depth(), len(tree)), (0, 50))


class BalancedPointsTests(unittest.TestCase):
    def test_depth_does_not_depend_on_positions(self):
        spread = [(i, -i, i) for i in range(100)]
        cluster = [(1 + i * 1e-12, 1, i) for i in range(99)] + [(1e9, 1e9, 99)]
        same = [(5, 5, i) for i in range(100)]
        for points in (spread, cluster, same):
            for capacity, depth in [(1, 7), (3, 6), (4, 5), (25, 2), (50, 1),
                                    (99, 1), (100, 0)]:
                index = BalancedPoints(points, capacity)
                self.assertEqual(index.depth(), depth)
                self.assertEqual(sorted(index.query(Rect(-1e9, -1e9, 1e9, 1e9))), sorted(points))

    def test_empty_and_validation(self):
        index = BalancedPoints([])
        self.assertEqual((index.query(Rect(0, 0, 1, 1)), index.depth()), ([], 0))
        with self.assertRaises(ValueError):
            BalancedPoints([], 0)
        with self.assertRaises(ValueError):
            BalancedPoints([(float("nan"), 0, "a")])
        with self.assertRaises(ValueError):
            index.query((0, 0, 1, 1))

    def test_random_against_brute_force(self):
        rng = random.Random(5454)
        for _ in range(150):
            points = [(rng.randint(0, 12), rng.randint(0, 12), i)
                      for i in range(rng.randint(0, 80))]
            index = BalancedPoints(iter(points), rng.randint(1, 5))
            for _ in range(10):
                box = random_box(rng, -1, 13)
                self.assertEqual(sorted(index.query(Rect(*box))), brute_force(points, box))


class MovingPointsTests(unittest.TestCase):
    def test_moves(self):
        index = MovingPoints(Rect(0, 0, 8, 8), 1)
        self.assertIs(index.update("d1", 1, 1), True)
        self.assertIs(index.update("d2", 1, 1), True)
        self.assertIs(index.update("d1", 7, 7), True)
        self.assertEqual(index.query(Rect(0, 0, 4, 4)), [(1, 1, "d2")])
        self.assertIs(index.update("d1", 9, 9), False)
        self.assertEqual(index.query(Rect(6, 6, 8, 8)), [(7, 7, "d1")])
        self.assertIs(index.update("d1", 7, 7), True)
        self.assertEqual(index.query(Rect(6, 6, 8, 8)), [(7, 7, "d1")])
        self.assertIs(index.remove("d1"), True)
        self.assertIs(index.remove("d1"), False)
        self.assertEqual(index.query(Rect(0, 0, 8, 8)), [(1, 1, "d2")])

    def test_bad_update_stores_nothing(self):
        index = MovingPoints(Rect(0, 0, 8, 8))
        with self.assertRaises(TypeError):
            index.update(["not", "hashable"], 1, 1)
        with self.assertRaises(ValueError):
            index.update("d1", float("nan"), 1)
        self.assertEqual(index.query(Rect(0, 0, 8, 8)), [])

    def test_random_against_dictionary(self):
        rng = random.Random(55)
        index, places = MovingPoints(Rect(0, 0, 20, 20), 2, 6), {}
        for _ in range(3000):
            who = rng.randrange(40)
            if rng.random() < 0.2:
                self.assertEqual(index.remove(who), places.pop(who, None) is not None)
            else:
                places[who] = (rng.randint(0, 20), rng.randint(0, 20))
                self.assertTrue(index.update(who, *places[who]))
            box = random_box(rng, 0, 20)
            points = [(x, y, name) for name, (x, y) in places.items()]
            self.assertEqual(sorted(index.query(Rect(*box))), brute_force(points, box))


if __name__ == "__main__":
    unittest.main()
