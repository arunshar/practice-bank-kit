"""Tests for b086. Random choices are tested by their properties, never by exact draws."""
import itertools
import random
import unittest
from collections import Counter
from fractions import Fraction

from solution import (
    assign_points,
    clustering_cost,
    kmeans,
    kmeans_fixed_iterations,
    kmeans_plus_plus,
    kmeans_restarts,
    mini_batch_kmeans,
    mini_batch_step,
    update_centers,
)

SQUARE = [(0, 0), (0, 2), (10, 0), (10, 2)]
LINE = [(1,), (2,), (4,), (7,), (11,)]


# ------------------------------------------------------------ test helpers

def as_fractions(rows):
    return [tuple(Fraction(v) for v in row) for row in rows]


def dist2(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b))


def mean(rows):
    return tuple(sum(column) / Fraction(len(rows)) for column in zip(*rows))


def slow_kmeans(points, centers, max_steps, empty):
    """A second implementation that rebuilds every cluster as a list, in exact arithmetic."""
    k = len(centers)

    def label_all():
        return [min(range(k), key=lambda j: (dist2(p, centers[j]), j)) for p in points]

    labels = label_all()
    for step in range(1, max_steps + 1):
        clusters = [[p for p, label in zip(points, labels) if label == j] for j in range(k)]
        centers = [mean(c) if c else centers[j] for j, c in enumerate(clusters)]
        if empty == "farthest":
            free = list(range(len(points)))
            own = [dist2(p, centers[label]) for p, label in zip(points, labels)]
            for j in range(k):
                if not clusters[j]:
                    pick = max(free, key=lambda i: (own[i], -i))
                    free.remove(pick)
                    if own[pick] > 0:
                        centers[j] = points[pick]
        previous, labels = labels, label_all()
        if labels == previous:
            return centers, labels, step, True
    return centers, labels, max_steps, False


def best_possible_cost(points, k):
    """Try every labeling. This is the true optimum of the k-means objective."""
    best = None
    for labels in itertools.product(range(k), repeat=len(points)):
        total = Fraction(0)
        for j in range(k):
            cluster = [p for p, label in zip(points, labels) if label == j]
            if cluster:
                center = mean(cluster)
                total += sum(dist2(p, center) for p in cluster)
        if best is None or total < best:
            best = total
    return best


def random_case(rng, max_n=9, side=4):
    n = rng.randint(1, max_n)
    d = rng.randint(1, 3)
    k = rng.randint(1, min(4, n))
    points = as_fractions([[rng.randint(0, side) for _ in range(d)] for _ in range(n)])
    centers = as_fractions([[rng.randint(-1, side + 1) for _ in range(d)] for _ in range(k)])
    return points, k, centers


class Base(unittest.TestCase):
    def assertCenters(self, actual, expected):
        self.assertEqual(len(actual), len(expected))
        for a, e in zip(actual, expected):
            self.assertEqual(len(a), len(e))
            for x, y in zip(a, e):
                self.assertAlmostEqual(x, y, places=9)


