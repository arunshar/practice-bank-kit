"""Tests for i033. They import only from the module `solution`."""

import math
import random
import unittest
from fractions import Fraction

from solution import (
    KNNClassifier,
    choose_k,
    knn_class_shares,
    knn_predict,
    knn_predict_weighted,
    knn_regress,
    standardize,
)

TRAIN = [(1, 1), (2, 1), (1, 2), (6, 5), (7, 6), (6, 7)]
LABELS = ["A", "A", "A", "B", "B", "B"]
LINE = [(0,), (3,), (4,)]
LINE_LABELS = ["x", "y", "y"]


def slow_distance(a, b, metric):
    """Exact ranking value for integer points."""
    if metric == "euclidean":
        return sum((x - y) ** 2 for x, y in zip(a, b))
    return sum(abs(x - y) for x, y in zip(a, b))


def slow_neighbors(points, query, k, metric):
    """Pick the nearest remaining index k times."""
    left = list(range(len(points)))
    chosen = []
    for _ in range(k):
        best = left[0]
        for i in left:
            if slow_distance(points[i], query, metric) < slow_distance(
                points[best], query, metric
            ):
                best = i
        chosen.append(best)
        left.remove(best)
    return chosen


def slow_predict(points, labels, query, k, metric="euclidean"):
    """Count each label directly, and let the nearest label win ties."""
    near = [labels[i] for i in slow_neighbors(points, query, k, metric)]
    winner = near[0]
    for label in near:
        if near.count(label) > near.count(winner):
            winner = label
    return winner


def random_case(rng):
    n, d = rng.randint(1, 12), rng.randint(1, 3)
    points = [tuple(rng.randint(-3, 3) for _ in range(d)) for _ in range(n)]
    labels = [rng.choice([-1, 0, 1]) for _ in range(n)]
    queries = [tuple(rng.randint(-3, 3) for _ in range(d)) for _ in range(3)]
    return points, labels, queries, rng.randint(1, n)


