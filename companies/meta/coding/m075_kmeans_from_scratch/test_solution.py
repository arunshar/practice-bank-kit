"""Tests for m075. The exact searches below are written here on purpose."""

import math
import random
import unittest
from fractions import Fraction
from itertools import product

from solution import (
    assign_points,
    choose_centers,
    clustering_cost,
    kmeans,
    kmeans_from_centers,
    update_centers,
)

SQUARES = [(0, 0), (0, 2), (2, 0), (2, 2), (10, 10), (10, 12), (12, 10), (12, 12)]
RECTANGLE = [(0, 0), (0, 2), (6, 0), (6, 2)]


def exact_distance(a, b):
    return sum((Fraction(x) - Fraction(y)) ** 2 for x, y in zip(a, b))


def exact_labels(points, centers):
    """Label by exact arithmetic, with ties to the lowest index."""
    labels = []
    for point in points:
        distances = [exact_distance(point, center) for center in centers]
        labels.append(distances.index(min(distances)))
    return labels


def exact_mean(group):
    return tuple(sum(Fraction(v) for v in column) / len(group) for column in zip(*group))


def best_cost(points, k):
    """Try every labeling of the points with k labels."""
    best = None
    for labels in product(range(k), repeat=len(points)):
        total = Fraction(0)
        for j in range(k):
            group = [p for p, label in zip(points, labels) if label == j]
            if group:
                center = exact_mean(group)
                total += sum(exact_distance(p, center) for p in group)
        if best is None or total < best:
            best = total
    return best


def random_points(rng, n, dimension, limit):
    return [tuple(rng.randint(-limit, limit) for _ in range(dimension)) for _ in range(n)]


class TestAssign(unittest.TestCase):
    def test_example(self):
        self.assertEqual(assign_points([(0,), (4,), (5,), (9,)], [(1,), (9,)]), [0, 0, 0, 1])

    def test_tie_goes_to_lowest_index(self):
        self.assertEqual(assign_points([(5,)], [(9,), (1,)]), [0])
        self.assertEqual(assign_points([(5,)], [(20,), (1,), (9,), (1,)]), [1])

    def test_diagonal_distance_is_euclidean(self):
        # (3, 3) is closer in Euclidean distance, and (0, 5) is closer in Manhattan distance.
        self.assertEqual(assign_points([(0, 0)], [(0, 5), (3, 3)]), [1])

    def test_random_against_exact_arithmetic(self):
        rng = random.Random(7501)
        for _ in range(200):
            dimension = rng.randint(1, 3)
            points = random_points(rng, rng.randint(1, 12), dimension, 4)
            centers = random_points(rng, rng.randint(1, 5), dimension, 4)
            self.assertEqual(assign_points(points, centers), exact_labels(points, centers))