class TestExamples(Base):
    def test_example_1_good_start(self):
        result = kmeans(SQUARE, 2, [(0, 0), (10, 0)])
        self.assertCenters(result.centers, [(0, 1), (10, 1)])
        self.assertEqual(result.labels, [0, 0, 1, 1])
        self.assertAlmostEqual(result.cost, 4)
        self.assertEqual((result.steps, result.converged), (1, True))

    def test_example_2_bad_start_is_a_worse_fixed_point(self):
        result = kmeans(SQUARE, 2, [(0, 0), (0, 2)])
        self.assertCenters(result.centers, [(5, 0), (5, 2)])
        self.assertEqual(result.labels, [0, 1, 0, 1])
        self.assertAlmostEqual(result.cost, 100)
        self.assertTrue(result.converged)

    def test_example_3_several_steps(self):
        result = kmeans(LINE, 2, [(1,), (2,)])
        self.assertCenters(result.centers, [(7 / 3,), (9,)])
        self.assertEqual(result.labels, [0, 0, 0, 1, 1])
        self.assertAlmostEqual(result.cost, 38 / 3)
        self.assertEqual((result.steps, result.converged), (3, True))

    def test_example_4_tie_goes_to_the_lower_index(self):
        result = kmeans([(0,), (2,), (4,)], 2, [(0,), (4,)])
        self.assertCenters(result.centers, [(1,), (4,)])
        self.assertEqual(result.labels, [0, 0, 1])

    def test_example_5_empty_cluster_keeps_its_center(self):
        result = kmeans([(0,), (1,), (10,)], 2, [(0,), (100,)])
        self.assertCenters(result.centers, [(11 / 3,), (100,)])
        self.assertEqual(result.labels, [0, 0, 0])
        self.assertAlmostEqual(result.cost, 182 / 3)

    def test_example_5_with_the_farthest_rule(self):
        result = kmeans([(0,), (1,), (10,)], 2, [(0,), (100,)], empty="farthest")
        self.assertCenters(result.centers, [(0.5,), (10,)])
        self.assertEqual(result.labels, [0, 0, 1])
        self.assertAlmostEqual(result.cost, 0.5)
        self.assertEqual((result.steps, result.converged), (2, True))


