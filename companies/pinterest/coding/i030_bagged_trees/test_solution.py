import math
import random
import unittest
from fractions import Fraction

from solution import (
    BaggedTrees,
    DecisionTree,
    aggregate_means,
    aggregate_predictions,
    aggregate_votes,
    bootstrap_positions,
    bootstrap_sample,
    gini_impurity,
    information_gain,
    random_forest,
)


class RecordingTree:
    """A stand-in for the provided tree. It records its data and has a fixed rule."""

    def __init__(self, number):
        self.number = number
        self.rows = None
        self.labels = None

    def fit(self, rows, labels):
        self.rows = list(rows)
        self.labels = list(labels)

    def answer(self, row):
        return (row[0] * (self.number + 1) + self.number) % 3

    def predict(self, rows):
        return [self.answer(row) for row in rows]


class ShortTree(RecordingTree):
    def predict(self, rows):
        return super().predict(rows)[:-1]


def brute_vote(votes):
    winner = None
    for label in sorted(set(votes)):
        if winner is None or votes.count(label) > votes.count(winner):
            winner = label
    return winner


def brute_impurity(labels):
    size = len(labels)
    return 1 - sum(Fraction(labels.count(c), size) ** 2 for c in set(labels))


def brute_tree(rows, labels, depth_left):
    """Return a function row -> label. It tries every split from its definition."""
    leaf = brute_vote(labels)
    if depth_left == 0 or len(set(labels)) == 1:
        return lambda row: leaf
    best = None
    for feature in range(len(rows[0])):
        for threshold in sorted({row[feature] for row in rows})[:-1]:
            left = [i for i, row in enumerate(rows) if row[feature] <= threshold]
            right = [i for i, row in enumerate(rows) if row[feature] > threshold]
            cost = len(left) * brute_impurity([labels[i] for i in left])
            cost += len(right) * brute_impurity([labels[i] for i in right])
            if best is None or cost < best[0]:
                best = (cost, feature, threshold, left, right)
    if best is None:
        return lambda row: leaf
    _, feature, threshold, left, right = best
    low = brute_tree([rows[i] for i in left], [labels[i] for i in left], depth_left - 1)
    high = brute_tree([rows[i] for i in right], [labels[i] for i in right], depth_left - 1)
    return lambda row: low(row) if row[feature] <= threshold else high(row)


def recording_model(tree_count, seed=0):
    made = []

    def make_tree(number):
        made.append(RecordingTree(number))
        return made[-1]

    return BaggedTrees(make_tree, tree_count, seed), made


class BootstrapTests(unittest.TestCase):
    def test_size_and_range(self):
        rng = random.Random(1)
        for count in range(1, 30):
            positions = bootstrap_positions(count, rng)
            self.assertEqual(len(positions), count)
            self.assertTrue(all(0 <= p < count for p in positions))

    def test_single_row(self):
        self.assertEqual(bootstrap_sample([[4]], ["a"], random.Random(0)), ([[4]], ["a"]))

    def test_every_position_is_equally_likely(self):
        rng = random.Random(2)
        counts = [0] * 5
        for _ in range(4000):
            for position in bootstrap_positions(5, rng):
                counts[position] += 1
        for count in counts:
            self.assertAlmostEqual(count, 4000, delta=350)

    def test_draws_repeat_and_leave_rows_out(self):
        rng = random.Random(3)
        shares = [len(set(bootstrap_positions(2000, rng))) / 2000 for _ in range(20)]
        self.assertAlmostEqual(sum(shares) / 20, 1 - 1 / math.e, delta=0.01)

    def test_rows_keep_their_labels_and_inputs_do_not_change(self):
        rows = [[i, -i] for i in range(200)]
        labels = [i * 7 for i in range(200)]
        sample_rows, sample_labels = bootstrap_sample(rows, labels, random.Random(4))
        self.assertEqual(len(sample_rows), 200)
        self.assertEqual([row[0] * 7 for row in sample_rows], sample_labels)
        self.assertEqual(rows, [[i, -i] for i in range(200)])
        self.assertEqual(labels, [i * 7 for i in range(200)])

    def test_same_seed_same_sample(self):
        first = bootstrap_positions(50, random.Random(9))
        self.assertEqual(first, bootstrap_positions(50, random.Random(9)))
        self.assertNotEqual(first, bootstrap_positions(50, random.Random(10)))

    def test_bad_input(self):
        rng = random.Random(0)
        for count in (0, -1, 2.0, True):
            with self.assertRaises(ValueError):
                bootstrap_positions(count, rng)
        for rows, labels in (
            ([], []),
            ([[1]], []),
            ([[1]], [0, 1]),
            ([[1], [2]], [0, "a"]),
            ([[1]], [True]),
            ([[1]], [None]),
            ([[1]], [1.0]),
        ):
            with self.assertRaises(ValueError):
                bootstrap_sample(rows, labels, rng)


