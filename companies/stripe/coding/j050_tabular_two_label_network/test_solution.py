"""Tests for the two-label network. They import only from solution."""

import math
import random
import unittest

from solution import TableEncoder, TwoLabelNetwork, average_precision, split_rows

LN3 = math.log(3)


def slow_loss(flat, d, h, sizes, features, labels, weights, positive_weights):
    """Recompute the loss from the written definition, one probability at a time."""
    values = iter(flat)
    hidden = [[next(values) for _ in range(d)] for _ in range(h)]
    hidden_bias = [next(values) for _ in range(h)]
    heads = []
    for size in sizes:
        head = [[next(values) for _ in range(h)] for _ in range(size)]
        heads.append((head, [next(values) for _ in range(size)]))
    total = 0.0
    for j, size in enumerate(sizes):
        terms = []
        for x, pair in zip(features, labels):
            y = pair[j]
            if y is None:
                continue
            a = []
            for k in range(h):
                z = hidden_bias[k]
                for i in range(d):
                    z += hidden[k][i] * x[i]
                a.append(z if z > 0 else 0.0)
            z = [
                heads[j][1][c] + sum(heads[j][0][c][k] * a[k] for k in range(h))
                for c in range(size)
            ]
            if size == 1:
                p = 1 / (1 + math.exp(-z[0]))
                terms.append(-positive_weights[j] * math.log(p) if y else -math.log(1 - p))
            else:
                terms.append(-math.log(math.exp(z[y]) / sum(math.exp(v) for v in z)))
        if terms:
            total += weights[j] * sum(terms) / len(terms)
    return total


def slow_average_precision(labels, scores):
    """Try each distinct score as a threshold and rescan every row."""
    positives = sum(labels)
    result = recall_before = 0.0
    for threshold in sorted(set(scores), reverse=True):
        chosen = [y for y, s in zip(labels, scores) if s >= threshold]
        recall = sum(chosen) / positives
        result += (recall - recall_before) * sum(chosen) / len(chosen)
        recall_before = recall
    return result


class Base(unittest.TestCase):
    def assertListsClose(self, left, right, delta=1e-6):
        self.assertEqual(len(left), len(right))
        for a, b in zip(left, right):
            self.assertAlmostEqual(a, b, delta=delta)


