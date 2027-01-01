import math
import random
import statistics
import unittest
from fractions import Fraction

from solution import (
    Confusion, DuplicateReport, Schema, average_precision, best_split, brier_score,
    calibration_error, choose_threshold, column_importance, confusion_at, duplicate_keys,
    fit_isotonic, fit_platt, fit_preprocessor, load_table, metric_interval,
    outlier_fences, profile_table, quantile, reliability_table, remove_duplicates, roc_auc,
    run_pipeline, split_by_group, split_by_time, split_rows, summarize, train_forest,
)

PAYMENTS = Schema("payment_id", ("amount", "account_age_days"), ("country", "card_type"),
                  "fraud", ("merchant_id", "created"))

SMALL = """payment_id,merchant_id,created,amount,account_age_days,country,card_type,fraud
p1,m1,2026-01-01,10,400,US,credit,0
p2,m1,2026-01-02,12,,US,debit,0
p2,m1,2026-01-02,12,,US,debit,0
p3,m2,2026-01-03,11,30,IE,credit,0
p4,m2,2026-01-04,900,2,US,,1
p5,m3,2026-01-05,13,365,IN,debit,0
p6,m3,2026-01-06,14,90,IE,credit,0
"""

LABELS = [0, 0, 1, 1, 0, 1]
SCORES = [0.1, 0.4, 0.35, 0.8, 0.4, 0.4]

TINY = Schema("id", ("x",), ("c",), "y")


def tiny(line):
    return load_table("id,x,c,y\n" + line + "\n", TINY)


def small_rows():
    return remove_duplicates(load_table(SMALL, PAYMENTS), "payment_id")[0]


def make_payments(count, seed):
    """A synthetic payment table with about 6% fraud, gaps, extremes and repeated lines."""
    rng = random.Random(seed)
    lines = ["payment_id,merchant_id,created,amount,account_age_days,country,card_type,fraud"]
    for i in range(count):
        amount = rng.lognormvariate(3.5, 1.0)
        age = rng.randrange(1, 1500)
        country = rng.choice(["US", "US", "US", "IE", "IN", "BR"])
        card = rng.choice(["credit", "debit", "prepaid"])
        logit = -5.2 + 2.2 * (amount > 80) + 2.4 * (age < 200) + 1.8 * (card == "prepaid")
        fraud = int(rng.random() < 1 / (1 + math.exp(-logit)))
        shown_age = "" if rng.random() < 0.08 else str(age)
        shown_country = "" if rng.random() < 0.05 else country
        line = (f"p{i},m{rng.randrange(40)},2026-{1 + i * 12 // count:02d}-01,"
                f"{amount:.2f},{shown_age},{shown_country},{card},{fraud}")
        lines += [line] * (2 if rng.random() < 0.02 else 1)
    return "\n".join(lines) + "\n"


class LoadTests(unittest.TestCase):
    def test_example(self):
        rows = load_table(SMALL, PAYMENTS)
        self.assertEqual(len(rows), 7)
        self.assertEqual(rows[4], {
            "payment_id": "p4", "merchant_id": "m2", "created": "2026-01-04", "amount": 900.0,
            "account_age_days": 2.0, "country": "US", "card_type": None, "fraud": 1})
        self.assertIsNone(rows[1]["account_age_days"])

    def test_missing_tokens(self):
        for token in ("", "  ", "NaN", "null", "N/A"):
            self.assertIsNone(tiny(f"a,{token},{token},0")[0]["x"])
            self.assertIsNone(tiny(f"a,{token},{token},0")[0]["c"])
        self.assertEqual(tiny("a,1,NA,0")[0]["c"], "NA")  # the country code of Namibia
        rows = load_table("id,x,c,y\na,-1,?,0\n", TINY, missing_tokens=("?",))
        self.assertEqual(rows, [{"id": "a", "x": -1.0, "c": None, "y": 0}])

    def test_numbers(self):
        for text, value in (("1", 1), ("-2.5", -2.5), (".5", 0.5), ("3.", 3), ("+1e3", 1000)):
            self.assertEqual(tiny(f"a,{text},r,0")[0]["x"], value)
        for bad in ("1_000", "\u0661\u0662", "inf", "1e999", "$5", '"1,200"', "abc", ".", "-"):
            with self.subTest(bad), self.assertRaises(ValueError):
                tiny(f"a,{bad},r,0")

    def test_bad_lines(self):
        for bad in ("a,1,r", "a,1,r,0,9", ",1,r,0", "a,1,r,2", "a,1,r,-1", "a,1,r,", "a,1,r,yes"):
            with self.subTest(bad), self.assertRaises(ValueError):
                tiny(bad)
        with self.assertRaisesRegex(ValueError, "line 3"):
            tiny("a,1,r,0\nb,1,r,7")

    def test_header(self):
        for text in ("", "id,x,c\n", "id,x,x,c,y\n"):
            with self.subTest(text), self.assertRaises(ValueError):
                load_table(text, TINY)
        with self.assertRaises(ValueError):
            load_table("id,x,c,y\n", Schema("id", ("x",), ("x",), "y"))
        self.assertEqual(load_table("id,x,c,y\n", TINY), [])

    def test_line_of_spaces_is_blank(self):
        self.assertEqual(len(load_table("id,x,c,y\na,1,r,0\n   \nb,2,r,1\n \n", TINY)), 2)
        with self.assertRaises(ValueError):
            tiny(",,,")  # empty cells are a row with a blank key

    def test_mark_quotes_blank_lines_and_extra_columns(self):
        rows = load_table('\ufeffid, x ,c,spare,y\r\n\r\na, 1 ," b, c ",z,1\r\n', TINY)
        self.assertEqual(rows, [{"id": "a", "x": 1.0, "c": "b, c", "y": 1}])


