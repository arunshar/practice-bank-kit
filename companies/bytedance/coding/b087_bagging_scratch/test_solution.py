"""Tests for b087. Run with: practicebank test b087 --target solution"""

import math
import random
import sys
import unittest
from collections import Counter
from fractions import Fraction

from solution import (
    BaggingClassifier,
    BaggingRegressor,
    DecisionTree,
    bootstrap_indices,
    fit_template_ensemble,
    majority_vote,
    mean_vote,
    predict_template_ensemble,
)

# Data of the worked examples in question.md.
ROWS = [[1], [2], [3], [4]]
LABELS = [0, 0, 1, 1]
TARGETS = [10, 12, 20, 22]
SAMPLES = [[0, 0, 1, 2], [0, 2, 3, 3], [0, 1, 1, 0]]


# ---------------------------------------------------------------------------
# Brute force reference: score every cut from its definition, in fractions
# ---------------------------------------------------------------------------

def brute_impurity(goals, task):
    """Impurity times the number of rows, straight from the definition."""
    n = len(goals)
    if task == "classification":
        return n * (1 - sum(Fraction(c, n) ** 2 for c in Counter(goals).values()))
    mean = sum(Fraction(g) for g in goals) / n
    return sum((Fraction(g) - mean) ** 2 for g in goals)


def brute_leaf(goals, task):
    if task == "regression":
        return sum(Fraction(g) for g in goals) / len(goals)
    best = None
    for label in sorted(set(goals)):
        if best is None or goals.count(label) > goals.count(best):
            best = label
    return best


def brute_tree_predict(rows, goals, query, task, max_depth):
    """Rebuild only the path that the query takes."""
    depth = 0
    while (max_depth is None or depth < max_depth) and len(set(goals)) > 1:
        options = []
        for feature in range(len(query)):
            values = sorted({Fraction(row[feature]) for row in rows})
            for low, high in zip(values, values[1:]):
                cut = (low + high) / 2
                left = [g for r, g in zip(rows, goals) if r[feature] <= cut]
                right = [g for r, g in zip(rows, goals) if r[feature] > cut]
                cost = brute_impurity(left, task) + brute_impurity(right, task)
                options.append((cost, feature, cut))
        if not options:
            break
        _, feature, cut = min(options)
        side = query[feature] <= cut
        kept = [(r, g) for r, g in zip(rows, goals) if (r[feature] <= cut) == side]
        rows = [r for r, _ in kept]
        goals = [g for _, g in kept]
        depth += 1
    return brute_leaf(goals, task)


def brute_bagging(rows, goals, samples, query, task, max_depth):
    votes = [
        brute_tree_predict([rows[i] for i in s], [goals[i] for i in s], query, task, max_depth)
        for s in samples
    ]
    return brute_leaf(votes, task)


class NearestRow:
    """A second base learner, used to test the pluggable factory."""

    def fit(self, rows, targets):
        self.pairs = list(zip(rows, targets))

    def predict_one(self, row):
        def distance(pair):
            return sum((a - b) ** 2 for a, b in zip(pair[0], row))

        return min(self.pairs, key=distance)[1]


class Recorder:
    """A stand-in for a supplied classifier. It records its sample and replays answers."""

    def __init__(self, answers=()):
        self.answers = list(answers)
        self.rows = self.labels = None

    def fit(self, rows, labels):
        self.rows, self.labels = list(rows), list(labels)

    def predict(self, rows):
        return tuple(self.answers)