class TestUpdate(unittest.TestCase):
    def test_example_means(self):
        got = update_centers([(0, 0), (2, 4), (9, 9)], [0, 0, 1], [(1, 1), (8, 8)])
        self.assertEqual(got, [(1.0, 2.0), (9.0, 9.0)])

    def test_empty_center_takes_farthest_point(self):
        got = update_centers([(0,), (1,), (10,)], [0, 0, 0], [(0,), (50,)])
        self.assertEqual(got, [(0.5,), (10.0,)])

    def test_farthest_tie_takes_lowest_point_index(self):
        got = update_centers([(-3,), (0,), (3,)], [0, 0, 0], [(0,), (50,)])
        self.assertEqual(got, [(1.5,), (-3.0,)])

    def test_only_member_is_not_taken(self):
        # Point 100 is farthest from its center, but it is alone in cluster 1.
        got = update_centers([(0,), (4,), (100,)], [0, 0, 1], [(0,), (50,), (999,)])
        self.assertEqual(got, [(0.0,), (100.0,), (4.0,)])

    def test_group_that_gave_a_point_can_run_out(self):
        # Center 1 takes 10, so 4 is alone in cluster 0 and center 2 must stay.
        got = update_centers([(4,), (10,), (100,), (100,)], [0, 0, 3, 3],
                             [(0,), (50,), (60,), (100,)])
        self.assertEqual(got, [(4.0,), (10.0,), (60.0,), (100.0,)])

    def test_point_at_distance_zero_is_not_taken(self):
        # Point 0 sits on its center, so only point 6 may move and center 2 stays.
        got = update_centers([(0,), (0,), (6,)], [0, 0, 0], [(0,), (50,), (70,)])
        self.assertEqual(got, [(0.0,), (6.0,), (70.0,)])

    def test_distance_uses_the_old_centers_and_not_the_new_means(self):
        # From the old center 0, point 9 is farthest. From the mean 7, point 4 would be.
        got = update_centers([(4,), (8,), (9,)], [0, 0, 0], [(0,), (50,)])
        self.assertEqual(got, [(6.0,), (9.0,)])

    def test_two_empty_centers_take_different_points(self):
        got = update_centers([(0,), (1,), (10,), (20,)], [1, 1, 1, 1], [(70,), (0,), (80,)])
        self.assertEqual(got, [(20.0,), (0.5,), (10.0,)])

    def test_empty_center_stays_when_no_point_can_move(self):
        got = update_centers([(3,), (3,)], [0, 0], [(3,), (8,)])
        self.assertEqual(got, [(3.0,), (8.0,)])

    def test_mean_of_equal_values_is_exact(self):
        for n in range(1, 60):
            self.assertEqual(update_centers([(0.1,)] * n, [0] * n, [(0,)]), [(0.1,)])

    def test_inputs_are_not_changed(self):
        points, labels, centers = [[0], [1], [10]], [0, 0, 0], [[0], [50]]
        update_centers(points, labels, centers)
        self.assertEqual((points, labels, centers), ([[0], [1], [10]], [0, 0, 0], [[0], [50]]))

    def test_bad_labels(self):
        for labels in ([0, -1], [0, 2], [0], [0, 1, 1], [0, True], [0, 1.0]):
            with self.subTest(labels=labels), self.assertRaises(ValueError):
                update_centers([(0,), (1,)], labels, [(0,), (1,)])
            with self.subTest(labels=labels), self.assertRaises(ValueError):
                clustering_cost([(0,), (1,)], [(0,), (1,)], labels)


class TestCost(unittest.TestCase):
    def test_example(self):
        self.assertEqual(clustering_cost([(0, 0), (3, 4), (9, 9)], [(0, 0), (9, 8)], [0, 0, 1]), 26.0)

    def test_uses_given_labels(self):
        self.assertEqual(clustering_cost([(0,)], [(0,), (5,)], [1]), 25.0)


class TestFromCenters(unittest.TestCase):
    def test_example_two_squares(self):
        got = kmeans_from_centers(SQUARES, [(0, 0), (12, 12)])
        self.assertEqual(got.centers, [(1.0, 1.0), (11.0, 11.0)])
        self.assertEqual(got.labels, [0, 0, 0, 0, 1, 1, 1, 1])
        self.assertEqual((got.cost, got.iterations, got.converged), (16.0, 2, True))

    def test_example_start_decides_the_result(self):
        good = kmeans_from_centers(RECTANGLE, [(0, 1), (6, 1)])
        bad = kmeans_from_centers(RECTANGLE, [(3, 0), (3, 2)])
        self.assertEqual((good.cost, good.labels), (4.0, [0, 0, 1, 1]))
        self.assertEqual((bad.cost, bad.labels), (36.0, [0, 1, 0, 1]))
        self.assertTrue(good.converged and bad.converged)

    def test_iteration_cap(self):
        got = kmeans_from_centers(SQUARES, [(0, 0), (0, 2)], max_iterations=1)
        self.assertEqual((got.iterations, got.converged), (1, False))
        self.assertEqual(got.labels, exact_labels(SQUARES, got.centers))

    def test_move_equal_to_tolerance_stops(self):
        # The only center moves from 0 to 2 in the first step.
        points = [(1,), (3,)]
        at = kmeans_from_centers(points, [(0,)], tolerance=2)
        below = kmeans_from_centers(points, [(0,)], tolerance=1.999)
        self.assertEqual((at.iterations, at.converged), (1, True))
        self.assertEqual((below.iterations, below.converged), (2, True))

    def test_tolerance_uses_the_largest_move(self):
        # Center 0 does not move, and center 1 moves by 5.
        got = kmeans_from_centers([(0,), (15,)], [(0,), (10,)], tolerance=1)
        self.assertEqual(got.iterations, 2)

    def test_largest_allowed_coordinates(self):
        big = 1e150
        got = kmeans_from_centers([(big, big), (-big, -big)], [(big, big), (big, big)])
        self.assertEqual((got.cost, sorted(got.labels), got.converged), (0.0, [0, 1], True))

    def test_labels_match_returned_centers_after_early_stop(self):
        rng = random.Random(7502)
        for _ in range(100):
            points = random_points(rng, 12, 2, 20)
            got = kmeans_from_centers(points, points[:3], max_iterations=1)
            self.assertEqual(got.labels, assign_points(points, got.centers))
            self.assertEqual(got.cost, clustering_cost(points, got.centers, got.labels))

    def test_cost_never_rises_and_ends_at_a_fixed_point(self):
        rng = random.Random(7503)
        for _ in range(120):
            n = rng.randint(1, 14)
            k = rng.randint(1, min(4, n))
            dimension = rng.randint(1, 3)
            points = random_points(rng, n, dimension, 6)
            # Far-away starts make empty clusters common.
            centers = random_points(rng, k, dimension, 30)
            final = kmeans_from_centers(points, centers)
            self.assertTrue(final.converged)
            previous = math.inf
            for cap in range(1, final.iterations + 1):
                cost = kmeans_from_centers(points, centers, max_iterations=cap).cost
                self.assertLessEqual(cost, previous + 1e-9)
                previous = cost
            groups = [[p for p, lab in zip(points, final.labels) if lab == j] for j in range(k)]
            for center, group in zip(final.centers, groups):
                if group:
                    for got, want in zip(center, exact_mean(group)):
                        self.assertAlmostEqual(got, float(want), places=9)
                else:
                    self.assertAlmostEqual(final.cost, 0.0, places=9)