class DuplicateTests(unittest.TestCase):
    A, A2, B = {"k": "a", "v": 1}, {"k": "a", "v": 2}, {"k": "b", "v": 1}

    def test_example(self):
        rows, report = remove_duplicates(load_table(SMALL, PAYMENTS), "payment_id")
        self.assertEqual([r["payment_id"] for r in rows], ["p1", "p2", "p3", "p4", "p5", "p6"])
        self.assertEqual(report, DuplicateReport(1, ()))

    def test_conflicts(self):
        rows = [self.A, self.B, self.A2, self.A, self.B]
        with self.assertRaises(ValueError):
            remove_duplicates(rows, "k")
        report = DuplicateReport(2, ("a",))
        self.assertEqual(remove_duplicates(rows, "k", "drop"), ([self.B], report))
        self.assertEqual(remove_duplicates(rows, "k", "first"), ([self.A, self.B], report))

    def test_count_keys(self):
        self.assertEqual(duplicate_keys(load_table(SMALL, PAYMENTS), "payment_id"), {("p2",): 2})
        rows = small_rows()
        self.assertEqual(duplicate_keys(rows, "payment_id"), {})
        self.assertEqual(duplicate_keys(rows, ["merchant_id", "country"]), {("m1", "US"): 2})
        self.assertEqual(duplicate_keys(rows, ("merchant_id", "created")), {})

    def test_count_keys_order_and_missing_parts(self):
        rows = [{"a": a, "b": b} for a, b in
                [("y", 1), ("x", None), ("y", 1), ("x", None), ("x", 1), (None, None), ("y", 1)]]
        self.assertEqual(list(duplicate_keys(rows, ["a", "b"]).items()),
                         [(("y", 1), 3), (("x", None), 2)])
        # Each column repeats alone, and the pair shows which rows really repeat.
        self.assertEqual(duplicate_keys(rows, ["a"]), {("y",): 3, ("x",): 3})
        for bad in ([], ["a", "a"]):
            with self.assertRaises(ValueError):
                duplicate_keys(rows, bad)

    def test_key_parts_do_not_run_together(self):
        rows = [{"a": "x1", "b": "1"}, {"a": "x", "b": "11"}, {"a": "x", "b": None}, {"a": "x", "b": "None"}]
        self.assertEqual(duplicate_keys(rows, ["a", "b"]), {})
        self.assertEqual(remove_duplicates(rows, ["a", "b"]), (rows, DuplicateReport(0, ())))

    def test_pair_key(self):
        rows = [{"k": "a", "t": "1", "v": 1}, {"k": "a", "t": "2", "v": 2}, {"k": "a", "t": "1", "v": 1},
                {"k": "b", "t": None, "v": 3}, {"k": "b", "t": None, "v": 4}, {"k": "b", "t": "1", "v": 5},
                {"k": "b", "t": "1", "v": 6}]
        with self.assertRaises(ValueError):
            remove_duplicates(rows, ("k", "t"))
        report = DuplicateReport(1, (("b", "1"), ("b", None)))
        self.assertEqual(remove_duplicates(rows, ("k", "t"), "drop"), (rows[:2], report))
        self.assertEqual(remove_duplicates(rows, ("k", "t"), "first"),
                         ([rows[0], rows[1], rows[3], rows[5]], report))
        # A single key in a list gives the same rows, and its conflicts come back as tuples.
        self.assertEqual(remove_duplicates(rows[:3], ["k"], "first"), (rows[:1], DuplicateReport(1, (("a",),))))

    def test_edges(self):
        self.assertEqual(remove_duplicates([], "k"), ([], DuplicateReport(0, ())))
        with self.assertRaises(ValueError):
            remove_duplicates([], "k", "last")


