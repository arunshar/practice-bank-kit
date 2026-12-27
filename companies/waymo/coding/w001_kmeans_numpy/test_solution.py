"""Tests for w001. Run with: practicebank test w001 --target solution"""
import itertools
import math
import random
import unittest

import numpy as np

from solution import (
    assign_labels,
    kmeans,
    kmeans_from,
    kmeans_plus_plus,
    kmeans_plus_plus_start,
    kmeans_second_way,
    update_centroids,
)

LINE = [[0.0], [2.0], [10.0], [12.0]]
RECTANGLE = [[0.0, 0.0], [0.0, 1.0], [4.0, 0.0], [4.0, 1.0]]


# ---------- plain Python reference, with loops on purpose ----------

def slow_sq(a, b):
    return sum((p - q) ** 2 for p, q in zip(a, b))


def slow_assign(points, centers):
    labels = []
    for p in points:
        dists = [slow_sq(p, c) for c in centers]
        labels.append(dists.index(min(dists)))
    return labels


def slow_update(points, labels, k):
    groups = [[p for p, lab in zip(points, labels) if lab == j] for j in range(k)]
    means = [[sum(col) / len(g) for col in zip(*g)] if g else None for g in groups]
    real = [m for m in means if m is not None]
    far = sorted(range(len(points)), key=lambda i: (-min(slow_sq(points[i], m) for m in real), i))
    spare = iter(far)
    return [m if m is not None else list(points[next(spare)]) for m in means]


def slow_kmeans(points, start, n_iter):
    centers = [list(c) for c in start]
    labels = slow_assign(points, centers)
    for _ in range(n_iter):
        centers = slow_update(points, labels, len(centers))
        new = slow_assign(points, centers)
        if new == labels:
            break
        labels = new
    return centers, labels


def slow_sse(points, centers, labels):
    return sum(slow_sq(p, centers[lab]) for p, lab in zip(points, labels))


def best_sse(points, k):
    """Smallest cost over every labeling. Only for tiny inputs."""
    best = math.inf
    for labels in itertools.product(range(k), repeat=len(points)):
        cost = 0.0
        for j in range(k):
            group = [p for p, lab in zip(points, labels) if lab == j]
            if group:
                mean = [sum(col) / len(group) for col in zip(*group)]
                cost += sum(slow_sq(p, mean) for p in group)
        best = min(best, cost)
    return best


def random_points(rng, n, d):
    return [[rng.gauss(0, 3) for _ in range(d)] for _ in range(n)]


def rows(array):
    return sorted(tuple(r) for r in np.asarray(array).tolist())


class ExampleTests(unittest.TestCase):
    def test_example_1_two_groups_on_a_line(self):
        for seed in range(20):
            C, labels = kmeans(LINE, 2, 10, seed=seed)
            self.assertEqual(rows(C), [(1.0,), (11.0,)])
            self.assertEqual(C[labels].tolist(), [[1.0], [1.0], [11.0], [11.0]])

    def test_example_2_identical_points(self):
        C, labels = kmeans([[5.0, 5.0]] * 3, 2, 10, seed=1)
        self.assertEqual(C.tolist(), [[5.0, 5.0], [5.0, 5.0]])
        self.assertEqual(labels.tolist(), [0, 0, 0])

    def test_example_3_one_cluster_per_point(self):
        X = [[1.0, 2.0], [3.0, 4.0], [5.0, 7.0]]
        C, labels = kmeans(X, 3, 5, seed=2)
        self.assertEqual(sorted(labels.tolist()), [0, 1, 2])
        self.assertEqual(C[labels].tolist(), X)

    def test_variant_example_first_round_and_final(self):
        for run in (kmeans_from, kmeans_second_way):
            with self.subTest(run=run.__name__):
                C, labels = run(LINE, [[0.0], [2.0]], 1)
                self.assertEqual((C.tolist(), labels.tolist()), ([[0.0], [8.0]], [0, 0, 1, 1]))
                C, labels = run(LINE, [[0.0], [2.0]], 10)
                self.assertEqual((C.tolist(), labels.tolist()), ([[1.0], [11.0]], [0, 0, 1, 1]))


