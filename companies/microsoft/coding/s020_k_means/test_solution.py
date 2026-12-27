"""Tests for s020. Helpers in this file use plain Python loops as the reference."""
import itertools
import math
import tracemalloc
import unittest

import numpy as np

from solution import (
    assign_labels,
    cluster_means,
    inertia,
    kmeans,
    kmeans_plain,
    kmeans_plus_plus_init,
    kmeans_restarts,
    mini_batch_kmeans,
    silhouette_score,
    soft_assign,
    squared_distances,
    update_centroids,
)

SQUARE = [[0, 0], [0, 2], [10, 0], [10, 2]]


def sq(p, q):
    return sum((a - b) ** 2 for a, b in zip(p, q, strict=True))


def slow_labels(points, centers):
    return [min(range(len(centers)), key=lambda j: (sq(p, centers[j]), j)) for p in points]


def slow_kmeans(points, centers, max_iter):
    """Loop version of the same rules. Returns None when a cluster becomes empty."""
    labels = slow_labels(points, centers)
    for _ in range(max_iter):
        new = []
        for j in range(len(centers)):
            mine = [p for p, lab in zip(points, labels, strict=True) if lab == j]
            if not mine:
                return None
            new.append([math.fsum(col) / len(mine) for col in zip(*mine, strict=True)])
        centers = new
        again = slow_labels(points, centers)
        if again == labels:
            break
        labels = again
    return centers, labels


def slow_silhouette(points, labels):
    total = 0.0
    for i, p in enumerate(points):
        groups = {}
        for j, q in enumerate(points):
            if i != j:
                groups.setdefault(labels[j], []).append(math.sqrt(sq(p, q)))
        if labels[i] not in groups:
            continue
        a = sum(groups[labels[i]]) / len(groups[labels[i]])
        b = min(sum(v) / len(v) for g, v in groups.items() if g != labels[i])
        if max(a, b) > 0:
            total += (b - a) / max(a, b)
    return total / len(points)


def best_possible(points, k):
    """Smallest sum of squares over every labelling. Tiny inputs only."""
    best = math.inf
    for labels in itertools.product(range(k), repeat=len(points)):
        total = 0.0
        for j in set(labels):
            mine = [p for p, lab in zip(points, labels, strict=True) if lab == j]
            mean = [sum(col) / len(mine) for col in zip(*mine, strict=True)]
            total += sum(sq(p, mean) for p in mine)
        best = min(best, total)
    return best


class Base(unittest.TestCase):
    def close(self, got, want, tol=1e-9):
        got = np.asarray(got)
        self.assertEqual(got.shape, np.asarray(want).shape)
        np.testing.assert_allclose(got, want, rtol=tol, atol=tol)