class ProfileTests(unittest.TestCase):
    def test_example(self):
        profile = profile_table(small_rows(), PAYMENTS)
        self.assertEqual(profile.row_count, 6)
        self.assertAlmostEqual(profile.positive_rate, 1 / 6)
        self.assertEqual(tuple(profile.numeric["amount"]), (0, 10, 11.25, 12.5, 13.75, 900, 1))
        self.assertEqual(tuple(profile.numeric["account_age_days"]), (1, 2, 30, 90, 365, 400, 0))
        self.assertEqual(profile.categorical["country"], {"US": 3, "IE": 2, "IN": 1})
        self.assertEqual(profile.categorical["card_type"], {"credit": 3, "debit": 2, None: 1})

    def test_edges(self):
        with self.assertRaises(ValueError):
            profile_table([], PAYMENTS)
        summary = profile_table(tiny("a,,r,0"), TINY).numeric["x"]
        self.assertEqual(tuple(summary), (1, None, None, None, None, None, 0))

    def test_quantile_against_statistics(self):
        rng = random.Random(1)
        for _ in range(200):
            values = [rng.uniform(-9, 9) for _ in range(rng.randrange(2, 30))]
            expected = statistics.quantiles(values, n=4, method="inclusive")
            for fraction, value in zip((0.25, 0.5, 0.75), expected):
                self.assertAlmostEqual(quantile(values, fraction), value)
        self.assertEqual(quantile([7], 0.9), 7)
        self.assertEqual((quantile([3, 1, 2], 0), quantile([3, 1, 2], 1)), (1, 3))
        for values, fraction in (([], 0.5), ([1], -0.1), ([1], 1.1)):
            with self.assertRaises(ValueError):
                quantile(values, fraction)

    def test_fences(self):
        self.assertEqual(outlier_fences([10, 11, 12, 13, 14, 900]), (7.5, 17.5))
        self.assertEqual(outlier_fences([0, 0, 0, 0, 50]), (-math.inf, math.inf))
        # The quartiles are 1 and 3, so 6 is exactly on the upper fence and is inside.
        rows = [{"id": str(i), "x": float(v), "c": None, "y": 0}
                for i, v in enumerate([0, 1, 2, 3, 6])]
        self.assertEqual(outlier_fences([0, 1, 2, 3, 6])[1], 6)
        self.assertEqual(profile_table(rows, TINY).numeric["x"].outliers, 0)
        for factor in (-1, math.nan, math.inf):
            with self.assertRaises(ValueError):
                outlier_fences([1, 2], factor)


class SplitTests(unittest.TestCase):
    def test_class_split(self):
        rows = [{"k": i, "y": int(i % 10 == 0)} for i in range(100)]
        train, test = split_rows(rows, "y", 0.25, seed=3)
        self.assertEqual(sum(r["y"] for r in test), 3)  # 2.5 rounds up
        self.assertEqual(len(test), 26)                 # 22.5 rounds up to 23
        self.assertEqual(sorted(r["k"] for r in train + test), list(range(100)))
        for part in (train, test):
            self.assertEqual([r["k"] for r in part], sorted(r["k"] for r in part))
        self.assertEqual((train, test), split_rows(rows, "y", 0.25, seed=3))
        self.assertNotEqual(test, split_rows(rows, "y", 0.25, seed=4)[1])

    def test_exact_half_rounds_up_for_any_decimal(self):
        rows = [{"y": y} for y in [0] * 50 + [1] * 50]
        # 50 * 0.29 is 14.5, but floating point gives 14.499999999999998.
        self.assertEqual(len(split_rows(rows, "y", 0.29, 0)[1]), 30)

    def test_group_split_stops_exactly_at_the_target(self):
        # 0.07 * 100 is 7.000000000000001 in floating point, and one group of 7 is enough.
        rows = [{"g": g} for g in "a" * 7 + "b" * 7 + "c" * 86]
        for seed in range(20):
            self.assertIn(len(split_by_group(rows, "g", 0.07, seed)[1]), (7, 86))

    def test_each_side_keeps_each_class(self):
        rows = [{"y": y} for y in (0, 0, 1, 1)]
        for fraction in (0.01, 0.99):
            for part in split_rows(rows, "y", fraction, 0):
                self.assertEqual([r["y"] for r in part], [0, 1])
        with self.assertRaises(ValueError):
            split_rows(rows[:3], "y", 0.5, 0)

    def test_time_split(self):
        rows = [{"k": k, "t": t} for k, t in enumerate("dabcce")]
        train, test = split_by_time(rows, "t", 0.5)  # the latest three rows start at c
        self.assertEqual([r["k"] for r in train], [1, 2])
        self.assertEqual([r["k"] for r in test], [0, 3, 4, 5])
        for bad in ([], rows[:1], [{"t": "a"}, {"t": "a"}], [{"t": "a"}, {"t": None}]):
            with self.assertRaises(ValueError):
                split_by_time(bad, "t", 0.5)

    def test_group_split(self):
        rng = random.Random(5)
        for seed in range(50):
            rows = [{"g": rng.choice("abcdefgh")} for _ in range(60)]
            train, test = split_by_group(rows, "g", 0.3, seed)
            self.assertFalse({r["g"] for r in train} & {r["g"] for r in test})
            self.assertEqual(len(train) + len(test), 60)
            self.assertGreaterEqual(len(test), 18)
            largest = max(sum(r["g"] == g for r in test) for g in {r["g"] for r in test})
            self.assertLess(len(test) - largest, 18)  # no group is added after the target
        two = [{"g": "a"}, {"g": "b"}]
        self.assertEqual([len(p) for p in split_by_group(two, "g", 0.9, 0)], [1, 1])
        self.assertEqual(len(split_by_group([{"g": g} for g in "abcd"], "g", 0.5, 0)[1]), 2)
        for bad in ([], [{"g": "a"}] * 3, [{"g": "a"}, {"g": None}]):
            with self.assertRaises(ValueError):
                split_by_group(bad, "g", 0.5, 0)

    def test_fraction_range(self):
        rows = [{"y": y, "t": t, "g": t} for y in (0, 1) for t in "abc"]
        for fraction in (0, 1, -0.2, 1.5, math.nan):
            for call in (lambda: split_rows(rows, "y", fraction, 0),
                         lambda: split_by_time(rows, "t", fraction),
                         lambda: split_by_group(rows, "g", fraction, 0)):
                with self.assertRaises(ValueError):
                    call()