class VoteTests(unittest.TestCase):
    def test_question_examples(self):
        self.assertEqual(aggregate_votes([1, 0, 1]), 1)
        self.assertEqual(aggregate_votes([2, 1, 1, 2]), 1)
        self.assertEqual(aggregate_votes(["pin", "ad", "pin"]), "pin")
        self.assertEqual(
            aggregate_predictions([[0, 1, 2], [0, 2, 1], [1, 2, 0]]), [0, 2, 0]
        )
        self.assertEqual(aggregate_means([[1.0, 4.0], [2.0, 8.0]]), [1.5, 6.0])

    def test_negative_labels_and_ties(self):
        self.assertEqual(aggregate_votes([1, -1, -1, 1]), -1)
        self.assertEqual(aggregate_votes([-1, 1, 1]), 1)
        self.assertEqual(aggregate_votes(["b", "a"]), "a")
        self.assertEqual(aggregate_votes([10, 9]), 9)
        self.assertEqual(aggregate_votes([3, 3, 2, 2, 1]), 2)
        self.assertEqual(aggregate_votes([5]), 5)

    def test_plurality_is_enough(self):
        self.assertEqual(aggregate_votes([0, 1, 2, 2, 3]), 2)

    def test_random_against_brute_force(self):
        rng = random.Random(5)
        for _ in range(500):
            trees, count = rng.randint(1, 9), rng.randint(1, 6)
            table = [[rng.randint(-2, 3) for _ in range(count)] for _ in range(trees)]
            expected = [brute_vote([line[i] for line in table]) for i in range(count)]
            self.assertEqual(aggregate_predictions(table), expected)

    def test_zero_rows(self):
        self.assertEqual(aggregate_predictions([[], []]), [])
        self.assertEqual(aggregate_means([[], []]), [])

    def test_bad_input(self):
        for votes in ([], [0, "0"], [True, False], [None], [0.5]):
            with self.assertRaises(ValueError):
                aggregate_votes(votes)
        for function in (aggregate_predictions, aggregate_means):
            with self.assertRaises(ValueError):
                function([])
            with self.assertRaises(ValueError):
                function([[1, 2], [1]])