class TestSteps(Base):
    def test_distances_small(self):
        self.close(squared_distances([[0, 0], [3, 4]], [[0, 0], [3, 0], [0, 4]]),
                   [[0, 9, 16], [25, 16, 9]])

    def test_distances_random(self):
        rng = np.random.default_rng(1)
        for _ in range(40):
            n, k, d = rng.integers(1, 9, size=3)
            X, C = rng.normal(size=(n, d)), rng.normal(size=(k, d))
            self.close(squared_distances(X, C), [[sq(x, c) for c in C] for x in X])

    def test_distances_far_from_origin(self):
        X = np.array([[0.0, 0], [1, 0], [0, 3]]) + 1e8
        self.close(squared_distances(X, X), [[0, 1, 9], [1, 0, 10], [9, 10, 0]], 1e-6)

    def test_one_far_centroid_does_not_blur_the_others(self):
        # Subtracting the first centroid here would leave errors above 100.
        X = [[0.9], [0.1], [2], [3], [1e9]]
        for C in ([[1e9], [0], [1]], [[0], [1e9], [1]], [[0], [1], [1e9]]):
            with self.subTest(C=C):
                self.assertEqual(assign_labels(X, C).tolist(), slow_labels(X, C))

    def test_distances_never_negative(self):
        X = np.random.default_rng(2).normal(size=(200, 7)) * 1e3
        self.assertTrue((squared_distances(X, X) >= 0).all())

    def test_distances_memory(self):
        X = np.ones((1000, 100))
        C = np.zeros((200, 100))
        tracemalloc.start()
        try:
            squared_distances(X, C)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        # The (N, k) result needs 1.6 MB. An (N, k, D) array would need 160 MB.
        self.assertLess(peak, 20_000_000)

    def test_tie_takes_lowest_index(self):
        self.assertEqual(assign_labels([[1], [0], [2]], [[0], [2]]).tolist(), [0, 0, 1])
        self.assertEqual(assign_labels([[1], [0], [2]], [[2], [0]]).tolist(), [0, 1, 0])
        self.assertEqual(assign_labels([[5, 5]], [[1, 1], [5, 5], [5, 5]]).tolist(), [1])

    def test_assign_random_integers_with_ties(self):
        rng = np.random.default_rng(3)
        for _ in range(60):
            n, k, d = rng.integers(1, 8, size=3)
            X, C = rng.integers(-3, 4, size=(n, d)), rng.integers(-3, 4, size=(k, d))
            self.assertEqual(assign_labels(X, C).tolist(), slow_labels(X.tolist(), C.tolist()))

    def test_cluster_means(self):
        means, counts = cluster_means([[1, 2], [3, 4], [10, 20]], [2, 2, 0], 4)
        self.assertEqual(counts.tolist(), [1, 0, 2, 0])
        self.close(means[[0, 2]], [[10, 20], [2, 3]])
        self.assertTrue(np.isnan(means[[1, 3]]).all())

    def test_cluster_means_integer_input_is_not_truncated(self):
        means, _ = cluster_means(np.array([[0], [1]]), [0, 0], 1)
        self.close(means, [[0.5]])

    def test_label_validation(self):
        X = [[0.0], [1.0]]
        for bad in ([-1, 0], [0, 2], [0], [0, 1, 1], [0.0, 1.0], [True, False], [[0], [1]]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    cluster_means(X, bad, 2)
                with self.assertRaises(ValueError):
                    inertia(X, [[0.0], [1.0]], bad)
                with self.assertRaises(ValueError):
                    update_centroids(X, bad, [[0.0], [1.0]])

    def test_update_moves_empty_to_farthest_point(self):
        # The mean of all rows is 4, so the gaps are 4, 3, 7 and row 2 is farthest.
        self.close(update_centroids([[0], [1], [11]], [0, 0, 0], [[0], [99]]), [[4], [11]])

    def test_two_empty_clusters_take_two_rows(self):
        self.close(update_centroids([[0], [1], [11]], [1, 1, 1], [[50], [0], [99]]), [[11], [4], [0]])

    def test_empty_tie_takes_lowest_row(self):
        self.close(update_centroids([[2], [0], [4], [0]], [0, 0, 0, 0], [[0], [9], [9]]),
                   [[1.5], [4], [0]])
        self.close(update_centroids([[4], [0]], [0, 0], [[0], [9]]), [[2], [4]])

    def test_empty_tie_with_many_rows(self):
        # The mean is the origin and all 64 different rows are equally far from it.
        X = [list(signs) for signs in itertools.product((-1, 1), repeat=6)]
        start = [[0] * 6] + [[99 + j] * 6 for j in range(3)]
        self.close(update_centroids(X, [0] * 64, start), [[0] * 6] + X[:3])
        # Rows 0 and 1 of each block sit at the mean, and the far rows tie with each other.
        Y = [[0, 0], [0, 0], [3, 0], [-3, 0], [0, 3], [0, -3]] * 20
        self.close(update_centroids(Y, [0] * 120, [[0, 0]] + [[99, 99]] * 4), [[0, 0], *Y[2:6]])

    def test_empty_keeps_old_centroid_when_no_gap_is_left(self):
        self.close(update_centroids([[5], [5], [8]], [0, 0, 1], [[5], [8], [77]]), [[5], [8], [77]])
        # The mean of three copies of 0.1 is not exactly 0.1 in floating point.
        self.close(update_centroids([[0.1]] * 3, [0, 0, 0], [[0.1], [7]]), [[0.1], [7]])


class TestKmeans(Base):
    def test_example_good_start(self):
        c, lab = kmeans(SQUARE, 2, init=[[0, 0], [10, 0]])
        self.close(c, [[0, 1], [10, 1]])
        self.assertEqual(lab.tolist(), [0, 0, 1, 1])
        self.assertAlmostEqual(inertia(SQUARE, c, lab), 4.0)

    def test_example_poor_start(self):
        c, lab = kmeans(SQUARE, 2, init=[[5, 0], [5, 2]])
        self.close(c, [[5, 0], [5, 2]])
        self.assertEqual(lab.tolist(), [0, 1, 0, 1])
        self.assertAlmostEqual(inertia(SQUARE, c, lab), 100.0)

    def test_example_empty_cluster(self):
        c, lab = kmeans([[0], [1], [10]], 3, init=[[0], [100], [200]])
        self.close(c, [[0], [10], [1]])
        self.assertEqual(lab.tolist(), [0, 2, 1])

    def test_default_start(self):
        c, lab = kmeans(SQUARE, 1)
        self.close(c, [[5, 1]])
        self.assertEqual(lab.tolist(), [0, 0, 0, 0])
        c, lab = kmeans(SQUARE, 4)
        self.assertEqual(sorted(c.tolist()), sorted(SQUARE))
        self.assertEqual(sorted(lab.tolist()), [0, 1, 2, 3])
        self.assertAlmostEqual(inertia(SQUARE, c, lab), 0.0)

    def test_single_point(self):
        c, lab = kmeans([[3, 4]], 1)
        self.close(c, [[3, 4]])
        self.assertEqual(lab.tolist(), [0])

    def test_fewer_distinct_points_than_clusters(self):
        for value in (5, 0.1):
            c, lab = kmeans([[value]] * 6, 3, tol=0)
            self.assertTrue(np.isfinite(c).all())
            self.assertAlmostEqual(inertia([[value]] * 6, c, lab), 0.0)

    def test_same_seed_same_answer_and_input_unchanged(self):
        X = np.random.default_rng(4).normal(size=(50, 3))
        before, start = X.copy(), X[:4].copy()
        a, b = kmeans(X, 4, seed=9), kmeans(X, 4, seed=9)
        np.testing.assert_array_equal(a[0], b[0])
        np.testing.assert_array_equal(a[1], b[1])
        kmeans(X, 4, init=start)
        mini_batch_kmeans(X, 4, init=start, batch_size=8, n_steps=5)
        np.testing.assert_array_equal(X, before)
        np.testing.assert_array_equal(start, before[:4])

    def test_random_against_loops(self):
        rng = np.random.default_rng(5)
        compared = 0
        for _ in range(120):
            n, d = int(rng.integers(2, 25)), int(rng.integers(1, 4))
            k = int(rng.integers(1, min(n, 5) + 1))
            X = rng.normal(size=(n, d))
            start = X[rng.permutation(n)[:k]]
            steps = int(rng.choice([1, 2, 100]))
            want = slow_kmeans(X.tolist(), start.tolist(), steps)
            if want is None:
                continue
            compared += 1
            c, lab = kmeans(X, k, init=start, max_iter=steps, tol=0)
            self.close(c, want[0])
            self.assertEqual(lab.tolist(), want[1])
        self.assertGreater(compared, 80)

    def test_result_is_a_fixed_point(self):
        X = np.random.default_rng(6).normal(size=(300, 2))
        c, lab = kmeans(X, 6, max_iter=1000, tol=0)
        self.assertEqual(lab.tolist(), slow_labels(X.tolist(), c.tolist()))
        self.close(cluster_means(X, lab, 6)[0], c)

    def test_inertia_never_rises(self):
        X = np.random.default_rng(7).normal(size=(200, 2))
        starts = [X[:5], np.vstack([X[:2], [[50, 50], [60, 60], [70, 70]]])]  # the second has empties
        for start in starts:
            values = [inertia(X, *kmeans(X, 5, init=start, max_iter=t, tol=0)) for t in range(1, 25)]
            for before, after in itertools.pairwise(values):
                self.assertLessEqual(after, before + 1e-9)
            self.assertLess(values[-1], values[0])

    def test_labels_match_returned_centroids_after_early_stop(self):
        X = [[0], [1], [2], [3], [10]]
        for kwargs in ({"max_iter": 1}, {"tol": 1e9}):
            c, lab = kmeans(X, 2, init=[[0], [1]], **kwargs)
            self.close(c, [[0], [4]])
            self.assertEqual(lab.tolist(), [0, 0, 0, 1, 1])  # row 2 is a tie at squared distance 4

    def test_tol_is_inclusive(self):
        # The first update moves the centroid by exactly 3.
        X, start = [[0], [1], [2], [9]], [[0], [1]]
        c, _ = kmeans(X, 2, init=start, tol=3.0)
        self.close(c, [[0], [4]])
        c, _ = kmeans(X, 2, init=start, tol=2.999)
        self.close(c, [[1], [9]])

    def test_validation(self):
        good = [[0.0], [1.0], [2.0]]
        for X in ([], [1, 2, 3], [[]], [[[1]]], [[math.nan]], [[math.inf]]):
            with self.subTest(X=X), self.assertRaises(ValueError):
                kmeans(X, 1)
        for k in (0, -1, 4, 1.0, True):
            with self.subTest(k=k), self.assertRaises(ValueError):
                kmeans(good, k)
        for kwargs in ({"max_iter": 0}, {"tol": -1.0}, {"tol": math.nan}, {"init": [[0.0]]},
                       {"init": [[0.0, 1.0], [1.0, 2.0]]}, {"init": [[0.0], [math.nan]]}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                kmeans(good, 2, **kwargs)


class TestPlain(Base):
    def test_examples(self):
        self.assertEqual(kmeans_plain(SQUARE, 2, init=[[0, 0], [10, 0]]),
                         ([[0.0, 1.0], [10.0, 1.0]], [0, 0, 1, 1]))
        self.assertEqual(kmeans_plain(SQUARE, 2, init=[[5, 0], [5, 2]]),
                         ([[5.0, 0.0], [5.0, 2.0]], [0, 1, 0, 1]))
        self.assertEqual(kmeans_plain([[0], [1], [10]], 3, init=[[0], [100], [200]]),
                         ([[0.0], [10.0], [1.0]], [0, 2, 1]))

    def test_same_answer_as_arrays(self):
        rng = np.random.default_rng(14)
        empties = 0
        for trial in range(150):
            n, d = int(rng.integers(2, 25)), int(rng.integers(1, 4))
            k = int(rng.integers(1, min(n, 5) + 1))
            X = rng.normal(size=(n, d))
            start = X[rng.permutation(n)[:k]]
            if trial % 3 == 0:
                start[-1] += 1000  # nobody joins this one, unless it is the only one
                empties += k > 1
            for steps in (1, 2, 100):
                c, lab = kmeans(X, k, init=start, max_iter=steps, tol=0)
                pc, plab = kmeans_plain(X.tolist(), k, init=start.tolist(), max_iter=steps, tol=0)
                self.close(pc, c)
                self.assertEqual(plab, lab.tolist())
        self.assertGreater(empties, 20)

    def test_ties_and_empty_rules(self):
        c, lab = kmeans_plain([[1], [0], [2]], 2, init=[[0], [2]], max_iter=1)
        self.assertEqual((c, lab), ([[0.5], [2.0]], [0, 0, 1]))
        # Rows 1 and 2 are equally far from the mean 2, so the lower row is taken.
        c, _ = kmeans_plain([[2], [4], [0]], 2, init=[[2], [99]], max_iter=1)
        self.assertEqual(c, [[2.0], [4.0]])
        # Three copies of 0.1 leave no gap, so the empty centroid stays.
        c, lab = kmeans_plain([[0.1]] * 3, 2, init=[[0.1], [7]])
        self.assertEqual((c, lab), ([[0.1], [7.0]], [0, 0, 0]))

    def test_points_at_a_rounded_mean_are_not_far(self):
        # The middle rows equal the mean up to rounding, so only two rows can move.
        rng = np.random.default_rng(15)
        for _ in range(200):
            x, step = float(rng.uniform(-9, 9)), float(rng.uniform(0.1, 3))
            X = [[x - step], [x], [x], [x], [x + step]]
            init = [[x], [1000], [1001], [1002], [1003]]
            for solve in (kmeans, kmeans_plain):
                c, _ = solve(X, 5, init=init, max_iter=1)
                self.assertEqual([float(row[0]) for row in c[3:]], [1002, 1003], (solve, X))

    def test_tol_is_inclusive(self):
        X, start = [[0], [1], [2], [9]], [[0], [1]]
        self.assertEqual(kmeans_plain(X, 2, init=start, tol=3.0)[0], [[0.0], [4.0]])
        self.assertEqual(kmeans_plain(X, 2, init=start, tol=2.999)[0], [[1.0], [9.0]])

    def test_default_start_uses_different_rows(self):
        points = [[0, 0], [0, 2], [10, 0], [10, 2]]
        for seed in range(10):
            c, lab = kmeans_plain(points, 4, seed=seed)
            self.assertEqual(sorted(c), sorted(SQUARE))
            self.assertEqual(sorted(lab), [0, 1, 2, 3])
            self.assertEqual(kmeans_plain(points, 2, seed=seed), kmeans_plain(points, 2, seed=seed))
        self.assertEqual(points, SQUARE)

    def test_validation(self):
        good = [[0.0], [1.0], [2.0]]
        for points in ([], [1, 2, 3], [[]], [[1], [1, 2]], [[math.nan]], [[math.inf]], [["1"]], [[True]]):
            with self.subTest(points=points), self.assertRaises(ValueError):
                kmeans_plain(points, 1)
        for k in (0, -1, 4, 1.0, True):
            with self.subTest(k=k), self.assertRaises(ValueError):
                kmeans_plain(good, k)
        for kwargs in ({"max_iter": 0}, {"tol": -1.0}, {"tol": math.nan}, {"init": [[0.0]]},
                       {"init": [[0.0, 1.0], [1.0, 2.0]]}, {"init": [[0.0], [math.nan]]}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                kmeans_plain(good, 2, **kwargs)


class TestFollowUps(Base):
    def test_plus_plus_picks_separate_rows(self):
        X = [[0], [0], [0], [7], [7], [100]]
        for seed in range(30):
            c = kmeans_plus_plus_init(X, 3, seed)
            self.assertEqual(sorted(c.ravel().tolist()), [0, 7, 100])

    def test_plus_plus_with_duplicates(self):
        c = kmeans_plus_plus_init([[1], [1], [2]], 3, 0)
        self.assertEqual(sorted(c.ravel().tolist()), [1, 1, 2])

    def test_plus_plus_probability_uses_squares(self):
        # From row 0 the weights are 1 and 9. From row 1 they are 1 and 4. From row 3 they are 9 and 4.
        X = [[0], [1], [3]]
        want = {(0, 1): (1 / 10 + 1 / 5) / 3, (0, 3): (9 / 10 + 9 / 13) / 3, (1, 3): (4 / 5 + 4 / 13) / 3}
        runs = 4000
        seen = dict.fromkeys(want, 0)
        for seed in range(runs):
            seen[tuple(sorted(kmeans_plus_plus_init(X, 2, seed).ravel().astype(int).tolist()))] += 1
        for pair, p in want.items():
            self.assertAlmostEqual(seen[pair] / runs, p, delta=0.04)

    def test_restarts_reach_the_best_value(self):
        rng = np.random.default_rng(8)
        for _ in range(6):
            X = np.vstack([rng.normal(m, 0.5, size=(3, 2)) for m in (0, 20)])
            c, lab = kmeans_restarts(X, 2, 10)
            self.assertAlmostEqual(inertia(X, c, lab), best_possible(X.tolist(), 2), places=8)

    def test_no_run_beats_the_best_possible(self):
        rng = np.random.default_rng(10)
        for seed in range(10):
            X = rng.normal(size=(7, 2))
            floor = best_possible(X.tolist(), 3)
            self.assertGreaterEqual(inertia(X, *kmeans(X, 3, seed=seed)), floor - 1e-9)
            self.assertAlmostEqual(inertia(X, *kmeans_restarts(X, 3, 50, seed=seed)), floor, places=8)

    def test_mini_batch_start_has_no_weight(self):
        c, lab = mini_batch_kmeans([[0], [10]] * 20, 2, init=[[1], [9]], batch_size=16, n_steps=20)
        self.close(c, [[0], [10]])
        self.assertEqual(lab.tolist(), [0, 1] * 20)

    def test_mini_batch_is_a_running_average(self):
        X = np.random.default_rng(11).normal(size=(1000, 1))
        c, _ = mini_batch_kmeans(X, 1, batch_size=5, n_steps=2000)
        self.assertLess(abs(c[0, 0] - X.mean()), 0.06)  # one batch alone has error near 0.45

    def test_mini_batch_leaves_unused_centroid(self):
        c, _ = mini_batch_kmeans([[0], [0]], 2, init=[[1], [50]], batch_size=4, n_steps=3)
        self.close(c, [[0], [50]])

    def test_shifted_data_gives_the_same_clusters(self):
        # The inputs are integers, so the shift itself loses no digits.
        X = np.random.default_rng(16).integers(-50, 50, size=(60, 3))
        c, lab = kmeans(X, 4, init=X[:4], tol=0)
        c2, lab2 = kmeans(X + 10**7, 4, init=X[:4] + 10**7, tol=0)
        self.assertEqual(lab.tolist(), lab2.tolist())
        self.close(c2 - 10**7, c, 1e-6)

    def test_soft_assign(self):
        w = soft_assign([[0], [1]], [[0], [2]], temperature=2.0)
        p = 1 / (1 + math.exp(-2))
        self.close(w, [[p, 1 - p], [0.5, 0.5]])

    def test_soft_assign_far_points_and_low_temperature(self):
        w = soft_assign([[1e4], [0.0]], [[0], [1]], temperature=1e-3)
        self.close(w, [[0, 1], [1, 0]])
        for bad in (0, -1, math.inf, math.nan):
            with self.assertRaises(ValueError):
                soft_assign([[0]], [[0]], bad)

    def test_silhouette_small(self):
        # Rows score 9.5/10.5, 8.5/9.5, 8.5/9.5 and 9.5/10.5.
        self.assertAlmostEqual(silhouette_score([[0], [1], [10], [11]], [0, 0, 1, 1]),
                               (9.5 / 10.5 + 8.5 / 9.5) / 2)
        self.assertAlmostEqual(silhouette_score([[0], [1], [10]], [0, 0, 5]), (9 / 10 + 8 / 9) / 3)
        self.assertEqual(silhouette_score([[2], [2]], [0, 1]), 0.0)
        self.assertEqual(silhouette_score([[2], [2], [2], [2]], [0, 0, 1, 1]), 0.0)

    def test_silhouette_of_equal_rows_ignores_rounding(self):
        # Fourteen equal rows are split over two clusters, and every other row is
        # alone in its cluster. So all rows score 0.
        rng = np.random.default_rng(13)
        labels = [0, 1] * 7 + list(range(2, 17))
        for _ in range(100):
            d = int(rng.integers(2, 30))
            X = np.vstack([np.tile(3 * rng.normal(size=d), (14, 1)), rng.normal(size=(15, d))])
            self.assertEqual(silhouette_score(X, labels), 0.0)

    def test_silhouette_random(self):
        rng = np.random.default_rng(12)
        for _ in range(30):
            X = rng.normal(size=(int(rng.integers(2, 15)), 2))
            labels = rng.integers(0, 4, size=len(X))
            labels[:2] = [0, 1]
            self.assertAlmostEqual(silhouette_score(X, labels),
                                   slow_silhouette(X.tolist(), labels.tolist()), places=6)

    def test_silhouette_validation(self):
        for bad in ([0, 0], [-1, 0], [0]):
            with self.assertRaises(ValueError):
                silhouette_score([[0], [1]], bad)


if __name__ == "__main__":
    unittest.main()