class PreprocessorTests(unittest.TestCase):
    def test_example(self):
        rows = small_rows()
        fitted = fit_preprocessor(rows, PAYMENTS)
        self.assertEqual(fitted.feature_names(), [
            "amount", "amount:missing", "account_age_days", "account_age_days:missing",
            "country=IE", "country=IN", "country=US", "country:missing",
            "card_type=credit", "card_type=debit", "card_type:missing"])
        matrix = fitted.transform(rows)
        self.assertEqual(matrix[1], [12, 0, 90, 1, 0, 0, 1, 0, 0, 1, 0])
        self.assertEqual(matrix[3], [17.5, 0, 2, 0, 0, 0, 1, 0, 0, 0, 1])

    def test_new_rows_use_the_fitted_values(self):
        fitted = fit_preprocessor(small_rows(), PAYMENTS)
        new = {"amount": None, "account_age_days": -5000.0, "country": "BR", "card_type": "debit"}
        other = {**new, "amount": 1e9}
        first = [12.5, 1, -472.5, 0, 0, 0, 0, 0, 0, 1, 0]
        self.assertEqual(fitted.transform([new]), [first])
        self.assertEqual(fitted.transform([new, other])[0], first)
        self.assertEqual(fitted.transform([other])[0][0], 17.5)
        self.assertEqual(fitted.transform([]), [])

    def test_no_clipping(self):
        rows = small_rows()
        self.assertEqual(fit_preprocessor(rows, PAYMENTS, None).transform(rows)[3][0], 900)

    def test_mostly_constant_column_keeps_its_signal(self):
        rows = [{"id": str(i), "x": float(v), "c": None, "y": 0}
                for i, v in enumerate([0, 0, 0, 0, 0, 0, 7])]
        self.assertEqual(fit_preprocessor(rows, TINY).transform(rows)[-1], [7, 0, 1])

    def test_empty_column(self):
        with self.assertRaises(ValueError):
            fit_preprocessor(tiny("a,,r,0"), TINY)


def brute_split(features, labels, columns, min_leaf):
    """Try every halfway threshold and count both sides from the start each time."""
    def gini(side):
        share = Fraction(sum(side), len(side))
        return 2 * share * (1 - share)

    best = None
    for column in sorted(columns):
        values = sorted({line[column] for line in features})
        for low, high in zip(values, values[1:]):
            threshold = (low + high) / 2
            left = [y for line, y in zip(features, labels) if line[column] <= threshold]
            right = [y for line, y in zip(features, labels) if line[column] > threshold]
            if min(len(left), len(right)) < min_leaf:
                continue
            impurity = (len(left) * gini(left) + len(right) * gini(right)) / len(labels)
            if best is None or impurity < best[2]:
                best = (column, threshold, impurity)
    return best