class KmeansTests(unittest.TestCase):
    def test_shapes_and_types(self):
        X = np.arange(24).reshape(8, 3)  # integer input is accepted
        C, labels = kmeans(X, 4, 3, seed=0)
        self.assertEqual((C.shape, labels.shape), ((4, 3), (8,)))
        self.assertEqual(C.dtype, np.float64)
        self.assertEqual(labels.dtype.kind, "i")

    def test_zero_rounds_shows_the_start(self):
        X = [[float(i), float(i * i)] for i in range(9)]
        seen = set()
        for seed in range(60):
            C, labels = kmeans(X, 4, 0, seed=seed)
            got = [tuple(c) for c in C.tolist()]
            self.assertEqual(len(set(got)), 4)  # four different rows
            self.assertTrue(set(got) <= {tuple(x) for x in X})
            self.assertEqual(labels.tolist(), slow_assign(X, got))
            seen |= set(got)
        self.assertEqual(len(seen), 9)  # every row can be a start

    def test_same_seed_same_answer_and_global_state_untouched(self):
        X = random_points(random.Random(3), 40, 2)
        np.random.seed(11)
        expected = np.random.random()
        np.random.seed(11)
        a, b = kmeans(X, 5, 20, seed=7), kmeans(X, 5, 20, seed=7)
        self.assertEqual(np.random.random(), expected)
        self.assertEqual(a[0].tolist(), b[0].tolist())
        self.assertEqual(a[1].tolist(), b[1].tolist())

    def test_one_cluster_is_the_mean(self):
        C, labels = kmeans([[1.0, 0.0], [2.0, 0.0], [6.0, 3.0]], 1, 4)
        self.assertEqual(C.tolist(), [[3.0, 1.0]])
        self.assertEqual(labels.tolist(), [0, 0, 0])

    def test_single_point(self):
        C, labels = kmeans([[4.0]], 1, 3)
        self.assertEqual((C.tolist(), labels.tolist()), ([[4.0]], [0]))

    def test_duplicate_starts_recover(self):
        # Two starting rows may both be 0, which leaves one cluster empty.
        for seed in range(25):
            C, labels = kmeans([[0.0], [0.0], [0.0], [9.0]], 2, 10, seed=seed)
            self.assertTrue(np.isfinite(C).all())
            self.assertEqual(rows(C), [(0.0,), (9.0,)])
            self.assertEqual(C[labels].tolist(), [[0.0], [0.0], [0.0], [9.0]])

    def test_input_is_not_changed_or_shared(self):
        X = np.array(LINE)
        C, _ = kmeans(X, 4, 0, seed=0)
        C[:] = -1
        self.assertEqual(X.tolist(), LINE)
        start = np.array([[0.0], [2.0]])
        for run in (kmeans_from, kmeans_second_way):
            for rounds in (0, 5):
                C, _ = run(X, start, rounds)
                C[:] = -1
        self.assertEqual((X.tolist(), start.tolist()), (LINE, [[0.0], [2.0]]))

    def test_labels_match_returned_centroids_at_every_round_limit(self):
        X = random_points(random.Random(5), 60, 2)
        for n_iter in range(8):
            C, labels = kmeans(X, 6, n_iter, seed=1)
            self.assertEqual(labels.tolist(), slow_assign(X, C.tolist()))

    def test_cost_never_rises_and_respects_the_optimum(self):
        rng = random.Random(8)
        for _ in range(12):
            X = random_points(rng, 7, 2)
            floor = best_sse(X, 3)
            costs = []
            for n_iter in range(6):
                C, labels = kmeans(X, 3, n_iter, seed=4)
                costs.append(slow_sse(X, C.tolist(), labels.tolist()))
            for before, after in zip(costs, costs[1:]):
                self.assertLessEqual(after, before + 1e-9)
            self.assertGreaterEqual(costs[-1], floor - 1e-9)

    def test_convergence_ends_the_run_long_before_a_huge_round_limit(self):
        # Without a working convergence test, a billion rounds would never finish.
        for call in (lambda n: kmeans(LINE, 2, n, seed=0)[0],
                     lambda n: kmeans_from(LINE, LINE[:2], n)[0],
                     lambda n: kmeans_second_way(LINE, LINE[:2], n)[0]):
            self.assertEqual(rows(call(10 ** 9)), [(1.0,), (11.0,)])

    def test_bad_arguments(self):
        good = LINE
        bad_calls = [
            ([], 1, 1), ([1.0, 2.0], 1, 1), ([[]], 1, 1), ([[math.nan]], 1, 1), ([[math.inf]], 1, 1),
            (good, 0, 1), (good, -1, 1), (good, 5, 1), (good, 2.0, 1), (good, True, 1),
            (good, 2, -1), (good, 2, 1.5),
        ]
        for X, k, n_iter in bad_calls:
            with self.subTest(X=X, k=k, n_iter=n_iter), self.assertRaises(ValueError):
                kmeans(X, k, n_iter)
        kmeans(good, 4, 1)  # k equal to n is allowed


