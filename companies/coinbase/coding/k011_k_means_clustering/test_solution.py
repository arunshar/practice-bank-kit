"""Tests for k011. Random choices are tested by their properties, never by exact draws."""
import itertools
import math
import random
import unittest
from collections import Counter
from fractions import Fraction

from solution import (
    assign_points,
    clustering_cost,
    kmeans,
    kmeans_plus_plus,
    kmeans_restarts,
    kmedoids,
    mini_batch_kmeans,
    mini_batch_step,
    reseed_empty,
    update_centers,
)

SQUARE = [(0, 0), (0, 2), (10, 0), (10, 2)]
LINE = [(1,), (2,), (4,), (7,), (11,)]


# ------------------------------------------------------------ test helpers

def as_fractions(rows):
    return [tuple(Fraction(v) for v in row) for row in rows]


def dist2(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b))


def dist(a, b):
    """The provided function. The square root of equal exact sums is equal, so ties stay exact."""
    return math.sqrt(dist2(a, b))


def manhattan(a, b):
    return sum(abs(x - y) for x, y in zip(a, b))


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
        result = kmeans(SQUARE, 2, dist, [(0, 0), (10, 0)])
        self.assertCenters(result.centers, [(0, 1), (10, 1)])
        self.assertEqual(result.labels, [0, 0, 1, 1])
        self.assertAlmostEqual(result.cost, 4)
        self.assertEqual((result.steps, result.converged), (1, True))

    def test_example_2_bad_start_is_a_worse_fixed_point(self):
        result = kmeans(SQUARE, 2, dist, [(0, 0), (0, 2)])
        self.assertCenters(result.centers, [(5, 0), (5, 2)])
        self.assertEqual(result.labels, [0, 1, 0, 1])
        self.assertAlmostEqual(result.cost, 100)
        self.assertTrue(result.converged)

    def test_example_3_several_steps(self):
        result = kmeans(LINE, 2, dist, [(1,), (2,)])
        self.assertCenters(result.centers, [(7 / 3,), (9,)])
        self.assertEqual(result.labels, [0, 0, 0, 1, 1])
        self.assertAlmostEqual(result.cost, 38 / 3)
        self.assertEqual((result.steps, result.converged), (3, True))

    def test_example_4_tie_goes_to_the_lower_index(self):
        result = kmeans([(0,), (2,), (4,)], 2, dist, [(0,), (4,)])
        self.assertCenters(result.centers, [(1,), (4,)])
        self.assertEqual(result.labels, [0, 0, 1])

    def test_example_5_empty_cluster_keeps_its_center(self):
        result = kmeans([(0,), (1,), (10,)], 2, dist, [(0,), (100,)])
        self.assertCenters(result.centers, [(11 / 3,), (100,)])
        self.assertEqual(result.labels, [0, 0, 0])
        self.assertAlmostEqual(result.cost, 182 / 3)

    def test_example_5_with_the_farthest_rule(self):
        result = kmeans([(0,), (1,), (10,)], 2, dist, [(0,), (100,)], empty="farthest")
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
            result = kmeans(LINE, 2, dist, [(1,), (2,)], max_steps=limit)
            self.assertCenters(result.centers, centers)
            self.assertEqual(result.labels, labels)
            self.assertEqual((result.steps, result.converged), (limit, converged))
            self.assertAlmostEqual(result.cost, sum(
                dist2(p, centers[label]) for p, label in zip(LINE, labels)))

    def test_one_cluster_is_the_mean(self):
        result = kmeans([(1, 2), (3, 6), (8, 1)], 1, dist)
        self.assertCenters(result.centers, [(4, 3)])
        self.assertEqual(result.labels, [0, 0, 0])

    def test_k_equals_n(self):
        result = kmeans([(3, 1), (4, 1), (5, 9)], 3, dist)
        self.assertEqual(result.cost, 0)
        self.assertEqual(sorted(result.labels), [0, 1, 2])

    def test_single_point(self):
        result = kmeans([(-7.5,)], 1, dist)
        self.assertCenters(result.centers, [(-7.5,)])
        self.assertEqual(result.cost, 0)

    def test_repeated_points_leave_a_cluster_empty(self):
        for rule in ("keep", "farthest"):
            result = kmeans([(5, 5)] * 3, 2, dist, empty=rule)
            self.assertEqual(result.labels, [0, 0, 0])
            self.assertCenters(result.centers, [(5, 5), (5, 5)])
            self.assertTrue(result.converged)

    def test_inputs_are_not_changed(self):
        points = [[0.0, 1.0], [4.0, 5.0], [9.0, 9.0]]
        centers = [[0.0, 0.0], [9.0, 9.0]]
        kmeans(points, 2, dist, centers)
        mini_batch_step(points, centers, [0, 0], dist)
        self.assertEqual(points, [[0.0, 1.0], [4.0, 5.0], [9.0, 9.0]])
        self.assertEqual(centers, [[0.0, 0.0], [9.0, 9.0]])

    def test_same_seed_same_result(self):
        rng = random.Random(5)
        points = [(rng.random(), rng.random()) for _ in range(40)]
        self.assertEqual(kmeans(points, 4, dist, seed=3), kmeans(points, 4, dist, seed=3))

    def test_random_start_uses_k_different_positions(self):
        points = [(i,) for i in range(6)]
        starts = set()
        for seed in range(60):
            centers = kmeans(points, 3, dist, max_steps=0, seed=seed).centers
            self.assertEqual(len(set(centers)), 3)
            self.assertTrue(set(centers) <= set(points))
            starts.add(frozenset(centers))
        self.assertGreater(len(starts), 1)

    def test_exact_ties_with_negative_and_fraction_values(self):
        third = Fraction(1, 3)
        self.assertEqual(assign_points([(0,)], [(third,), (-third,)], dist), [0])
        self.assertEqual(assign_points([(0,)], [(-third,), (third,)], dist), [0])
        # The last center is a copy of the first one, so it never wins a point.
        result = kmeans([(-4,), (-2,), (6,)], 3, dist, [(-3,), (6,), (-3,)])
        self.assertEqual(result.labels, [0, 0, 1])
        self.assertCenters(result.centers, [(-3,), (6,), (-3,)])

    def test_building_blocks(self):
        self.assertEqual(assign_points([(0,), (5,), (9,)], [(0,), (10,)], dist), [0, 0, 1])
        self.assertEqual(assign_points([(1, 1)], [(3, 3), (0, 1), (1, 0)], dist), [1])
        self.assertCenters(update_centers([(0, 0), (2, 4)], [1, 1], [(7, 7), (0, 0)]),
                           [(7, 7), (1, 2)])
        self.assertEqual(clustering_cost([(0, 0), (3, 4)], [0, 0], [(0, 0)], dist), 25)

    def test_matches_slow_version_exactly(self):
        rng = random.Random(86)
        empties = 0
        for _ in range(1500):
            points, k, centers = random_case(rng)
            limit = rng.choice([0, 1, 2, 100])
            for rule in ("keep", "farthest"):
                result = kmeans(points, k, dist, centers, max_steps=limit, empty=rule)
                want = slow_kmeans(points, centers, limit, rule)
                self.assertEqual(tuple(result[:2]) + tuple(result[3:]), want)
                self.assertAlmostEqual(result.cost, sum(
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
                    result = kmeans(points, k, dist, centers, max_steps=limit, empty=rule)
                    if last is not None:
                        self.assertLessEqual(result.cost, last + 1e-9)
                    self.assertGreaterEqual(result.cost, optimum - 1e-9)
                    last = result.cost
                    if result.converged:
                        break
                self.assertTrue(result.converged)

    def test_float_fixed_point(self):
        rng = random.Random(88)
        points = [(rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)) for _ in range(300)]
        result = kmeans(points, 5, dist, seed=1, max_steps=1000)
        self.assertTrue(result.converged)
        for j, center in enumerate(result.centers):
            cluster = [p for p, label in zip(points, result.labels) if label == j]
            if cluster:
                self.assertCenters([center], [[sum(c) / len(cluster) for c in zip(*cluster)]])
        for p, label in zip(points, result.labels):
            nearest = min(dist2(p, c) for c in result.centers)
            self.assertAlmostEqual(dist2(p, result.centers[label]), nearest)


class TestProvidedDistance(Base):
    def test_the_function_decides_the_label(self):
        # From (0, 0): dist gives 4.24 and 5, and manhattan gives 6 and 5.
        centers = [(3, 3), (0, 5)]
        self.assertEqual(assign_points([(0, 0)], centers, dist), [0])
        self.assertEqual(assign_points([(0, 0)], centers, manhattan), [1])
        self.assertEqual(kmeans([(0, 0), (0, 0)], 2, manhattan, centers, max_steps=0).labels, [1, 1])

    def test_the_cost_squares_the_returned_value(self):
        self.assertEqual(clustering_cost([(0, 0), (1, 1)], [0, 0], [(3, 3)], manhattan), 36 + 16)

    def test_the_point_is_the_first_argument(self):
        seen = set()

        def spy(a, b):
            seen.add((tuple(a), tuple(b)))
            return dist(a, b)

        assign_points([(1,), (2,)], [(8,), (9,)], spy)
        self.assertEqual(seen, {((1,), (8,)), ((1,), (9,)), ((2,), (8,)), ((2,), (9,))})

    def test_a_squared_function_changes_the_cost_and_not_the_clusters(self):
        rng = random.Random(92)
        for _ in range(200):
            points, k, centers = random_case(rng)
            plain = kmeans(points, k, dist, centers)
            squared = kmeans(points, k, dist2, centers)
            self.assertEqual((plain.centers, plain.labels, plain.steps),
                             (squared.centers, squared.labels, squared.steps))
        self.assertAlmostEqual(kmeans(SQUARE, 2, dist2, [(0, 0), (0, 2)]).cost, 2500)

    def test_number_of_calls(self):
        calls = []

        def counted(a, b):
            calls.append(1)
            return dist(a, b)

        result = kmeans(LINE, 2, counted, [(1,), (2,)])
        self.assertEqual(len(calls), (result.steps + 1) * 5 * 2 + 5)

    def test_library_distance(self):
        self.assertEqual(kmeans(SQUARE, 2, math.dist, [(0, 0), (10, 0)]).labels, [0, 0, 1, 1])


class TestFarthestRule(Base):
    def test_distance_ties_use_the_lowest_point_index(self):
        # The mean is 5, and points 1 and 2 are both 5 away from it.
        moved = reseed_empty([(5,), (10,), (0,)], [0, 0, 0], [(5,), (99,)], dist)
        self.assertCenters(moved, [(5,), (10,)])

    def test_two_empty_clusters_take_two_points(self):
        points, labels = [(0,), (4,), (11,)], [1, 1, 1]
        centers = update_centers(points, labels, [(90,), (0,), (99,)])
        self.assertCenters(centers, [(90,), (5,), (99,)])
        moved = reseed_empty(points, labels, centers, dist)
        self.assertCenters(moved, [(11,), (5,), (0,)])

    def test_no_move_without_an_empty_cluster_or_a_positive_distance(self):
        points = [(0,), (4,)]
        self.assertCenters(reseed_empty(points, [0, 1], [(1,), (9,)], dist), [(1,), (9,)])
        self.assertCenters(reseed_empty([(3,), (3,)], [0, 0], [(3,), (8,)], dist), [(3,), (8,)])

    def test_far_is_measured_with_the_provided_function(self):
        # From (0, 0), the point (3, 3) is nearer than (0, 5) by dist and farther by manhattan.
        points, centers = [(3, 3), (0, 5)], [(0, 0), (50, 50)]
        self.assertCenters(reseed_empty(points, [0, 0], centers, dist), [(0, 0), (0, 5)])
        self.assertCenters(reseed_empty(points, [0, 0], centers, manhattan), [(0, 0), (3, 3)])

    def test_empty_clusters_remain_only_when_values_run_out(self):
        rng = random.Random(89)
        for _ in range(400):
            points, k, centers = random_case(rng, side=2)
            result = kmeans(points, k, dist, centers, max_steps=10_000, empty="farthest")
            self.assertTrue(result.converged)
            self.assertEqual(len(set(result.labels)), min(k, len(set(points))))


    def test_rounded_means_can_cycle_until_the_step_limit(self):
        # The float mean of three copies of 0.1 is not 0.1, so the empty center keeps moving.
        points = [(0.1,)] * 3
        result = kmeans(points, 2, dist, points[:2], max_steps=25, empty="farthest")
        self.assertEqual((result.steps, result.converged), (25, False))
        self.assertAlmostEqual(result.cost, 0)
        self.assertEqual(result.labels, assign_points(points, result.centers, dist))
        exact = [(Fraction(1, 10),)] * 3
        self.assertTrue(kmeans(exact, 2, dist, exact[:2], empty="farthest").converged)


class TestPlusPlus(Base):
    def test_a_tiny_distance_still_beats_a_repeated_point(self):
        points = [(0,), (0,), (0,), (0.01,)]
        for seed in range(80):
            self.assertEqual(set(kmeans_plus_plus(points, 2, dist, seed)), {(0,), (0.01,)})

    def test_the_weight_of_the_third_center(self):
        # After 0 and 100, the weights of 102 and 104 are 4 and 16.
        points = [(0,), (100,), (102,), (104,)]
        third = [c[2] for c in (kmeans_plus_plus(points, 3, dist, s) for s in range(9000))
                 if c[:2] == [(0,), (100,)]]
        self.assertGreater(len(third), 400)
        self.assertAlmostEqual(third.count((102,)) / len(third), 0.2, delta=0.06)

    def test_covers_distinct_values_first(self):
        points = [(0,), (0,), (0,), (3,), (3,), (8,)]
        for seed in range(200):
            self.assertEqual(set(kmeans_plus_plus(points, 3, dist, seed)), {(0,), (3,), (8,)})

    def test_more_centers_than_values(self):
        # Once every value is chosen, each unused position must still be used once.
        for seed in range(60):
            centers = kmeans_plus_plus([(1,), (1,), (2,), (2,)], 4, dist, seed)
            self.assertEqual(sorted(centers), [(1,), (1,), (2,), (2,)])

    def test_squared_distance_weights(self):
        # From 0 the weights are 1 and 9, from 1 they are 1 and 4, from 3 they are 9 and 4.
        trials = 6000
        seen = Counter(frozenset(c[0] for c in kmeans_plus_plus([(0,), (1,), (3,)], 2, dist, s))
                       for s in range(trials))
        expected = {
            frozenset((0, 1)): (1 / 10 + 1 / 5) / 3,
            frozenset((0, 3)): (9 / 10 + 9 / 13) / 3,
            frozenset((1, 3)): (4 / 5 + 4 / 13) / 3,
        }
        self.assertEqual(set(seen), set(expected))
        for pair, probability in expected.items():
            self.assertAlmostEqual(seen[pair] / trials, probability, delta=0.03)

    def test_third_center_also_uses_squared_distances(self):
        values = [0, 2, 5, 11]
        expected = Counter()
        for i, j, m in itertools.permutations(range(4), 3):
            second = [(v - values[i]) ** 2 for v in values]
            third = [min(w, (v - values[j]) ** 2) for w, v in zip(second, values)]
            chance = second[j] / sum(second) * third[m] / sum(third) / 4
            expected[frozenset((values[i], values[j], values[m]))] += chance
        points, trials = [(v,) for v in values], 6000
        seen = Counter(frozenset(c[0] for c in kmeans_plus_plus(points, 3, dist, s))
                       for s in range(trials))
        for triple, probability in expected.items():
            self.assertAlmostEqual(seen[triple] / trials, probability, delta=0.03)

    def test_same_seed_same_centers(self):
        points = [(i, i * i % 7) for i in range(20)]
        self.assertEqual(kmeans_plus_plus(points, 5, dist, 4), kmeans_plus_plus(points, 5, dist, 4))


class TestRestarts(Base):
    def test_keeps_the_cheapest_run(self):
        # About one start in ten leads to the bad split, which costs 16.
        rectangle = [(0, 0), (0, 2), (4, 0), (4, 2)]
        for seed in range(60):
            self.assertAlmostEqual(kmeans_restarts(rectangle, 2, dist, 12, seed=seed).cost, 4)

    def test_reaches_the_optimum_on_separated_groups(self):
        points = as_fractions([(0, 0), (1, 0), (0, 1), (20, 0), (21, 1), (0, 30), (1, 31)])
        result = kmeans_restarts(points, 3, dist, 20)
        self.assertAlmostEqual(result.cost, best_possible_cost(points, 3))
        self.assertEqual(result.cost,
                         clustering_cost(points, result.labels, result.centers, dist))


    def test_the_earliest_run_wins_a_tie(self):
        # Good runs all cost 4 here, but the order of their centers can differ.
        different = 0
        for seed in range(60):
            first = kmeans_restarts(SQUARE, 2, dist, 1, seed=seed)
            best = kmeans_restarts(SQUARE, 2, dist, 6, seed=seed)
            if first.cost == best.cost:
                self.assertEqual(best, first)
                different += 1
        self.assertGreater(different, 40)


class TestMiniBatch(Base):
    def test_one_batch_by_hand(self):
        centers, counts = mini_batch_step([(2,), (4,), (12,)], [(0,), (10,)], [1, 0], dist)
        self.assertCenters(centers, [(2,), (12,)])
        self.assertEqual(counts, [3, 1])

    def test_labels_are_fixed_before_centers_move(self):
        # The first point pulls center 0 to 4. The point 5 must still go to center 0 or 1
        # by the old centers 0 and 9, so it goes to center 1.
        centers, counts = mini_batch_step([(4,), (5,)], [(0,), (9,)], [0, 0], dist)
        self.assertCenters(centers, [(4,), (5,)])
        self.assertEqual(counts, [1, 1])

    def test_full_batch_from_zero_counts_is_one_lloyd_update(self):
        rng = random.Random(90)
        for _ in range(300):
            points, k, centers = random_case(rng)
            labels = [min(range(k), key=lambda j: (dist2(p, centers[j]), j)) for p in points]
            moved, counts = mini_batch_step(points, centers, [0] * k, dist)
            self.assertEqual(moved, update_centers(points, labels, centers))
            self.assertEqual(counts, [labels.count(j) for j in range(k)])

    def test_finds_separated_groups(self):
        rng = random.Random(91)
        points = [(rng.gauss(100 * (i % 3), 1), rng.gauss(0, 1)) for i in range(300)]
        centers, labels = mini_batch_kmeans(points, 3, dist, 30, 40, [(5, 5), (90, 5), (220, 5)])
        self.assertEqual(labels, [i % 3 for i in range(300)])
        for j, center in enumerate(centers):
            self.assertLess(dist2(center, (100 * j, 0)), 1)

    def test_batches_are_random_samples(self):
        points = [(i,) for i in range(50)]
        seen = {mini_batch_kmeans(points, 1, dist, 1, 1, [(0,)], seed)[0][0] for seed in range(40)}
        self.assertGreater(len(seen), 5)

    def test_counts_carry_over_between_steps(self):
        # With one center and batches of one point, the center is the mean of all draws.
        # If the counts restarted in each step, it would jump to the last draw, 0 or 100.
        for seed in range(10):
            centers, _ = mini_batch_kmeans([(0,), (100,)], 1, dist, 1, 1000, [(7,)], seed)
            self.assertAlmostEqual(centers[0][0], 50, delta=10)

    def test_zero_steps_and_large_batch(self):
        centers, labels = mini_batch_kmeans(LINE, 2, dist, 5, 0, [(1,), (2,)])
        self.assertCenters(centers, [(1,), (2,)])
        self.assertEqual(labels, [0, 1, 1, 1, 1])
        centers, _ = mini_batch_kmeans(LINE, 1, dist, 1000, 1)  # the batch is capped at n points
        self.assertCenters(centers, [(5,)])


def slow_kmedoids(points, distance, medoids, max_steps):
    """A second implementation that works from a full distance table."""
    n, k = len(points), len(medoids)
    table = [[distance(p, q) for q in points] for p in points]
    medoids = list(medoids)

    def label_all():
        return [min(range(k), key=lambda j: (table[i][medoids[j]], j)) for i in range(n)]

    labels = label_all()
    for _ in range(max_steps):
        old = list(medoids)
        for j in range(k):
            group = [i for i in range(n) if labels[i] == j]
            if group:
                options = [medoids[j]] + group  # min keeps the first one on a tie
                medoids[j] = min(options, key=lambda c: sum(table[i][c] for i in group))
        labels = label_all()
        if medoids == old:
            break
    return medoids, labels, sum(table[i][medoids[labels[i]]] for i in range(n))


class TestKMedoids(Base):
    def test_example_6(self):
        self.assertEqual(kmedoids([(0,), (1,), (2,), (10,), (12,), (50,)], 2, manhattan, [0, 1]),
                         ([1, 4], [0, 0, 0, 1, 1, 1], 42))

    def test_zero_steps(self):
        self.assertEqual(kmedoids(LINE, 2, manhattan, [0, 1], max_steps=0),
                         ([0, 1], [0, 1, 1, 1, 1], 16))

    def test_the_current_medoid_survives_a_tie(self):
        self.assertEqual(kmedoids([(0,), (4,)], 1, manhattan, [1]), ([1], [0, 0], 4))
        # Positions 1 and 2 both total 6. Position 0 totals 10, so the lower of the two wins.
        self.assertEqual(kmedoids([(0,), (4,), (4,), (6,)], 1, manhattan, [0]), ([1], [0] * 4, 6))

    def test_works_without_coordinates(self):
        # Only the table has meaning. The one number in each point is a row of the table.
        table = [[0, 1, 9, 8], [1, 0, 7, 9], [9, 7, 0, 2], [8, 9, 2, 0]]
        rows = [(0,), (1,), (2,), (3,)]

        def lookup(a, b):
            return table[a[0]][b[0]]

        self.assertEqual(kmedoids(rows, 2, lookup, [1, 2]), ([1, 2], [0, 0, 1, 1], 3))
        # This start stops at a worse answer, because every pair is a tie for the medoid.
        self.assertEqual(kmedoids(rows, 2, lookup, [0, 1]), ([0, 1], [0, 1, 1, 0], 15))

    def test_matches_slow_version_and_never_beats_the_optimum(self):
        rng = random.Random(93)
        for _ in range(500):
            points, k, _ = random_case(rng)
            start = rng.sample(range(len(points)), k)
            for limit in (1, 2, 100):
                result = kmedoids(points, k, manhattan, start, max_steps=limit)
                self.assertEqual(tuple(result), slow_kmedoids(points, manhattan, start, limit))
            optimum = min(sum(min(manhattan(p, points[m]) for m in chosen) for p in points)
                          for chosen in itertools.combinations(range(len(points)), k))
            self.assertGreaterEqual(result.cost, optimum)

    def test_random_start(self):
        starts = {tuple(kmedoids(LINE, 2, dist, max_steps=0, seed=s).medoids) for s in range(40)}
        self.assertGreater(len(starts), 5)
        self.assertTrue(all(a != b for a, b in starts))
        self.assertEqual(kmedoids(LINE, 2, dist, seed=3), kmedoids(LINE, 2, dist, seed=3))


class TestValidation(unittest.TestCase):
    def reject(self, function, *args, **kwargs):
        with self.assertRaises(ValueError, msg=f"{function.__name__} {args} {kwargs}"):
            function(*args, **kwargs)

    def test_bad_points(self):
        for points in ([], [()], [(1, 2), (3,)], [("1",)], [(True,)], [(None,)],
                       [(float("nan"),)], [(float("inf"),)]):
            self.reject(kmeans, points, 1, dist)
            self.reject(kmeans_plus_plus, points, 1, dist)
            self.reject(assign_points, points, [(0,)], dist)

    def test_bad_k(self):
        for k in (0, -1, 6, 2.0, True, "2", None):
            self.reject(kmeans, LINE, k, dist)
            self.reject(kmeans_plus_plus, LINE, k, dist)
            self.reject(kmeans_restarts, LINE, k, dist)
            self.reject(mini_batch_kmeans, LINE, k, dist, 2, 2)

    def test_bad_centers(self):
        for centers in ([], [(1,)], [(1,), (2,), (3,)], [(1, 1), (2, 2)], [(1,), (float("nan"),)]):
            self.reject(kmeans, LINE, 2, dist, centers)
            self.reject(mini_batch_kmeans, LINE, 2, dist, 2, 2, centers)

    def test_bad_options(self):
        self.reject(kmeans, LINE, 2, dist, max_steps=-1)
        self.reject(kmeans, LINE, 2, dist, max_steps=1.5)
        self.reject(kmeans, LINE, 2, dist, empty="drop")
        self.reject(kmeans_restarts, LINE, 2, dist, 0)
        self.reject(mini_batch_kmeans, LINE, 2, dist, 0, 5)
        self.reject(mini_batch_kmeans, LINE, 2, dist, 5, -1)
        self.reject(mini_batch_step, LINE, [(0,), (1,)], [0], dist)
        self.reject(mini_batch_step, LINE, [(0,), (1,)], [0, -1], dist)

    def test_bad_labels(self):
        for labels in ([0, -1], [0, 2], [0], [0, 1, 1], [0, 1.0], [0, True]):
            self.reject(update_centers, [(0,), (1,)], labels, [(0,), (1,)])
            self.reject(clustering_cost, [(0,), (1,)], labels, [(0,), (1,)], dist)
            self.reject(reseed_empty, [(0,), (1,)], labels, [(0,), (1,)], dist)

    def test_bad_distance_results(self):
        for value in (float("nan"), float("inf"), -1, -0.5, None, True, "3"):
            def broken(a, b, value=value):
                return value
            self.reject(assign_points, LINE, [(0,), (1,)], broken)
            self.reject(kmeans, LINE, 2, broken)
            self.reject(kmedoids, LINE, 2, broken)

    def test_distance_must_be_callable(self):
        for bad in (None, 2, "euclidean"):
            self.reject(assign_points, LINE, [(0,)], bad)
            self.reject(clustering_cost, LINE, [0] * 5, [(0,)], bad)
            self.reject(reseed_empty, LINE, [0] * 5, [(0,)], bad)
            self.reject(kmeans, LINE, 2, bad)
            self.reject(kmeans_plus_plus, LINE, 1, bad)
            self.reject(kmeans_restarts, LINE, 2, bad)
            self.reject(mini_batch_kmeans, LINE, 2, bad, 1, 0)
            self.reject(kmedoids, LINE, 2, bad)

    def test_bad_medoids(self):
        for start in ([0], [0, 1, 2], [0, 5], [0, -1], [1, 1], [0, 1.0], [0, True]):
            self.reject(kmedoids, LINE, 2, dist, start)
        self.reject(kmedoids, LINE, 6, dist)
        self.reject(kmedoids, LINE, 0, dist)
        self.reject(kmedoids, LINE, 2, dist, [0, 1], -1)


if __name__ == "__main__":
    unittest.main()