class PredictTests(unittest.TestCase):
    def test_two_groups(self):
        self.assertEqual(knn_predict(TRAIN, LABELS, [(2, 2), (6, 6)], 3), ["A", "B"])

    def test_k_changes_the_answer(self):
        self.assertEqual(knn_predict(LINE, LINE_LABELS, [(1,)], 1), ["x"])
        self.assertEqual(knn_predict(LINE, LINE_LABELS, [(1,)], 3), ["y"])

    def test_equal_distance_uses_smaller_index(self):
        self.assertEqual(knn_predict([(0,), (2,)], ["x", "y"], [(1,)], 1), ["x"])
        self.assertEqual(knn_predict([(2,), (0,)], ["y", "x"], [(1,)], 1), ["y"])

    def test_vote_tie_goes_to_nearest_label(self):
        points = [(0,), (4,)]
        self.assertEqual(knn_predict(points, ["x", "y"], [(1,), (3,)], 2), ["x", "y"])
        self.assertEqual(
            knn_predict([(4,), (3,), (2,), (1,)], list("abba"), [(0,)], 4), ["a"]
        )

    def test_nearest_label_loses_when_it_is_not_tied(self):
        # c is nearest, but only a and b are tied for the top count.
        points = [(1,), (2,), (3,), (4,), (5,)]
        self.assertEqual(knn_predict(points, list("cbaab"), [(0,)], 5), ["b"])

    def test_metrics(self):
        points, labels = [(3, 3), (0, 5)], ["a", "b"]
        self.assertEqual(knn_predict(points, labels, [(0, 0)], 1), ["a"])
        self.assertEqual(knn_predict(points, labels, [(0, 0)], 1, "manhattan"), ["b"])
        points, labels = [(10, 0), (1, 1)], ["a", "b"]
        self.assertEqual(knn_predict(points, labels, [(1, 0)], 1), ["b"])
        self.assertEqual(knn_predict(points, labels, [(1, 0)], 1, "cosine"), ["a"])

    def test_cosine_parallel_vectors_tie(self):
        points = [(m, m, m) for m in (3, 1, 7, 0.1)]
        self.assertEqual(knn_predict(points, list("abcd"), [(1, 1, 1)], 1, "cosine"), ["a"])

    def test_cosine_opposite_is_farthest(self):
        points = [(-1, 0), (0, 1)]
        self.assertEqual(knn_predict(points, ["a", "b"], [(2, 0)], 1, "cosine"), ["b"])

    def test_duplicates_and_tie_at_the_cutoff(self):
        # All distances tie, so indices 0 and 1 fill the two places.
        points = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        self.assertEqual(knn_predict(points, [0, -1, -1, -1], [(0, 0)], 2), [0])
        self.assertEqual(knn_predict(points, [0, -1, -1, -1], [(0, 0)], 3), [-1])

    def test_edges(self):
        self.assertEqual(knn_predict(TRAIN, LABELS, [], 1), [])
        self.assertEqual(knn_predict([(5,)], [None], [(9,)], 1), [None])
        self.assertEqual(knn_predict([(1,), (1,), (1,)], [-1, 0, 0], [(1,)], 3), [0])
        self.assertEqual(knn_predict([(1,), (2,)], [("p", 1), ("q", 2)], [(2,)], 1), [("q", 2)])

    def test_inputs_are_not_changed(self):
        points, labels, queries = [[2, 0], [0, 1]], ["a", "b"], [[0, 0]]
        knn_predict(points, labels, queries, 1)
        self.assertEqual((points, labels, queries), ([[2, 0], [0, 1]], ["a", "b"], [[0, 0]]))

    def test_bad_input(self):
        cases = [
            ([], [], [], 1),
            ([(1,)], [], [], 1),
            ([(1,)], ["a", "b"], [], 1),
            ([()], ["a"], [], 1),
            ([(1,), (1, 2)], ["a", "b"], [], 1),
            ([(1,)], ["a"], [(1, 2)], 1),
            ([(1,)], ["a"], [(1,)], 0),
            ([(1,)], ["a"], [(1,)], -1),
            ([(1,)], ["a"], [(1,)], 2),
            ([(1,)], ["a"], [(1,)], True),
            ([(1,)], ["a"], [(1,)], 1.0),
            ([(math.nan,)], ["a"], [], 1),
            ([(1,)], ["a"], [(math.inf,)], 1),
        ]
        for call in (knn_predict, knn_predict_weighted, knn_class_shares, knn_regress):
            for case in cases:
                with self.subTest(call=call.__name__, case=case):
                    with self.assertRaises(ValueError):
                        call(*case)

    def test_bad_metric_and_zero_vector(self):
        with self.assertRaises(ValueError):
            knn_predict([(1,)], ["a"], [(1,)], 1, "hamming")
        with self.assertRaises(ValueError):
            knn_predict([(0, 0)], ["a"], [(1, 0)], 1, "cosine")
        with self.assertRaises(ValueError):
            knn_predict([(1, 0)], ["a"], [(0, 0)], 1, "cosine")

    def test_random_against_brute_force(self):
        rng = random.Random(33)
        for _ in range(1500):
            points, labels, queries, k = random_case(rng)
            for metric in ("euclidean", "manhattan"):
                want = [slow_predict(points, labels, q, k, metric) for q in queries]
                self.assertEqual(knn_predict(points, labels, queries, k, metric), want)