class BaggedTreesTests(unittest.TestCase):
    ROWS = [[i] for i in range(12)]
    LABELS = [i % 3 for i in range(12)]

    def test_each_tree_gets_its_own_paired_full_size_sample(self):
        model, made = recording_model(8)
        self.assertIs(model.fit(self.ROWS, self.LABELS), model)
        self.assertEqual([tree.number for tree in made], list(range(8)))
        for tree in made:
            self.assertEqual(len(tree.rows), 12)
            self.assertEqual([row[0] % 3 for row in tree.rows], tree.labels)
        self.assertGreater(len({tuple(tree.labels) for tree in made}), 1)
        self.assertGreater(len({str(tree.rows) for tree in made}), 1)

    def test_predictions_match_a_vote_by_hand(self):
        for tree_count in range(1, 8):
            model, made = recording_model(tree_count, seed=tree_count)
            model.fit(self.ROWS, self.LABELS)
            queries = [[i] for i in range(40)]
            expected = [brute_vote([t.answer(q) for t in made]) for q in queries]
            self.assertEqual(model.predict(queries), expected)
            self.assertEqual(model.predict([]), [])

    def test_seed_refit_and_global_state(self):
        state = random.getstate()
        model, made = recording_model(4, seed=11)
        model.fit(self.ROWS, self.LABELS)
        model.fit(self.ROWS, self.LABELS)
        self.assertEqual(random.getstate(), state)
        self.assertEqual([t.rows for t in made[:4]], [t.rows for t in made[4:]])
        other, other_made = recording_model(4, seed=12)
        other.fit(self.ROWS, self.LABELS)
        self.assertNotEqual([t.rows for t in made[:4]], [t.rows for t in other_made])

    def test_refit_replaces_the_old_trees(self):
        made = []

        class Memory(RecordingTree):
            def predict(self, rows):
                return [self.labels[0]] * len(rows)

        model = BaggedTrees(lambda number: made.append(0) or Memory(number), 3)
        model.fit([[0], [1]], [7, 7])
        self.assertEqual(model.predict([[0]]), [7])
        model.fit([[0], [1]], [9, 9])
        self.assertEqual(model.predict([[0]]), [9])
        self.assertEqual(len(made), 6)

    def test_out_of_bag_against_the_recorded_samples(self):
        saw_none = saw_label = False
        for seed in range(60):
            count = 1 + seed % 7
            rows, labels = self.ROWS[:count], self.LABELS[:count]
            model, made = recording_model(1 + seed % 5, seed)
            model.fit(rows, labels)
            expected = []
            for row in rows:
                votes = [t.answer(row) for t in made if row not in t.rows]
                expected.append(brute_vote(votes) if votes else None)
            self.assertEqual(model.out_of_bag_predictions(), expected)
            scored = [(g, y) for g, y in zip(expected, labels) if g is not None]
            saw_none |= len(scored) < count
            saw_label |= bool(scored)
            if scored:
                share = sum(g == y for g, y in scored) / len(scored)
                self.assertAlmostEqual(model.out_of_bag_accuracy(), share)
            else:
                self.assertIsNone(model.out_of_bag_accuracy())
        self.assertTrue(saw_none and saw_label)

    def test_bad_use(self):
        for count in (0, -3, 1.5, True):
            with self.assertRaises(ValueError):
                BaggedTrees(RecordingTree, count)
        model = BaggedTrees(RecordingTree, 2)
        for call in (
            lambda: model.predict([[1]]),
            lambda: model.predict([]),
            model.out_of_bag_predictions,
            model.out_of_bag_accuracy,
        ):
            with self.assertRaises(RuntimeError):
                call()
        for rows, labels in (([], []), ([[1]], [1, 2]), ([[1], [2]], [1, "a"])):
            with self.assertRaises(ValueError):
                model.fit(rows, labels)
        with self.assertRaises(ValueError):
            BaggedTrees(ShortTree, 2).fit([[1], [2]], [0, 1]).predict([[1], [2]])


class ImpurityTests(unittest.TestCase):
    def test_known_values(self):
        self.assertAlmostEqual(gini_impurity([0, 0, 1, 1]), 0.5)
        self.assertAlmostEqual(gini_impurity(["a", "b", "c"]), 2 / 3)
        self.assertEqual(gini_impurity([4, 4]), 0.0)
        self.assertAlmostEqual(information_gain([0, 0, 1, 1], [0, 0], [1, 1]), 1.0)
        self.assertAlmostEqual(information_gain([0, 0, 1, 1], [0, 1], [0, 1]), 0.0)
        self.assertAlmostEqual(information_gain([0, 1], [], [1, 0]), 0.0)
        # H(1/4) - 3/4 * H(1/3), worked out from the definition.
        expected = (0.25 * 2 + 0.75 * math.log2(4 / 3)) - 0.75 * (
            math.log2(3) / 3 + 2 / 3 * math.log2(1.5)
        )
        self.assertAlmostEqual(information_gain([1, 0, 0, 0], [0], [1, 0, 0]), expected)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            gini_impurity([])
        with self.assertRaises(ValueError):
            information_gain([], [], [])
        for left, right in (([0], []), ([0], [0]), ([0, 1], [1])):
            with self.assertRaises(ValueError):
                information_gain([0, 1], left, right)


