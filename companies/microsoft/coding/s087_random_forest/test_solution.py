"""Tests for s087. The reference in this file is a slow, literal, recursive build."""
import copy
import json
import math
import random
import sys
import time
import unittest
from fractions import Fraction

from solution import (
    out_of_bag_error,
    random_forest_predict,
    random_forest_predict_multiclass,
    random_forest_regress,
    run_json,
)


def make(X, y, X_test, n_estimators=1, max_depth=2, seed=0):
    return {
        "X": X,
        "y": y,
        "X_test": X_test,
        "n_estimators": n_estimators,
        "max_depth": max_depth,
        "seed": seed,
    }


# ---------------------------------------------------------------------------
# Slow reference
# ---------------------------------------------------------------------------

def ref_leaf(targets, regression):
    if regression:
        return sum(Fraction(t) for t in targets) / len(targets)
    return min(set(targets), key=lambda label: (-targets.count(label), label))


def ref_impurity(targets, regression):
    size = len(targets)
    if regression:
        mean = ref_leaf(targets, True)
        return sum((Fraction(t) - mean) ** 2 for t in targets) / size
    return 1 - sum(Fraction(targets.count(label), size) ** 2 for label in set(targets))


def ref_tree(X, y, members, depth, max_depth, k, rng, regression):
    targets = [y[i] for i in members]
    if depth == max_depth or len(set(targets)) == 1:
        return ref_leaf(targets, regression)
    best = None
    for feature in sorted(rng.sample(range(len(X[0])), k)):
        values = sorted({X[i][feature] for i in members})
        for low, high in zip(values, values[1:]):
            threshold = (low + high) / 2
            left = [i for i in members if X[i][feature] <= threshold]
            right = [i for i in members if X[i][feature] > threshold]
            score = sum(
                len(side) * ref_impurity([y[i] for i in side], regression)
                for side in (left, right)
            ) / len(members)
            if best is None or score < best[0]:
                best = (score, feature, threshold, left, right)
    if best is None:
        return ref_leaf(targets, regression)
    _, feature, threshold, left, right = best
    left_tree = ref_tree(X, y, left, depth + 1, max_depth, k, rng, regression)
    right_tree = ref_tree(X, y, right, depth + 1, max_depth, k, rng, regression)
    return (feature, threshold, left_tree, right_tree)


def ref_walk(tree, row):
    while isinstance(tree, tuple):
        feature, threshold, left, right = tree
        tree = left if row[feature] <= threshold else right
    return tree


