"""Tests for c050. All data is made up here from fixed seeds, because the source gives no data set."""

import copy
import math
import random
import unittest

from solution import (
    FixedLengthClassifier,
    VariableLengthClassifier,
    binary_loss,
    choose_threshold,
    fit_fill_values,
    pad_batch,
    probability_from_score,
)

NAN = float("nan")
INF = float("inf")


def gaussian_sequence(rng, length, features=6, mean=0.0, spread=1.0):
    return [[rng.gauss(mean, spread) for _ in range(features)] for _ in range(length)]


def accuracy(predictions, labels):
    return sum(p == y for p, y in zip(predictions, labels)) / len(labels)


def shifted_data(rng, count, min_len=16, max_len=16):
    """Label 1 moves feature 0 up and label 0 moves it down."""
    sequences, labels = [], []
    for i in range(count):
        label = i % 2
        sequence = gaussian_sequence(rng, rng.randint(min_len, max_len))
        for point in sequence:
            point[0] += 0.6 if label else -0.6
        sequences.append(sequence)
        labels.append(label)
    return sequences, labels


def brute_fill_values(sequences, num_features):
    result = []
    for f in range(num_features):
        seen = [p[f] for s in sequences for p in s if p[f] is not None and not math.isnan(p[f])]
        result.append(sum(seen) / len(seen) if seen else 0.0)
    return result


def brute_threshold(probabilities, labels):
    best = None
    for t in sorted(set(probabilities)) + [INF]:
        correct = sum((p >= t) == (y == 1) for p, y in zip(probabilities, labels))
        if best is None or correct > best[0]:
            best = (correct, t)
    return best[1]


class AlmostEqualLists(unittest.TestCase):
    def assert_close(self, left, right, tolerance=1e-9):
        self.assertEqual(len(left), len(right))
        for a, b in zip(left, right):
            self.assertAlmostEqual(a, b, delta=tolerance)


class ScoreAndLossTests(AlmostEqualLists):
    def test_probability_known_values(self):
        self.assertEqual(probability_from_score(0.0), 0.5)
        self.assertAlmostEqual(probability_from_score(math.log(3)), 0.75)
        self.assertAlmostEqual(probability_from_score(-math.log(3)), 0.25)

    def test_probability_extreme_scores(self):
        self.assertEqual(probability_from_score(5000.0), 1.0)
        self.assertEqual(probability_from_score(-5000.0), 0.0)

    def test_loss_known_values(self):
        self.assertAlmostEqual(binary_loss([0.0, 0.0], [0, 1]), math.log(2))
        self.assertAlmostEqual(binary_loss([math.log(3)], [1]), -math.log(0.75))
        self.assertAlmostEqual(binary_loss([math.log(3)], [0]), -math.log(0.25))

    def test_loss_stays_finite(self):
        self.assertAlmostEqual(binary_loss([1000.0], [0]), 1000.0)
        self.assertAlmostEqual(binary_loss([-1000.0], [1]), 1000.0)
        self.assertAlmostEqual(binary_loss([1000.0, -1000.0], [1, 0]), 0.0)

    def test_loss_random_against_textbook_formula(self):
        rng = random.Random(1)
        for _ in range(200):
            n = rng.randint(1, 8)
            scores = [rng.uniform(-8, 8) for _ in range(n)]
            labels = [rng.randrange(2) for _ in range(n)]
            total = 0.0
            for s, y in zip(scores, labels):
                p = 1 / (1 + math.exp(-s))
                total -= math.log(p) if y else math.log(1 - p)
            self.assertAlmostEqual(binary_loss(scores, labels), total / n, places=9)

    def test_loss_bad_input(self):
        for scores, labels in [([], []), ([1.0], []), ([1.0], [2]), ([1.0], [-1]), ([1.0], [0.5])]:
            with self.subTest(labels=labels), self.assertRaises(ValueError):
                binary_loss(scores, labels)