class TemplateTests(unittest.TestCase):
    ROWS = [[i] for i in range(40)]
    LABELS = [100 + i for i in range(40)]

    def test_example_from_question(self):
        models = [Recorder([0, 2]), Recorder([1, 2]), Recorder([1, 0])]
        self.assertEqual(predict_template_ensemble(models, [[5], [6]]), [1, 2])

    def test_each_classifier_gets_its_own_sample_with_replacement(self):
        models = fit_template_ensemble(self.ROWS, self.LABELS, Recorder, 5, seed=3)
        self.assertEqual(len(models), 5)
        self.assertEqual(len({id(model) for model in models}), 5)
        for model in models:
            self.assertEqual(len(model.rows), 40)
            self.assertEqual(model.labels, [100 + row[0] for row in model.rows])
            self.assertLess(len({row[0] for row in model.rows}), 40)  # rows repeat
        self.assertEqual(len({tuple(model.labels) for model in models}), 5)

    def test_seed_and_global_state(self):
        random.seed(7)
        state = random.getstate()
        samples = [
            [m.labels for m in fit_template_ensemble(self.ROWS, self.LABELS, Recorder, 3, seed)]
            for seed in (1, 1, 2)
        ]
        self.assertEqual(random.getstate(), state)
        self.assertEqual(samples[0], samples[1])
        self.assertNotEqual(samples[0], samples[2])

    def test_vote_tie_and_negative_and_text_labels(self):
        self.assertEqual(predict_template_ensemble([Recorder([4]), Recorder([-1])], [[0]]), [-1])
        self.assertEqual(predict_template_ensemble([Recorder(["b"]), Recorder(["a"])], [[0]]), ["a"])

    def test_no_query_and_iterator_of_queries(self):
        self.assertEqual(predict_template_ensemble([Recorder()], []), [])
        self.assertEqual(predict_template_ensemble([Recorder([1, 1])], iter([[0], [1]])), [1, 1])

    def test_bad_input(self):
        for rows, labels, count in (
            ([], [], 1), ([[1]], [0, 1], 1), ([[1], [2]], [0], 1),
            ([[1]], [0], 0), ([[1]], [0], -1), ([[1]], [0], True),
        ):
            with self.subTest(rows=rows, count=count), self.assertRaises(ValueError):
                fit_template_ensemble(rows, labels, Recorder, count)
        with self.assertRaises(ValueError):
            predict_template_ensemble([], [[0]])
        for wrong in ([1], [1, 2, 3]):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                predict_template_ensemble([Recorder([1, 2]), Recorder(wrong)], [[0], [1]])

    def test_vote_against_brute_force(self):
        rng = random.Random(90)
        for _ in range(200):
            width = rng.randint(1, 5)
            table = [[rng.randint(-2, 2) for _ in range(width)] for _ in range(rng.randint(1, 6))]
            expected = [brute_leaf(list(column), "classification") for column in zip(*table)]
            models = [Recorder(answers) for answers in table]
            self.assertEqual(predict_template_ensemble(models, [[0]] * width), expected, table)


class ExampleTests(unittest.TestCase):
    def test_example_1_classification(self):
        model = BaggingClassifier(n_estimators=3, max_depth=1).fit(ROWS, LABELS, SAMPLES)
        self.assertEqual([t.threshold[0] for t in model.learners[:2]], [2.5, 2.0])
        votes = [[t.predict_one([x]) for t in model.learners] for x in (1, 2.2, 4)]
        self.assertEqual(votes, [[0, 0, 0], [0, 1, 0], [1, 1, 0]])
        self.assertEqual(model.predict([[1], [2.2], [4]]), [0, 0, 1])

    def test_example_2_regression(self):
        model = BaggingRegressor(n_estimators=3, max_depth=1).fit(ROWS, TARGETS, SAMPLES)
        self.assertEqual([t.threshold[0] for t in model.learners], [2.5, 2.0, 1.5])
        low, high = model.predict([[1], [4]])
        self.assertAlmostEqual(low, 92 / 9)
        self.assertAlmostEqual(high, 160 / 9)

    def test_example_3_votes(self):
        self.assertEqual(majority_vote([1, 0, 1]), 1)
        self.assertEqual(majority_vote([1, 0]), 0)
        self.assertEqual(majority_vote(["b", "a", "b", "a"]), "a")
        self.assertEqual(mean_vote([1, 2, 6]), 3.0)

    def test_example_4_soft_voting(self):
        model = BaggingClassifier(n_estimators=3, max_depth=1).fit(ROWS, LABELS, SAMPLES)
        shares = model.predict_proba([[4]])[0]
        self.assertEqual(sorted(shares), [0, 1])
        self.assertAlmostEqual(shares[0], 1 / 3)
        self.assertAlmostEqual(shares[1], 2 / 3)

    def test_example_5_out_of_bag(self):
        model = BaggingClassifier(n_estimators=3, max_depth=1).fit(ROWS, LABELS, SAMPLES)
        self.assertEqual(model.oob_predictions(), [None, 0, 0, 0])
        self.assertAlmostEqual(model.oob_error(), 2 / 3)