class StepTests(unittest.TestCase):
    def test_assign_tie_takes_lower_index(self):
        self.assertEqual(assign_labels([[1.0], [3.0]], [[2.0], [0.0], [4.0]]).tolist(), [0, 0])
        self.assertEqual(assign_labels([[1.0], [3.0]], [[0.0], [2.0], [4.0]]).tolist(), [0, 1])

    def test_assign_allows_more_centroids_than_points(self):
        self.assertEqual(assign_labels([[5.0]], [[0.0], [9.0], [6.0]]).tolist(), [2])

    def test_assign_bad_centroids(self):
        for C in ([[1.0, 2.0]], [], [[math.nan]], [1.0]):
            with self.subTest(C=C), self.assertRaises(ValueError):
                assign_labels(LINE, C)

    def test_update_means(self):
        X = [[0.0, 0.0], [2.0, 4.0], [5.0, 5.0], [4.0, 8.0]]
        self.assertEqual(update_centroids(X, [1, 1, 0, 1], 2).tolist(), [[5.0, 5.0], [2.0, 4.0]])

    def test_update_empty_clusters_farthest_first(self):
        # The mean is 7.75, so row 3 is farthest and row 0 is second.
        X = [[0.0], [1.0], [10.0], [20.0]]
        self.assertEqual(update_centroids(X, [0, 0, 0, 0], 3).tolist(), [[7.75], [20.0], [0.0]])
        self.assertEqual(update_centroids(X, [2, 2, 2, 2], 3).tolist(), [[20.0], [0.0], [7.75]])

    def test_update_empty_cluster_tie_takes_lower_row(self):
        self.assertEqual(update_centroids([[0.0], [4.0]], [0, 0], 2).tolist(), [[2.0], [0.0]])
        self.assertEqual(update_centroids([[4.0], [0.0]], [1, 1], 2).tolist(), [[4.0], [2.0]])

    def test_update_empty_clusters_many_ties_keep_row_order(self):
        # All 200 rows are at distance 1 from the mean 0, so rows 0, 1, 2, ... must be taken in order.
        X = [[1.0, 0.0], [0.0, 1.0], [-1.0, 0.0], [0.0, -1.0]] * 50
        got = update_centroids(X, [0] * 200, 120).tolist()
        self.assertEqual(got, [[0.0, 0.0]] + X[:119])

    def test_update_accepts_small_unsigned_labels(self):
        labels = np.array([0, 0, 1, 1], dtype=np.uint8)
        self.assertEqual(update_centroids(LINE, labels, 2).tolist(), [[1.0], [11.0]])

    def test_update_empty_cluster_ignores_the_origin(self):
        # An empty cluster has no position yet, so it must not count as a centroid at zero.
        X = [[0.0], [100.0], [104.0], [105.0]]
        self.assertEqual(update_centroids(X, [0, 0, 0, 0], 2).tolist(), [[77.25], [0.0]])

    def test_update_bad_labels(self):
        for labels in ([0, 0, 0, -1], [0, 0, 0, 2], [0, 0, 0], [0.0, 0.0, 0.0, 1.0], [[0, 0, 0, 1]]):
            with self.subTest(labels=labels), self.assertRaises(ValueError):
                update_centroids(LINE, labels, 2)
        with self.assertRaises(ValueError):
            update_centroids(LINE, [0, 0, 0, 0], 5)


