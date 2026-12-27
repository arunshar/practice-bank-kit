"""Tests for k016. The reference methods below use exact fractions."""

import math
import random
import unittest
from collections import Counter
from fractions import Fraction

from solution import (
    DecisionTreeClassifier,
    best_split,
    impurity,
    information_gain,
)

PAYMENTS = [[10, 30], [20, 5], [80, 40], [90, 3], [70, 2], [15, 1]]
REVIEWS = ["ok", "ok", "ok", "review", "review", "ok"]
XOR_ROWS = [[0, 0], [0, 1], [1, 0], [1, 1]]
XOR_LABELS = [0, 1, 1, 0]


# --- Exact reference, written without the code under test -------------------

def exact_score(groups, criterion):
    """Return a number that is smaller for a better split, with exact ties.

    Gini: the sum of n - S / n. Entropy: 2 ** (n * weighted entropy), which is
    the product of n ** n / product of c ** c, a rational number.
    """
    score = Fraction(0) if criterion == "gini" else Fraction(1)
    for group in groups:
        n = len(group)
        counts = Counter(group).values()
        if criterion == "gini":
            score += n - Fraction(sum(c * c for c in counts), n)
        else:
            score *= Fraction(n**n, math.prod(c**c for c in counts))
    return score


def sides(rows, feature, value, is_category):
    def left(row):
        return row[feature] == value if is_category else row[feature] <= value

    return (
        [i for i, row in enumerate(rows) if left(row)],
        [i for i, row in enumerate(rows) if not left(row)],
    )


def brute_split(rows, labels, criterion, min_leaf, categorical):
    best = None
    for feature in range(len(rows[0])):
        is_category = feature in categorical
        values = sorted({row[feature] for row in rows})
        tests = values if is_category else [(a + b) / 2 for a, b in zip(values, values[1:])]
        for value in tests:
            parts = sides(rows, feature, value, is_category)
            if min(map(len, parts)) < min_leaf:
                continue
            score = exact_score([[labels[i] for i in part] for part in parts], criterion)
            if best is None or score < best[0]:
                best = (score, feature, value)
    return None if best is None else best[1:]


def brute_tree(rows, labels, criterion, max_depth, min_split, min_leaf, categorical):
    """Return nested tuples: a label, or (feature, value, left, right)."""
    counts = Counter(labels)
    label = min(counts, key=lambda k: (-counts[k], k))
    if len(counts) == 1 or max_depth == 0 or len(rows) < min_split:
        return label
    found = brute_split(rows, labels, criterion, min_leaf, categorical)
    if found is None:
        return label
    children = [
        brute_tree(
            [rows[i] for i in part], [labels[i] for i in part], criterion,
            None if max_depth is None else max_depth - 1, min_split, min_leaf, categorical,
        )
        for part in sides(rows, *found, found[0] in categorical)
    ]
    return (*found, *children)


def as_tuples(node):
    if node.split is None:
        return node.label
    return (node.split.feature, node.split.value, as_tuples(node.left), as_tuples(node.right))


def random_case(rng):
    n, width, k = rng.randint(1, 12), rng.randint(1, 3), rng.randint(1, 3)
    rows = [[rng.randint(-2, 3) for _ in range(width)] for _ in range(n)]
    labels = [rng.randint(-1, k - 2) for _ in range(n)]
    categorical = [c for c in range(width) if rng.random() < 0.3]
    return rows, labels, categorical


class PurityTests(unittest.TestCase):
    def test_example_values(self):
        for labels, entropy, gini in [
            ([0, 0, 0, 0], 0.0, 0.0),
            ([0, 0, 1, 1], 1.0, 0.5),
            ([0, 0, 0, 1], 0.8112781245, 0.375),
            (["a", "b", "c", "d"], 2.0, 0.75),
        ]:
            self.assertAlmostEqual(impurity(labels), entropy, places=9)
            self.assertAlmostEqual(impurity(labels, "gini"), gini, places=9)

    def test_example_gain(self):
        self.assertAlmostEqual(information_gain([[0, 0], [1, 1]]), 1.0)
        self.assertAlmostEqual(information_gain([[0], [0, 1, 1]]), 0.3112781245, places=9)
        self.assertAlmostEqual(information_gain([[0], [0, 1, 1]], "gini"), 1 / 6)
        self.assertAlmostEqual(information_gain([[0, 1], [0, 1]]), 0.0)
        self.assertAlmostEqual(information_gain([[0, 1], []]), 0.0)

    def test_bad_input(self):
        for call in (
            lambda: impurity([]),
            lambda: impurity([0, 1], "error"),
            lambda: impurity([0, "a"]),
            lambda: impurity([float("nan")]),
            lambda: information_gain([[], []]),
            lambda: information_gain([[0]], "error"),
        ):
            with self.assertRaises(ValueError):
                call()