class ModelTests(unittest.TestCase):
    def test_split_against_brute_force(self):
        rng = random.Random(11)
        for _ in range(600):
            count, width = rng.randrange(1, 13), rng.randrange(1, 4)
            features = [[float(rng.randrange(5)) for _ in range(width)] for _ in range(count)]
            labels = [rng.randrange(2) for _ in range(count)]
            columns = rng.sample(range(width), rng.randrange(1, width + 1))
            min_leaf = rng.randrange(1, 4)
            found = best_split(features, labels, columns, min_leaf)
            expected = brute_split(features, labels, columns, min_leaf)
            if expected is None:
                self.assertIsNone(found)
            else:
                self.assertEqual(found[:2], expected[:2])
                self.assertAlmostEqual(found.impurity, float(expected[2]))

    def test_split_examples_and_ties(self):
        self.assertEqual(best_split([[1.0], [2.0], [8.0], [9.0]], [0, 0, 1, 1], [0]), (0, 5.0, 0.0))
        same = [[0.0, 0.0], [1.0, 1.0]]
        self.assertEqual(best_split(same, [0, 1], [1, 0]).column, 0)
        self.assertEqual(best_split([[0.0], [1.0], [2.0]], [1, 0, 1], [0]).threshold, 0.5)
        self.assertIsNone(best_split([[1.0], [1.0]], [0, 1], [0]))

    def test_neighboring_floats_still_separate(self):
        low = 1.0
        high = math.nextafter(low, 2)
        for a, b in ((low, high), (high, math.nextafter(high, 2)), (-1.7e308, 1.7e308)):
            threshold = best_split([[a], [b]], [0, 1], [0]).threshold
            self.assertTrue(a <= threshold < b)

    def test_split_validation(self):
        good = [[0.0], [1.0]]
        for call in (lambda: best_split(good, [0, 1], [-1]), lambda: best_split(good, [0, 1], [1]),
                     lambda: best_split(good, [0, -1], [0]), lambda: best_split(good, [0, 2], [0]),
                     lambda: best_split(good, [0], [0]), lambda: best_split([], [], [0]),
                     lambda: best_split([[0.0], []], [0, 1], [0]),
                     lambda: best_split([[0.0], [math.nan]], [0, 1], [0]),
                     lambda: best_split(good, [0, 1], [0], 0)):
            with self.assertRaises(ValueError):
                call()

    def test_single_full_tree_fits_xor(self):
        features = [[0.0, 0.0], [0.0, 1.0], [1.0, 0.0], [1.0, 1.0]]
        model = train_forest(features, [0, 1, 1, 0], tree_count=1, max_depth=2, min_leaf=1,
                             columns_per_split=2, resample=False)
        self.assertEqual(model.predict(features), [0, 1, 1, 0])

    def test_depth_and_leaf_limits(self):
        features, labels = [[0.0], [1.0], [2.0], [3.0]], [0, 0, 0, 1]
        options = dict(tree_count=1, resample=False)
        self.assertEqual(train_forest(features, labels, max_depth=0, min_leaf=1, **options)
                         .predict(features), [0.25] * 4)
        self.assertEqual(train_forest(features, labels, max_depth=9, min_leaf=2, **options)
                         .predict(features), [0, 0, 0.5, 0.5])
        self.assertEqual(train_forest(features, labels, max_depth=1, min_leaf=1, **options)
                         .predict(features), [0, 0, 0, 1])

    def test_value_on_the_threshold_goes_left(self):
        model = train_forest([[0.0], [2.0]], [0, 1], tree_count=1, min_leaf=1, resample=False)
        self.assertEqual(model.predict([[1.0], [1.001]]), [0, 1])

    def test_constant_columns_do_not_stop_growth(self):
        features = [[5.0] * 8 + [float(i)] for i in range(10)]
        labels = [int(i >= 5) for i in range(10)]
        model = train_forest(features, labels, tree_count=1, min_leaf=1, columns_per_split=1,
                             resample=False)
        self.assertEqual(model.predict(features), labels)

    def test_deep_tree(self):
        count = 1200  # alternating labels force a chain deeper than the recursion limit
        features = [[float(i)] for i in range(count)]
        labels = [i % 2 for i in range(count)]
        model = train_forest(features, labels, tree_count=1, max_depth=count, min_leaf=1,
                             resample=False)
        self.assertEqual(model.predict(features), labels)

    def test_seed_and_one_class(self):
        rng = random.Random(2)
        features = [[rng.random(), rng.random()] for _ in range(80)]
        labels = [int(a + b > 1) for a, b in features]
        first = train_forest(features, labels, seed=1).predict(features)
        self.assertEqual(first, train_forest(features, labels, seed=1).predict(features))
        self.assertNotEqual(first, train_forest(features, labels, seed=2).predict(features))
        self.assertTrue(all(0 <= s <= 1 for s in first))
        self.assertEqual(train_forest(features, [0] * 80).predict(features), [0] * 80)

    def test_settings(self):
        for bad in (dict(tree_count=0), dict(max_depth=-1), dict(min_leaf=0),
                    dict(columns_per_split=0), dict(columns_per_split=2)):
            with self.subTest(bad), self.assertRaises(ValueError):
                train_forest([[0.0], [1.0]], [0, 1], **bad)
        with self.assertRaises(ValueError):
            train_forest([[0.0], [1.0]], [0, 1]).predict([[0.0, 1.0]])