class EncoderTests(Base):
    ROWS = [
        {"amount": 10, "country": "US"},
        {"amount": None, "country": "BR"},
        {"amount": "30", "country": "US"},
    ]

    def test_example_1(self):
        encoder = TableEncoder(["amount"], ["country"])
        self.assertIs(encoder.fit(self.ROWS), encoder)
        self.assertEqual(
            encoder.feature_names,
            ["amount", "amount_missing", "country=BR", "country=US", "country=<other>"],
        )
        z = math.sqrt(1.5)
        expected = [[-z, 0, 0, 1, 0], [0, 1, 1, 0, 0], [z, 0, 0, 1, 0]]
        for got, want in zip(encoder.transform(self.ROWS), expected, strict=True):
            self.assertListsClose(got, want)
        new = encoder.transform([{"amount": 40, "country": "FR"}])
        self.assertListsClose(new[0], [2 * z, 0, 0, 0, 1])

    def test_new_rows_do_not_change_the_fitted_values(self):
        encoder = TableEncoder(["amount"], ["country"]).fit(self.ROWS)
        before = encoder.transform(self.ROWS)
        encoder.transform([{"amount": 1e9, "country": "FR"}] * 5)
        self.assertEqual(encoder.transform(self.ROWS), before)

    def test_median_resists_an_outlier(self):
        rows = [{"a": v} for v in (1, 2, 3, 1000, None)]
        encoder = TableEncoder(["a"], []).fit(rows)
        filled = encoder.transform([{"a": None}, {"a": 2.5}])
        self.assertAlmostEqual(filled[0][0], filled[1][0])
        self.assertEqual([row[1] for row in filled], [1.0, 0.0])

    def test_missing_forms_of_a_number(self):
        encoder = TableEncoder(["a"], []).fit([{"a": 1}, {"a": 3}])
        for cell in (None, "", "  ", "NA", "n/a", "NaN", "null", "None", float("nan")):
            with self.subTest(cell=cell):
                self.assertEqual(encoder.transform([{"a": cell}]), [[0.0, 1.0]])
        self.assertEqual(encoder.transform([{"a": " 3e0 "}]), [[1.0, 0.0]])

    def test_bad_numbers_raise(self):
        for cell in ("12 usd", "1,000", "1_000", "\u0663", "inf", "1e999",
                     float("inf"), 10**400, [1], "--1"):
            with self.subTest(cell=cell), self.assertRaises(ValueError):
                TableEncoder(["a"], []).fit([{"a": cell}])

    def test_na_is_a_real_category_but_blank_is_missing(self):
        rows = [{"c": "NA"}, {"c": " NA "}, {"c": ""}, {"c": None}, {"c": 7}, {"c": "na"}]
        encoder = TableEncoder([], ["c"]).fit(rows)
        self.assertEqual(encoder.feature_names, ["c=7", "c=NA", "c=na", "c=<other>"])
        self.assertEqual(
            encoder.transform(rows),
            [[0, 1, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1], [0, 0, 0, 1], [1, 0, 0, 0],
             [0, 0, 1, 0]],
        )

    def test_degenerate_columns(self):
        rows = [{"same": 0.1, "empty": None}] * 3
        encoder = TableEncoder(["same", "empty"], []).fit(rows)
        self.assertEqual(encoder.transform(rows), [[0.0, 0.0, 0.0, 1.0]] * 3)
        later = encoder.transform([{"same": 1.1, "empty": 5}])
        self.assertListsClose(later[0], [1.0, 0.0, 5.0, 0.0])

    def test_very_large_and_very_small_values_scale(self):
        for unit in (1e200, 1e-200):
            rows = [{"a": -unit}, {"a": unit}]
            encoder = TableEncoder(["a"], []).fit(rows)
            for got, want in zip(encoder.transform(rows), [[-1, 0], [1, 0]], strict=True):
                self.assertListsClose(got, want)

    def test_misuse_raises(self):
        with self.assertRaises(ValueError):
            TableEncoder(["a"], []).fit([])
        with self.assertRaises(ValueError):
            TableEncoder(["a"], []).transform([{"a": 1}])
        with self.assertRaises(ValueError):
            TableEncoder(["a"], []).fit([{"b": 1}])
        with self.assertRaises(ValueError):
            TableEncoder([], ["a"]).fit([{"a": "x"}]).transform([{"A": "x"}])


class SplitTests(Base):
    def test_group_counts(self):
        labels = [(0, 0)] * 90 + [(1, 0)] * 10 + [(0, 1)] * 2 + [(1, 1)] + [(None, 1)] * 6
        train, valid = split_rows(labels, 0.25, seed=3)
        self.assertEqual(sorted(train + valid), list(range(len(labels))))
        self.assertEqual((train, valid), (sorted(train), sorted(valid)))
        chosen = [labels[i] for i in valid]
        # 22.5 and 2.5 and 1.5 round up. The pair of rows gives one to each side.
        want = {(0, 0): 23, (1, 0): 3, (0, 1): 1, (1, 1): 0, (None, 1): 2}
        for pair, count in want.items():
            self.assertEqual(chosen.count(pair), count, pair)

    def test_both_sides_keep_one_row(self):
        for fraction, count in ((0.01, 1), (0.99, 2)):
            _, valid = split_rows([(0, 0)] * 3, fraction, seed=0)
            self.assertEqual(len(valid), count)

    def test_exact_half_rounds_up_for_any_decimal(self):
        # 50 * 0.29 is 14.5, but floating point gives 14.499999999999998.
        self.assertEqual(len(split_rows([(0, 0)] * 50, 0.29, seed=0)[1]), 15)

    def test_bad_labels_raise(self):
        for pair in ((-1, 0), (0, -1), (0.5, 0), ("1", 0), (math.nan, 0)):
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                split_rows([(0, 0), pair], 0.5, 0)

    def test_seed_controls_the_choice(self):
        labels = [(0, 0)] * 100
        self.assertEqual(split_rows(labels, 0.2, 5), split_rows(labels, 0.2, 5))
        self.assertNotEqual(split_rows(labels, 0.2, 5), split_rows(labels, 0.2, 6))
        # A choice that ignored the seed and took the first rows would be biased.
        self.assertNotEqual(split_rows(labels, 0.2, 5)[1], list(range(20)))

    def test_empty_and_bad_input(self):
        self.assertEqual(split_rows([], 0.5, 0), ([], []))
        for fraction in (0, 1, -0.1, 1.5):
            with self.assertRaises(ValueError):
                split_rows([(0, 0)], fraction, 0)
        with self.assertRaises(ValueError):
            split_rows([(0,)], 0.5, 0)