class TestBase(Base):
    def test_step_limit_returns_matching_centers_and_labels(self):
        expected = [
            ([(1,), (2,)], [0, 1, 1, 1, 1], False),
            ([(1,), (6,)], [0, 0, 1, 1, 1], False),
            ([(1.5,), (22 / 3,)], [0, 0, 0, 1, 1], False),
            ([(7 / 3,), (9,)], [0, 0, 0, 1, 1], True),
        ]
        for limit, (centers, labels, converged) in enumerate(expected):
            result = kmeans(LINE, 2, [(1,), (2,)], max_steps=limit)
            self.assertCenters(result.centers, centers)
            self.assertEqual(result.labels, labels)
            self.assertEqual((result.steps, result.converged), (limit, converged))
            self.assertAlmostEqual(result.cost, sum(
                dist2(p, centers[label]) for p, label in zip(LINE, labels)))

    def test_one_cluster_is_the_mean(self):
        result = kmeans([(1, 2), (3, 6), (8, 1)], 1)
        self.assertCenters(result.centers, [(4, 3)])
        self.assertEqual(result.labels, [0, 0, 0])

    def test_k_equals_n(self):
        result = kmeans([(3, 1), (4, 1), (5, 9)], 3)
        self.assertEqual(result.cost, 0)
        self.assertEqual(sorted(result.labels), [0, 1, 2])

    def test_single_point(self):
        result = kmeans([(-7.5,)], 1)
        self.assertCenters(result.centers, [(-7.5,)])
        self.assertEqual(result.cost, 0)

    def test_repeated_points_leave_a_cluster_empty(self):
        for rule in ("keep", "farthest"):
            result = kmeans([(5, 5)] * 3, 2, empty=rule)
            self.assertEqual(result.labels, [0, 0, 0])
            self.assertCenters(result.centers, [(5, 5), (5, 5)])
            self.assertTrue(result.converged)

    def test_inputs_are_not_changed(self):
        points = [[0.0, 1.0], [4.0, 5.0], [9.0, 9.0]]
        centers = [[0.0, 0.0], [9.0, 9.0]]
        kmeans(points, 2, centers)
        mini_batch_step(points, centers, [0, 0])
        self.assertEqual(points, [[0.0, 1.0], [4.0, 5.0], [9.0, 9.0]])
        self.assertEqual(centers, [[0.0, 0.0], [9.0, 9.0]])

    def test_same_seed_same_result(self):
        rng = random.Random(5)
        points = [(rng.random(), rng.random()) for _ in range(40)]
        self.assertEqual(kmeans(points, 4, seed=3), kmeans(points, 4, seed=3))

    def test_random_start_uses_k_different_positions(self):
        points = [(i,) for i in range(6)]
        starts = set()
        for seed in range(60):
            centers = kmeans(points, 3, max_steps=0, seed=seed).centers
            self.assertEqual(len(set(centers)), 3)
            self.assertTrue(set(centers) <= set(points))
            starts.add(frozenset(centers))
        self.assertGreater(len(starts), 1)

    def test_exact_ties_with_negative_and_fraction_values(self):
        third = Fraction(1, 3)
        self.assertEqual(assign_points([(0,)], [(third,), (-third,)]), [0])
        self.assertEqual(assign_points([(0,)], [(-third,), (third,)]), [0])
        # The last center is a copy of the first one, so it never wins a point.
        result = kmeans([(-4,), (-2,), (6,)], 3, [(-3,), (6,), (-3,)])
        self.assertEqual(result.labels, [0, 0, 1])
        self.assertCenters(result.centers, [(-3,), (6,), (-3,)])

    def test_building_blocks(self):
        self.assertEqual(assign_points([(0,), (5,), (9,)], [(0,), (10,)]), [0, 0, 1])
        self.assertEqual(assign_points([(1, 1)], [(3, 3), (0, 1), (1, 0)]), [1])
        self.assertCenters(update_centers([(0, 0), (2, 4)], [1, 1], [(7, 7), (0, 0)]),
                           [(7, 7), (1, 2)])
        self.assertEqual(clustering_cost([(0, 0), (3, 4)], [0, 0], [(0, 0)]), 25)

    def test_matches_slow_version_exactly(self):
        rng = random.Random(86)
        empties = 0
        for _ in range(1500):
            points, k, centers = random_case(rng)
            limit = rng.choice([0, 1, 2, 100])
            for rule in ("keep", "farthest"):
                result = kmeans(points, k, centers, max_steps=limit, empty=rule)
                want = slow_kmeans(points, centers, limit, rule)
                self.assertEqual(tuple(result[:2]) + tuple(result[3:]), want)
                self.assertEqual(result.cost, sum(
                    dist2(p, want[0][j]) for p, j in zip(points, want[1])))
                empties += len(set(result.labels)) < k
        self.assertGreater(empties, 50)  # the cases do reach the empty-cluster rule

    def test_cost_never_rises_and_never_beats_the_optimum(self):
        rng = random.Random(87)
        for _ in range(60):
            points, k, centers = random_case(rng, max_n=6)
            k, centers = min(k, 3), centers[:3]
            optimum = best_possible_cost(points, k)
            for rule in ("keep", "farthest"):
                last = None
                for limit in range(50):
                    result = kmeans(points, k, centers, max_steps=limit, empty=rule)
                    if last is not None:
                        self.assertLessEqual(result.cost, last)
                    self.assertGreaterEqual(result.cost, optimum)
                    last = result.cost
                    if result.converged:
                        break
                self.assertTrue(result.converged)

    def test_float_fixed_point(self):
        rng = random.Random(88)
        points = [(rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)) for _ in range(300)]
        result = kmeans(points, 5, seed=1, max_steps=1000)
        self.assertTrue(result.converged)
        for j, center in enumerate(result.centers):
            cluster = [p for p, label in zip(points, result.labels) if label == j]
            if cluster:
                self.assertCenters([center], [[sum(c) / len(cluster) for c in zip(*cluster)]])
        for p, label in zip(points, result.labels):
            nearest = min(dist2(p, c) for c in result.centers)
            self.assertAlmostEqual(dist2(p, result.centers[label]), nearest)