class TestChooseCenters(unittest.TestCase):
    def test_all_positions_used_when_k_is_n(self):
        points = [(float(i),) for i in range(6)]
        for method in ("uniform", "spread"):
            for seed in range(30):
                self.assertEqual(sorted(choose_centers(points, 6, seed, method)), points)

    def test_same_seed_same_centers(self):
        for method in ("uniform", "spread"):
            runs = [choose_centers(SQUARES, 3, seed, method) for seed in range(20)]
            again = [choose_centers(SQUARES, 3, seed, method) for seed in range(20)]
            self.assertEqual(runs, again)
            self.assertGreater(len(set(map(tuple, runs))), 1)

    def test_duplicates(self):
        for method in ("uniform", "spread"):
            self.assertEqual(choose_centers([(1,), (1,), (1,)], 3, 0, method), [(1.0,)] * 3)
        for seed in range(40):
            # The spread method must reach the one point that differs.
            got = choose_centers([(1,), (1,), (1,), (5,)], 2, seed, "spread")
            self.assertEqual(sorted(got), [(1.0,), (5.0,)])

    def check_pairs(self, method, expected):
        points, trials = [(0,), (1,), (3,)], 6000
        counts = {}
        for seed in range(trials):
            pair = tuple(choose_centers(points, 2, seed, method))
            counts[pair] = counts.get(pair, 0) + 1
        for pair, chance in expected.items():
            self.assertAlmostEqual(counts.get(pair, 0) / trials, chance, delta=0.03)

    def test_uniform_probabilities(self):
        self.check_pairs("uniform", {
            ((a,), (b,)): 1 / 6 for a in (0.0, 1.0, 3.0) for b in (0.0, 1.0, 3.0) if a != b})

    def test_spread_probabilities(self):
        self.check_pairs("spread", {
            ((0.0,), (1.0,)): 1 / 30, ((0.0,), (3.0,)): 9 / 30,
            ((1.0,), (0.0,)): 2 / 30, ((1.0,), (3.0,)): 8 / 30,
            ((3.0,), (0.0,)): 9 / 39, ((3.0,), (1.0,)): 4 / 39})

    def test_spread_third_center_uses_the_closest_chosen_center(self):
        # With 0 and 100 chosen, 101 has weight 1 and 50 has weight 2500.
        points = [(0,), (50,), (100,), (101,)]
        crowded = sum(
            {(100.0,), (101.0,)} <= set(choose_centers(points, 3, seed, "spread"))
            for seed in range(500))
        self.assertLess(crowded, 15)