class BestSplitTests(unittest.TestCase):
    def check(self, split, feature, value, gain):
        self.assertEqual((split.feature, split.value), (feature, value))
        self.assertAlmostEqual(split.gain, gain, places=9)

    def test_example_tie_goes_to_the_lowest_feature(self):
        self.check(best_split(PAYMENTS, REVIEWS), 0, 45.0, 0.4591479170)
        swapped = [row[::-1] for row in PAYMENTS]
        self.check(best_split(swapped, REVIEWS), 0, 4.0, 0.4591479170)

    def test_tie_goes_to_the_lowest_threshold(self):
        self.check(best_split([[1], [2], [3]], [0, 1, 0]), 0, 1.5, 0.2516291674)

    def test_zero_gain_split_is_returned(self):
        self.check(best_split(XOR_ROWS, XOR_LABELS), 0, 0.5, 0.0)

    def test_no_split(self):
        self.assertIsNone(best_split([[1, 2], [1, 2]], [0, 1]))
        self.assertIsNone(best_split([[1]], [0]))
        self.assertIsNone(best_split([["a"], ["a"]], [0, 1], categorical=[0]))
        self.assertIsNone(best_split([[1], [2], [3]], [0, 1, 1], min_samples_leaf=2))

    def test_min_samples_leaf_moves_the_threshold(self):
        rows = [[1], [2], [3], [4]]
        self.check(best_split(rows, [0, 1, 1, 1]), 0, 1.5, 0.8112781245)
        split = best_split(rows, [0, 1, 1, 1], min_samples_leaf=2)
        self.check(split, 0, 2.5, 0.3112781245)

    def test_neighboring_and_huge_floats(self):
        low, high = 1.0, math.nextafter(1.0, 2.0)
        self.assertEqual(best_split([[low], [high]], [0, 1]).value, low)
        # This midpoint rounds to the higher value, which would leave the right side empty.
        higher = math.nextafter(high, 2.0)
        self.assertEqual(high / 2 + higher / 2, higher)
        self.assertEqual(best_split([[high], [higher]], [0, 1]).value, high)
        self.assertEqual(best_split([[1e308], [1.5e308]], [0, 1]).value, 1.25e308)

    def test_example_criteria_disagree(self):
        rows, labels = [[i] for i in range(1, 8)], [0, 1, 0, 0, 0, 1, 0]
        self.check(best_split(rows, labels), 0, 1.5, 0.0760098537)
        self.check(best_split(rows, labels, "gini"), 0, 2.5, 0.0367346939)

    def test_random_against_exact_brute_force(self):
        rng = random.Random(16)
        for _ in range(1500):
            rows, labels, categorical = random_case(rng)
            criterion = rng.choice(["entropy", "gini"])
            min_leaf = rng.randint(1, 3)
            expected = brute_split(rows, labels, criterion, min_leaf, categorical)
            split = best_split(rows, labels, criterion, min_leaf, categorical)
            actual = None if split is None else (split.feature, split.value)
            self.assertEqual(actual, expected, (rows, labels, criterion, min_leaf, categorical))
            if split is not None:
                self.assertEqual(split.categorical, split.feature in categorical)
                parts = sides(rows, *expected, split.categorical)
                gain = information_gain([[labels[i] for i in p] for p in parts], criterion)
                self.assertAlmostEqual(split.gain, gain, places=12)

    def test_bad_input(self):
        for args, kwargs in [
            (([], []), {}),
            (([[]], [0]), {}),
            (([[1]], [0, 1]), {}),
            (([[1], [1, 2]], [0, 1]), {}),
            (([[float("nan")]], [0]), {}),
            (([[float("inf")]], [0]), {}),
            (([[True]], [0]), {}),
            (([["1"]], [0]), {}),
            (([[None]], [0]), {}),
            (([[10**400]], [0]), {}),
            (([[1], [2]], [0, "a"]), {}),
            (([[1]], [0]), {"min_samples_leaf": 0}),
            (([[1]], [0]), {"criterion": "error"}),
            (([[1]], [0]), {"categorical": [-1]}),
            (([[1]], [0]), {"categorical": [1]}),
            (([[None]], [0]), {"categorical": [0]}),
            (([["a"], [1]], [0, 1]), {"categorical": [0]}),
        ]:
            with self.subTest(args=args, kwargs=kwargs), self.assertRaises(ValueError):
                best_split(*args, **kwargs)


    def test_one_shot_categorical_columns(self):
        split = best_split([["a", 1], ["b", 1]], [0, 1], categorical=iter([0]))
        self.assertEqual((split.value, split.categorical), ("a", True))

    def test_values_that_are_equal_as_numbers(self):
        self.assertIsNone(best_split([[0.0], [-0.0]], [0, 1]))
        self.assertIsNone(best_split([[2**53], [2**53 + 1]], [0, 1]))

    def test_min_samples_leaf_counts_the_other_categories(self):
        rows, labels = [["a"], ["a"], ["a"], ["b"]], [0, 0, 0, 1]
        self.assertIsNone(best_split(rows, labels, min_samples_leaf=2, categorical=[0]))
        # Only "b" has two rows on both sides.
        rows, labels = [["a"], ["b"], ["b"], ["c"]], [1, 0, 1, 0]
        split = best_split(rows, labels, min_samples_leaf=2, categorical=[0])
        self.assertEqual(split.value, "b")