class NetworkTests(Base):
    def example(self):
        network = TwoLabelNetwork(2, 2)
        network.set_parameters([1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 1, 0])
        return network

    def test_example_2(self):
        network = self.example()
        x, y = [[LN3, -5.0]], [(1, 0)]
        self.assertListsClose(network.predict(x)[0], (0.75, 0.5))
        self.assertAlmostEqual(network.loss(x, y), 0.980829, places=6)
        want = [-LN3 / 4, 1.25, 0, 0, -0.25, 0, -LN3 / 4, 0, -0.25, LN3 / 2, 0, 0.5]
        self.assertListsClose(network.gradient(x, y), want)

    def test_all_zero_parameters(self):
        network = TwoLabelNetwork(2, 3)
        network.set_parameters([0] * len(network.parameters()))
        x, y = [[1.0, 2.0], [3.0, 4.0]], [(1, 0), (1, 1)]
        self.assertEqual(network.predict(x), [(0.5, 0.5)] * 2)
        self.assertAlmostEqual(network.loss(x, y), 2 * math.log(2))
        # Each hidden value is exactly 0. Only the output biases have a slope.
        self.assertListsClose(network.gradient(x, y), [0] * 12 + [-0.5] + [0] * 3 + [0])

    def test_slope_at_exactly_zero_is_zero(self):
        network = TwoLabelNetwork(1, 1)
        network.set_parameters([1, 0, 2, 0, 3, 0])
        grad = network.gradient([[0.0]], [(1, 0)])
        self.assertListsClose(grad, [0, 0, 0, -0.5, 0, 0.5])

    def test_random_gradients_match_finite_differences(self):
        rng = random.Random(50)
        settings = [(1, 1), (1, 3), (2, 1), (4, 2)]
        for trial in range(40):
            d, h, n = rng.randint(1, 4), rng.randint(1, 5), rng.randint(1, 6)
            sizes = settings[trial % 4]
            weights = (rng.uniform(0, 2), rng.uniform(0, 2))
            positive = tuple(rng.uniform(0.5, 5) if s == 1 else 1.0 for s in sizes)
            network = TwoLabelNetwork(
                d, h, seed=trial, head_sizes=sizes, loss_weights=weights,
                positive_weights=positive,
            )
            x = [[rng.gauss(0, 1) for _ in range(d)] for _ in range(n)]
            y = [
                tuple(None if rng.random() < 0.2 else rng.randrange(max(s, 2)) for s in sizes)
                for _ in range(n)
            ]
            flat = [rng.gauss(0, 1) for _ in network.parameters()]
            network.set_parameters(flat)

            def reference(values):
                return slow_loss(values, d, h, sizes, x, y, weights, positive)

            self.assertAlmostEqual(network.loss(x, y), reference(flat), places=9)
            step, numeric = 1e-6, []
            for p in range(len(flat)):
                up, down = list(flat), list(flat)
                up[p] += step
                down[p] -= step
                numeric.append((reference(up) - reference(down)) / (2 * step))
            self.assertListsClose(network.gradient(x, y), numeric, delta=1e-5)
            self.assertEqual(network.parameters(), flat)

    def test_huge_outputs_stay_finite(self):
        for sizes in ((1, 1), (3, 1)):
            for sign in (1, -1):
                network = TwoLabelNetwork(1, 1, head_sizes=sizes)
                count = len(network.parameters())
                values = [1.0, 0.0] + [0.0] * (count - 2)
                values[2] = values[-2] = 1000.0 * sign
                network.set_parameters(values)
                right, wrong = (1, 0) if sign == 1 else (0, 1)
                first = {1: (right, wrong), 3: (0, 1) if sign == 1 else (1, 0)}[sizes[0]]
                self.assertAlmostEqual(
                    network.loss([[1.0]], [(first[1], wrong)]), 2000.0, delta=1.0)
                self.assertAlmostEqual(
                    network.loss([[1.0]], [(first[0], right)]), 0.0, delta=1.0)
                self.assertTrue(all(map(math.isfinite, network.gradient([[1.0]], [(0, 0)]))))
                self.assertAlmostEqual(network.predict([[1.0]])[0][1], float(sign == 1))

    def test_missing_label_still_helps_the_other(self):
        network = self.example()
        x = [[LN3, 1.0], [2.0, 0.5]]
        only_first = network.gradient(x, [(1, None), (0, None)])
        self.assertEqual(only_first[-3:], [0, 0, 0])
        self.assertTrue(any(only_first[:9]))
        # The average runs over known rows, so an unknown row does not dilute it.
        self.assertAlmostEqual(
            network.loss(x, [(1, None), (None, None)]), network.loss(x[:1], [(1, None)]))
        self.assertEqual(network.loss(x, [(None, None)] * 2), 0)
        self.assertFalse(any(network.gradient(x, [(None, None)] * 2)))

    def test_weights_scale_the_right_rows(self):
        x, y = [[LN3, -5.0]] * 2, [(1, 1), (0, 0)]
        flat = self.example().parameters()
        network = TwoLabelNetwork(2, 2, loss_weights=(2.0, 0.0), positive_weights=(10.0, 1.0))
        network.set_parameters(flat)
        want = 2 * (10 * -math.log(0.75) - math.log(0.25)) / 2
        self.assertAlmostEqual(network.loss(x, y), want)
        self.assertEqual(network.gradient(x, y)[-3:], [0, 0, 0])

    def test_several_classes(self):
        network = TwoLabelNetwork(1, 1, head_sizes=(1, 3))
        logits = [0.0, math.log(2), math.log(5)]
        network.set_parameters([0, 0] + [0, 0] + [0, 0, 0] + logits)
        first, second = network.predict([[1.0]])[0]
        self.assertAlmostEqual(first, 0.5)
        self.assertListsClose(second, [1 / 8, 2 / 8, 5 / 8])
        self.assertAlmostEqual(network.loss([[1.0]], [(None, 2)]), -math.log(5 / 8))

    def test_bad_labels_raise(self):
        network = TwoLabelNetwork(1, 2, head_sizes=(1, 3))
        for pair in ((-1, 0), (2, 0), (0, -1), (0, 3), (0.5, 0), ("1", 0), (1.0, 0), (0,)):
            for call in (network.loss, network.gradient):
                with self.subTest(pair=pair), self.assertRaises(ValueError):
                    call([[1.0]], [pair])
        network.loss([[1.0]], [(1, 2)])

    def test_bad_shapes_and_settings_raise(self):
        network = TwoLabelNetwork(2, 2)
        self.assertEqual(network.predict([]), [])
        for x, y in (([], []), ([[1, 2]], []), ([[1]], [(0, 0)]), ([[1, math.nan]], [(0, 0)])):
            for call in (network.loss, network.gradient, lambda a, b: network.fit(a, b, 1)):
                with self.assertRaises(ValueError):
                    call(x, y)
        with self.assertRaises(ValueError):
            network.predict([[1, 2, 3]])
        with self.assertRaises(ValueError):
            network.set_parameters([0.0])
        for bad in (
            {"n_features": 0}, {"hidden": 0}, {"head_sizes": (1, 0)}, {"head_sizes": (1,)},
            {"loss_weights": (-1, 1)}, {"positive_weights": (0, 1)},
            {"loss_weights": (math.inf, 1)},
            {"head_sizes": (1, 3), "positive_weights": (1, 2)},
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                TwoLabelNetwork(**{"n_features": 1, "hidden": 1, **bad})

    def test_parameters_returns_a_copy(self):
        network = self.example()
        network.parameters()[0] = 99
        self.assertEqual(network.parameters()[0], 1)


class TrainingTests(Base):
    CORNERS = [[0.0, 0.0], [0.0, 1.0], [1.0, 0.0], [1.0, 1.0]]

    def test_hidden_units_start_different(self):
        weights = TwoLabelNetwork(3, 4, seed=1).parameters()[:12]
        rows = {tuple(weights[k * 3 : k * 3 + 3]) for k in range(4)}
        self.assertEqual(len(rows), 4)

    def test_overfits_one_small_batch_that_is_not_linear(self):
        labels = [(0, 1), (1, 1), (1, 1), (0, 0)]  # XOR and NAND
        network = TwoLabelNetwork(2, 16, seed=0)
        start = network.loss(self.CORNERS, labels)
        history = network.fit(self.CORNERS, labels, epochs=600, learning_rate=0.02)
        self.assertEqual(len(history), 600)
        self.assertLess(history[-1], min(0.05, start))
        self.assertAlmostEqual(history[-1], network.loss(self.CORNERS, labels))
        got = [tuple(int(p > 0.5) for p in pair) for pair in network.predict(self.CORNERS)]
        self.assertEqual(got, labels)

    def test_several_classes_can_be_learned(self):
        labels = [(0, 0), (1, 1), (1, 2), (0, 0)]
        network = TwoLabelNetwork(2, 16, seed=0, head_sizes=(1, 3))
        self.assertLess(network.fit(self.CORNERS, labels, 600, 0.02)[-1], 0.05)

    def test_same_seed_same_result(self):
        labels = [(0, 1), (1, 1), (1, 1), (0, 0)]
        runs = []
        for seed in (7, 7, 8):
            network = TwoLabelNetwork(2, 4, seed=seed)
            runs.append((network.fit(self.CORNERS, labels, 5, batch_size=3, seed=seed),
                         network.parameters()))
        self.assertEqual(runs[0], runs[1])
        self.assertNotEqual(runs[0], runs[2])

    def test_zero_epochs_and_bad_settings(self):
        network = TwoLabelNetwork(2, 2)
        before = network.parameters()
        labels = [(0, 0)] * 4
        self.assertEqual(network.fit(self.CORNERS, labels, 0), [])
        self.assertEqual(network.parameters(), before)
        for bad in ({"epochs": -1}, {"batch_size": 0}, {"learning_rate": 0}):
            with self.assertRaises(ValueError):
                network.fit(self.CORNERS, labels, **{"epochs": 1, **bad})

    def test_full_path_beats_the_base_rate(self):
        rng = random.Random(4)
        rows, labels = [], []
        for _ in range(400):
            amount, age = rng.gauss(0, 1), rng.uniform(0, 100)
            country = rng.choice(["US", "BR", "IN"])
            risk = 2.5 * amount - 0.05 * age + (2 if country == "BR" else 0)
            fraud = int(risk + rng.gauss(0, 0.5) > 1)
            dispute = int(risk + rng.gauss(0, 0.5) > 0)
            rows.append({"amount": None if rng.random() < 0.05 else amount,
                         "age": age, "country": country})
            labels.append((fraud, dispute if rng.random() < 0.8 else None))
        train, valid = split_rows(labels, 0.25, seed=1)
        encoder = TableEncoder(["amount", "age"], ["country"]).fit([rows[i] for i in train])
        network = TwoLabelNetwork(len(encoder.feature_names), 8, seed=2)
        network.fit(encoder.transform([rows[i] for i in train]),
                    [labels[i] for i in train], epochs=25, seed=3)
        predictions = network.predict(encoder.transform([rows[i] for i in valid]))
        for j in range(2):
            known = [(labels[i][j], p[j]) for i, p in zip(valid, predictions)
                     if labels[i][j] is not None]
            truth = [y for y, _ in known]
            score = average_precision(truth, [p for _, p in known])
            self.assertGreater(score, 0.75)
            self.assertGreater(score, sum(truth) / len(truth) + 0.2)


class AveragePrecisionTests(Base):
    def test_example_3(self):
        self.assertAlmostEqual(average_precision([1, 0, 1, 0], [0.9, 0.8, 0.7, 0.1]), 5 / 6)
        self.assertAlmostEqual(average_precision([1, 0], [0.5, 0.5]), 0.5)
        self.assertAlmostEqual(average_precision([0, 1], [0.5, 0.5]), 0.5)

    def test_random_against_slow_version(self):
        rng = random.Random(9)
        for _ in range(300):
            n = rng.randint(1, 12)
            labels = [rng.randint(0, 1) for _ in range(n)]
            labels[rng.randrange(n)] = 1
            scores = [rng.randint(0, 5) / 5 for _ in range(n)]
            self.assertAlmostEqual(
                average_precision(labels, scores), slow_average_precision(labels, scores))

    def test_bad_input_raises(self):
        for labels, scores in (([], []), ([0, 0], [1, 2]), ([1], []), ([1, -1], [1, 2]),
                               ([1, 2], [1, 2]), ([1], [math.nan]), ([1, None], [1, 2])):
            with self.subTest(labels=labels), self.assertRaises(ValueError):
                average_precision(labels, scores)


if __name__ == "__main__":
    unittest.main()