class TestFixedIterations(Base):
    def test_labels_after_each_iteration_count(self):
        expected = {0: [0, 1, 1, 1, 1], 1: [0, 0, 1, 1, 1], 2: [0, 0, 0, 1, 1],
                    3: [0, 0, 0, 1, 1], 50: [0, 0, 0, 1, 1]}
        for iterations, labels in expected.items():
            self.assertEqual(kmeans_fixed_iterations(LINE, 2, [(1,), (2,)], iterations), labels)

    def test_bad_start_ties_and_empty_cluster(self):
        self.assertEqual(kmeans_fixed_iterations(SQUARE, 2, [(0, 0), (0, 2)], 5), [0, 1, 0, 1])
        self.assertEqual(kmeans_fixed_iterations([(0,), (2,), (4,)], 2, [(0,), (4,)], 1), [0, 0, 1])
        # Center 1 gets no point, so it stays at 100 and never divides by zero.
        self.assertEqual(kmeans_fixed_iterations([(0,), (1,), (10,)], 2, [(0,), (100,)], 4),
                         [0, 0, 0])
        # Center 0 starts empty at -50 and must still be there after the update.
        self.assertEqual(kmeans_fixed_iterations([(0,), (8,)], 2, [(-50,), (1,)], 1), [1, 1])
        self.assertEqual(kmeans_fixed_iterations([(5, 5)] * 3, 2, [(5, 5), (5, 5)], 3), [0, 0, 0])

    def test_matches_slow_version_without_early_stop(self):
        rng = random.Random(92)
        for _ in range(800):
            points, k, centers = random_case(rng)
            iterations = rng.randint(0, 6)
            current = list(centers)
            for done in range(iterations + 1):
                labels = [min(range(k), key=lambda j: (dist2(p, current[j]), j)) for p in points]
                if done < iterations:
                    for j in range(k):
                        cluster = [p for p, label in zip(points, labels) if label == j]
                        if cluster:
                            current[j] = mean(cluster)
            self.assertEqual(kmeans_fixed_iterations(points, k, centers, iterations), labels)

    def test_inputs_are_not_changed(self):
        points = [[0.0], [1.0], [10.0]]
        centers = [[0.0], [1.0]]
        kmeans_fixed_iterations(points, 2, centers, 3)
        self.assertEqual(points, [[0.0], [1.0], [10.0]])
        self.assertEqual(centers, [[0.0], [1.0]])

    def test_bad_input(self):
        good = [(1,), (2,)]
        bad = [([], 1, good[:1], 1), (LINE, 0, [], 1), (LINE, 6, good * 3, 1),
               (LINE, 2, None, 1), (LINE, 2, [(1,)], 1), (LINE, 2, good + [(3,)], 1),
               (LINE, 2, [(1, 1), (2, 2)], 1), (LINE, 2, good, -1),
               (LINE, 2, good, 1.5), (LINE, 2, good, True), (LINE, 2, good, None)]
        for arguments in bad:
            with self.assertRaises(ValueError, msg=str(arguments)):
                kmeans_fixed_iterations(*arguments)


class TestFarthestRule(Base):
    def test_distance_ties_use_the_lowest_point_index(self):
        # The mean is 5, and points 1 and 2 are both 5 away from it.
        moved = update_centers([(5,), (10,), (0,)], [0, 0, 0], [(5,), (99,)], "farthest")
        self.assertCenters(moved, [(5,), (10,)])

    def test_two_empty_clusters_take_two_points(self):
        moved = update_centers([(0,), (4,), (11,)], [1, 1, 1],
                               [(90,), (0,), (99,)], "farthest")
        self.assertCenters(moved, [(11,), (5,), (0,)])

    def test_empty_clusters_remain_only_when_values_run_out(self):
        rng = random.Random(89)
        for _ in range(400):
            points, k, centers = random_case(rng, side=2)
            result = kmeans(points, k, centers, max_steps=10_000, empty="farthest")
            self.assertTrue(result.converged)
            self.assertEqual(len(set(result.labels)), min(k, len(set(points))))