class MetricTests(unittest.TestCase):
    def test_example(self):
        confusion = confusion_at(LABELS, SCORES, 0.4)
        self.assertEqual(confusion, Confusion(2, 2, 1, 1))
        metrics = summarize(confusion)
        for name, value in (("accuracy", 1 / 2), ("precision", 1 / 2), ("recall", 2 / 3),
                            ("f1", 4 / 7)):
            self.assertAlmostEqual(metrics[name], value)
        self.assertAlmostEqual(roc_auc(LABELS, SCORES), 2 / 3)
        self.assertAlmostEqual(average_precision(LABELS, SCORES), 0.7)
        self.assertEqual(choose_threshold(LABELS, SCORES, 1, 5), (0.35, 2))

    def test_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(500):
            count = rng.randrange(2, 12)
            labels = [0, 1] + [rng.randrange(2) for _ in range(count - 2)]
            scores = [rng.randrange(6) / 5 for _ in range(count)]
            pos = [s for y, s in zip(labels, scores) if y]
            neg = [s for y, s in zip(labels, scores) if not y]
            wins = sum((p > n) + (p == n) / 2 for p in pos for n in neg)
            self.assertAlmostEqual(roc_auc(labels, scores), wins / (len(pos) * len(neg)))
            area, recall = 0.0, 0.0
            for cut in sorted(set(scores), reverse=True):
                hits = sum(p >= cut for p in pos)
                flagged = sum(s >= cut for s in scores)
                area += (hits / len(pos) - recall) * hits / flagged
                recall = hits / len(pos)
            self.assertAlmostEqual(average_precision(labels, scores), area)
            fp_cost, fn_cost = rng.randrange(1, 4), rng.randrange(1, 9)
            costs = [(fp_cost * sum(n >= cut for n in neg) + fn_cost * sum(p < cut for p in pos),
                      -cut) for cut in [*set(scores), math.inf]]
            cost, minus_cut = min(costs)
            self.assertEqual(choose_threshold(labels, scores, fp_cost, fn_cost), (-minus_cut, cost))

    def test_tied_scores_do_not_depend_on_the_row_order(self):
        rng = random.Random(71)
        rows = [(1, 0.5), (0, 0.5), (0, 0.5), (1, 0.2), (0, 0.2), (1, 0.9), (0, 0.9)]
        results = set()
        for _ in range(50):
            rng.shuffle(rows)
            labels, scores = [y for y, _ in rows], [s for _, s in rows]
            results.add((roc_auc(labels, scores), average_precision(labels, scores),
                         choose_threshold(labels, scores, 1, 2), tuple(fit_isotonic(labels, scores)([0.2, 0.5, 0.9]))))
        self.assertEqual(len(results), 1)
        # The positives beat 3, 1 and 0 negatives, and they tie with 1, 2 and 1.
        self.assertAlmostEqual(results.pop()[0], (3.5 + 2 + 0.5) / 12)

    def test_flag_nothing_and_ties(self):
        self.assertEqual(choose_threshold([0, 0], [0.5, 0.9], 1, 1), (math.inf, 0))
        self.assertEqual(choose_threshold([1, 0], [0.5, 0.5], 2, 2), (math.inf, 2))
        self.assertEqual(summarize(confusion_at([0, 1], [0.1, 0.2], math.inf)),
                         {"accuracy": 0.5, "precision": 0.0, "recall": 0.0, "f1": 0.0})
        self.assertEqual(roc_auc([0, 1, 1], [0.5] * 3), 0.5)
        self.assertAlmostEqual(average_precision([0, 1, 1], [0.5] * 3), 2 / 3)

    def test_validation(self):
        for metric in (roc_auc, average_precision, lambda y, s: confusion_at(y, s, 0.5),
                       lambda y, s: choose_threshold(y, s, 1, 1)):
            for labels, scores in (([], []), ([0, 1], [0.5]), ([0, -1], [0, 1]), ([0, 2], [0, 1]),
                                   ([0, 1], [0.1, math.nan])):
                with self.assertRaises(ValueError):
                    metric(labels, scores)
        for metric in (roc_auc, average_precision):
            for label in (0, 1):
                with self.assertRaises(ValueError):
                    metric([label] * 2, [0.1, 0.2])
        for costs in ((0, 1), (1, -1), (math.inf, 1), (1, math.nan)):
            with self.assertRaises(ValueError):
                choose_threshold([0, 1], [0.1, 0.2], *costs)
        with self.assertRaises(ValueError):
            confusion_at([0, 1], [0.1, 0.2], math.nan)

    def test_interval(self):
        rng = random.Random(9)
        labels = [int(i < 30) for i in range(200)]
        scores = [rng.gauss(label, 1) for label in labels]
        low, high = metric_interval(labels, scores, roc_auc, seed=1)
        self.assertLess(low, roc_auc(labels, scores))
        self.assertGreater(high, roc_auc(labels, scores))
        inner = metric_interval(labels, scores, roc_auc, level=0.5, seed=1)
        self.assertTrue(low < inner[0] < inner[1] < high)
        self.assertEqual((low, high), metric_interval(labels, scores, roc_auc, seed=1))
        self.assertEqual(metric_interval([0, 1], [0.0, 1.0], roc_auc), (1, 1))
        for bad in (dict(level=0), dict(level=1), dict(repeats=0)):
            with self.assertRaises(ValueError):
                metric_interval(labels, scores, roc_auc, **bad)