class SamplingTests(unittest.TestCase):
    def test_range_and_size(self):
        rng = random.Random(1)
        for n in (1, 2, 5):
            drawn = bootstrap_indices(n, 400, rng)
            self.assertEqual(len(drawn), 400)
            self.assertEqual(set(drawn), set(range(n)))  # both ends are reachable

    def test_draws_are_close_to_uniform(self):
        counts = Counter(bootstrap_indices(10, 50_000, random.Random(2)))
        for index in range(10):
            self.assertAlmostEqual(counts[index] / 50_000, 0.1, delta=0.01)

    def test_unique_share_is_close_to_theory(self):
        n = 5_000
        share = len(set(bootstrap_indices(n, n, random.Random(3)))) / n
        self.assertAlmostEqual(share, 1 - (1 - 1 / n) ** n, delta=0.03)

    def test_without_replacement(self):
        drawn = bootstrap_indices(8, 8, random.Random(4), replace=False)
        self.assertEqual(sorted(drawn), list(range(8)))
        with self.assertRaises(ValueError):
            bootstrap_indices(8, 9, random.Random(4), replace=False)

    def test_bad_sizes(self):
        for n, size in ((0, 1), (1, 0), (-1, 1), (3, -1), (2.0, 1), (True, 1)):
            with self.subTest(n=n, size=size), self.assertRaises(ValueError):
                bootstrap_indices(n, size, random.Random(0))