class DecisionTreeTests(unittest.TestCase):
    def test_threshold_is_an_observed_value_and_equal_goes_left(self):
        tree = DecisionTree().fit([[0], [10]], ["low", "high"])
        self.assertEqual(
            tree.predict([[-5], [0], [0.1], [10], [99]]),
            ["low", "low", "high", "high", "high"],
        )
        self.assertEqual(tree.depth(), 1)

    def test_exclusive_or_needs_two_levels(self):
        rows, labels = [[0, 0], [0, 1], [1, 0], [1, 1]], [0, 1, 1, 0]
        tree = DecisionTree().fit(rows, labels)
        self.assertEqual(tree.predict(rows), labels)
        self.assertEqual(tree.depth(), 2)
        self.assertEqual(DecisionTree(max_depth=1).fit(rows, labels).depth(), 1)

    def test_leaf_cases(self):
        for tree in (
            DecisionTree(max_depth=0).fit([[1], [2], [3]], [5, 4, 4]),
            DecisionTree().fit([[1], [1], [1], [1]], [5, 4, 4, 5]),
            DecisionTree().fit([[1], [2]], [4, 4]),
        ):
            self.assertEqual(tree.depth(), 0)
            self.assertEqual(tree.predict([[0], [9]]), [4, 4])
            self.assertEqual(tree.predict([]), [])

    def test_random_against_brute_force(self):
        rng = random.Random(6)
        for _ in range(250):
            count, width = rng.randint(1, 14), rng.randint(1, 3)
            rows = [[rng.randint(0, 4) for _ in range(width)] for _ in range(count)]
            labels = [rng.randint(-1, 2) for _ in range(count)]
            limit = rng.choice([None, 0, 1, 2, 3])
            reference = brute_tree(rows, labels, 99 if limit is None else limit)
            queries = rows + [
                [rng.randint(-1, 5) + 0.5 * rng.randint(0, 1) for _ in range(width)]
                for _ in range(25)
            ]
            tree = DecisionTree(max_depth=limit).fit(rows, labels)
            self.assertEqual(tree.predict(queries), [reference(q) for q in queries])

    def test_very_deep_tree(self):
        rows = [[i] for i in range(2200)]
        labels = [i % 2 for i in range(2200)]
        tree = DecisionTree().fit(rows, labels)
        self.assertGreater(tree.depth(), 1000)
        self.assertEqual(tree.predict(rows), labels)

    def test_bad_input(self):
        for arguments in ({"max_depth": -1}, {"max_depth": 1.5}, {"max_features": 0}):
            with self.assertRaises(ValueError):
                DecisionTree(**arguments)
        for rows, labels in (
            ([], []),
            ([[1]], [0, 1]),
            ([[]], [0]),
            ([[1], [1, 2]], [0, 1]),
            ([[float("nan")]], [0]),
            ([[float("inf")]], [0]),
            ([["1"]], [0]),
            ([[1]], [None]),
        ):
            with self.assertRaises(ValueError):
                DecisionTree().fit(rows, labels)
        with self.assertRaises(ValueError):
            DecisionTree(max_features=2).fit([[1]], [0])
        tree = DecisionTree()
        with self.assertRaises(RuntimeError):
            tree.predict([[1]])
        with self.assertRaises(RuntimeError):
            tree.depth()
        tree.fit([[1]], [0])
        for row in ([1, 2], [], [float("nan")]):
            with self.assertRaises(ValueError):
                tree.predict([row])