class VariantTests(unittest.TestCase):
    RUNS = (kmeans_from, kmeans_second_way)

    def test_eps_is_strict(self):
        # The first round moves the second centroid from 2 to 8, so the movement is exactly 6.
        for run in self.RUNS:
            with self.subTest(run=run.__name__):
                self.assertEqual(run(LINE, [[0.0], [2.0]], 10, eps=6.0)[0].tolist(), [[1.0], [11.0]])
                self.assertEqual(run(LINE, [[0.0], [2.0]], 10, eps=6.5)[0].tolist(), [[0.0], [8.0]])

    def test_eps_uses_total_movement(self):
        # The first round moves the centroids by 3 and 4, so the total movement is 5.
        # The largest single move is 4 and the plain sum is 7, and neither one is the rule.
        X, start = [[0.0], [1.0], [8.0], [11.0]], [[6.0], [15.0]]
        for run in self.RUNS:
            with self.subTest(run=run.__name__):
                self.assertEqual(run(X, start, 10, eps=6.0)[0].tolist(), [[3.0], [11.0]])
                self.assertEqual(run(X, start, 10, eps=5.0)[0].tolist(), [[0.5], [9.5]])
                self.assertEqual(run(X, start, 10, eps=4.5)[0].tolist(), [[0.5], [9.5]])

    def test_poor_start_stays_at_a_local_optimum(self):
        for run in self.RUNS:
            with self.subTest(run=run.__name__):
                C, labels = run(RECTANGLE, RECTANGLE[:2], 50)
                self.assertEqual(C.tolist(), [[2.0, 0.0], [2.0, 1.0]])
                self.assertEqual(labels.tolist(), [0, 1, 0, 1])
                self.assertEqual(slow_sse(RECTANGLE, C.tolist(), labels.tolist()), 16.0)
        self.assertEqual(best_sse(RECTANGLE, 2), 1.0)

    def test_random_runs_match_plain_python(self):
        rng = random.Random(20260513)
        for trial in range(150):
            n, d = rng.randint(1, 25), rng.randint(1, 4)
            k = rng.randint(1, min(n, 6))
            X = random_points(rng, n, d)
            start = [list(X[i]) for i in rng.sample(range(n), k)]
            if trial % 3 == 0:  # a far start leaves clusters empty in the first round
                start = [[c + 1000.0 * j for c in row] for j, row in enumerate(start)]
            n_iter = rng.choice([0, 1, 2, 50])
            want_C, want_labels = slow_kmeans(X, start, n_iter)
            for run in self.RUNS:
                with self.subTest(trial=trial, run=run.__name__):
                    C, labels = run(X, start, n_iter)
                    self.assertEqual(labels.tolist(), want_labels)
                    np.testing.assert_allclose(C, want_C, atol=1e-9)

    def test_large_shared_offset_keeps_the_same_labels(self):
        rng = random.Random(6)
        # Quarter steps stay exact in float64 after the offset is added.
        X = [[rng.randint(-40, 40) / 4 for _ in range(2)] for _ in range(80)]
        shifted = [[v + 2.0 ** 30 for v in row] for row in X]
        want = slow_assign(X, X[:5])
        for run in self.RUNS:
            with self.subTest(run=run.__name__):
                self.assertEqual(run(shifted, shifted[:5], 0)[1].tolist(), want)

    def test_bad_arguments(self):
        for run in self.RUNS:
            for start, n_iter, eps in (
                ([[0.0, 1.0]], 1, 0.0), ([[0.0]] * 5, 1, 0.0), ([[math.nan]], 1, 0.0),
                ([[0.0]], -1, 0.0), ([[0.0]], 1, -0.1), ([[0.0]], 1, math.nan),
            ):
                with self.subTest(run=run.__name__, start=start), self.assertRaises(ValueError):
                    run(LINE, start, n_iter, eps)


