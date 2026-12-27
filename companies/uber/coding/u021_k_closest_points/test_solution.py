import math
import random
import unittest
from collections import Counter

from solution import (
    MovingPoints,
    k_closest,
    k_closest_by_road,
    move_k_closest_to_front,
    solve,
    split_by_distance,
)


def squared(point, target=(0, 0)):
    return (point[0] - target[0]) ** 2 + (point[1] - target[1]) ** 2


def brute_distances(points, k, target):
    return sorted(squared(p, target) for p in points)[:k]


def random_points(rng, n, span):
    return [(rng.randint(-span, span), rng.randint(-span, span)) for _ in range(n)]


BAD_POINT_LISTS = [
    [(1, 2), (1.0, 2)], [(1, 2), (True, 2)], [(1, 2), ("1", 2)], [(1, 2), (1, 2, 3)], [(1, 2), 5],
]


class Checks(unittest.TestCase):
    def assert_answer(self, result, points, k, target=(0, 0)):
        self.assertEqual(len(result), k)
        self.assertEqual(
            sorted(squared(p, target) for p in result), brute_distances(points, k, target)
        )
        # Every returned point must come from the input, with no extra copies.
        self.assertFalse(Counter(map(tuple, result)) - Counter(map(tuple, points)))


class TestKClosest(Checks):
    def test_examples(self):
        self.assertEqual(k_closest([(1, 3), (-2, 2), (5, 8)], 1), [(-2, 2)])
        points = [(3, 3), (5, -1), (-2, 4)]
        self.assertEqual(sorted(k_closest(points, 2)), [(-2, 4), (3, 3)])
        self.assertEqual(k_closest(points, 1, (5, 0)), [(5, -1)])
        self.assertEqual(k_closest([(2, 2), (2, 2), (9, 9)], 2), [(2, 2), (2, 2)])

    def test_ties(self):
        points = [(1, 0), (0, 1), (-1, 0)]
        self.assert_answer(k_closest(points, 2), points, 2)

    def test_single_point_all_points_and_point_on_target(self):
        self.assertEqual(k_closest([(7, 7)], 1), [(7, 7)])
        points = [(4, 4), (0, 0), (4, 5)]
        self.assertEqual(sorted(k_closest(points, 3)), sorted(points))
        self.assertEqual(k_closest(points, 1, (4, 5)), [(4, 5)])

    def test_large_coordinates_are_exact(self):
        big = 10**9
        points = [(big, big), (big, big - 1)]
        self.assertEqual(k_closest(points, 1, (-big, -big)), [(big, big - 1)])
        # 10**18 and 10**18 + 1 are the same 64-bit float, so integers are needed.
        near = [(big, 1), (big, 0)]
        self.assertEqual(k_closest(near, 1), [(big, 0)])
        self.assertEqual(k_closest(near[::-1], 1), [(big, 0)])

    def test_input_unchanged_and_one_pass(self):
        points = [(3, 3), (1, 1), (2, 2)]
        k_closest(points, 1)
        self.assertEqual(points, [(3, 3), (1, 1), (2, 2)])
        self.assertEqual(k_closest((p for p in points), 1), [(1, 1)])

    def test_invalid(self):
        for k in (0, -1, 3, True, 1.0, "1", None):
            with self.subTest(k=k), self.assertRaises(ValueError):
                k_closest([(1, 1), (2, 2)], k)
        with self.assertRaises(ValueError):
            k_closest([], 1)
        for points in BAD_POINT_LISTS:
            with self.subTest(points=points), self.assertRaises(ValueError):
                k_closest(points, 1)
        with self.assertRaises(ValueError):
            k_closest([(1, 1)], 1, (0.5, 0))

    def test_random(self):
        rng = random.Random(21)
        for _ in range(600):
            points = random_points(rng, rng.randint(1, 30), rng.choice([2, 10, 10**9]))
            k = rng.randint(1, len(points))
            target = random_points(rng, 1, 10)[0]
            self.assert_answer(k_closest(points, k, target), points, k, target)