def pooled(labels, scores):
    """The closed form of the best nondecreasing fit, at each distinct score."""
    marks = sorted(set(scores))
    groups = [[y for y, s in zip(labels, scores) if s == mark] for mark in marks]

    def mean(j, k):
        part = [y for group in groups[j:k + 1] for y in group]
        return Fraction(sum(part), len(part))

    return marks, [max(min(mean(j, k) for k in range(i, len(marks))) for j in range(i + 1))
                   for i in range(len(marks))]


class CalibrationTests(unittest.TestCase):
    def test_example(self):
        table = reliability_table(LABELS, SCORES, bin_count=2)
        self.assertEqual([tuple(b)[:3] for b in table], [(0, 0.5, 5), (0.5, 1, 1)])
        for got, expected in zip([v for b in table for v in b[3:]], [0.33, 0.4, 0.8, 1]):
            self.assertAlmostEqual(got, expected)
        self.assertAlmostEqual(calibration_error(LABELS, SCORES, 2), 0.55 / 6)
        self.assertAlmostEqual(brier_score(LABELS, SCORES), 1.1525 / 6)
        self.assertEqual(fit_isotonic(LABELS, SCORES)([0.05, 0.1, 0.35, 0.4, 0.6, 0.8]),
                         [0, 0, 0.5, 0.5, 0.5, 1])
        platt = [round(p, 2) for p in fit_platt(LABELS, SCORES)([0.1, 0.4, 0.8])]
        self.assertEqual(platt, [0.26, 0.5, 0.8])

    def test_bin_edges(self):
        for bins in (1, 3, 10, 100):
            for i in range(bins):
                (only,) = reliability_table([1], [i / bins], bins)
                self.assertEqual((only.low, only.high, only.count), (i / bins, (i + 1) / bins, 1))
            self.assertEqual(reliability_table([0], [1.0], bins)[0].high, 1)
        self.assertEqual(reliability_table([0, 1], [0.05, 0.95])[1].low, 0.9)  # empty bins are left out

    def test_perfect_and_poor_scores(self):
        labels = [0, 0, 0, 1]
        self.assertEqual(calibration_error(labels, [0.25] * 4), 0)
        self.assertEqual(calibration_error(labels, [0.75] * 4), 0.5)
        self.assertEqual(brier_score(labels, [0, 0, 0, 1]), 0)
        self.assertEqual(brier_score(labels, [1, 1, 1, 0]), 1)

    def test_isotonic_against_the_closed_form(self):
        rng = random.Random(13)
        for _ in range(300):
            count = rng.randrange(1, 11)
            labels = [rng.randrange(2) for _ in range(count)]
            scores = [rng.randrange(7) / 6 for _ in range(count)]
            marks, expected = pooled(labels, scores)
            self.assertEqual(fit_isotonic(labels, scores)(marks), [float(v) for v in expected])

    def test_platt_solves_its_equations(self):
        rng = random.Random(17)
        for _ in range(150):
            count = rng.randrange(2, 30)
            labels = [0, 1] + [rng.randrange(2) for _ in range(count - 2)]
            scores = [rng.randrange(6) / 5 for _ in range(count)]
            positives = sum(labels)
            targets = [(positives + 1) / (positives + 2) if y else 1 / (count - positives + 2)
                       for y in labels]
            fitted = fit_platt(labels, scores)(scores)
            # At the lowest log loss, both of these sums are zero.
            self.assertAlmostEqual(sum(p - t for p, t in zip(fitted, targets)), 0, places=5)
            self.assertAlmostEqual(
                sum((p - t) * s for p, t, s in zip(fitted, targets, scores)), 0, places=5)

    def test_platt_edges(self):
        # Equal scores carry no information, so every probability is the mean target.
        for got in fit_platt([0, 0, 1], [0.4] * 3)([0.4]):
            self.assertAlmostEqual(got, (0.25 + 0.25 + 2 / 3) / 3)
        low, high = fit_platt([0] * 20 + [1] * 20, [0.1] * 20 + [0.9] * 20)([0.1, 0.9])
        self.assertAlmostEqual(low, 1 / 22)  # perfect separation stays away from 0 and 1
        self.assertAlmostEqual(high, 21 / 22)
        self.assertEqual(fit_platt([0, 1], [0.1, 0.9])([]), [])

    def test_calibration_repairs_inflated_scores(self):
        rng = random.Random(21)
        truth = [rng.random() ** 2 for _ in range(4000)]
        labels = [int(rng.random() < p) for p in truth]
        shown = [p * 9 / (p * 9 + 1 - p) for p in truth]  # the odds are nine times too high
        fit, test = slice(0, 2000), slice(2000, 4000)
        before = calibration_error(labels[test], shown[test])
        self.assertGreater(before, 0.2)
        for method in (fit_platt, fit_isotonic):
            after = method(labels[fit], shown[fit])(shown[test])
            self.assertLess(calibration_error(labels[test], after), before / 3)
            self.assertLess(brier_score(labels[test], after), brier_score(labels[test], shown[test]))
            pairs = sorted(zip(shown[test], after))
            self.assertTrue(all(a[1] <= b[1] for a, b in zip(pairs, pairs[1:])))

    def test_validation(self):
        calls = (reliability_table, calibration_error, brier_score, fit_isotonic, fit_platt)
        for call in calls:
            for labels, scores in (([], []), ([0, 1], [0.5]), ([0, 2], [0, 1]), ([0, 1], [-0.1, 1]),
                                   ([0, 1], [0, 1.1]), ([0, 1], [0.1, math.nan])):
                with self.subTest(call=call.__name__, scores=scores), self.assertRaises(ValueError):
                    call(labels, scores)
        with self.assertRaises(ValueError):
            fit_platt([1, 1], [0.1, 0.2])
        with self.assertRaises(ValueError):
            reliability_table([0, 1], [0, 1], 0)
        for method in (fit_isotonic, fit_platt):
            for bad in (-0.1, 1.1, math.nan):
                with self.assertRaises(ValueError):
                    method([0, 1], [0.1, 0.9])([bad])