def ref_forest(data, regression=False):
    X, y = data["X"], data["y"]
    n, d = len(X), len(X[0])
    k = max(1, d // 3) if regression else max(1, math.floor(math.sqrt(d)))
    rng = random.Random(data["seed"])
    forest = []
    for _ in range(data["n_estimators"]):
        drawn = [rng.randrange(n) for _ in range(n)]
        forest.append((ref_tree(X, y, drawn, 0, data["max_depth"], k, rng, regression), drawn))
    return forest


def ref_predict(data, regression=False):
    forest = ref_forest(data, regression)
    return [
        ref_leaf([ref_walk(tree, row) for tree, _ in forest], regression)
        for row in data["X_test"]
    ]


def ref_oob(data):
    forest = ref_forest(data)
    wrong = judged = 0
    for i, row in enumerate(data["X"]):
        votes = [ref_walk(tree, row) for tree, drawn in forest if i not in drawn]
        if votes:
            judged += 1
            wrong += ref_leaf(votes, False) != data["y"][i]
    return wrong / judged if judged else None


def random_case(rng, labels, max_n=14):
    n, d = rng.randint(1, max_n), rng.randint(1, 10)
    spread = rng.choice([1, 3, 20])

    def row():
        if spread == 20:
            return [rng.randint(-80, 80) / 4 for _ in range(d)]
        return [rng.randint(-spread, spread) for _ in range(d)]

    return make(
        [row() for _ in range(n)],
        [labels(rng) for _ in range(n)],
        [row() for _ in range(rng.randint(0, 6))],
        n_estimators=rng.randint(1, 6),
        max_depth=rng.randint(0, 5),
        seed=rng.randint(0, 10**6),
    )


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class ExampleTests(unittest.TestCase):
    def test_example_1_from_the_source(self):
        data = make([[0], [1], [2]], [0, 1, 1], [[0], [1], [3]])
        self.assertEqual(random_forest_predict(data), [0, 1, 1])

    def test_example_2_equal_scores_keep_the_first_threshold(self):
        # Rows 2, 0, 1 are drawn. Thresholds 0.5 and 1.5 have the same score.
        # With 0.5 the right leaf holds one label of each kind and answers 0.
        data = make([[0], [1], [2]], [0, 1, 0], [[0.5], [1], [2]], max_depth=1, seed=6)
        self.assertEqual(random_forest_predict(data), [0, 0, 0])

    def test_example_3_split_without_gain(self):
        X = [[0, 0], [0, 1], [1, 0], [1, 1]]
        data = make(X, [0, 1, 1, 0], X, max_depth=2, seed=4)
        self.assertEqual(random_forest_predict(data), [0, 1, 1, 0])
        data["max_depth"] = 1
        self.assertEqual(random_forest_predict(data), [0, 0, 0, 0])

    def test_example_4_vote_tie(self):
        # Tree 1 draws rows 0, 0 and answers 0. Tree 2 draws 1, 0 and splits.
        data = make([[0], [1]], [0, 1], [[0], [1]], n_estimators=2, max_depth=1, seed=1)
        self.assertEqual(random_forest_predict(data), [0, 0])

    def test_example_5_regression(self):
        data = make([[0], [1], [2]], [10, 20, 40], [[0], [1], [3]], n_estimators=2)
        self.assertEqual(random_forest_regress(data), [15.0, 20.0, 30.0])

    def test_example_6_out_of_bag(self):
        data = make([[0], [1], [2]], [0, 1, 1], [], n_estimators=3)
        self.assertEqual(out_of_bag_error(data), 0.5)
        del data["X_test"]  # this field is not needed here
        self.assertEqual(out_of_bag_error(data), 0.5)

    def test_example_7_more_than_two_labels(self):
        data = make([[0], [1], [2], [3]], [7, 7, -1, 3], [[0], [2], [3]], 5, 2, seed=1)
        self.assertEqual(random_forest_predict_multiclass(data), [7, -1, 3])


class RuleTests(unittest.TestCase):
    def test_value_on_the_threshold_goes_left(self):
        # Rows 1, 1, 0 are drawn, so the threshold is 0.5.
        data = make([[0], [1], [2]], [0, 1, 1], [[0.5], [0.500001]])
        self.assertEqual(random_forest_predict(data), [0, 1])

    def test_depth_zero_is_one_leaf(self):
        # Rows 1, 1, 0 are drawn, so label 1 has the majority everywhere.
        data = make([[0], [1], [2]], [0, 1, 1], [[-9], [9]], max_depth=0)
        self.assertEqual(random_forest_predict(data), [1, 1])

    def test_leaf_tie_answers_zero(self):
        # Rows 1, 0 are drawn, and both rows look the same.
        for seed in range(20):
            data = make([[5], [5]], [0, 1], [[5]], max_depth=3, seed=seed)
            draw = random.Random(seed)
            labels = {draw.randrange(2) for _ in range(2)}
            expected = 1 if labels == {1} else 0
            self.assertEqual(random_forest_predict(data), [expected])

    def test_one_training_row(self):
        for label in (0, 1):
            data = make([[3, 4]], [label], [[0, 0], [9, 9]], n_estimators=4)
            self.assertEqual(random_forest_predict(data), [label, label])

    def test_one_class_only(self):
        data = make([[1], [2], [3]], [1, 1, 1], [[0], [8]], n_estimators=3)
        self.assertEqual(random_forest_predict(data), [1, 1])

    def test_no_queries(self):
        data = make([[1], [2]], [0, 1], [])
        self.assertEqual(random_forest_predict(data), [])
        self.assertEqual(random_forest_predict_multiclass(data), [])
        self.assertEqual(random_forest_regress(data), [])

    def test_neighboring_floats_are_separated(self):
        low = 1.0
        for _ in range(4):  # one of two neighbors rounds the midpoint upward
            high = math.nextafter(low, 2.0)
            data = make([[low], [high]], [0, 1], [[low], [high]], 25, 3, seed=3)
            self.assertEqual(random_forest_predict(data), [0, 1])
            low = high

    def test_very_large_features(self):
        data = make([[1e308], [1.7e308]], [0, 1], [[1e308], [1.3e308], [1.7e308]], 25, 3, seed=3)
        self.assertEqual(random_forest_predict(data), [0, 0, 1])

    def test_deep_tree_needs_no_deep_call_stack(self):
        # Doubling targets make each cut remove only the last few rows, so this
        # tree has more than 50 levels. The call stack gets 30 spare frames.
        n = 200
        data = make([[i] for i in range(n)], [2**i for i in range(n)], [[0], [n]], max_depth=n)
        (tree, _), = ref_forest(data, regression=True)
        levels = 0
        walk = tree
        while isinstance(walk, tuple):
            walk, levels = walk[2], levels + 1
        self.assertGreater(levels, 50)
        expected = [float(ref_walk(tree, row)) for row in data["X_test"]]
        frame, used = sys._getframe(), 0
        while frame is not None:
            frame, used = frame.f_back, used + 1
        limit = sys.getrecursionlimit()
        sys.setrecursionlimit(used + 30)
        try:
            answers = random_forest_regress(data)
        finally:
            sys.setrecursionlimit(limit)
        self.assertEqual(answers, expected)

    def test_same_seed_same_answer_and_input_unchanged(self):
        data = random_case(random.Random(5), lambda r: r.randint(0, 1))
        before = copy.deepcopy(data)
        random.seed(77)
        state = random.getstate()
        self.assertEqual(random_forest_predict(data), random_forest_predict(data))
        self.assertEqual(data, before)
        self.assertEqual(random.getstate(), state)

    def test_out_of_bag_without_any_unseen_row(self):
        self.assertIsNone(out_of_bag_error(make([[1]], [0], [], n_estimators=5)))

    def test_forest_learns_a_simple_rule(self):
        rng = random.Random(9)
        X = [[rng.uniform(-1, 1) for _ in range(4)] for _ in range(100)]
        y = [int(row[0] + row[1] > 0) for row in X]
        queries = [[rng.uniform(-1, 1) for _ in range(4)] for _ in range(100)]
        truth = [int(row[0] + row[1] > 0) for row in queries]
        answers = random_forest_predict(make(X, y, queries, 25, 8, seed=1))
        self.assertGreater(sum(a == t for a, t in zip(answers, truth)), 75)


class JsonTests(unittest.TestCase):
    def test_source_example_as_text(self):
        text = (
            '{"X":[[0],[1],[2]],"y":[0,1,1],"X_test":[[0],[1],[3]],'
            '"n_estimators":1,"max_depth":2,"seed":0}'
        )
        self.assertEqual(json.loads(run_json(text)), [0, 1, 1])

    def test_bad_text(self):
        for text in ("", "{", "[]", "3", '{"X":[[NaN]],"y":[0],"X_test":[],'
                     '"n_estimators":1,"max_depth":1,"seed":0}'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                run_json(text)


class BadInputTests(unittest.TestCase):
    def check(self, function=random_forest_predict, **changes):
        data = make([[0, 1], [1, 2]], [0, 1], [[0, 0]])
        data.update(changes)
        with self.subTest(changes=changes), self.assertRaises(ValueError):
            function(data)

    def test_labels(self):
        for bad in ([0, 2], [-1, 0], [0, 1.0], [0, True], [0, "1"], [0], [0, 1, 1], None):
            self.check(y=bad)
            self.check(out_of_bag_error, y=bad)
        for bad in ([0, 0.5], [0, True], [0, "a"], [0]):
            self.check(random_forest_predict_multiclass, y=bad)
        for bad in ([0, math.nan], [0, math.inf], [0, True], [0, "a"], [0]):
            self.check(random_forest_regress, y=bad)

    def test_rows(self):
        for bad in ([], [[0, 1], [1]], [[], []], [[0, 1], [1, math.nan]], [[0, 1], [1, math.inf]],
                    [[0, 1], [1, "2"]], [[0, 1], [1, True]], [[0, 1], 7], [[0, 1], [1, 10**400]], None):
            self.check(X=bad)
        for bad in ([[0]], [[0, 1, 2]], [[0, math.nan]], [3], None):
            self.check(X_test=bad)

    def test_settings(self):
        for bad in (0, -1, 1.0, True, "3", None):
            self.check(n_estimators=bad)
        for bad in (-1, 1.0, False, None):
            self.check(max_depth=bad)
        for bad in (0.5, "0", None, True):
            self.check(seed=bad)

    def test_missing_field(self):
        for name in ("X", "y", "X_test", "n_estimators", "max_depth", "seed"):
            data = make([[0]], [0], [[0]])
            del data[name]
            with self.subTest(name=name), self.assertRaises(ValueError):
                random_forest_predict(data)


class RandomTests(unittest.TestCase):
    def test_binary_against_reference(self):
        rng = random.Random(870)
        for _ in range(300):
            data = random_case(rng, lambda r: r.randint(0, 1))
            with self.subTest(data=data):
                self.assertEqual(random_forest_predict(data), ref_predict(data))

    def test_multiclass_against_reference(self):
        rng = random.Random(871)
        for _ in range(200):
            data = random_case(rng, lambda r: r.randint(-2, 2))
            with self.subTest(data=data):
                self.assertEqual(random_forest_predict_multiclass(data), ref_predict(data))

    def test_regression_against_reference(self):
        rng = random.Random(872)
        for _ in range(120):
            data = random_case(rng, lambda r: r.choice([r.randint(-3, 3), r.randint(-9, 9) / 10]), 10)
            with self.subTest(data=data):
                expected = [float(value) for value in ref_predict(data, regression=True)]
                self.assertEqual(random_forest_regress(data), expected)

    def test_out_of_bag_against_reference(self):
        rng = random.Random(873)
        for _ in range(200):
            data = random_case(rng, lambda r: r.randint(0, 1))
            with self.subTest(data=data):
                self.assertEqual(out_of_bag_error(data), ref_oob(data))

    def test_largest_practice_input(self):
        rng = random.Random(874)
        X = [[rng.uniform(-1e6, 1e6) for _ in range(10)] for _ in range(100)]
        y = [rng.randint(0, 1) for _ in X]
        data = make(X, y, X, n_estimators=25, max_depth=8, seed=1)
        start = time.perf_counter()
        answers = random_forest_predict(data)
        self.assertLess(time.perf_counter() - start, 5)
        self.assertEqual(len(answers), 100)
        self.assertEqual(answers, ref_predict(data))



class AdversarialTests(unittest.TestCase):
    def test_deeply_nested_text(self):
        for text in ("[" * 200_000, '{"X":' + "[" * 200_000):
            with self.assertRaises(ValueError):
                run_json(text)

    def test_exact_tie_that_float_scores_would_break(self):
        # Two cuts tie as fractions in each case. Summing n * 2p(1 - p) in floats
        # makes the later cut look slightly better and changes the answers.
        X = [[i] for i in range(6)]
        for y, seed, expected in (
            ([0, 1, 0, 1, 0, 1], 87, [0, 1, 1, 1, 1, 1]),
            ([0, 1, 1, 1, 0, 1], 64, [0, 0, 1, 1, 1, 1]),
            ([1, 0, 1, 0, 1, 0], 65, [0, 0, 1, 1, 1, 1]),
        ):
            data = make(X, y, X, max_depth=1, seed=seed)
            with self.subTest(seed=seed):
                self.assertEqual(ref_predict(data), expected)
                self.assertEqual(random_forest_predict(data), expected)

    def test_signed_zeros_and_tiny_values(self):
        tiny = 5e-324  # half of this value rounds to zero
        data = make([[-0.0], [0.0], [tiny]], [0, 0, 1], [[-0.0], [0.0], [tiny]], 25, 3, seed=2)
        self.assertEqual(random_forest_predict(data), [0, 0, 1])

    def test_integers_beyond_float_precision(self):
        low = 2**53
        data = make([[low], [low + 1]], [0, 1], [[low], [low + 1]], 25, 2, seed=3)
        self.assertEqual(random_forest_predict(data), [0, 1])


if __name__ == "__main__":
    unittest.main()
