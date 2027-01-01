import math
import random
import time
import unittest
from itertools import combinations

from solution import LargeClosePointStream, ClosePointStream, emitted_groups

BOTH = (ClosePointStream, LargeClosePointStream)


class BruteStream:
    """After each arrival, test every choice of K active points, pair by pair."""

    def __init__(self, distance, group_size=3, tolerance=0.0):
        self.limit, self.size, self.points = distance + tolerance, group_size, []

    def groups(self):
        return [
            group
            for group in combinations(sorted(self.points), self.size)
            if all(abs(a - b) <= self.limit for a, b in combinations(group, 2))
        ]

    def add(self, x):
        self.points.append(float(x))
        found = self.groups()
        if not found:
            return None
        best = min(found)
        for p in best:
            self.points.remove(p)
        return list(best)


def run(stream, points):
    return [stream.add(x) for x in points]


class SmallCases(unittest.TestCase):
    def check(self, points, distance, expected, left, size=3, tolerance=0.0):
        for kind in (BruteStream, *BOTH):
            with self.subTest(kind=kind.__name__):
                stream = kind(distance, size, tolerance)
                self.assertEqual(run(stream, points), expected)
                waiting = sorted(stream.points) if kind is BruteStream else stream.active()
                self.assertEqual(waiting, left)

    def test_first_example(self):
        self.check([1.0, 5.0, 2.0, 1.5], 1.0, [None, None, None, [1.0, 1.5, 2.0]], [5.0])

    def test_new_point_at_the_left_middle_and_right(self):
        for points in ([2.0, 3.0, 1.0], [1.0, 3.0, 2.0], [1.0, 2.0, 3.0]):
            self.check(points, 2.0, [None, None, [1.0, 2.0, 3.0]], [])

    def test_close_to_the_new_point_is_not_enough(self):
        self.check([1.0, 3.0, 2.0], 1.0, [None] * 3, [1.0, 2.0, 3.0])

    def test_spread_equal_to_the_distance(self):
        self.check([0.0, 1.0, 0.5], 1.0, [None, None, [0.0, 0.5, 1.0]], [])
        self.check([0.0, math.nextafter(1.0, 2), 0.5], 1.0, [None] * 3,
                   [0.0, 0.5, math.nextafter(1.0, 2)])

    def test_two_groups_qualify(self):
        self.check([0.0, 1.0, 3.0, 4.0, 2.0], 2.0, [None] * 4 + [[0.0, 1.0, 2.0]], [3.0, 4.0])

    def test_points_that_stay_can_join_a_later_group(self):
        self.check([0.0, 1.0, 3.0, 4.0, 2.0, 5.0, 2.0], 2.0,
                   [None] * 4 + [[0.0, 1.0, 2.0], [3.0, 4.0, 5.0], None], [2.0])

    def test_difference_too_large_for_a_float(self):
        # 1e308 - (-1e308) is infinity in floats, which is above any distance.
        self.check([1e308, -1e308, 0.0], 1e308, [None, None, [-1e308, 0.0]], [1e308], size=2)
        self.check([1e308, -1e308, 0.0], 1e308, [None] * 3, [-1e308, 0.0, 1e308])

    def test_removed_points_are_not_used_again(self):
        self.check([0.0, 0.0, 0.0, 0.0, 0.0, 0.0], 0.0,
                   [None, None, [0.0] * 3, None, None, [0.0] * 3], [])
        self.check([1, 2, 3, 3, 4], 2, [None, None, [1, 2, 3], None, None], [3, 4])

    def test_equal_points(self):
        self.check([5.0, 5.0, 5.1, 5.0], 0.0, [None] * 3 + [[5.0] * 3], [5.1])
        self.check([0.0, -0.0, 0.0], 0.0, [None, None, [0.0] * 3], [])

    def test_group_sizes(self):
        self.check([7.0, 7.0], 1.0, [[7.0], [7.0]], [], size=1)
        self.check([1.0, 3.0, 2.0], 1.0, [None, None, [1.0, 2.0]], [3.0], size=2)
        self.check([1.0, 4.0, 2.0, 3.0], 3.0, [None] * 3 + [[1.0, 2.0, 3.0, 4.0]], [], size=4)
        self.check([1.0, 4.0, 2.0, 3.0], 2.9, [None] * 4, [1.0, 2.0, 3.0, 4.0], size=4)

    def test_negative_points(self):
        self.check([-1.0, 1.0, -0.5, -0.1], 1.0, [None] * 3 + [[-1.0, -0.5, -0.1]], [1.0])

    def test_float_rounding_and_tolerance(self):
        # 0.8 - 0.7 is a little more than 0.1 in floats.
        self.check([0.7, 0.8], 0.1, [None, None], [0.7, 0.8], size=2)
        self.check([0.7, 0.8], 0.1, [None, [0.7, 0.8]], [], size=2, tolerance=1e-9)

    def test_difference_that_rounds_down_to_the_distance(self):
        # The exact difference is a little over 1, and the float result is 1.0.
        low = math.nextafter(1.0, 0)
        self.assertEqual(2.0 - low, 1.0)
        self.check([low, 2.0], 1.0, [None, [low, 2.0]], [], size=2)
        self.check([2.0, low], 1.0, [None, [low, 2.0]], [], size=2)

    def test_tiny_distance_and_large_points(self):
        self.check([1e10, 1e10, 1e10], 1e-310, [None, None, [1e10] * 3], [])

    def test_default_group_size_is_three(self):
        for kind in BOTH:
            self.assertEqual(run(kind(0.0), [1, 1, 1]), [None, None, [1.0] * 3])