class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = make_payments(2000, seed=4)
        cls.report = run_pipeline(cls.text, PAYMENTS, seed=1)
        cls.rows = remove_duplicates(load_table(cls.text, PAYMENTS), "payment_id")[0]

    def test_no_key_is_shared(self):
        parts = self.report.train_keys, self.report.validation_keys, self.report.test_keys
        self.assertEqual(sum(map(len, parts)), 2000)
        self.assertEqual(len(set().union(*parts)), 2000)
        self.assertEqual([round(len(part) / 2000, 2) for part in parts], [0.6, 0.2, 0.2])
        self.assertGreater(self.report.duplicates.repeated_rows, 0)

    def test_only_training_rows_are_fitted(self):
        keys = set(self.report.train_keys)
        train = [row for row in self.rows if row["payment_id"] in keys]
        expected = fit_preprocessor(train, PAYMENTS)
        # Extreme and missing values show every number that the fit learned.
        numeric = [{**train[0], **dict.fromkeys(PAYMENTS.numeric, v)} for v in (-1e12, None, 1e12)]
        probe = self.rows + numeric
        self.assertEqual(self.report.preprocessor.feature_names(), expected.feature_names())
        self.assertEqual(self.report.preprocessor.transform(probe), expected.transform(probe))
        self.assertEqual(self.report.profile, profile_table(train, PAYMENTS))

    def scored(self, keys):
        part = [row for row in self.rows if row["payment_id"] in set(keys)]
        features = self.report.preprocessor.transform(part)
        return [row["fraud"] for row in part], self.report.model.predict(features)

    def test_threshold_comes_from_validation(self):
        labels, scores = self.scored(self.report.validation_keys)
        self.assertEqual(self.report.threshold, choose_threshold(labels, scores, 1, 10)[0])

    def test_metrics_come_from_test_rows(self):
        labels, scores = self.scored(self.report.test_keys)
        confusion = confusion_at(labels, scores, self.report.threshold)
        self.assertEqual(self.report.confusion, confusion)
        self.assertEqual(self.report.metrics, {
            **summarize(confusion), "roc_auc": roc_auc(labels, scores),
            "average_precision": average_precision(labels, scores)})
        self.assertAlmostEqual(self.report.base_rate, sum(labels) / len(labels))

    def test_model_beats_the_base_rate(self):
        self.assertGreater(self.report.metrics["average_precision"], 2 * self.report.base_rate)
        self.assertGreater(self.report.metrics["roc_auc"], 0.75)

    def test_importance(self):
        keys = set(self.report.test_keys)
        rows = [row for row in self.rows if row["payment_id"] in keys]
        before = [dict(row) for row in rows]
        drops = column_importance(
            lambda part: self.report.model.predict(self.report.preprocessor.transform(part)),
            rows, ["amount", "account_age_days", "card_type", "country", "merchant_id"], "fraud")
        self.assertEqual(drops["merchant_id"], 0)  # a carried column is not a model input
        self.assertGreater(drops["account_age_days"], drops["country"])
        self.assertGreater(drops["account_age_days"], 0.05)
        self.assertEqual(rows, before)
        with self.assertRaises(ValueError):
            column_importance(lambda part: [], rows, [], "fraud", repeats=0)

    def test_conflicting_key(self):
        text = self.text + "p0,m1,2026-01-01,1.00,5,US,credit,1\n"
        with self.assertRaises(ValueError):
            run_pipeline(text, PAYMENTS)


if __name__ == "__main__":
    unittest.main()