class VoteTests(unittest.TestCase):
    def test_negative_labels(self):
        self.assertEqual(majority_vote([-1, 0, -1]), -1)
        self.assertEqual(majority_vote([0, -1]), -1)
        self.assertEqual(majority_vote([10, 9]), 9)

    def test_bad_votes(self):
        for votes in ([], [1, "a"], [[1], [2]], [math.nan]):
            with self.subTest(votes=votes), self.assertRaises(ValueError):
                majority_vote(votes)
        for values in ([], [math.inf], ["1"], [None], [True], [10**400]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                mean_vote(values)

    def test_mean_does_not_depend_on_order(self):
        values = [0.1] * 10 + [1e6, -1e6]
        self.assertEqual(mean_vote(values), mean_vote(values[::-1]))


class TreeTests(unittest.TestCase):
    def test_value_on_threshold_goes_left(self):
        tree = DecisionTree().fit([[1], [3]], ["left", "right"])
        self.assertEqual(tree.threshold[0], 2.0)
        self.assertEqual(tree.predict_one([2]), "left")
        self.assertEqual(tree.predict_one([2.0000001]), "right")

    def test_split_tie_takes_lowest_feature_then_threshold(self):
        tree = DecisionTree(max_depth=1).fit([[1, 1], [2, 2]], [0, 1])
        self.assertEqual(tree.feature[0], 0)
        tree = DecisionTree(max_depth=1).fit([[1], [2], [3]], [0, 1, 0])
        self.assertEqual(tree.threshold[0], 1.5)

    def test_split_without_gain_is_allowed(self):
        rows = [[0, 0], [0, 1], [1, 0], [1, 1]]
        tree = DecisionTree(max_depth=2).fit(rows, [0, 1, 1, 0])
        self.assertEqual([tree.predict_one(r) for r in rows], [0, 1, 1, 0])

    def test_equal_rows_give_one_leaf(self):
        tree = DecisionTree().fit([[5], [5], [5]], [2, 1, 2])
        self.assertEqual(len(tree.feature), 1)
        self.assertEqual(tree.predict_one([5]), 2)

    def test_leaf_tie_and_unusual_labels(self):
        # Equal rows cannot be split, so the leaf has to break the tie itself.
        self.assertEqual(DecisionTree().fit([[0]] * 4, [0, -2, 0, -2]).predict_one([0]), -2)
        # A full-width digit two sorts after the ASCII digit nine as a string.
        self.assertEqual(DecisionTree().fit([[0]] * 2, ["\uff12", "9"]).predict_one([0]), "9")

    def test_negative_and_zero_features(self):
        tree = DecisionTree().fit([[-3], [-1], [0], [0]], [1, 1, 0, 0])
        self.assertEqual(tree.threshold[0], -0.5)
        self.assertEqual([tree.predict_one([x]) for x in (-0.5, -0.4, -0.0)], [1, 0, 0])

    def test_depth_limits(self):
        rows, labels = [[1], [2], [3]], [0, 1, 1]
        self.assertEqual(DecisionTree(max_depth=0).fit(rows, labels).feature, [None])
        alternating = [i % 2 for i in range(8)]
        stump = DecisionTree(max_depth=1).fit([[i] for i in range(8)], alternating)
        self.assertEqual(len(stump.feature), 3)

    def test_neighbouring_floats_can_be_split(self):
        low = 1.0
        for _ in range(4):
            high = math.nextafter(low, 2.0)
            tree = DecisionTree().fit([[low], [high]], [0, 1])
            self.assertEqual([tree.predict_one([low]), tree.predict_one([high])], [0, 1])
            low = high

    def test_very_large_features(self):
        tree = DecisionTree().fit([[1.6e308], [1.7e308]], [0, 1])
        self.assertTrue(1.6e308 < tree.threshold[0] < 1.7e308)  # low + high overflows
        self.assertEqual([tree.predict_one([1.6e308]), tree.predict_one([1.7e308])], [0, 1])

    def test_deep_tree_needs_no_recursion(self):
        # Each target is three times the one before, so each cut removes only
        # the last row. The tree gets deeper than the lowered recursion limit.
        n = 600
        rows = [[i] for i in range(n)]
        targets = [3**i for i in range(n)]
        limit = sys.getrecursionlimit()
        sys.setrecursionlimit(400)
        try:
            tree = DecisionTree("regression").fit(rows, targets)
            answers = [tree.predict_one(row) for row in rows]
        finally:
            sys.setrecursionlimit(limit)
        depth, node = 0, 0
        while tree.feature[node] is not None:
            node, depth = tree.left[node], depth + 1
        self.assertGreater(depth, 500)
        self.assertEqual(answers, [float(target) for target in targets])

    def test_split_scores_agree_across_features(self):
        # Feature 1 separates the targets perfectly. Feature 0 starts with a 9,
        # so shifting the targets separately per feature would favor feature 0.
        rows = [[2, 1], [3, 1], [4, 1], [5, 1], [1, 2], [6, 2]]
        tree = DecisionTree("regression", max_depth=1).fit(rows, [1, 1, 1, 1, 9, 9])
        self.assertEqual((tree.feature[0], tree.threshold[0]), (1, 1.5))

    def test_large_target_offset_keeps_the_split(self):
        offset = 10**12
        plain = DecisionTree("regression", max_depth=1).fit(ROWS, TARGETS)
        moved = DecisionTree("regression", max_depth=1).fit(
            ROWS, [float(t + offset) for t in TARGETS]
        )
        self.assertEqual(plain.threshold, moved.threshold)

    def test_random_features_skip_constant_ones(self):
        rows = [[7, 7, i, 7] for i in range(6)]
        for seed in range(20):
            tree = DecisionTree(max_features=1, rng=random.Random(seed))
            tree.fit(rows, [0, 0, 0, 1, 1, 1])
            self.assertEqual(tree.feature[0], 2)

    def test_random_features_vary_and_respect_the_limit(self):
        rows = [[i, i, i] for i in range(4)]
        roots = Counter()
        for seed in range(300):
            tree = DecisionTree(max_features=1, rng=random.Random(seed)).fit(rows, LABELS)
            roots[tree.feature[0]] += 1
        self.assertEqual(set(roots), {0, 1, 2})
        self.assertGreater(min(roots.values()), 60)
        # With two of three features, the tie rule picks 2 only if it can pick
        # neither 0 nor 1, and that cannot happen.
        for seed in range(50):
            tree = DecisionTree(max_features=2, rng=random.Random(seed)).fit(rows, LABELS)
            self.assertIn(tree.feature[0], (0, 1))

    def test_bad_settings(self):
        for settings in (
            {"task": "ranking"}, {"max_depth": -1}, {"max_depth": 1.5},
            {"max_depth": True}, {"max_features": 0},
        ):
            with self.subTest(settings=settings), self.assertRaises(ValueError):
                DecisionTree(**settings)
        with self.assertRaises(ValueError):
            DecisionTree(max_features=2).fit(ROWS, LABELS)
        with self.assertRaises(ValueError):
            DecisionTree("regression").fit(ROWS, TARGETS).proba_one([1])
        with self.assertRaises(RuntimeError):
            DecisionTree().predict_one([1])
        with self.assertRaises(ValueError):
            DecisionTree().fit(ROWS, LABELS).predict_one([1, 2])


class EnsembleTests(unittest.TestCase):
    def test_one_row(self):
        self.assertEqual(BaggingClassifier(5).fit([[3]], ["x"]).predict([[0], [9]]), ["x", "x"])
        self.assertEqual(BaggingRegressor(5).fit([[3]], [2.5]).predict([[0]]), [2.5])

    def test_negative_zero_and_text_labels(self):
        rows = [[i] for i in range(10)]
        for names in ((-1, 0), (0, 1), ("cat", "dog"), (-5, 7)):
            labels = [names[0]] * 5 + [names[1]] * 5
            model = BaggingClassifier(31, seed=5).fit(rows, labels)
            self.assertEqual(model.predict([[0], [9]]), list(names))

    def test_vote_tie_takes_smallest_label(self):
        model = BaggingClassifier(2).fit([[0], [1]], [7, 3], [[0], [1]])
        self.assertEqual(model.predict([[0]]), [3])
        self.assertEqual(model.predict_soft([[0]]), [3])

    def test_soft_and_hard_voting_can_differ(self):
        rows = [[0]] * 6
        labels = [0, 0, 1, 1, 1, 0]
        samples = [[0, 1, 2, 3, 4]] * 2 + [[0, 1, 5]]
        model = BaggingClassifier(3).fit(rows, labels, samples)
        self.assertEqual(model.predict([[0]]), [1])
        self.assertEqual(model.predict_soft([[0]]), [0])
        self.assertAlmostEqual(model.predict_proba([[0]])[0][1], 0.4)

    def test_soft_voting_when_a_sample_misses_a_class(self):
        # The second learner never saw "b", and no learner saw "c".
        rows, labels = [[0], [0], [0]], ["a", "b", "c"]
        model = BaggingClassifier(2).fit(rows, labels, [[0, 1, 1, 1], [0]])
        self.assertEqual(model.predict_proba([[0]]), [{"a": 0.625, "b": 0.375, "c": 0.0}])
        self.assertEqual(model.predict_soft([[0]]), ["a"])

    def test_soft_tie_is_exact(self):
        # The six shares of label 0 are 0.1, 0.2, 0.7, 1.0, 0.5 and 0.5. They add
        # up to exactly 3 in fractions, so both labels have a mean share of 1/2.
        rows = [[0]] * 20
        labels = [0] * 10 + [1] * 10
        samples = [[0] * k + [10] * (10 - k) for k in (1, 2, 7, 10, 5, 5)]
        model = BaggingClassifier(6).fit(rows, labels, samples)
        self.assertEqual(model.predict_proba([[0]]), [{0: 0.5, 1: 0.5}])
        self.assertEqual(model.predict_soft([[0]]), [0])

    def test_seed_fixes_the_result_and_more_learners_keep_the_first(self):
        rows = [[i, (i * 7) % 5] for i in range(12)]
        labels = [i % 3 for i in range(12)]
        small = BaggingClassifier(4, max_features=1, seed=9).fit(rows, labels)
        again = BaggingClassifier(4, max_features=1, seed=9).fit(rows, labels)
        large = BaggingClassifier(8, max_features=1, seed=9).fit(rows, labels)
        other = BaggingClassifier(4, max_features=1, seed=10).fit(rows, labels)
        self.assertEqual(small.samples, again.samples)
        self.assertEqual(small.samples, large.samples[:4])
        self.assertEqual([t.feature for t in small.learners], [t.feature for t in large.learners[:4]])
        self.assertNotEqual(small.samples, other.samples)
        self.assertEqual(len({tuple(s) for s in large.samples}), 8)

    def test_global_random_state_is_untouched(self):
        random.seed(123)
        before = random.getstate()
        BaggingClassifier(3, max_features=1).fit(ROWS, LABELS)
        self.assertEqual(random.getstate(), before)

    def test_sample_size_and_pasting(self):
        rows = [[i] for i in range(9)]
        labels = [i % 2 for i in range(9)]
        model = BaggingClassifier(6, max_samples=4, replace=False).fit(rows, labels)
        for sample in model.samples:
            self.assertEqual(len(sample), 4)
            self.assertEqual(len(set(sample)), 4)
        self.assertEqual({len(s) for s in BaggingClassifier(6).fit(rows, labels).samples}, {9})
        full = BaggingClassifier(6, replace=False).fit(rows, labels)
        self.assertEqual(full.predict(rows), labels)  # six equal trees fit the data
        with self.assertRaises(ValueError):
            BaggingClassifier(2, max_samples=10, replace=False).fit(rows, labels)

    def test_custom_learner(self):
        model = BaggingClassifier(3, make_learner=lambda rng: NearestRow())
        model.fit(ROWS, LABELS, SAMPLES)
        self.assertEqual(model.predict([[1], [3], [4]]), [0, 1, 1])
        self.assertEqual(len({id(learner) for learner in model.learners}), 3)
        with self.assertRaises(ValueError):
            model.predict_soft([[1]])
        with self.assertRaises(ValueError):
            BaggingClassifier(3, max_depth=1, make_learner=lambda rng: NearestRow())

    def test_inputs_are_not_changed(self):
        rows, labels = [[1, 2], [3, 4], [5, 6]], [1, 0, 1]
        samples = [[2, 0], [1, 1]]
        BaggingClassifier(2).fit(rows, labels, samples).predict(rows)
        self.assertEqual(rows, [[1, 2], [3, 4], [5, 6]])
        self.assertEqual((labels, samples), ([1, 0, 1], [[2, 0], [1, 1]]))

    def test_no_query(self):
        self.assertEqual(BaggingClassifier(2).fit(ROWS, LABELS).predict([]), [])

    def test_oob_regression_and_full_cover(self):
        model = BaggingRegressor(2).fit([[0], [1]], [4, 10], [[0], [1]])
        self.assertEqual(model.oob_predictions(), [10.0, 4.0])
        self.assertEqual(model.oob_error(), 36.0)
        covered = BaggingRegressor(1).fit([[0], [1]], [4, 10], [[0, 1]])
        self.assertEqual(covered.oob_predictions(), [None, None])
        with self.assertRaises(ValueError):
            covered.oob_error()

    def test_bad_sample_indices(self):
        for sample in ([-1], [4], [0, -4], [], [1.0], [True]):
            with self.subTest(sample=sample), self.assertRaises(ValueError):
                BaggingClassifier(1).fit(ROWS, LABELS, [sample])
        with self.assertRaises(ValueError):
            BaggingClassifier(2).fit(ROWS, LABELS, [[0]])

    def test_bad_training_input(self):
        for rows, labels in (
            ([], []), ([[1]], [0, 1]), ([[1], [1, 2]], [0, 1]), ([[], []], [0, 1]),
            ([[math.nan]], [0]), ([[math.inf]], [0]), ([["1"]], [0]), ([[None]], [0]),
            ([[True]], [0]), ([[1], [2]], [0, "a"]), ([[1]], [math.nan]),
        ):
            with self.subTest(rows=rows, labels=labels), self.assertRaises(ValueError):
                BaggingClassifier(2).fit(rows, labels)
        for target in (math.nan, math.inf, "3", None):
            with self.subTest(target=target), self.assertRaises(ValueError):
                BaggingRegressor(2).fit([[1]], [target])

    def test_bad_settings_and_queries(self):
        for settings in (
            {"n_estimators": 0}, {"n_estimators": -2}, {"n_estimators": 2.0},
            {"max_samples": 0}, {"max_depth": -1}, {"max_features": 0},
        ):
            with self.subTest(settings=settings), self.assertRaises(ValueError):
                BaggingClassifier(**settings)
        for call in ("predict", "predict_soft", "predict_proba"):
            with self.assertRaises(RuntimeError):
                getattr(BaggingClassifier(2), call)([[1]])
        with self.assertRaises(RuntimeError):
            BaggingClassifier(2).oob_predictions()
        model = BaggingClassifier(2).fit(ROWS, LABELS)
        for query in ([1, 2], [], [math.nan]):
            with self.subTest(query=query), self.assertRaises(ValueError):
                model.predict([query])


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(87)
        for trial in range(250):
            n = rng.randint(1, 9)
            width = rng.randint(1, 3)
            rows = [[rng.randint(-3, 3) for _ in range(width)] for _ in range(n)]
            depth = rng.choice([None, 0, 1, 2, 3])
            learners = rng.randint(1, 6)
            settings = {
                "n_estimators": learners,
                "max_depth": depth,
                "max_samples": rng.choice([None, 1, n, n + 2]),
                "seed": trial,
            }
            queries = rows + [[rng.randint(-8, 8) / 2 for _ in range(width)] for _ in range(4)]
            labels = [rng.choice([-1, 0, 2]) for _ in range(n)]
            targets = [rng.randint(-5, 5) for _ in range(n)]

            model = BaggingClassifier(**settings).fit(rows, labels)
            expected = [
                brute_bagging(rows, labels, model.samples, q, "classification", depth)
                for q in queries
            ]
            self.assertEqual(model.predict(queries), expected, (trial, rows, labels))

            model = BaggingRegressor(**settings).fit(rows, targets)
            for query, answer in zip(queries, model.predict(queries)):
                want = brute_bagging(rows, targets, model.samples, query, "regression", depth)
                self.assertAlmostEqual(answer, float(want), places=9)

    def test_out_of_bag_against_brute_force(self):
        rng = random.Random(88)
        for trial in range(100):
            n = rng.randint(2, 8)
            rows = [[rng.randint(0, 4)] for _ in range(n)]
            labels = [rng.randint(0, 2) for _ in range(n)]
            model = BaggingClassifier(rng.randint(1, 5), max_depth=2, seed=trial).fit(rows, labels)
            expected = []
            for i in range(n):
                unseen = [s for s in model.samples if i not in s]
                expected.append(
                    brute_bagging(rows, labels, unseen, rows[i], "classification", 2)
                    if unseen else None
                )
            self.assertEqual(model.oob_predictions(), expected)

    def test_bagging_lowers_the_error_of_a_deep_tree(self):
        rng = random.Random(89)

        def curve(x):
            return math.sin(6 * x)

        rows = [[rng.random()] for _ in range(150)]
        targets = [curve(r[0]) + rng.gauss(0, 0.5) for r in rows]
        grid = [[i / 200] for i in range(201)]

        def error(answers):
            return sum((a - curve(g[0])) ** 2 for a, g in zip(answers, grid)) / len(grid)

        tree = DecisionTree("regression").fit(rows, targets)
        single = error([tree.predict_one(g) for g in grid])
        bagged = error(BaggingRegressor(40, seed=1).fit(rows, targets).predict(grid))
        self.assertLess(bagged, 0.75 * single)


class AdversarialTests(unittest.TestCase):
    def test_nan_and_unhashable_labels_are_refused(self):
        for labels in ([0.0, float("nan")], [[0], [1]]):
            with self.assertRaises(ValueError):
                BaggingClassifier().fit([[1], [2]], labels)

    def test_smallest_label_wins_a_tie_for_negative_and_huge_labels(self):
        huge = 10**30
        self.assertEqual(majority_vote([0, -huge, huge, -huge, huge, 0]), -huge)
        self.assertEqual(majority_vote(["\u0663", "3", "\u0663", "3"]), "3")

    def test_subnormal_features_can_be_split(self):
        rows = [[5e-324], [1e-323]]
        tree = DecisionTree().fit(rows, [0, 1])
        self.assertEqual([tree.predict_one(row) for row in rows], [0, 1])

    def test_template_classifier_that_returns_too_many_labels(self):
        class TooMany:
            def fit(self, rows, labels):
                pass

            def predict(self, rows):
                return [0] * (len(rows) + 1)

        models = fit_template_ensemble(ROWS, LABELS, TooMany, 3)
        with self.assertRaises(ValueError):
            predict_template_ensemble(models, ROWS)


if __name__ == "__main__":
    unittest.main()