class ForestTests(unittest.TestCase):
    def test_constant_features_do_not_stop_growth(self):
        rows = [[3, 3, 3, i] for i in range(8)]
        labels = [i // 4 for i in range(8)]
        for seed in range(20):
            tree = DecisionTree(max_features=1, seed=seed).fit(rows, labels)
            self.assertEqual(tree.predict(rows), labels)

    def test_feature_choice_varies_with_the_seed(self):
        # Both features separate the labels, so the chosen one shows in [0, 9].
        rows, labels = [[0, 0], [9, 9]], [0, 1]
        answers = {
            DecisionTree(max_features=1, seed=seed).fit(rows, labels).predict([[0, 9]])[0]
            for seed in range(40)
        }
        self.assertEqual(answers, {0, 1})
        self.assertEqual(DecisionTree().fit(rows, labels).predict([[0, 9]]), [0])

    def test_trees_in_one_forest_choose_differently(self):
        # Any one of the 3 features separates the labels. A tree says 1 for the
        # query only when it chose feature 0, so 1 is a clear minority of the
        # votes unless all the trees copy one choice.
        rows, labels = [[0, 0, 0]] * 10 + [[9, 9, 9]] * 10, [0] * 10 + [1] * 10
        for seed in range(20):
            model = random_forest(101, 1, seed=seed).fit(rows, labels)
            self.assertEqual(model.predict([[9, 0, 0]]), [0])

    def test_bagging_and_forest_learn_clear_groups(self):
        rng = random.Random(8)
        rows, labels = [], []
        for i in range(120):
            rows.append([rng.gauss(10 * (i % 3), 1), rng.gauss(-10 * (i % 3), 1)])
            labels.append("abc"[i % 3])
        for model in (
            BaggedTrees(lambda number: DecisionTree(), 15),
            random_forest(15, 1, max_depth=4),
        ):
            model.fit(rows, labels)
            self.assertEqual(model.predict([[0, 0], [10, -10], [20, -20]]), ["a", "b", "c"])
            self.assertGreater(model.out_of_bag_accuracy(), 0.9)

    def test_same_seed_and_bad_settings(self):
        rng = random.Random(12)
        rows = [[rng.random(), rng.random()] for _ in range(60)]
        labels = [rng.randint(0, 1) for _ in range(60)]
        queries = [[rng.random(), rng.random()] for _ in range(60)]
        first = random_forest(7, 1, seed=3).fit(rows, labels).predict(queries)
        self.assertEqual(first, random_forest(7, 1, seed=3).fit(rows, labels).predict(queries))
        for arguments in ((0, 1), (3, 0), (3, 1, -1)):
            with self.assertRaises(ValueError):
                random_forest(*arguments)


class AdversarialTests(unittest.TestCase):
    def test_split_that_isolates_the_first_or_the_last_row(self):
        rows = [[i] for i in range(6)]
        for labels, query, expected in (
            ([1, 0, 0, 0, 0, 0], [[0], [0.5]], [1, 0]),
            ([0, 0, 0, 0, 0, 1], [[4], [4.5]], [0, 1]),
        ):
            tree = DecisionTree(max_depth=1).fit(rows, labels)
            self.assertEqual(tree.predict(query), expected)

    def test_out_of_bag_goes_by_position_when_rows_repeat(self):
        # Equal rows are still separate training rows.
        class First(RecordingTree):
            def predict(self, rows):
                return [0] * len(rows)

        for seed in range(20):
            model = BaggedTrees(First, 1, seed).fit([[1]] * 5, [0] * 5)
            drawn = set(bootstrap_positions(5, random.Random(seed)))
            expected = [None if i in drawn else 0 for i in range(5)]
            self.assertEqual(model.out_of_bag_predictions(), expected)

    def test_values_that_floats_cannot_tell_apart(self):
        big = 10**30
        tree = DecisionTree().fit([[big], [big + 1]], [0, 1])
        self.assertEqual(tree.predict([[big], [big + 1]]), [0, 1])

    def test_failed_refit_keeps_the_old_model(self):
        model = BaggedTrees(lambda number: DecisionTree(), 3).fit([[0], [1]], [4, 4])
        with self.assertRaises(ValueError):
            model.fit([[0], [float("nan")]] * 20, [5, 5] * 20)
        self.assertEqual(model.predict([[0]]), [4])

    def test_non_ascii_text_labels_tie_by_string_order(self):
        self.assertEqual(aggregate_votes(["\u0663", "3"]), "3")
        self.assertEqual(aggregate_votes(["", "a"]), "")


if __name__ == "__main__":
    unittest.main()
