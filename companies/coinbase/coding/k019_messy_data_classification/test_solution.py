"""Tests for k019. All data here is synthetic and was written for this bank."""

import copy
import math
import random
import unittest

from solution import (
    MISSING_WORDS,
    FeatureBuilder,
    MessyClassifier,
    choose_threshold,
    clean_rows,
    fit_weights,
    leakage_suspects,
    parse_label,
    parse_number,
    rank_auc,
    run_experiment,
    score_report,
    screen_columns,
    smallest_good_enough,
    split_rows,
    time_split,
)

EXAMPLE = [
    {"id": "a1", "amount": "$1,200.50", "country": " US", "risky": "Yes"},
    {"id": "a2", "amount": "n/a", "country": "us", "risky": "no"},
    {"id": "a2", "amount": "N/A", "country": "US ", "risky": "No"},
    {"id": "a3", "amount": "75", "country": "", "risky": "0"},
    {"id": "a4", "amount": "60", "country": "DE", "risky": ""},
    {"id": "a5", "amount": "90%", "country": "de", "risky": "TRUE"},
]


def make_messy_rows(n, seed):
    """SYNTHETIC customers. Risk depends on failed logins, account age and one country.

    Run it in a notebook to get practice data: rows = make_messy_rows(600, 0)."""
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        logins = rng.randrange(0, 9)
        age = rng.uniform(1, 1000)
        country = rng.choice(["us", "de", "br", "in"])
        z = -2.2 + 0.7 * logins - 0.004 * age + (1.2 if country == "br" else 0)
        risky = rng.random() < 1 / (1 + math.exp(-z))
        amount = rng.uniform(5, 3000)
        rows.append({
            "customer_id": f"c{i:05d}",
            "failed_logins": rng.choice(["", "N/A", "unknown"]) if rng.random() < 0.08 else str(logins),
            "account_age": "999999999" if rng.random() < 0.01 else f"{age:.1f}",
            "amount": f"${amount:,.2f}" if rng.random() < 0.9 else None,
            "country": rng.choice([country, country.upper(), f" {country} "]),
            "noise": f"{rng.gauss(0, 1):.3f}",
            "currency": "USD",
            "referral": "friend" if rng.random() < 0.1 else "",
            "chargeback": "yes" if risky else "no",
            "risky": rng.choice(["1", "Yes", "true"] if risky else ["0", "No", "false"]),
        })
    rows += [dict(row) for row in rng.sample(rows, n // 20)]
    rng.shuffle(rows)
    return rows


def slow_auc(labels, scores):
    """Compare every positive with every negative."""
    pos = [s for s, y in zip(scores, labels) if y]
    neg = [s for s, y in zip(scores, labels) if not y]
    return sum((p > q) + 0.5 * (p == q) for p in pos for q in neg) / (len(pos) * len(neg))


def slow_threshold(labels, probs, floor):
    """Try every distinct probability as the threshold."""
    options = []
    for t in set(probs):
        flagged = [y for p, y in zip(probs, labels) if p >= t]
        if sum(flagged) and sum(flagged) / len(flagged) >= floor:
            options.append((sum(flagged), t))
    return max(options)[1] if options else None


def full_loss(matrix, labels, weights, intercept, penalty):
    total = penalty / 2 * sum(w * w for w in weights)
    for x, y in zip(matrix, labels):
        z = sum(w * v for w, v in zip(weights, x)) + intercept
        total += math.log1p(math.exp(-z if y else z))
    return total


class CellTests(unittest.TestCase):
    def test_numbers(self):
        for cell, want in [("12", 12), (" 1,234.5 ", 1234.5), ("$1,200.50", 1200.5), ("-$5", -5), ("+3", 3),
                           (".5", 0.5), ("5.", 5), ("1E3", 1000), (7, 7), (2.5, 2.5), ("0", 0),
                           ("1234567", 1234567)]:
            self.assertEqual(parse_number(cell), want, cell)
        self.assertAlmostEqual(parse_number("90%"), 0.9)

    def test_missing(self):
        for cell in [None, float("nan"), "  ", " Unknown ", *MISSING_WORDS]:
            self.assertIsNone(parse_number(cell), cell)
            self.assertIsNone(parse_label(cell), cell)

    def test_bad_numbers(self):
        for cell in ["abc", "12,34", "1,2345", ".", "$", "%", "1 2", "--1", "$5%", "inf", float("inf"),
                     "1e999", "\u0663", "\u0663,000", "\u00b2", "1_000", True]:
            with self.assertRaises(ValueError, msg=repr(cell)):
                parse_number(cell)

    def test_labels(self):
        for cell in [1, 1.0, True, "YES", " y ", "True", "t"]:
            self.assertEqual(parse_label(cell), 1)
        for cell in [0, 0.0, False, "no", "N", "false", "F"]:
            self.assertEqual(parse_label(cell), 0)
        for cell in ["2", -1, "maybe", "0.5"]:
            with self.assertRaises(ValueError):
                parse_label(cell)


class CleanTests(unittest.TestCase):
    def test_example(self):
        before = copy.deepcopy(EXAMPLE)
        self.assertEqual(clean_rows(EXAMPLE, "risky"), [
            {"id": "a1", "amount": "$1,200.50", "country": "us", "risky": 1},
            {"id": "a2", "amount": None, "country": "us", "risky": 0},
            {"id": "a3", "amount": "75", "country": None, "risky": 0},
            {"id": "a5", "amount": "90%", "country": "de", "risky": 1},
        ])
        self.assertEqual(EXAMPLE, before)

    def test_ragged_conflict_and_idempotence(self):
        rows = [{"a": "New  York", "y": 1}, {"y": 0, "b": 5}, {"b": "5", "y": "no", "a": ""},
                {"a": "new york", "y": 0}]
        clean = clean_rows(rows, "y")
        self.assertEqual(clean, [{"a": "new york", "y": 1, "b": None}, {"a": None, "y": 0, "b": "5"},
                                 {"a": "new york", "y": 0, "b": None}])
        self.assertEqual(clean_rows(clean, "y"), clean)

    def test_errors(self):
        self.assertEqual(clean_rows([], "y"), [])
        with self.assertRaises(ValueError):
            clean_rows([{"a": 1}], "y")
        with self.assertRaises(ValueError):
            clean_rows([{"y": "perhaps"}], "y")


class SplitTests(unittest.TestCase):
    def test_sizes_order_and_seed(self):
        rows = [{"i": str(i), "y": int(i % 5 == 0)} for i in range(50)]
        train, test = split_rows(rows, "y", 0.25, seed=3)
        # 10 positives give 2.5, which rounds up to 3. 40 negatives give 10.
        self.assertEqual((sum(r["y"] for r in test), len(test)), (3, 13))
        self.assertEqual(sorted(train + test, key=lambda r: int(r["i"])), rows)
        for part in (train, test):
            self.assertEqual(part, sorted(part, key=lambda r: int(r["i"])))
        self.assertEqual(split_rows(rows, "y", 0.25, seed=3), (train, test))
        self.assertNotEqual(split_rows(rows, "y", 0.25, seed=4), (train, test))

    def test_small_classes(self):
        rows = [{"i": "a", "y": 0}, {"i": "b", "y": 0}, {"i": "c", "y": 1}, {"i": "d", "y": 1}]
        for fraction in (0.01, 0.99):
            train, test = split_rows(rows, "y", fraction)
            self.assertEqual([sorted(r["y"] for r in part) for part in (train, test)], [[0, 1], [0, 1]])
        for bad in (rows[:3], rows[:2], []):
            with self.assertRaises(ValueError):
                split_rows(bad, "y")
        for fraction in (0, 1, -0.5):
            with self.assertRaises(ValueError):
                split_rows(rows, "y", fraction)

    def test_labels_are_checked(self):
        with self.assertRaises(ValueError):
            split_rows([{"y": -1}, {"y": -1}, {"y": 1}, {"y": 1}], "y")

    def test_time_split(self):
        rows = [{"d": d} for d in ["2026-01-04", "2026-01-01", "2026-01-03", "2026-01-03", "2026-01-02"]]
        # The nominal test size is 2, but both rows of 3 January must stay together.
        train, test = time_split(rows, "d", 0.4)
        self.assertEqual(train, [rows[1], rows[4]])
        self.assertEqual(test, [rows[0], rows[2], rows[3]])
        self.assertEqual(time_split(rows, "d", 0.2)[1], [rows[0]])
        for bad in ([{"d": "2026-01-01"}] * 4, rows + [{"d": None}], rows + [{"d": "03/01/2026"}],
                    rows[:1], []):
            with self.assertRaises(ValueError):
                time_split(bad, "d")


class ScreenTests(unittest.TestCase):
    def test_reasons(self):
        rows = [{"id": f"u{i}", "same": "x", "empty": None, "rare": "7" if i < 3 else None,
                 "edge": str(i) if i < 4 else None, "flag": "x" if i < 5 else None,
                 "n": str(i), "half": f"h{i % 5}", "y": i % 2} for i in range(10)]
        self.assertEqual(screen_columns(rows, "y"), {
            "id": "identifier", "same": "constant", "empty": "constant", "rare": "mostly missing"})
        self.assertEqual(screen_columns([], "y"), {})


class FeatureTests(unittest.TestCase):
    def test_numeric_uses_training_values(self):
        train = [{"x": v} for v in ["1", "2", "3", "4", None]]
        builder = FeatureBuilder(["x"]).fit(train)
        self.assertEqual(builder.feature_names, ["x", "x:missing"])
        got = builder.transform([{"x": "2.5"}, {}, {"x": "3.5"}])
        # The fill is 2.5, the mean is 2.5 and the standard deviation is 1.
        for line, want in zip(got, [[0, 0], [0, 1], [1, 0]]):
            for a, b in zip(line, want):
                self.assertAlmostEqual(a, b)

    def test_far_values_are_capped(self):
        train = [{"x": str(v)} for v in [0, 1, 2, 3, 4, 1000]]
        # The quartiles are 1.25 and 3.75, so the upper limit is 3.75 + 3 * 2.5 = 11.25.
        builder = FeatureBuilder(["x"]).fit(train)
        cap, large, below = [v[0] for v in builder.transform([{"x": "11.25"}, {"x": "9e9"}, {"x": "11"}])]
        self.assertEqual(cap, large)
        self.assertLess(below, cap)

    def test_no_spread_keeps_the_column(self):
        builder = FeatureBuilder(["x"]).fit([{"x": "0"}] * 9 + [{"x": "1"}])
        self.assertEqual(builder.feature_names, ["x"])

    def test_categories(self):
        train = [{"c": c} for c in ["b"] * 5 + ["a"] * 6 + ["r"] * 4 + [None]]
        builder = FeatureBuilder(["c"]).fit(train)
        self.assertEqual(builder.feature_names, ["c=a", "c=b", "c:other", "c:missing"])
        self.assertEqual(builder.sources, ["c"] * 4)
        self.assertEqual(builder.transform([{"c": " A"}, {"c": "b"}, {"c": "r"}, {"c": "new"}, {"c": "?"}]),
                         [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 1, 0], [0, 0, 0, 1]])

    def test_numeric_share_is_ninety_percent(self):
        nine = [{"x": str(i)} for i in range(9)] + [{"x": "oops"}]
        self.assertEqual(FeatureBuilder(["x"]).fit(nine).feature_names, ["x", "x:missing"])
        eight = [{"x": str(i)} for i in range(8)] + [{"x": "oops"}] * 2
        self.assertNotIn("x", FeatureBuilder(["x"]).fit(eight).feature_names)
        with self.assertRaises(ValueError):
            FeatureBuilder(["x"]).fit([])


class ScoreTests(unittest.TestCase):
    def test_example(self):
        report = score_report([1, 0, 1, 0, 0], [0.9, 0.6, 0.5, 0.4, 0.1])
        for key, want in {"accuracy": 0.8, "precision": 2 / 3, "recall": 1, "f1": 0.8, "auc": 5 / 6}.items():
            self.assertAlmostEqual(report[key], want)

    def test_nothing_flagged(self):
        report = score_report([0, 0, 0, 1], [0.25] * 4)
        self.assertEqual(report, {"accuracy": 0.75, "precision": 0, "recall": 0, "f1": 0, "auc": 0.5})

    def test_bad_input(self):
        for labels, scores in [([1, 1], [1, 2]), ([], []), ([0, 1], [1]), ([-1, 1], [0, 1]),
                               ([0, 1], [0, math.nan])]:
            with self.assertRaises(ValueError):
                rank_auc(labels, scores)

    def test_random_against_brute_force(self):
        rng = random.Random(19)
        for _ in range(500):
            n = rng.randrange(2, 14)
            labels = [0, 1] + [rng.randrange(2) for _ in range(n - 2)]
            rng.shuffle(labels)
            scores = [rng.randrange(6) / 5 for _ in range(n)]
            self.assertAlmostEqual(rank_auc(labels, scores), slow_auc(labels, scores))
            floor = rng.choice([0.25, 0.5, 0.75, 1.0])
            self.assertEqual(choose_threshold(labels, scores, floor), slow_threshold(labels, scores, floor))

    def test_threshold_example(self):
        labels, probs = [1, 1, 0, 1, 0], [0.9, 0.8, 0.7, 0.6, 0.2]
        self.assertEqual(choose_threshold(labels, probs, 0.75), 0.6)
        self.assertEqual(choose_threshold(labels, probs, 0.8), 0.8)
        self.assertIsNone(choose_threshold([0, 1], [0.9, 0.1], 0.6))
        for bad in (0, 1.5):
            with self.assertRaises(ValueError):
                choose_threshold(labels, probs, bad)
        with self.assertRaises(ValueError):
            choose_threshold([1, 1], [0.5, 0.5], 0.5)

    def test_smallest_good_enough(self):
        scores = {1: 0.5, 2: 0.75, 5: 1.0, 8: 0.875}
        self.assertEqual(smallest_good_enough(scores, 0), 5)
        self.assertEqual(smallest_good_enough(scores, 0.25), 2)
        self.assertEqual(smallest_good_enough(scores, 0.5), 1)
        for bad in (({}, 0), (scores, -1)):
            with self.assertRaises(ValueError):
                smallest_good_enough(*bad)


class WeightTests(unittest.TestCase):
    def test_no_small_change_lowers_the_loss(self):
        rng = random.Random(7)
        for _ in range(25):
            d, n = rng.randrange(1, 4), rng.randrange(5, 30)
            matrix = [[rng.gauss(0, 2) for _ in range(d)] for _ in range(n)]
            labels = [0, 1] + [rng.randrange(2) for _ in range(n - 2)]
            penalty = rng.choice([0.1, 1.0, 10.0])
            weights, intercept = fit_weights(matrix, labels, penalty)
            best = full_loss(matrix, labels, weights, intercept, penalty)
            for j in range(d + 1):
                for move in (-1e-3, 1e-3):
                    other = [*weights, intercept]
                    other[j] += move
                    self.assertGreater(full_loss(matrix, labels, other[:-1], other[-1], penalty), best)

    def test_separable_repeated_and_flat_columns(self):
        weights, intercept = fit_weights([[-2, -2], [-1, -1], [1, 1], [2, 2]], [0, 0, 1, 1])
        self.assertAlmostEqual(weights[0], weights[1])
        self.assertGreater(weights[0], 0)
        self.assertAlmostEqual(intercept, 0)
        weights, intercept = fit_weights([[0.0]] * 4, [1, 0, 0, 0])
        self.assertAlmostEqual(weights[0], 0)
        self.assertAlmostEqual(intercept, math.log(1 / 3))

    def test_large_values(self):
        weights, _ = fit_weights([[-3000.0], [3000.0], [2000.0], [-2500.0]], [0, 1, 0, 1], 0.01)
        self.assertTrue(math.isfinite(weights[0]))

    def test_errors(self):
        for args in [([[1.0], [2.0]], [0, 0]), ([[1.0], [2.0]], [0, 1], 0), ([[1.0]], [0, 1]),
                     ([[1.0], [2.0, 3.0]], [0, 1]), ([[1.0], [math.nan]], [0, 1]), ([[1.0], [2.0]], [-1, 1])]:
            with self.assertRaises(ValueError):
                fit_weights(*args)


class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = make_messy_rows(600, 0)
        cls.result = run_experiment(cls.rows, "risky", exclude=["chargeback"])

    def test_beats_the_baseline(self):
        scores, baseline = self.result["scores"], self.result["baseline"]
        self.assertEqual(baseline["auc"], 0.5)
        self.assertGreater(scores["auc"], 0.75)
        self.assertLess(scores["auc"], 0.99)
        self.assertGreater(scores["accuracy"], baseline["accuracy"])

    def test_held_out_rows_stay_out_of_training(self):
        train, test = split_rows(clean_rows(self.rows, "risky"), "risky")
        alone = MessyClassifier("risky", ["chargeback"]).fit(train)
        self.assertEqual(alone.predict_proba(test), self.result["model"].predict_proba(test))

    def test_choices(self):
        model = self.result["model"]
        self.assertEqual(model.dropped, {"chargeback": "excluded", "customer_id": "identifier",
                                         "currency": "constant", "referral": "mostly missing"})
        self.assertEqual(set(model.features[:2]), {"failed_logins", "account_age"})
        self.assertLessEqual(len(model.features), 5)
        best = max(model.cv_scores.values())
        self.assertEqual(len(model.features), min(k for k, s in model.cv_scores.items() if s >= best - 0.01))

    def test_raw_rows_and_repeatability(self):
        model = self.result["model"]
        again = run_experiment(self.rows, "risky", exclude=["chargeback"])
        self.assertEqual(again["scores"], self.result["scores"])
        odd = [{}, {"failed_logins": "8", "country": "zz"}, {"failed_logins": "0", "account_age": "bad cell"}]
        probs = model.predict_proba(odd)
        self.assertEqual(len(probs), 3)
        self.assertTrue(all(0 <= p <= 1 for p in probs))
        self.assertGreater(probs[1], probs[2])
        self.assertEqual(model.predict_proba([]), [])
        one_by_one = [model.predict_proba([row])[0] for row in self.rows[:20]]
        self.assertEqual(one_by_one, model.predict_proba(self.rows[:20]))

    def test_leak_is_flagged(self):
        clean = clean_rows(self.rows, "risky")
        self.assertEqual(leakage_suspects(clean, "risky"), ["chargeback"])
        leaked = run_experiment(self.rows, "risky")
        self.assertEqual(leaked["scores"]["auc"], 1)

    def test_pure_noise_scores_near_chance(self):
        # Choosing features outside the folds would make the cross-validated score look good here.
        rng = random.Random(5)
        best = []
        for _ in range(4):
            rows = [{**{f"n{j}": f"{rng.gauss(0, 1):.4f}" for j in range(40)}, "y": i % 2}
                    for i in range(60)]
            best.append(max(MessyClassifier("y").fit(rows).cv_scores.values()))
        self.assertLess(sum(best) / 4, 0.72)

    def test_errors(self):
        rows = [{"a": str(i), "y": i % 2} for i in range(12)]
        for exclude in (["typo"], ["y"], ["a"]):  # the last one leaves no column
            with self.assertRaises(ValueError):
                MessyClassifier("y", exclude).fit(rows)
        for bad in ([], [{"a": "1", "y": 1}] * 5, rows[:3]):
            with self.assertRaises(ValueError):
                MessyClassifier("y").fit(bad)


class AdversarialTests(unittest.TestCase):
    def test_shares_that_round_badly(self):
        # In floating point, 0.28 * 25 is above 7 and 0.29 * 100 is below 29.
        self.assertEqual(choose_threshold([1] * 7 + [0] * 18, [0.9] * 25, 0.28), 0.9)
        rows = [{"a": None if i < 29 else str(i), "y": 0} for i in range(100)]
        self.assertEqual(screen_columns(rows, "y", 0.29), {})
        self.assertEqual(screen_columns(rows, "y", 0.28), {"a": "mostly missing"})
        self.assertEqual(smallest_good_enough({1: 0.3, 2: 0.4}, 0.1), 1)
        self.assertEqual(smallest_good_enough({1: 0.299, 2: 0.4}, 0.1), 2)

    def test_precision_floor_for_every_small_count(self):
        for flagged in range(1, 101):
            for hits in range(1, flagged + 1):
                labels = [1] * hits + [0] * (flagged - hits) + [0]
                probs = [0.9] * flagged + [0.1]
                self.assertEqual(choose_threshold(labels, probs, hits / flagged), 0.9)

    def test_missing_label_is_a_value_error(self):
        rows = [{"x": "1"}, {"x": "2"}, {"x": "3"}, {"x": "4"}]
        for call in (split_rows, leakage_suspects):
            with self.assertRaises(ValueError):
                call(rows, "y")
        with self.assertRaises(ValueError):
            leakage_suspects([{"x": "a", "y": 1}] * 3, "y")
        with self.assertRaises(ValueError):
            choose_threshold([0, 1], [0.5, math.nan], 0.5)

    def test_enormous_cell_does_not_overflow(self):
        train = [{"x": "0"}] * 18 + [{"x": "1"}, {"x": "1e200"}]
        builder = FeatureBuilder(["x"]).fit(train)
        self.assertEqual(builder.feature_names, ["x", "x:missing"])
        self.assertEqual(builder.transform([{"x": "-1e300"}]), builder.transform([{}]))

    def test_minimum_across_scales_and_penalties(self):
        rng = random.Random(1)
        for _ in range(400):
            scale, penalty = 10 ** rng.uniform(-3, 3), 10 ** rng.uniform(-3, 3)
            matrix = [[rng.gauss(0, 1) * scale for _ in range(2)] for _ in range(rng.randint(2, 12))]
            labels = [0, 1] + [int(x[0] > 0) for x in matrix[2:]]
            weights, intercept = fit_weights(matrix, labels, penalty)
            slope = [penalty * w for w in weights] + [0.0]
            for x, y in zip(matrix, labels):
                z = sum(w * v for w, v in zip(weights, x)) + intercept
                p = 1 / (1 + math.exp(-z)) if z > -700 else 0.0
                for j, v in enumerate([*x, 1.0]):
                    slope[j] += (p - y) * v
            self.assertLess(max(map(abs, slope)), 1e-5 * max(1, scale))


if __name__ == "__main__":
    unittest.main()