class TestPlusPlus(Base):
    def test_covers_distinct_values_first(self):
        points = [(0,), (0,), (0,), (3,), (3,), (8,)]
        for seed in range(200):
            self.assertEqual(set(kmeans_plus_plus(points, 3, seed)), {(0,), (3,), (8,)})

    def test_more_centers_than_values(self):
        # Once every value is chosen, each unused position must still be used once.
        for seed in range(60):
            centers = kmeans_plus_plus([(1,), (1,), (2,), (2,)], 4, seed)
            self.assertEqual(sorted(centers), [(1,), (1,), (2,), (2,)])

    def test_squared_distance_weights(self):
        # From 0 the weights are 1 and 9, from 1 they are 1 and 4, from 3 they are 9 and 4.
        trials = 6000
        seen = Counter(frozenset(c[0] for c in kmeans_plus_plus([(0,), (1,), (3,)], 2, s))
                       for s in range(trials))
        expected = {
            frozenset((0, 1)): (1 / 10 + 1 / 5) / 3,
            frozenset((0, 3)): (9 / 10 + 9 / 13) / 3,
            frozenset((1, 3)): (4 / 5 + 4 / 13) / 3,
        }
        self.assertEqual(set(seen), set(expected))
        for pair, probability in expected.items():
            self.assertAlmostEqual(seen[pair] / trials, probability, delta=0.03)

    def test_same_seed_same_centers(self):
        points = [(i, i * i % 7) for i in range(20)]
        self.assertEqual(kmeans_plus_plus(points, 5, 4), kmeans_plus_plus(points, 5, 4))


class TestRestarts(Base):
    def test_keeps_the_cheapest_run(self):
        # About one start in ten leads to the bad split, which costs 16.
        rectangle = [(0, 0), (0, 2), (4, 0), (4, 2)]
        for seed in range(60):
            self.assertAlmostEqual(kmeans_restarts(rectangle, 2, 12, seed=seed).cost, 4)

    def test_reaches_the_optimum_on_separated_groups(self):
        points = as_fractions([(0, 0), (1, 0), (0, 1), (20, 0), (21, 1), (0, 30), (1, 31)])
        result = kmeans_restarts(points, 3, 20)
        self.assertEqual(result.cost, best_possible_cost(points, 3))
        self.assertEqual(result.cost, clustering_cost(points, result.labels, result.centers))


class TestMiniBatch(Base):
    def test_one_batch_by_hand(self):
        centers, counts = mini_batch_step([(2,), (4,), (12,)], [(0,), (10,)], [1, 0])
        self.assertCenters(centers, [(2,), (12,)])
        self.assertEqual(counts, [3, 1])

    def test_labels_are_fixed_before_centers_move(self):
        # The first point pulls center 0 to 4. The point 5 must still go to center 0 or 1
        # by the old centers 0 and 9, so it goes to center 1.
        centers, counts = mini_batch_step([(4,), (5,)], [(0,), (9,)], [0, 0])
        self.assertCenters(centers, [(4,), (5,)])
        self.assertEqual(counts, [1, 1])

    def test_full_batch_from_zero_counts_is_one_lloyd_update(self):
        rng = random.Random(90)
        for _ in range(300):
            points, k, centers = random_case(rng)
            labels = [min(range(k), key=lambda j: (dist2(p, centers[j]), j)) for p in points]
            moved, counts = mini_batch_step(points, centers, [0] * k)
            self.assertEqual(moved, update_centers(points, labels, centers))
            self.assertEqual(counts, [labels.count(j) for j in range(k)])

    def test_finds_separated_groups(self):
        rng = random.Random(91)
        points = [(rng.gauss(100 * (i % 3), 1), rng.gauss(0, 1)) for i in range(300)]
        centers, labels = mini_batch_kmeans(points, 3, 30, 40, [(5, 5), (90, 5), (220, 5)])
        self.assertEqual(labels, [i % 3 for i in range(300)])
        for j, center in enumerate(centers):
            self.assertLess(dist2(center, (100 * j, 0)), 1)

    def test_batches_are_random_samples(self):
        points = [(i,) for i in range(50)]
        seen = {mini_batch_kmeans(points, 1, 1, 1, [(0,)], seed)[0][0] for seed in range(40)}
        self.assertGreater(len(seen), 5)

    def test_counts_carry_over_between_steps(self):
        # With one center and batches of one point, the center is the mean of all draws.
        # If the counts restarted in each step, it would jump to the last draw, 0 or 100.
        for seed in range(10):
            centers, _ = mini_batch_kmeans([(0,), (100,)], 1, 1, 1000, [(7,)], seed)
            self.assertAlmostEqual(centers[0][0], 50, delta=10)

    def test_zero_steps_and_large_batch(self):
        centers, labels = mini_batch_kmeans(LINE, 2, 5, 0, [(1,), (2,)])
        self.assertCenters(centers, [(1,), (2,)])
        self.assertEqual(labels, [0, 1, 1, 1, 1])
        centers, _ = mini_batch_kmeans(LINE, 1, 1000, 1)  # the batch is capped at n points
        self.assertCenters(centers, [(5,)])