class ClassTests(unittest.TestCase):
    def test_fit_predict_and_refit(self):
        model = KNNClassifier(3)
        self.assertIs(model.fit(TRAIN, LABELS), model)
        self.assertEqual(model.predict([(2, 2), (6, 6)]), ["A", "B"])
        model.fit(LINE, LINE_LABELS)
        self.assertEqual(model.predict([(1,)]), ["y"])

    def test_metric_is_used(self):
        model = KNNClassifier(1, "manhattan").fit([(3, 3), (0, 5)], ["a", "b"])
        self.assertEqual(model.predict([(0, 0)]), ["b"])

    def test_fit_copies(self):
        points, labels = [[0], [9]], ["a", "b"]
        model = KNNClassifier(1).fit(points, labels)
        points[0][0], labels[0] = 100, "z"
        self.assertEqual(model.predict([(1,)]), ["a"])

    def test_errors(self):
        with self.assertRaises(RuntimeError):
            KNNClassifier(1).predict([(1,)])
        with self.assertRaises(ValueError):
            KNNClassifier(0)
        with self.assertRaises(ValueError):
            KNNClassifier(1, "other")
        with self.assertRaises(ValueError):
            KNNClassifier(2).fit([(1,)], ["a"])


class WeightedTests(unittest.TestCase):
    def test_near_point_outvotes_two_far_ones(self):
        self.assertEqual(knn_predict_weighted(LINE, LINE_LABELS, [(1,)], 3), ["x"])

    def test_uses_distance_and_not_its_square(self):
        # Votes: x has 1/2, and y has 1/3 + 1/3. Squares would favor x.
        points = [(2,), (3,), (-3,)]
        self.assertEqual(knn_predict_weighted(points, list("xyy"), [(0,)], 3), ["y"])

    def test_exact_matches_vote_alone(self):
        points = [(0,), (1,), (1,), (1,)]
        self.assertEqual(knn_predict_weighted(points, list("xyyy"), [(0,)], 4), ["x"])
        points = [(0,), (0,), (0,), (1,)]
        self.assertEqual(knn_predict_weighted(points, list("xyyx"), [(0,)], 4), ["y"])

    def test_equal_totals_go_to_nearest_label(self):
        # Votes: x has 1, and y has 1/2 + 1/2.
        points = [(2,), (-2,), (1,)]
        self.assertEqual(knn_predict_weighted(points, list("yyx"), [(0,)], 3), ["x"])

    def test_random_against_exact_fractions(self):
        rng = random.Random(7)
        checked = 0
        for _ in range(1500):
            points, labels, queries, k = random_case(rng)
            query = queries[0]
            near = slow_neighbors(points, query, k, "manhattan")
            dist = {i: slow_distance(points[i], query, "manhattan") for i in near}
            zeros = [i for i in near if dist[i] == 0]
            totals = {}
            for i in zeros or near:
                vote = Fraction(1) if zeros else Fraction(1, dist[i])
                totals[labels[i]] = totals.get(labels[i], Fraction(0)) + vote
            best = max(totals.values())
            winners = [label for label in totals if totals[label] == best]
            if len(winners) > 1:
                continue  # Rounding may decide a tie. Fixed tests cover ties.
            checked += 1
            got = knn_predict_weighted(points, labels, [query], k, "manhattan")
            self.assertEqual(got, winners)
        self.assertGreater(checked, 1000)


class SharesTests(unittest.TestCase):
    def test_example(self):
        got = knn_class_shares(LINE, LINE_LABELS, [(1,)], 3)
        self.assertEqual(got, [{"x": 1 / 3, "y": 2 / 3}])

    def test_absent_label_is_zero(self):
        got = knn_class_shares(LINE, LINE_LABELS, [(0,), (4,)], 1)
        self.assertEqual(got, [{"x": 1.0, "y": 0.0}, {"x": 0.0, "y": 1.0}])


class RegressTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(knn_regress([(0,), (1,), (10,)], [2, 4, 100], [(0.4,)], 2), [3.0])

    def test_all_points_give_the_mean(self):
        self.assertEqual(knn_regress([(0,), (1,), (2,)], [1, 2, 6], [(50,)], 3), [3.0])

    def test_bad_target(self):
        with self.assertRaises(ValueError):
            knn_regress([(0,)], [math.nan], [(0,)], 1)

    def test_random(self):
        rng = random.Random(11)
        for _ in range(500):
            points, targets, queries, k = random_case(rng)
            want = [
                sum(targets[i] for i in slow_neighbors(points, q, k, "euclidean")) / k
                for q in queries
            ]
            self.assertEqual(knn_regress(points, targets, queries, k), want)


