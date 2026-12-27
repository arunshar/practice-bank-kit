"""Tests for u018. Run with: practicebank test u018 --target solution"""

import random
import unittest
from itertools import combinations

from solution import (
    min_seconds_many_balls,
    min_seconds_same_line,
    min_seconds_to_absorb,
    min_seconds_to_absorb_second_way,
)

EUCLIDEAN = (
    min_seconds_to_absorb,
    min_seconds_to_absorb_second_way,
    min_seconds_many_balls,
)
ALL = EUCLIDEAN + (min_seconds_same_line,)


def near(p, q, d):
    return (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 < d * d


def on_line(p, q, d):
    same_row = p[1] == q[1] and abs(p[0] - q[0]) <= d
    same_column = p[0] == q[0] and abs(p[1] - q[1]) <= d
    return same_row or same_column


def brute_force(points, d, attracts):
    """Try every set of starting balls, from the smallest set upward."""
    n = len(points)
    chains = []
    for start in range(n):
        absorbed = {start}
        grew = True
        while grew:
            new = {
                j
                for j in range(n)
                if j not in absorbed
                and any(attracts(points[i], points[j], d) for i in absorbed)
            }
            grew = bool(new)
            absorbed |= new
        chains.append(absorbed)
    for count in range(n + 1):
        for starts in combinations(range(n), count):
            if len(set().union(*(chains[s] for s in starts))) == n:
                return count
    raise AssertionError("starting every ball absorbs all of them")


class EuclideanRule(unittest.TestCase):
    def check(self, points, d, expected):
        for solve in EUCLIDEAN:
            with self.subTest(solve=solve.__name__, d=d):
                self.assertEqual(solve(points, d), expected)

    def test_source_example_1(self):
        self.check([[0, 0], [1, 0], [2, 0], [10, 0]], 2, 2)

    def test_source_example_2(self):
        self.check([[0, 0], [3, 0], [0, 4]], 6, 1)

    def test_source_example_3_exact_distance(self):
        self.check([[0, 0], [2, 0], [4, 0]], 2, 3)

    def test_empty_and_single(self):
        self.check([], 1, 0)
        self.check([[7, -7]], 1, 1)

    def test_diagonal_tie(self):
        self.check([[0, 0], [3, 4]], 5, 2)
        self.check([[0, 0], [3, 4]], 6, 1)
        self.check([[0, 0], [-3, -4]], 5, 2)
        self.check([[0, 0], [-3, 4]], 6, 1)

    def test_shared_position(self):
        self.check([[2, 2], [2, 2]], 1, 1)
        self.check([[2, 2], [2, 2], [3, 2]], 1, 2)

    def test_two_chains_joined_by_a_late_ball(self):
        self.check([[0, 0], [1, 0], [4, 0], [5, 0], [2, 0], [3, 0]], 2, 1)

    def test_closed_ring_counts_once(self):
        self.check([[0, 0], [1, 0], [1, 1], [0, 1]], 2, 1)

    def test_extreme_coordinates(self):
        m = 10**6
        corners = [[-m, -m], [m, m], [-m, m], [m, -m]]
        self.check(corners, m, 4)
        self.check([[-m, 0], [0, 0], [m, 0]], m, 3)
        self.check([[1 - m, 0], [0, 0], [m - 1, 0]], m, 1)

    def test_comparison_is_exact_for_huge_values(self):
        # (2k^2)^2 + (2k)^2 equals d^2 - 1 for d = 2k^2 + 1.
        for k in (700, 10**5, 10**9):
            d = 2 * k * k + 1
            self.check([[0, 0], [2 * k * k, 2 * k]], d, 1)
            self.check([[0, 0], [d, 0]], d, 2)

    def test_every_small_offset(self):
        for d in range(1, 8):
            for dx in range(-8, 9):
                for dy in range(-8, 9):
                    expected = 1 if dx * dx + dy * dy < d * d else 2
                    for ox in (0, 3):
                        points = [[ox, ox], [ox + dx, ox + dy]]
                        for solve in EUCLIDEAN:
                            self.assertEqual(
                                solve(points, d), expected, (points, d)
                            )

    def test_far_corners_of_nearby_groups(self):
        # The only close pair joins two crowded blobs, on both sides of zero.
        left = [[-x, -y] for x in range(1, 6) for y in range(1, 6)]
        right = [[x + 6, y + 7] for x in range(5) for y in range(5)]
        # The closest pair is (-1, -1) and (6, 7), which is sqrt(113) apart.
        self.check(left + right, 11, 1)
        self.check(left + right, 10, 2)

    def test_full_size_chain(self):
        chain = [[i * 4, 0] for i in range(1000)]
        random.Random(1).shuffle(chain)
        self.check(chain, 5, 1)
        self.check(chain, 4, 1000)


class SameLineRule(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(min_seconds_same_line([[0, 0], [2, 0], [4, 0]], 2), 1)
        self.assertEqual(min_seconds_same_line([[0, 0], [1, 1]], 5), 2)

    def test_gap_boundary_on_both_axes(self):
        for other in ([3, 0], [-3, 0], [0, 3], [0, -3]):
            self.assertEqual(min_seconds_same_line([[0, 0], other], 3), 1)
            self.assertEqual(min_seconds_same_line([[0, 0], other], 2), 2)

    def test_chain_turns_a_corner(self):
        points = [[0, 0], [3, 3], [3, 0], [9, 9]]
        self.assertEqual(min_seconds_same_line(points, 3), 2)

    def test_empty_single_and_shared_position(self):
        self.assertEqual(min_seconds_same_line([], 1), 0)
        self.assertEqual(min_seconds_same_line([[5, 5]], 1), 1)
        self.assertEqual(min_seconds_same_line([[5, 5], [5, 5]], 1), 1)

    def test_end_of_one_row_does_not_reach_the_next(self):
        points = [[5, 0], [6, 1]]
        self.assertEqual(min_seconds_same_line(points, 3), 2)

    def test_large_input(self):
        row = [[i * 2, 7] for i in range(50_000)]
        self.assertEqual(min_seconds_same_line(row, 2), 1)
        self.assertEqual(min_seconds_same_line(row, 1), 50_000)


class ManyBalls(unittest.TestCase):
    def test_sparse_and_chained(self):
        row = [[i * 10, 0] for i in range(50_000)]
        self.assertEqual(min_seconds_many_balls(row, 11), 1)
        self.assertEqual(min_seconds_many_balls(row, 10), 50_000)

    def test_crowded(self):
        rng = random.Random(3)
        blob = [[rng.randrange(100), rng.randrange(100)] for _ in range(30_000)]
        far = [[x + 5000, y] for x, y in blob]
        self.assertEqual(min_seconds_many_balls(blob + far, 1000), 2)


class SharedRules(unittest.TestCase):
    def test_invalid_input(self):
        for solve in ALL:
            for d in (0, -1, 2.0, True, "2", None):
                with self.subTest(solve=solve.__name__, d=d):
                    with self.assertRaises(ValueError):
                        solve([[0, 0]], d)
            for point in (
                [], [1], [1, 2, 3], [1.0, 2], [True, 0], ["1", 2], "12", 5, None
            ):
                with self.subTest(solve=solve.__name__, point=point):
                    with self.assertRaises(ValueError):
                        solve([[0, 0], point], 2)

    def test_input_is_not_changed(self):
        for solve in ALL:
            points = [[4, 0], [0, 0], [1, 0]]
            solve(points, 2)
            self.assertEqual(points, [[4, 0], [0, 0], [1, 0]])

    def test_random_against_brute_force(self):
        rng = random.Random(18)
        for _ in range(1500):
            n = rng.randint(1, 7)
            span = rng.randint(1, 8)
            points = [
                [rng.randint(-span, span), rng.randint(-span, span)]
                for _ in range(n)
            ]
            d = rng.randint(1, 6)
            expected = brute_force(points, d, near)
            for solve in EUCLIDEAN:
                self.assertEqual(solve(points, d), expected, (points, d))
            self.assertEqual(
                min_seconds_same_line(points, d),
                brute_force(points, d, on_line),
                (points, d),
            )

    def test_methods_agree_on_medium_inputs(self):
        rng = random.Random(81)
        for d in (1, 2, 3, 7, 20, 45):
            points = [
                [rng.randint(-300, 300), rng.randint(-300, 300)]
                for _ in range(300)
            ]
            answers = {solve(points, d) for solve in EUCLIDEAN}
            self.assertEqual(len(answers), 1, d)


if __name__ == "__main__":
    unittest.main()