class TestValidation(unittest.TestCase):
    def reject(self, function, *args, **kwargs):
        with self.assertRaises(ValueError, msg=f"{function.__name__} {args} {kwargs}"):
            function(*args, **kwargs)

    def test_bad_points(self):
        for points in ([], [()], [(1, 2), (3,)], [("1",)], [(True,)], [(None,)],
                       [(float("nan"),)], [(float("inf"),)]):
            self.reject(kmeans, points, 1)
            self.reject(kmeans_plus_plus, points, 1)
            self.reject(assign_points, points, [(0,)])

    def test_bad_k(self):
        for k in (0, -1, 6, 2.0, True, "2", None):
            self.reject(kmeans, LINE, k)
            self.reject(kmeans_plus_plus, LINE, k)
            self.reject(kmeans_restarts, LINE, k)
            self.reject(mini_batch_kmeans, LINE, k, 2, 2)

    def test_bad_centers(self):
        for centers in ([], [(1,)], [(1,), (2,), (3,)], [(1, 1), (2, 2)], [(1,), (float("nan"),)]):
            self.reject(kmeans, LINE, 2, centers)
            self.reject(mini_batch_kmeans, LINE, 2, 2, 2, centers)

    def test_bad_options(self):
        self.reject(kmeans, LINE, 2, max_steps=-1)
        self.reject(kmeans, LINE, 2, max_steps=1.5)
        self.reject(kmeans, LINE, 2, empty="drop")
        self.reject(update_centers, LINE, [0] * 5, [(0,)], "drop")
        self.reject(kmeans_restarts, LINE, 2, 0)
        self.reject(mini_batch_kmeans, LINE, 2, 0, 5)
        self.reject(mini_batch_kmeans, LINE, 2, 5, -1)
        self.reject(mini_batch_step, LINE, [(0,), (1,)], [0])
        self.reject(mini_batch_step, LINE, [(0,), (1,)], [0, -1])

    def test_bad_labels(self):
        for labels in ([0, -1], [0, 2], [0], [0, 1, 1], [0, 1.0], [0, True]):
            self.reject(update_centers, [(0,), (1,)], labels, [(0,), (1,)])
            self.reject(clustering_cost, [(0,), (1,)], labels, [(0,), (1,)])


class TestAdversarial(Base):
    def test_rows_that_are_not_sequences(self):
        for rows in ([1, 2], [None], [(1,), 2]):
            with self.assertRaises(ValueError):
                assign_points(rows, [(0,)])
            with self.assertRaises(ValueError):
                kmeans(rows, 1)
        with self.assertRaises(ValueError):
            kmeans([(1,), (2,)], 2, [1, 2])

    def test_the_lower_index_wins_every_way(self):
        # Four centers at the same distance, then duplicates of the winner.
        ring = [(0, 1), (1, 0), (0, -1), (-1, 0)]
        for shift in range(4):
            centers = ring[shift:] + ring[:shift]
            self.assertEqual(assign_points([(0, 0)], centers), [0])
        self.assertEqual(assign_points([(3,)], [(9,), (3,), (3,)]), [1])

    def test_far_negative_values_stay_exact(self):
        low = -10**6
        points = [(Fraction(low),), (Fraction(low + 1),), (Fraction(-low),)]
        result = kmeans(points, 2, [(Fraction(0),), (Fraction(1),)])
        self.assertEqual(result.labels, [0, 0, 1])
        self.assertEqual(result.centers, [(Fraction(2 * low + 1, 2),), (Fraction(-low),)])
        self.assertEqual(result.cost, Fraction(1, 2))


if __name__ == "__main__":
    unittest.main()