class TestKMeans(unittest.TestCase):
    def test_k_is_one(self):
        got = kmeans([(0, 0), (4, 0), (2, 6)], 1)
        self.assertEqual((got.centers, got.labels, got.cost), ([(2.0, 2.0)], [0, 0, 0], 32.0))

    def test_k_is_n(self):
        got = kmeans([(5,), (1,), (9,)], 3)
        self.assertEqual((got.cost, sorted(got.labels)), (0.0, [0, 1, 2]))

    def test_single_point(self):
        got = kmeans([(7, 8)], 1)
        self.assertEqual((got.centers, got.labels, got.cost), ([(7.0, 8.0)], [0], 0.0))

    def test_all_points_equal(self):
        for method in ("uniform", "spread"):
            got = kmeans([(0.1, 0.7)] * 7, 3, method=method)
            self.assertEqual((got.labels, got.cost, got.converged), ([0] * 7, 0.0, True))

    def test_first_run_starts_from_choose_centers(self):
        rng = random.Random(7504)
        for seed in range(30):
            points = random_points(rng, 15, 2, 20)
            for method in ("uniform", "spread"):
                start = choose_centers(points, 4, seed, method)
                self.assertEqual(kmeans(points, 4, seed, method), kmeans_from_centers(points, start))

    def test_restarts_never_hurt_and_can_help(self):
        helped = 0
        for seed in range(40):
            costs = [kmeans(RECTANGLE, 2, seed, restarts=r).cost for r in (1, 2, 4, 12)]
            self.assertEqual(costs, sorted(costs, reverse=True))
            self.assertEqual(costs[-1], 4.0)
            helped += costs[0] > costs[-1]
        self.assertGreater(helped, 0)

    def test_earliest_run_wins_a_tie(self):
        # Many runs reach cost 4 with different numberings. Later ones must not replace it.
        for seed in range(20):
            runs = [kmeans(RECTANGLE, 2, seed, restarts=r) for r in range(1, 13)]
            for before, after in zip(runs, runs[1:]):
                if before.cost == after.cost:
                    self.assertEqual(before, after)

    def test_random_against_every_labeling(self):
        rng = random.Random(7505)
        for _ in range(60):
            n = rng.randint(1, 7)
            k = rng.randint(1, min(3, n))
            points = random_points(rng, n, rng.randint(1, 2), 8)
            best = float(best_cost(points, k))
            for method in ("uniform", "spread"):
                once = kmeans(points, k, seed=1, method=method)
                many = kmeans(points, k, seed=1, method=method, restarts=40)
                self.assertGreaterEqual(once.cost, best - 1e-9)
                self.assertAlmostEqual(many.cost, best, places=9)

    def test_recovers_separated_groups(self):
        rng = random.Random(7506)
        truth = [i % 3 for i in range(90)]
        middles = [(0, 0), (50, 0), (0, 50)]
        points = [(middles[t][0] + rng.gauss(0, 1), middles[t][1] + rng.gauss(0, 1)) for t in truth]
        got = kmeans(points, 3, method="spread", restarts=5)
        # Cluster numbers are arbitrary, so compare the grouping only.
        self.assertEqual(len(set(zip(truth, got.labels))), 3)
        self.assertEqual(len(set(got.labels)), 3)


class TestValidation(unittest.TestCase):
    def test_bad_points(self):
        bad = ([], [()], [(1, 2), (3,)], [(math.nan,)], [(math.inf,)], [(1e200,)],
               [("1",)], [(True,)], [(None,)])
        for points in bad:
            with self.subTest(points=points):
                with self.assertRaises(ValueError):
                    kmeans(points, 1)
                with self.assertRaises(ValueError):
                    choose_centers(points, 1)
                with self.assertRaises(ValueError):
                    assign_points(points, [(0,)])
                with self.assertRaises(ValueError):
                    assign_points([(0,)], points)

    def test_dimension_mismatch(self):
        with self.assertRaises(ValueError):
            assign_points([(1, 2)], [(1,)])

    def test_bad_k(self):
        for k in (0, -1, 3, True, 1.0, None):
            with self.subTest(k=k):
                with self.assertRaises(ValueError):
                    kmeans([(0,), (1,)], k)
                with self.assertRaises(ValueError):
                    choose_centers([(0,), (1,)], k)

    def test_more_centers_than_points(self):
        with self.assertRaises(ValueError):
            kmeans_from_centers([(0,)], [(0,), (1,)])

    def test_bad_options(self):
        for options in ({"max_iterations": 0}, {"max_iterations": 1.5}, {"tolerance": -0.1},
                        {"tolerance": math.nan}, {"tolerance": math.inf}, {"tolerance": "0"},
                        {"restarts": 0}, {"restarts": True}, {"method": "other"},
                        {"method": None}, {"seed": 1.5}, {"seed": None}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                kmeans([(0,), (1,)], 1, **options)


if __name__ == "__main__":
    unittest.main()