class TreeTests(unittest.TestCase):
    def test_example_payments(self):
        tree = DecisionTreeClassifier().fit(PAYMENTS, REVIEWS)
        self.assertEqual(as_tuples(tree.root), (0, 45.0, "ok", (1, 21.5, "review", "ok")))
        self.assertEqual((tree.depth(), tree.leaf_count()), (2, 3))
        queries = [[45, 1], [45.5, 21.5], [45.5, 22], [500, 0]]
        self.assertEqual(tree.predict(queries), ["ok", "review", "ok", "review"])
        self.assertEqual(tree.predict([]), [])

    def test_example_xor(self):
        tree = DecisionTreeClassifier().fit(XOR_ROWS, XOR_LABELS)
        self.assertEqual(tree.predict(XOR_ROWS), XOR_LABELS)
        self.assertEqual(tree.depth(), 2)
        stopped = DecisionTreeClassifier(min_gain=0.01).fit(XOR_ROWS, XOR_LABELS)
        self.assertEqual(as_tuples(stopped.root), 0)

    def test_example_conflicting_rows_and_probabilities(self):
        tree = DecisionTreeClassifier().fit([[1], [1], [1], [1], [2]], [1, 0, 0, 1, 1])
        self.assertEqual(tree.predict([[1], [2]]), [0, 1])
        self.assertEqual(tree.predict_proba([[1], [2]]), [{0: 0.5, 1: 0.5}, {0: 0.0, 1: 1.0}])

    def test_example_categorical(self):
        rows = [["btc", 5], ["eth", 5], ["sol", 5], ["btc", 9]]
        tree = DecisionTreeClassifier(categorical=[0]).fit(rows, [1, 0, 1, 1])
        self.assertEqual(as_tuples(tree.root), (0, "eth", 0, 1))
        self.assertEqual(tree.predict([["eth", 5], ["doge", 5]]), [0, 1])

    def test_example_importances(self):
        tree = DecisionTreeClassifier().fit(PAYMENTS, REVIEWS)
        for actual, expected in zip(tree.feature_importances(), [0.5, 0.5]):
            self.assertAlmostEqual(actual, expected)
        noise = DecisionTreeClassifier().fit([[7, 1], [7, 2]], [0, 1])
        self.assertEqual(noise.feature_importances(), [0.0, 1.0])
        leaf = DecisionTreeClassifier().fit([[1, 2]], [0])
        self.assertEqual(leaf.feature_importances(), [0.0, 0.0])

    def test_example_prune(self):
        rows, labels = [[1], [2], [3], [4], [5]], [0, 0, 1, 0, 1]
        tree = DecisionTreeClassifier().fit(rows, labels)
        self.assertEqual(as_tuples(tree.root), (0, 2.5, 0, (0, 3.5, 1, (0, 4.5, 0, 1))))
        tree.prune([[1], [3], [4], [5]], [0, 1, 1, 1])
        self.assertEqual(as_tuples(tree.root), (0, 2.5, 0, 1))
        self.assertEqual(tree.feature_importances(), [1.0])

    def test_limits(self):
        rows, labels = [[1], [2], [3], [4]], [0, 1, 0, 1]
        self.assertEqual(DecisionTreeClassifier(max_depth=0).fit(rows, labels).leaf_count(), 1)
        self.assertEqual(DecisionTreeClassifier(max_depth=1).fit(rows, labels).depth(), 1)
        # The first cut leaves 1 and 3 rows, so a limit of 3 allows a second cut.
        by_limit = [
            DecisionTreeClassifier(min_samples_split=s).fit(rows, labels).leaf_count()
            for s in (2, 3, 4, 5)
        ]
        self.assertEqual(by_limit, [4, 3, 2, 1])

    def test_min_gain_boundary_is_allowed(self):
        rows, labels = [[1], [2], [3], [4]], [0, 0, 1, 1]
        self.assertEqual(DecisionTreeClassifier(min_gain=1).fit(rows, labels).leaf_count(), 2)
        self.assertEqual(DecisionTreeClassifier(min_gain=1.001).fit(rows, labels).leaf_count(), 1)

    def test_random_trees_against_exact_brute_force(self):
        rng = random.Random(61)
        for _ in range(700):
            rows, labels, categorical = random_case(rng)
            criterion = rng.choice(["entropy", "gini"])
            limits = rng.choice([None, 0, 1, 2, 3]), rng.randint(2, 5), rng.randint(1, 3)
            tree = DecisionTreeClassifier(criterion, *limits, categorical=categorical)
            tree.fit(rows, labels)
            expected = brute_tree(rows, labels, criterion, *limits, categorical)
            self.assertEqual(as_tuples(tree.root), expected, (rows, labels, limits, categorical))

    def test_unlimited_tree_fits_consistent_rows_in_any_order(self):
        rng = random.Random(5)
        for _ in range(100):
            table = {
                (rng.randint(0, 4), rng.randint(0, 4)): rng.choice("abc") for _ in range(15)
            }
            rows, labels = [list(row) for row in table], list(table.values())
            tree = DecisionTreeClassifier().fit(rows, labels)
            self.assertEqual(tree.predict(rows), labels)
            order = rng.sample(range(len(rows)), len(rows))
            other = DecisionTreeClassifier().fit([rows[i] for i in order], [labels[i] for i in order])
            self.assertEqual(as_tuples(tree.root), as_tuples(other.root))

    def test_prune_gives_the_smallest_tree_with_the_fewest_errors(self):
        def all_prunings(node, rows, labels):
            """Return (errors, leaves) for every way to prune this subtree."""
            found = {(sum(label != node.label for label in labels), 1)}
            if node.split is not None:
                split = node.split
                parts = sides(rows, split.feature, split.value, split.categorical)
                results = [
                    all_prunings(child, [rows[i] for i in part], [labels[i] for i in part])
                    for child, part in zip((node.left, node.right), parts)
                ]
                found |= {(a + c, b + d) for a, b in results[0] for c, d in results[1]}
            return found

        rng = random.Random(8)
        for _ in range(200):
            rows, labels, _ = random_case(rng)
            held = [[rng.randint(-2, 3) for _ in rows[0]] for _ in range(6)]
            truth = [rng.randint(-1, 2) for _ in held]
            tree = DecisionTreeClassifier().fit(rows, labels)
            best = min(all_prunings(tree.root, held, truth))
            tree.prune(held, truth)
            errors = sum(a != b for a, b in zip(tree.predict(held), truth))
            self.assertEqual((errors, tree.leaf_count()), best)

    def test_deep_tree(self):
        n = 1300
        labels = [i % 2 for i in range(n)]
        for criterion in ("entropy", "gini"):
            tree = DecisionTreeClassifier(criterion).fit([[i] for i in range(n)], labels)
            self.assertEqual(tree.depth(), n - 1)
            self.assertEqual(tree.predict([[i] for i in range(n)]), labels)
            tree.prune([[0]], [0])
            self.assertEqual(tree.leaf_count(), 1)

    def test_fit_again_and_inputs_unchanged(self):
        rows = [[1, "a"], [2, "b"]]
        tree = DecisionTreeClassifier(categorical=[1]).fit(rows, [0, 1])
        self.assertEqual(rows, [[1, "a"], [2, "b"]])
        tree.fit([[1, "a"]], [-7])
        self.assertEqual(tree.predict([[9, "z"]]), [-7])
        self.assertEqual(tree.predict_proba([[9, "z"]]), [{-7: 1.0}])

    def test_bad_settings(self):
        for kwargs in (
            {"criterion": "error"}, {"max_depth": -1}, {"max_depth": 1.5},
            {"max_depth": True}, {"min_samples_split": 1}, {"min_samples_leaf": 0},
            {"min_gain": -0.1}, {"min_gain": float("nan")},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                DecisionTreeClassifier(**kwargs)
        for column in (-1, 1):
            with self.assertRaises(ValueError):
                DecisionTreeClassifier(categorical=[column]).fit([[1]], [0])

    def test_bad_calls(self):
        for name, args in [
            ("predict", ([[1]],)), ("predict_proba", ([[1]],)), ("depth", ()),
            ("leaf_count", ()), ("feature_importances", ()), ("prune", ([[1]], [0])),
        ]:
            with self.subTest(name=name), self.assertRaises(RuntimeError):
                getattr(DecisionTreeClassifier(), name)(*args)
        tree = DecisionTreeClassifier().fit([[1], [2]], [0, 1])
        for rows in ([[1, 2]], [[]], [[float("nan")]], [["1"]]):
            with self.assertRaises(ValueError):
                tree.predict(rows)
        for rows, labels in (([], []), ([[1]], [0, 1])):
            with self.assertRaises(ValueError):
                tree.prune(rows, labels)


if __name__ == "__main__":
    unittest.main()