class TestSolve(unittest.TestCase):
    def test_format(self):
        self.assertEqual(solve("3 1 0 0\n1 3\n-2 2\n5 8\n").strip(), "-2 2")
        lines = solve("3 2 5 0\n3 3\n5 -1\n6 0\n").strip().splitlines()
        self.assertEqual(sorted(lines), ["5 -1", "6 0"])

    def test_invalid(self):
        for text in ("", "1 1 0", "2 1 0 0\n1 1", "1 1 0 0\n1 1 1", "0 1 0 0", "-1 1 0 0",
                     "1 2 0 0\n1 1", "1 1 0 0\n1_0 1", "1 1 0 0\n1.5 1", "1 1 0 0\n- 1",
                     "1 1 0 0\n\u0663 1"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)


class TestSecondMethod(Checks):
    def check_split(self, points, left, right, pivot, target):
        before = list(points)
        start, end = split_by_distance(points, left, right, pivot, target)
        self.assertTrue(left <= start <= end <= right)
        self.assertTrue(all(squared(p, target) < pivot for p in points[left:start]))
        self.assertTrue(all(squared(p, target) == pivot for p in points[start:end]))
        self.assertTrue(all(squared(p, target) > pivot for p in points[end:right]))
        self.assertEqual(points[:left], before[:left])
        self.assertEqual(points[right:], before[right:])
        self.assertEqual(Counter(points), Counter(before))
        return start, end

    def test_split_example(self):
        points = [(3, 0), (1, 0), (0, 2), (5, 0), (2, 0)]
        self.assertEqual(self.check_split(points, 0, 5, 4, (0, 0)), (1, 3))

    def test_split_no_equal_and_empty_range(self):
        self.assertEqual(self.check_split([(3, 0), (1, 0)], 0, 2, 4, (0, 0)), (1, 1))
        self.assertEqual(self.check_split([(3, 0), (1, 0)], 1, 1, 4, (0, 0)), (1, 1))

    def test_split_random(self):
        rng = random.Random(5)
        for _ in range(500):
            points = random_points(rng, rng.randint(1, 15), 3)
            left = rng.randint(0, len(points))
            right = rng.randint(left, len(points))
            self.check_split(points, left, right, rng.randint(0, 12), (1, -1))

    def test_split_invalid(self):
        for left, right in ((-1, 2), (0, 3), (2, 1), (0, -1), (False, 1), (0, 1.0)):
            with self.subTest(left=left, right=right), self.assertRaises(ValueError):
                split_by_distance([(1, 1), (2, 2)], left, right, 1, (0, 0))
        with self.assertRaises(ValueError):
            split_by_distance([(1, 1)], 0, 1, 1.5, (0, 0))
        with self.assertRaises(ValueError):
            split_by_distance([(1, "1")], 0, 1, 1, (0, 0))

    def test_move_random(self):
        rng = random.Random(6)
        for _ in range(600):
            points = random_points(rng, rng.randint(1, 30), rng.choice([2, 10, 10**9]))
            k = rng.randint(1, len(points))
            target = random_points(rng, 1, 10)[0]
            work = list(points)
            self.assertIsNone(move_k_closest_to_front(work, k, target))
            self.assertEqual(Counter(work), Counter(points))
            self.assert_answer(work[:k], points, k, target)

    def test_move_many_equal_distances(self):
        # A partition that keeps equal points in one side takes quadratic time here.
        points = [(3, 4), (4, 3), (-5, 0), (0, 5)] * 10000 + [(0, 1)]
        move_k_closest_to_front(points, 20000)
        self.assertIn((0, 1), points[:20000])

    def test_move_sorted_input(self):
        points = [(i, 0) for i in range(40000)]
        move_k_closest_to_front(points, 10)
        self.assertEqual(sorted(points[:10]), [(i, 0) for i in range(10)])

    def test_move_invalid_leaves_input_alone(self):
        for k in (0, -1, 4, True, 1.0):
            points = [(9, 9), (1, 1), (5, 5)]
            with self.subTest(k=k), self.assertRaises(ValueError):
                move_k_closest_to_front(points, k)
            self.assertEqual(points, [(9, 9), (1, 1), (5, 5)])
        points = [(9, 9), (1, 1), (5, 5.0)]
        with self.assertRaises(ValueError):
            move_k_closest_to_front(points, 1)
        self.assertEqual(points, [(9, 9), (1, 1), (5, 5.0)])
        with self.assertRaises(ValueError):
            move_k_closest_to_front([], 1)