class PlusPlusTests(unittest.TestCase):
    def test_covers_every_distinct_location(self):
        # A row that equals an earlier pick has weight zero.
        X = [[0.0, 0.0]] * 30 + [[1.0, 0.0]] + [[0.0, 5.0]]
        for seed in range(40):
            C = kmeans_plus_plus_start(X, 3, seed=seed)
            self.assertEqual(rows(C), [(0.0, 0.0), (0.0, 5.0), (1.0, 0.0)])

    def test_pick_probabilities(self):
        # Worked out by hand from weights equal to the squared distance.
        want = {
            ((0.0,), (1.0,)): (1 / 10 + 1 / 5) / 3,
            ((0.0,), (3.0,)): (9 / 10 + 9 / 13) / 3,
            ((1.0,), (3.0,)): (4 / 5 + 4 / 13) / 3,
        }
        trials = 4000
        counts = dict.fromkeys(want, 0)
        for seed in range(trials):
            counts[tuple(rows(kmeans_plus_plus_start([[0.0], [1.0], [3.0]], 2, seed=seed)))] += 1
        for pair, p in want.items():
            self.assertAlmostEqual(counts[pair] / trials, p, delta=0.04)

    def test_third_pick_uses_the_nearest_earlier_pick(self):
        # Picks 0 and 100 leave the row at 101 with weight 1 against 2500 for the row at 50.
        X = [[0.0], [50.0], [100.0], [101.0]]
        hits = sum((50.0,) in rows(kmeans_plus_plus_start(X, 3, seed=s)) for s in range(300))
        self.assertGreater(hits, 290)

    def test_fewer_distinct_rows_than_clusters(self):
        C, labels = kmeans_plus_plus([[2.0]] * 4, 3, 5, seed=0)
        self.assertEqual((C.tolist(), labels.tolist()), ([[2.0]] * 3, [0, 0, 0, 0]))

    def test_full_run(self):
        rng = random.Random(2)
        middles = [(0.0, 0.0), (50.0, 0.0), (0.0, 50.0), (50.0, 50.0)]
        X = [[mx + rng.uniform(-1, 1), my + rng.uniform(-1, 1)] for mx, my in middles for _ in range(15)]
        for seed in range(10):
            C, labels = kmeans_plus_plus(X, 4, 50, seed=seed)
            blocks = [set(labels[i:i + 15].tolist()) for i in range(0, 60, 15)]
            self.assertTrue(all(len(b) == 1 for b in blocks))
            self.assertEqual(len(set().union(*blocks)), 4)
            self.assertEqual(labels.tolist(), slow_assign(X, C.tolist()))

    def test_seed_and_bad_arguments(self):
        X = random_points(random.Random(1), 20, 2)
        self.assertEqual(kmeans_plus_plus_start(X, 4, seed=5).tolist(), kmeans_plus_plus_start(X, 4, seed=5).tolist())
        for k in (0, -2, 21):
            with self.subTest(k=k), self.assertRaises(ValueError):
                kmeans_plus_plus_start(X, k)


if __name__ == "__main__":
    unittest.main()