class FillValueTests(AlmostEqualLists):
    def test_hand_computed(self):
        # Feature 0 sees 1, 2 and 6. Feature 1 sees only 4. Feature 2 is never seen.
        sequences = [[[1.0, None, None], [2.0, 4.0, NAN]], [[6.0, NAN, None]]]
        self.assert_close(fit_fill_values(sequences, 3), [3.0, 4.0, 0.0])

    def test_real_zero_counts_as_observed(self):
        self.assert_close(fit_fill_values([[[0.0], [4.0], [None]]], 1), [2.0])

    def test_no_points(self):
        self.assertEqual(fit_fill_values([], 2), [0.0, 0.0])

    def test_random_against_brute_force(self):
        rng = random.Random(2)
        for _ in range(100):
            sequences = [
                [
                    [rng.choice([None, NAN, rng.uniform(-5, 5)]) for _ in range(3)]
                    for _ in range(rng.randint(0, 4))
                ]
                for _ in range(rng.randint(0, 4))
            ]
            self.assert_close(fit_fill_values(sequences, 3), brute_fill_values(sequences, 3))

    def test_bad_input(self):
        for bad in ([[[1.0]]], [[[1.0, 2.0, 3.0]]], [[[1.0, INF]]], [[[-INF, 1.0]]]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                fit_fill_values(bad, 2)


class PadBatchTests(unittest.TestCase):
    def test_small_batch(self):
        batch = [[[1.0, 2.0]], [[3.0, None], [5.0, 6.0], [7.0, 8.0]]]
        before = copy.deepcopy(batch)
        points, mask = pad_batch(batch, 2, 9.0)
        self.assertEqual(points[0], [[1.0, 2.0], [9.0, 9.0], [9.0, 9.0]])
        self.assertEqual(points[1], [[3.0, None], [5.0, 6.0], [7.0, 8.0]])
        self.assertEqual(mask, [[True, False, False], [True, True, True]])
        points[0][0][0] = 100.0
        points[0][1][0] = 100.0
        self.assertEqual(points[0][2], [9.0, 9.0])  # padded points are separate lists
        self.assertEqual(batch, before)

    def test_empty_shapes(self):
        self.assertEqual(pad_batch([], 2), ([], []))
        self.assertEqual(pad_batch([[], [[1.0]]], 1), ([[[0.0]], [[1.0]]], [[False], [True]]))
        self.assertEqual(pad_batch([[]], 1), ([[]], [[]]))

    def test_wrong_feature_count(self):
        with self.assertRaises(ValueError):
            pad_batch([[[1.0, 2.0, 3.0]]], 2)


class ThresholdTests(unittest.TestCase):
    def test_known_values(self):
        self.assertEqual(choose_threshold([0.1, 0.4, 0.6, 0.9], [0, 0, 1, 1]), 0.6)
        self.assertEqual(choose_threshold([0.2, 0.7], [1, 1]), 0.2)
        self.assertEqual(choose_threshold([0.2, 0.7], [0, 0]), INF)

    def test_lowest_candidate_wins_tie(self):
        # Thresholds 0.3 and infinity both give one correct answer.
        self.assertEqual(choose_threshold([0.3, 0.3], [0, 1]), 0.3)
        self.assertEqual(choose_threshold([0.3, 0.8], [1, 0]), 0.3)

    def test_random_against_brute_force(self):
        rng = random.Random(3)
        for _ in range(500):
            n = rng.randint(1, 9)
            probabilities = [rng.randint(0, 5) / 5 for _ in range(n)]
            labels = [rng.randrange(2) for _ in range(n)]
            self.assertEqual(choose_threshold(probabilities, labels), brute_threshold(probabilities, labels))

    def test_bad_input(self):
        for p, y in [([], []), ([0.5], []), ([0.5], [-1]), ([1.5], [1]), ([-0.1], [0]), ([NAN], [0])]:
            with self.subTest(p=p, y=y), self.assertRaises(ValueError):
                choose_threshold(p, y)


class FixedLengthTests(AlmostEqualLists):
    @classmethod
    def setUpClass(cls):
        sequences, labels = shifted_data(random.Random(10), 160)
        cls.train, cls.train_labels = sequences[:100], labels[:100]
        cls.test, cls.test_labels = sequences[100:], labels[100:]
        cls.model = FixedLengthClassifier(epochs=15).fit(cls.train, cls.train_labels)

    def test_source_shape_gives_one_label_per_sequence(self):
        self.assertEqual((len(self.test[0]), len(self.test[0][0])), (16, 6))
        probabilities = self.model.predict_proba(self.test)
        predictions = self.model.predict(self.test)
        self.assertEqual(len(probabilities), len(self.test))
        self.assertTrue(all(0.0 <= p <= 1.0 for p in probabilities))
        self.assertTrue(set(predictions) <= {0, 1})
        self.assertEqual(self.model.predict([]), [])

    def test_held_out_accuracy(self):
        self.assertGreaterEqual(accuracy(self.model.predict(self.test), self.test_labels), 0.9)

    def test_fits_a_tiny_set_with_random_labels(self):
        rng = random.Random(11)
        sequences = [gaussian_sequence(rng, 16) for _ in range(8)]
        labels = [0, 1, 1, 0, 1, 0, 0, 1]
        short = FixedLengthClassifier(epochs=1).fit(sequences, labels)
        long = FixedLengthClassifier(epochs=150).fit(sequences, labels)
        self.assertEqual(long.predict(sequences), labels)
        self.assertLess(long.loss(sequences, labels), 0.1)
        self.assertLess(long.loss(sequences, labels), short.loss(sequences, labels))

    def test_same_seed_repeats_and_leaves_global_random_alone(self):
        random.seed(5)
        state = random.getstate()
        a = FixedLengthClassifier(epochs=2, seed=4).fit(self.train[:20], self.train_labels[:20])
        b = FixedLengthClassifier(epochs=2, seed=4).fit(self.train[:20], self.train_labels[:20])
        self.assertEqual(random.getstate(), state)
        expected = b.predict_proba(self.test)
        self.assertEqual(a.predict_proba(self.test), expected)
        a.fit(self.train[:20], self.train_labels[:20])  # a second fit starts from scratch
        self.assertEqual(a.predict_proba(self.test), expected)

    def test_threshold_is_inclusive(self):
        p = self.model.predict_proba(self.test[:1])[0]
        self.assertEqual(self.model.predict(self.test[:1], threshold=p), [1])
        self.assertEqual(self.model.predict(self.test[:1], threshold=math.nextafter(p, 2.0)), [0])

    def test_linear_limit(self):
        # A linear score cannot get all four right, and the default model can.
        sequences = [[[-1.0, -1.0]], [[-1.0, 1.0]], [[1.0, -1.0]], [[1.0, 1.0]]]
        labels = [0, 1, 1, 0]
        linear = FixedLengthClassifier(1, 2, linear=True, epochs=300).fit(sequences, labels)
        default = FixedLengthClassifier(1, 2, epochs=300).fit(sequences, labels)
        self.assertLessEqual(accuracy(linear.predict(sequences), labels), 0.75)
        self.assertEqual(default.predict(sequences), labels)

    def test_linear_score_is_linear_and_still_learns(self):
        model = FixedLengthClassifier(linear=True, epochs=15).fit(self.train, self.train_labels)
        self.assertGreaterEqual(accuracy(model.predict(self.test), self.test_labels), 0.9)
        a, b = self.test[0], self.test[1]
        middle = [[(x + y) / 2 for x, y in zip(p, q)] for p, q in zip(a, b)]
        sa, sb, sm = (math.log(p / (1 - p)) for p in model.predict_proba([a, b, middle]))
        self.assertAlmostEqual(sm, (sa + sb) / 2, places=6)

    def test_bad_input(self):
        good, y = self.train[:2], [0, 1]
        bad_calls = {
            "no data": ([], []),
            "label count": (good, [0]),
            "label 2": (good, [0, 2]),
            "label -1": (good, [0, -1]),
            "15 points": ([good[0], good[1][:15]], y),
            "17 points": ([good[0], good[1] + [[0.0] * 6]], y),
            "5 features": ([good[0], [[0.0] * 5] * 16], y),
            "7 features": ([good[0], [[0.0] * 7] * 16], y),
            "missing": ([good[0], [[None] + [0.0] * 5] * 16], y),
            "nan": ([good[0], [[NAN] + [0.0] * 5] * 16], y),
            "infinite": ([good[0], [[INF] + [0.0] * 5] * 16], y),
        }
        for name, (sequences, labels) in bad_calls.items():
            with self.subTest(name), self.assertRaises(ValueError):
                FixedLengthClassifier(epochs=1).fit(sequences, labels)
        with self.assertRaises(ValueError):
            self.model.predict([good[0][:15]])
        with self.assertRaises(ValueError):
            self.model.loss(good, [0])
        for arguments in ({"num_points": 0}, {"num_features": 0}, {"epochs": 0}):
            with self.subTest(arguments), self.assertRaises(ValueError):
                FixedLengthClassifier(**arguments)

    def test_use_before_fit(self):
        with self.assertRaises(RuntimeError):
            FixedLengthClassifier().predict(self.test)
        with self.assertRaises(RuntimeError):
            VariableLengthClassifier().predict_proba([])


class VariableLengthTests(AlmostEqualLists):
    @classmethod
    def setUpClass(cls):
        rng = random.Random(20)
        # The label is set by the spread of feature 0, so its average alone does not help.
        sequences, labels = [], []
        for i in range(90):
            sequence = gaussian_sequence(rng, rng.randint(16, 40))
            for point in sequence:
                point[0] *= 2.0 if i % 2 else 0.5
            sequences.append(sequence)
            labels.append(i % 2)
        cls.model = VariableLengthClassifier(epochs=30).fit(sequences[:60], labels[:60])
        cls.test, cls.test_labels = sequences[60:], labels[60:]

    def test_held_out_accuracy(self):
        self.assertGreaterEqual(accuracy(self.model.predict(self.test), self.test_labels), 0.9)

    def test_length_limits(self):
        rng = random.Random(21)
        batch = [gaussian_sequence(rng, n) for n in (16, 100, 57)]
        self.assertEqual(len(self.model.predict_proba(batch)), 3)
        for n in (0, 15, 101):
            with self.subTest(n=n), self.assertRaises(ValueError):
                self.model.predict_proba([gaussian_sequence(rng, n)])

    def test_batch_equals_one_at_a_time(self):
        together = self.model.predict_proba(self.test)
        self.assert_close(together, [self.model.predict_proba([s])[0] for s in self.test])

    def test_point_order_does_not_change_the_answer(self):
        rng = random.Random(22)
        shuffled = [rng.sample(s, len(s)) for s in self.test]
        self.assert_close(self.model.predict_proba(shuffled), self.model.predict_proba(self.test))

    def test_padding_has_no_effect(self):
        points, mask = pad_batch(self.test, 6, 1e6)
        for row, flags in zip(points, mask):  # more points than the longest sequence needs
            row.extend([[-1e6] * 6 for _ in range(70)])
            flags.extend([False] * 70)
        self.assert_close(self.model.predict_proba_padded(points, mask), self.model.predict_proba(self.test))

    def test_shortest_and_longest_in_one_padded_batch(self):
        rng = random.Random(24)
        batch = [gaussian_sequence(rng, 16), gaussian_sequence(rng, 100)]
        points, mask = pad_batch(batch)
        self.assertEqual([len(row) for row in points], [100, 100])
        self.assertEqual([sum(flags) for flags in mask], [16, 100])
        alone = [self.model.predict_proba([s])[0] for s in batch]
        self.assert_close(self.model.predict_proba_padded(points, mask), alone)

    def test_padded_shape_errors(self):
        points, mask = pad_batch(self.test[:2])
        with self.assertRaises(ValueError):
            self.model.predict_proba_padded(points, mask[:1])
        with self.assertRaises(ValueError):
            self.model.predict_proba_padded(points, [mask[0][:-1], mask[1]])
        with self.assertRaises(ValueError):
            self.model.predict_proba_padded(points, [[False] * len(m) for m in mask])

    def test_length_option(self):
        rng = random.Random(23)
        sequences = [[[1.0] * 2] * (rng.randint(4, 9) if i % 2 else rng.randint(1, 3)) for i in range(40)]
        labels = [i % 2 for i in range(40)]
        settings = dict(num_features=2, min_points=1, max_points=9)
        without = VariableLengthClassifier(**settings, epochs=2).fit(sequences, labels)
        self.assertEqual(len({round(p, 9) for p in without.predict_proba(sequences)}), 1)
        with_length = VariableLengthClassifier(**settings, use_length=True, epochs=120).fit(sequences, labels)
        self.assertEqual(with_length.predict(sequences), labels)

    def test_one_allowed_length(self):
        model = VariableLengthClassifier(1, 1, 1, order_matters=True, use_length=True, epochs=60)
        model.fit([[[0.0]], [[1.0]]], [0, 1])
        self.assertEqual(model.predict([[[0.0]], [[1.0]]]), [0, 1])

    def test_bad_settings(self):
        for low, high in ((0, 5), (6, 5)):
            with self.subTest(low=low), self.assertRaises(ValueError):
                VariableLengthClassifier(min_points=low, max_points=high)


class OrderTests(AlmostEqualLists):
    def test_rising_against_falling(self):
        # Each falling sequence is a rising one backwards, so both hold the same set of points.
        rng = random.Random(30)
        sequences, labels = [], []
        for _ in range(40):
            n = rng.randint(16, 24)
            rising = [[4 * i / n - 2 + rng.gauss(0, 0.5), rng.gauss(0, 1)] for i in range(n)]
            sequences += [rising, rising[::-1]]
            labels += [1, 0]
        train, train_labels = sequences[:50], labels[:50]
        test, test_labels = sequences[50:], labels[50:]
        ordered = VariableLengthClassifier(2, order_matters=True, epochs=40).fit(train, train_labels)
        unordered = VariableLengthClassifier(2, epochs=2).fit(train, train_labels)
        self.assertGreaterEqual(accuracy(ordered.predict(test), test_labels), 0.9)
        # Without order, each pair gets the same probability, so exactly half are right.
        probabilities = unordered.predict_proba(test)
        self.assert_close(probabilities[::2], probabilities[1::2])


class MissingFeatureTests(AlmostEqualLists):
    def test_learns_with_missing_values(self):
        rng = random.Random(40)
        sequences, labels = shifted_data(rng, 100, 16, 30)
        sequences = [[[None if rng.random() < 0.2 else v for v in p] for p in s] for s in sequences]
        model = VariableLengthClassifier(epochs=15).fit(sequences[:60], labels[:60])
        self.assertGreaterEqual(accuracy(model.predict(sequences[60:]), labels[60:]), 0.9)

    def test_learns_from_the_fact_that_a_value_is_missing(self):
        rng = random.Random(41)
        sequences, labels = [], []
        for i in range(80):
            rate = 0.7 if i % 2 else 0.2
            sequence = gaussian_sequence(rng, 16, 2)
            sequences.append([[a, None if rng.random() < rate else b] for a, b in sequence])
            labels.append(i % 2)
        model = VariableLengthClassifier(2, epochs=40).fit(sequences[:50], labels[:50])
        self.assertGreaterEqual(accuracy(model.predict(sequences[50:]), labels[50:]), 0.9)

    def test_none_and_nan_mean_the_same(self):
        rng = random.Random(42)
        full = [gaussian_sequence(rng, 16) for _ in range(6)]
        with_none = [[[None if rng.random() < 0.3 else v for v in p] for p in s] for s in full]
        with_nan = [[[NAN if v is None else v for v in p] for p in s] for s in with_none]
        labels = [0, 1] * 3
        a = VariableLengthClassifier(epochs=2).fit(with_none, labels).predict_proba(with_none)
        b = VariableLengthClassifier(epochs=2).fit(with_nan, labels).predict_proba(with_nan)
        self.assertEqual(a, b)
        self.assertFalse(any(math.isnan(p) for p in a))

    def test_new_missing_value_acts_like_the_training_mean(self):
        rng = random.Random(43)
        train = [gaussian_sequence(rng, 16, 2, mean=5.0) for _ in range(10)]
        model = VariableLengthClassifier(2, epochs=3).fit(train, [0, 1] * 5)
        fill = fit_fill_values(train, 2)
        missing = [[None, 4.0]] + train[0][1:]
        filled = [[fill[0], 4.0]] + train[0][1:]
        self.assert_close(model.predict_proba([missing]), model.predict_proba([filled]))

    def test_feature_that_training_never_showed_is_ignored(self):
        rng = random.Random(44)
        # Feature 1 is always missing in training, and feature 2 always holds 7.
        train = [[[rng.gauss(0, 1), None, 7.0] for _ in range(16)] for _ in range(10)]
        model = VariableLengthClassifier(3, epochs=3).fit(train, [0, 1] * 5)
        base = model.predict_proba([train[0]])
        self.assertFalse(math.isnan(base[0]))
        changed = [[p[0], 1000.0, -500.0] for p in train[0]]
        self.assert_close(model.predict_proba([changed]), base)

    def test_prediction_does_not_depend_on_other_sequences(self):
        rng = random.Random(45)
        train = [gaussian_sequence(rng, 16) for _ in range(10)]
        model = VariableLengthClassifier(epochs=2).fit(train, [0, 1] * 5)
        base = model.predict_proba([train[0]])[0]
        extreme = [[1e5] * 6 for _ in range(16)]
        self.assertAlmostEqual(model.predict_proba([train[0], extreme])[0], base)
        self.assertAlmostEqual(model.predict_proba([train[0]])[0], base)


class ExtremeValueTests(AlmostEqualLists):
    def test_values_too_large_to_scale_are_rejected(self):
        good = [[[0.0, 1.0]], [[1.0, 2.0]]]
        model = VariableLengthClassifier(2, 1, 5, epochs=1).fit(good, [0, 1])
        for value in (1e200, -1e200, 1e308, INF, -INF):
            bad = [[[0.0, 1.0]], [[value, 2.0]]]
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    VariableLengthClassifier(2, 1, 5, epochs=1).fit(bad, [0, 1])
                with self.assertRaises(ValueError):
                    model.predict_proba(bad)
                with self.assertRaises(ValueError):
                    fit_fill_values(bad, 2)

    def test_large_legal_values_stay_finite(self):
        for scale in (1e100, 1e-100):
            data = [[[scale * (i % 2), -scale]] for i in range(8)]
            for model in (
                VariableLengthClassifier(2, 1, 5, epochs=60),
                FixedLengthClassifier(1, 2, epochs=60),
                FixedLengthClassifier(1, 2, linear=True, epochs=60),
            ):
                with self.subTest(scale=scale, model=type(model).__name__):
                    model.fit(data, [0, 1] * 4)
                    self.assertEqual(model.predict(data), [0, 1] * 4)
                    far = model.predict_proba([[[1e100, -1e100]], [[-1e100, 1e100]]])
                    self.assertTrue(all(0.0 <= p <= 1.0 for p in far))

    def test_held_out_values_do_not_change_the_fitted_scales(self):
        rng = random.Random(46)
        train = [gaussian_sequence(rng, 16, 2) for _ in range(8)]
        model = VariableLengthClassifier(2, epochs=2).fit(train, [0, 1] * 4)
        base, weights = model.predict_proba(train), model.get_weights()
        model.predict_proba([[[1e6, None]] * 40, [[NAN, -1e6]] * 100])
        model.loss([[[1e6, 5.0]] * 20], [1])
        self.assertEqual(model.predict_proba(train), base)
        self.assertEqual(model.get_weights(), weights)

    def test_one_label_only_is_legal(self):
        rng = random.Random(47)
        train = [gaussian_sequence(rng, 16, 2) for _ in range(6)]
        model = VariableLengthClassifier(2, epochs=60).fit(train, [0] * 6)
        self.assertEqual(model.predict(train), [0] * 6)


class AdversarialTests(AlmostEqualLists):
    def test_labels_that_only_look_like_0_or_1(self):
        data = [[[0.0]], [[1.0]]]
        for bad in ("0", "1", "\uff11", "\u0661", None, NAN, 1 + 1e-12):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    VariableLengthClassifier(1, 1, 3, epochs=1).fit(data, [0, bad])
                with self.assertRaises(ValueError):
                    choose_threshold([0.2, 0.8], [0, bad])

    def test_repeating_every_point_changes_nothing_without_the_length(self):
        rng = random.Random(60)
        train = [gaussian_sequence(rng, 4, 2) for _ in range(6)]
        model = VariableLengthClassifier(2, 1, 20, epochs=5).fit(train, [0, 1] * 3)
        self.assert_close(
            model.predict_proba([s * 3 for s in train]), model.predict_proba(train)
        )

    def test_order_of_only_two_points(self):
        sequences = [[[0.0], [1.0]], [[1.0], [0.0]]]
        model = VariableLengthClassifier(1, 2, 2, order_matters=True, epochs=80)
        model.fit(sequences, [1, 0])
        self.assertEqual(model.predict(sequences), [1, 0])

    def test_tied_probabilities_move_together(self):
        self.assertEqual(choose_threshold([0.5, 0.5, 0.5, 0.9], [0, 0, 1, 1]), 0.9)
        self.assertEqual(choose_threshold([0.0, 0.0, 1.0, 1.0], [0, 0, 1, 1]), 1.0)


class GradientTests(AlmostEqualLists):
    """Compare the training gradient with finite differences of the loss."""

    def check(self, model, sequences, labels):
        model.fit(sequences, labels)
        weights = model.get_weights()
        gradient = model.loss_gradient(sequences, labels)
        self.assertEqual(len(gradient), len(weights))
        self.assertGreater(max(abs(g) for g in gradient), 1e-4)
        step = 1e-5
        for i in range(len(weights)):
            values = []
            for change in (step, -step):
                moved = list(weights)
                moved[i] += change
                model.set_weights(moved)
                values.append(model.loss(sequences, labels))
            self.assertAlmostEqual(gradient[i], (values[0] - values[1]) / (2 * step), delta=1e-7)
        model.set_weights(weights)
        self.assertEqual(model.get_weights(), weights)

    def test_variable_length_with_every_option(self):
        rng = random.Random(50)
        sequences = [
            [[None if rng.random() < 0.3 else v for v in point] for point in gaussian_sequence(rng, n, 2)]
            for n in (1, 3, 5)
        ]
        self.check(VariableLengthClassifier(2, 1, 5, True, True, epochs=1), sequences, [0, 1, 1])

    def test_fixed_length(self):
        rng = random.Random(51)
        sequences = [gaussian_sequence(rng, 3, 2) for _ in range(4)]
        self.check(FixedLengthClassifier(3, 2, epochs=1), sequences, [0, 1, 1, 0])
        self.check(FixedLengthClassifier(3, 2, linear=True, epochs=1), sequences, [0, 1, 1, 0])

    def test_bad_input(self):
        model = FixedLengthClassifier(1, 1, epochs=1).fit([[[0.0]], [[1.0]]], [0, 1])
        with self.assertRaises(ValueError):
            model.set_weights(model.get_weights()[:-1])
        with self.assertRaises(ValueError):
            model.loss_gradient([[[0.0]]], [-1])
        with self.assertRaises(ValueError):
            model.loss_gradient([], [])


if __name__ == "__main__":
    unittest.main()