class RuleTests(unittest.TestCase):
    def test_bad_settings(self):
        for kind in BOTH:
            for args in [(-1.0,), (math.nan,), (math.inf,), ("1",), (True,), (1.0, 0),
                         (1.0, 2.0), (1.0, True), (1.0, 3, -0.1), (1e308, 3, 1e308)]:
                with self.subTest(kind=kind.__name__, args=args):
                    with self.assertRaises(ValueError):
                        kind(*args)

    def test_bad_point_changes_nothing(self):
        for kind in BOTH:
            stream = kind(1.0)
            stream.add(2)
            for bad in (math.nan, math.inf, -math.inf, "1", None, True, 10**400):
                with self.subTest(kind=kind.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        stream.add(bad)
            self.assertEqual(stream.active(), [2.0])

    def test_returned_lists_are_copies(self):
        for kind in BOTH:
            stream = kind(1.0)
            stream.add(2.0)
            stream.active().clear()
            self.assertEqual(stream.active(), [2.0])


class IteratorTests(unittest.TestCase):
    def test_groups_come_out_without_reading_ahead(self):
        read = []

        def source():
            for x in [1.0, 1.5, 9.0, 2.0, 9.0, 9.0]:
                read.append(x)
                yield x

        groups = emitted_groups(source(), 1.0)
        self.assertEqual(next(groups), [1.0, 1.5, 2.0])
        self.assertEqual(len(read), 4)
        self.assertEqual(list(groups), [[9.0, 9.0, 9.0]])
        self.assertEqual(list(emitted_groups([], 1.0)), [])

    def test_settings_are_checked_at_the_first_request(self):
        groups = emitted_groups([1.0], -1.0)
        with self.assertRaises(ValueError):
            next(groups)


class RandomTests(unittest.TestCase):
    def compare(self, points, distance, size, tolerance=0.0):
        brute = BruteStream(distance, size, tolerance)
        streams = [kind(distance, size, tolerance) for kind in BOTH]
        for x in points:
            expected = brute.add(x)
            self.assertEqual(brute.groups(), [])  # one arrival never leaves a second group
            for stream in streams:
                self.assertEqual(stream.add(x), expected)
                self.assertEqual(stream.active(), sorted(brute.points))

    def test_small_grid_of_values(self):
        rng = random.Random(127)
        for _ in range(500):
            points = [rng.randint(-8, 8) / 2 for _ in range(rng.randint(0, 14))]
            self.compare(points, rng.randint(0, 6) / 2, rng.randint(1, 4))

    def test_values_that_round(self):
        rng = random.Random(1270)
        for _ in range(500):
            scale = rng.choice([0.1, 0.7, 1e-3, 1e9, 1e16])
            points = [rng.randint(-12, 12) * scale for _ in range(12)]
            distance = rng.randint(1, 5) * scale
            self.compare(points, distance, rng.randint(2, 4), rng.choice([0.0, scale * 1e-9]))

    def test_neighboring_floats(self):
        rng = random.Random(5)
        for _ in range(300):
            base = rng.choice([1.0, 2.0**53, 0.1, 3e-310])
            near = [base]
            for _ in range(6):
                near.append(math.nextafter(near[-1], math.inf))
            points = [rng.choice(near) for _ in range(10)]
            self.compare(points, near[rng.randint(1, 4)] - base, rng.randint(2, 4))

    def test_many_active_points(self):
        n = 40_000
        rng = random.Random(6)
        points = [float(3 * i) for i in range(n)]
        rng.shuffle(points)
        for kind in BOTH:
            began = time.perf_counter()
            stream = kind(2.0)
            self.assertEqual(set(run(stream, points)), {None})
            self.assertEqual(run(stream, [3.0, 4.0]), [None, [3.0, 3.0, 4.0]])
            self.assertEqual(len(stream.active()), n - 1)
            self.assertLess(time.perf_counter() - began, 2)


if __name__ == "__main__":
    unittest.main()