class TestMovingPoints(unittest.TestCase):
    def test_basic_moves(self):
        index = MovingPoints(10)
        self.assertEqual(index.k_nearest((0, 0), 3), [])
        index.update(1, 5, 5)
        index.update(2, 50, 50)
        index.update(3, -1, -1)
        self.assertEqual(index.k_nearest((0, 0), 2), [3, 1])
        index.update(2, 0, 0)
        self.assertEqual(index.k_nearest((0, 0), 2), [2, 3])
        index.remove(2)
        self.assertEqual(index.k_nearest((0, 0), 9), [3, 1])
        self.assertEqual(len(index), 2)

    def crowded_index(self, spacing):
        """An index with 60 far points, so that a query has many cells to avoid."""
        index = MovingPoints(spacing)
        for far in range(100, 160):
            index.update(far, 1000 * far, 0)
        return index

    def test_neighbor_cell_can_be_closer(self):
        index = self.crowded_index(10)
        index.update(1, 0, 0)    # squared distance 81
        index.update(2, 10, 0)   # squared distance 1, across the line x = 10
        self.assertEqual(index.k_nearest((9, 0), 1), [2])

    def test_next_square_out_can_beat_a_diagonal_neighbor(self):
        index = self.crowded_index(10)
        index.update(1, 19, 19)  # one square away on the diagonal, squared distance 557
        index.update(2, -11, 5)  # two squares away, squared distance 121
        self.assertEqual(index.k_nearest((0, 5), 1), [2])

    def test_tie_across_cells_prefers_smaller_id(self):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for spacing in (1, 2, 5, 10):
                for start in range(-6, 6):
                    index = self.crowded_index(spacing)
                    index.update(7, start - 4 * dx, start - 4 * dy)
                    index.update(3, start + 4 * dx, start + 4 * dy)
                    self.assertEqual(index.k_nearest((start, start), 1), [3])

    def test_far_and_sparse(self):
        index = MovingPoints(1)
        index.update(0, 10**9, 10**9)
        index.update(1, -(10**9), 10**9)
        self.assertEqual(index.k_nearest((-1, 0), 1), [1])

    def test_random_against_scan(self):
        rng = random.Random(8)
        for spacing in (1, 3, 7, 50, 10**6):
            index, model = MovingPoints(spacing), {}
            for _ in range(1500):
                point_id = rng.randrange(150)
                if point_id in model and rng.random() < 0.2:
                    index.remove(point_id)
                    del model[point_id]
                else:
                    x, y = random_points(rng, 1, 25)[0]
                    index.update(point_id, x, y)
                    model[point_id] = (x, y)
                target = random_points(rng, 1, 35)[0]
                k = rng.randint(1, 8)
                expected = sorted(model, key=lambda i: (squared(model[i], target), i))[:k]
                self.assertEqual(index.k_nearest(target, k), expected)
                self.assertEqual(len(index), len(model))

    def test_invalid(self):
        for spacing in (0, -1, 1.5, True):
            with self.subTest(spacing=spacing), self.assertRaises(ValueError):
                MovingPoints(spacing)
        index = MovingPoints(5)
        index.update(1, 0, 0)
        for args in ((-1, 0, 0), (True, 0, 0), ("a", 0, 0), (2, 0.5, 0), (1, 0, None)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                index.update(*args)
        for point_id in (2, -1, True):
            with self.assertRaises(ValueError):
                index.remove(point_id)
        for k in (0, -1, True, 1.0):
            with self.assertRaises(ValueError):
                index.k_nearest((0, 0), k)
        with self.assertRaises(ValueError):
            index.k_nearest((0, 0.5), 1)
        self.assertEqual(index.k_nearest((0, 0), 5), [1])


def river_road(a, b):
    """Streets follow the axes. A river at x = 1 has one bridge, at (1, 10)."""
    if (a[0] < 1) == (b[0] < 1):
        return abs(a[0] - b[0]) + abs(a[1] - b[1])
    return sum(abs(p[0] - 1) + abs(p[1] - 10) for p in (a, b))


class TestRoad(unittest.TestCase):
    RIVER = [(2, 0), (-5, 0), (-20, 0), (0, -6)]

    def test_river_changes_the_answer(self):
        calls = []

        def road(a, b):
            calls.append(b)
            return river_road(a, b)

        self.assertEqual(sorted(k_closest(self.RIVER, 2)), [(-5, 0), (2, 0)])
        self.assertEqual(k_closest_by_road(self.RIVER, 2, (0, 0), road), [(-5, 0), (0, -6)])
        # The point at straight-line distance 20 cannot beat a road distance of 6.
        self.assertEqual(sorted(calls), [(-5, 0), (0, -6), (2, 0)])

    def test_stops_when_bound_equals_kth(self):
        calls = []

        def road(a, b):
            calls.append(b)
            return river_road(a, b)

        k_closest_by_road([(-5, 0), (0, -5), (0, 5)], 1, (0, 0), road)
        self.assertEqual(len(calls), 1)

    def test_target_is_passed_first(self):
        def road(a, b):
            self.assertEqual(a, (3, 3))
            return abs(a[0] - b[0]) + abs(a[1] - b[1])

        self.assertEqual(k_closest_by_road([(9, 9), (4, 3)], 1, (3, 3), road), [(4, 3)])

    def test_unreachable_points_are_left_out(self):
        def road(a, b):
            return math.inf if b[0] > 0 else math.dist(a, b)

        points = [(1, 0), (2, 0), (-3, 0)]
        self.assertEqual(k_closest_by_road(points, 2, (0, 0), road), [(-3, 0)])

    def test_random_and_call_bound(self):
        rng = random.Random(9)
        for _ in range(500):
            points = random_points(rng, rng.randint(1, 25), 15)
            k = rng.randint(1, len(points))
            target = random_points(rng, 1, 15)[0]
            calls = []

            def road(a, b):
                calls.append(b)
                return river_road(a, b)

            result = k_closest_by_road(points, k, target, road)
            expected = sorted(river_road(target, p) for p in points)[:k]
            self.assertEqual([river_road(target, p) for p in result], expected)
            self.assertFalse(Counter(result) - Counter(points))
            # A call is needed only when the straight line does not exceed the k-th road.
            self.assertTrue(all(squared(p, target) <= expected[-1] ** 2 for p in calls))

    def test_straight_float_roads_are_accepted(self):
        rng = random.Random(10)
        points = random_points(rng, 300, 10**9)
        result = k_closest_by_road(points, 300, (0, 0), math.dist)
        self.assertEqual(sorted(result), sorted(points))

    def test_invalid(self):
        for value in (1, -5, math.nan, -math.inf):
            with self.subTest(value=value), self.assertRaises(ValueError):
                k_closest_by_road([(3, 4)], 1, (0, 0), lambda a, b: value)
        for k in (0, 2, True):
            with self.assertRaises(ValueError):
                k_closest_by_road([(3, 4)], k, (0, 0), river_road)
        with self.assertRaises(ValueError):
            k_closest_by_road([(3, 4.0)], 1, (0, 0), river_road)


class AdversarialTests(unittest.TestCase):
    def test_huge_finite_road_distances_do_not_overflow(self):
        # Squaring 1e200 with ** raises OverflowError, but a detour may be any float.
        roads = {(1, 0): 1e200, (2, 0): 5.0, (3, 0): 1e201}
        result = k_closest_by_road(list(roads), 2, (0, 0), lambda a, b: roads[b])
        self.assertEqual(result, [(2, 0), (1, 0)])

    def test_every_k_with_many_ties_and_copies(self):
        points = [(0, 0), (0, 0), (1, 0), (0, -1), (-1, 0), (2, 0), (0, 2), (2, 0)]
        for k in range(1, len(points) + 1):
            want = sorted(squared(p) for p in points)[:k]
            work = list(points)
            move_k_closest_to_front(work, k)
            self.assertEqual(sorted(squared(p) for p in work[:k]), want)
            self.assertEqual(sorted(squared(p) for p in k_closest(points, k)), want)
            lines = solve(f"8 {k} 0 0 " + " ".join(f"{x} {y}" for x, y in points)).splitlines()
            self.assertEqual(len(lines), k)

    def test_road_tie_that_needs_the_last_call(self):
        # The point at straight-line distance 4 still beats a detour of 5.
        roads = {(3, 0): 5, (4, 0): 4, (5, 0): 5}
        calls = []

        def road(a, b):
            calls.append(b)
            return roads[b]

        self.assertEqual(k_closest_by_road(list(roads), 1, (0, 0), road), [(4, 0)])
        self.assertEqual(calls, [(3, 0), (4, 0)])


if __name__ == "__main__":
    unittest.main()