class StandardizeTests(unittest.TestCase):
    def test_example(self):
        train, queries = standardize([(0, 100), (2, 300)], [(1, 200), (3, 0)])
        self.assertEqual(train, [(-1, -1), (1, 1)])
        self.assertEqual(queries, [(0, 0), (2, -2)])

    def test_constant_feature_is_only_shifted(self):
        train, queries = standardize([(0.1,), (0.1,), (0.1,)], [(2.1,)])
        self.assertEqual(train, [(0,), (0,), (0,)])
        self.assertAlmostEqual(queries[0][0], 2.0)

    def test_tiny_and_huge_spreads(self):
        # Squaring these deviations would give zero or overflow.
        for size in (1e-170, 1e200):
            train, queries = standardize([(0,), (size,)], [(2 * size,)])
            self.assertAlmostEqual(train[0][0], -1.0)
            self.assertAlmostEqual(train[1][0], 1.0)
            self.assertAlmostEqual(queries[0][0], 3.0)

    def test_random_mean_and_deviation(self):
        rng = random.Random(12)
        for _ in range(200):
            train = [(rng.uniform(-9, 9), 5) for _ in range(rng.randint(2, 9))]
            got, _ = standardize(train, [])
            column = [row[0] for row in got]
            self.assertAlmostEqual(sum(column), 0)
            self.assertAlmostEqual(sum(v * v for v in column) / len(column), 1)
            self.assertEqual({row[1] for row in got}, {0})

    def test_rescaling_can_change_a_prediction(self):
        train, labels, query = [(0, 1000), (1, 1100), (0, 2000)], list("aba"), [(0, 1090)]
        self.assertEqual(knn_predict(train, labels, query, 1), ["b"])
        new_train, new_query = standardize(train, query)
        self.assertEqual(knn_predict(new_train, labels, new_query, 1), ["a"])

    def test_errors(self):
        for train, queries in (([], []), ([(1,), (1, 2)], []), ([(1,)], [(1, 2)])):
            with self.assertRaises(ValueError):
                standardize(train, queries)


class ChooseKTests(unittest.TestCase):
    points = [(0,), (1,), (2,), (3,), (10,), (11,), (12,)]
    labels = list("aabaabb")

    def test_example(self):
        self.assertEqual(choose_k([(0,), (1,), (2,), (3,), (4,)], list("aabaa"), [1, 3]), 3)

    def test_equal_scores_go_to_smallest(self):
        points = [(0,), (1,), (2,), (10,), (11,), (12,)]
        self.assertEqual(choose_k(points, list("aaabbb"), [2, 1, 2]), 1)

    def test_errors(self):
        for candidates in ([], [0], [-1], [7], [1, 7], [True]):
            with self.subTest(candidates=candidates):
                with self.assertRaises(ValueError):
                    choose_k(self.points, self.labels, candidates)
        self.assertEqual(choose_k(self.points, self.labels, [6]), 6)
        with self.assertRaises(ValueError):
            choose_k([(1,)], ["a"], [1])

    def test_random_against_removal(self):
        rng = random.Random(5)
        for _ in range(300):
            points, labels, _, _ = random_case(rng)
            if len(points) < 2:
                continue
            scores = {}
            for k in range(1, len(points)):
                scores[k] = sum(
                    slow_predict(
                        points[:i] + points[i + 1:], labels[:i] + labels[i + 1:],
                        points[i], k,
                    ) == labels[i]
                    for i in range(len(points))
                )
            want = min(k for k in scores if scores[k] == max(scores.values()))
            self.assertEqual(choose_k(points, labels, list(scores)), want)


if __name__ == "__main__":
    unittest.main()
