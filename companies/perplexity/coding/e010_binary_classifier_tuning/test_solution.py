import math
import random
import unittest

from solution import (
    best_threshold,
    binary_metrics,
    cross_validate,
    default_candidates,
    roc_auc,
    run_experiment,
    score,
    stratified_folds,
    stratified_split,
)


def ring_data(n=300, seed=0, flip=0.05):
    """Points in a square. Label 1 is inside a circle, and a few labels are flipped."""
    rng = random.Random(seed)
    X, y = [], []
    for _ in range(n):
        a, b = rng.uniform(-2, 2), rng.uniform(-2, 2)
        label = int(a * a + b * b < 1.5)
        if rng.random() < flip:
            label = 1 - label
        X.append([a, b])
        y.append(label)
    return X, y


def line_data(n=120, seed=1):
    """Two classes on the two sides of a line, with a gap between them."""
    rng = random.Random(seed)
    X, y = [], []
    while len(X) < n:
        a, b = rng.uniform(-1, 1), rng.uniform(-1, 1)
        if abs(a + b) > 0.2:
            X.append([a, b])
            y.append(int(a + b > 0))
    return X, y


def slow_auc(y, s):
    pairs = [(p, q) for p, a in zip(s, y) if a == 1 for q, b in zip(s, y) if b == 0]
    return sum(1.0 if p > q else 0.5 if p == q else 0.0 for p, q in pairs) / len(pairs)


def slow_metric(y, pred, metric):
    tp = sum(a == 1 and b == 1 for a, b in zip(y, pred))
    fp = sum(a == 0 and b == 1 for a, b in zip(y, pred))
    fn = sum(a == 1 and b == 0 for a, b in zip(y, pred))
    if metric == "accuracy":
        return (len(y) - fp - fn) / len(y)
    return 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else 0.0


def slow_threshold(y, s, metric):
    """Try every cut named in the question and apply the tie rule."""
    d = sorted(set(s))
    cuts = [d[0]] + [(a + b) / 2 for a, b in zip(d, d[1:])] + [math.inf]
    values = [slow_metric(y, [int(p >= c) for p in s], metric) for c in cuts]
    top = max(values)
    tied = [c for c, v in zip(cuts, values) if v == top]
    return min(tied, key=lambda c: (abs(c - 0.5), c)), top


class Spy:
    """A stub model that scores a row by its first feature and logs every call."""

    def __init__(self, log, name, sign=1):
        self.log, self.name, self.sign = log, name, sign

    def fit(self, X, y):
        self.log.append((self.name, "fit", [r[1] for r in X]))
        return self

    def predict_proba(self, X):
        self.log.append((self.name, "predict", [r[1] for r in X]))
        return [r[0] if self.sign > 0 else 1 - r[0] for r in X]


class SplitTests(unittest.TestCase):
    def test_example(self):
        train, test = stratified_split([0] * 8 + [1] * 4, 0.25, seed=0)
        self.assertEqual((len(train), len(test)), (9, 3))
        self.assertEqual(sum(i >= 8 for i in test), 1)
        self.assertEqual(sorted(train + test), list(range(12)))

    def test_half_rounds_up_and_order(self):
        train, test = stratified_split([0] * 10 + [1] * 6, 0.25, seed=3)
        self.assertEqual(sum(i < 10 for i in test), 3)
        self.assertEqual(sum(i >= 10 for i in test), 2)
        self.assertEqual(train, sorted(train))
        self.assertEqual(test, sorted(test))

    def test_exact_half_survives_float_rounding(self):
        # 0.29 * 50 is 14.5, but the float product is slightly smaller.
        _, test = stratified_split([0] * 50 + [1] * 50, 0.29)
        self.assertEqual(len(test), 30)

    def test_both_sides_keep_both_classes(self):
        y = [0] * 50 + [1, 1]
        for fraction in (0.01, 0.99):
            train, test = stratified_split(y, fraction, seed=1)
            self.assertEqual({y[i] for i in train}, {0, 1})
            self.assertEqual({y[i] for i in test}, {0, 1})

    def test_seed(self):
        y = [i % 2 for i in range(60)]
        self.assertEqual(stratified_split(y, 0.25, 5), stratified_split(y, 0.25, 5))
        self.assertNotEqual(stratified_split(y, 0.25, 5), stratified_split(y, 0.25, 6))
        self.assertNotEqual(stratified_folds(y, 5, 5), stratified_folds(y, 5, 6))

    def test_split_errors(self):
        for y, f in (([], .5), ([0, 0, 1], .5), ([0, 0, 0], .5), ([0, 0, 1, 1], 0),
                     ([0, 0, 1, 1], 1), ([0, 0, 1, -1], .5), ([0, 0, 1, 1, 2], .5),
                     ([0, 0, 1, 1, True], .5), ([0, 0, 1, 1, 1.0], .5)):
            with self.subTest(y=y, f=f), self.assertRaises(ValueError):
                stratified_split(y, f)

    def test_folds_random(self):
        rng = random.Random(4)
        for _ in range(100):
            k = rng.randint(2, 6)
            y = [0] * rng.randint(k, 30) + [1] * rng.randint(k, 30)
            rng.shuffle(y)
            folds = stratified_folds(y, k, rng.randint(0, 99))
            self.assertEqual(len(folds), k)
            self.assertEqual(sorted(i for f in folds for i in f), list(range(len(y))))
            for counts in ([len(f) for f in folds], [sum(y[i] for i in f) for f in folds]):
                self.assertLessEqual(max(counts) - min(counts), 1)
            for f in folds:
                self.assertEqual(f, sorted(f))

    def test_fold_errors(self):
        for y, k in (([0, 0, 1, 1], 1), ([0, 0, 0, 1, 1], 3), ([0, 1, -1], 2), ([], 2)):
            with self.subTest(y=y, k=k), self.assertRaises(ValueError):
                stratified_folds(y, k)


class MetricTests(unittest.TestCase):
    def test_metric_example(self):
        got = binary_metrics([1, 1, 1, 0, 0], [1, 1, 0, 1, 0])
        self.assertEqual(set(got), {"accuracy", "precision", "recall", "f1"})
        self.assertAlmostEqual(got["accuracy"], 0.6)
        for key in ("precision", "recall", "f1"):
            self.assertAlmostEqual(got[key], 2 / 3)

    def test_precision_differs_from_recall(self):
        got = binary_metrics([1, 1, 1, 1, 0], [1, 0, 0, 0, 0])
        self.assertAlmostEqual(got["precision"], 1.0)
        self.assertAlmostEqual(got["recall"], 0.25)
        self.assertAlmostEqual(got["f1"], 0.4)

    def test_zero_denominators(self):
        self.assertEqual(binary_metrics([0, 0], [0, 0]),
                         {"accuracy": 1.0, "precision": 0.0, "recall": 0.0, "f1": 0.0})
        self.assertEqual(binary_metrics([1, 1], [0, 0])["precision"], 0.0)
        self.assertEqual(binary_metrics([0, 0], [1, 1])["recall"], 0.0)

    def test_metric_errors(self):
        for a, b in (([], []), ([0, 1], [0]), ([0, 2], [0, 1]), ([0, 1], [0, -1])):
            with self.subTest(a=a, b=b), self.assertRaises(ValueError):
                binary_metrics(a, b)

    def test_auc_examples(self):
        self.assertAlmostEqual(roc_auc([0, 0, 1, 1], [0.1, 0.4, 0.35, 0.8]), 0.75)
        self.assertEqual(roc_auc([0, 1, 0, 1], [0.3] * 4), 0.5)
        self.assertEqual(roc_auc([1, 0], [-5, 5]), 0.0)

    def test_score(self):
        y, p = [0, 1, 1], [0.5, 0.5, 0.2]
        self.assertAlmostEqual(score(y, p, "accuracy"), 1 / 3)
        self.assertAlmostEqual(score(y, p, "accuracy", 0.51), 1 / 3)
        self.assertAlmostEqual(score(y, p, "f1", 0.2), 0.8)
        self.assertAlmostEqual(score(y, p, "roc_auc", 0.9), 0.25)

    def test_score_errors(self):
        for y, p, m in (([0, 0], [.1, .2], "roc_auc"), ([0, 1], [.1], "f1"),
                        ([0, 1], [.1, math.nan], "f1"), ([0, 1], [.1, .2], "loss"),
                        ([0, -1], [.1, .2], "roc_auc")):
            with self.subTest(y=y, p=p, m=m), self.assertRaises(ValueError):
                score(y, p, m)

    def test_threshold_example(self):
        cut, value = best_threshold([0, 0, 1, 1], [0.1, 0.4, 0.35, 0.8], "f1")
        self.assertAlmostEqual(cut, 0.225)
        self.assertAlmostEqual(value, 0.8)

    def test_threshold_edges(self):
        self.assertEqual(best_threshold([0, 0], [0.7, 0.9], "accuracy"), (math.inf, 1.0))
        self.assertEqual(best_threshold([1, 1], [0.7, 0.9], "accuracy"), (0.7, 1.0))
        self.assertEqual(best_threshold([0, 1], [0.6, 0.6], "accuracy"), (0.6, 0.5))
        low = 0.3
        for _ in range(4):  # a rounded midpoint falls on either neighbor in turn
            high = math.nextafter(low, 1)
            self.assertEqual(best_threshold([0, 1], [low, high], "f1"), (high, 1.0))
            low = high
        for bad in (([0, 1], [.1, .2], "roc_auc"), ([0, 1], [.1], "f1"),
                    ([], [], "f1"), ([0, 1], [.1, math.inf], "f1")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                best_threshold(*bad)

    def test_random_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(600):
            n = rng.randint(2, 14)
            y = [rng.randint(0, 1) for _ in range(n)]
            s = [rng.randint(0, 8) / 8 for _ in range(n)]  # many ties, exact midpoints
            if 0 < sum(y) < n:
                self.assertAlmostEqual(roc_auc(y, s), slow_auc(y, s))
            for metric in ("accuracy", "f1"):
                cut, value = best_threshold(y, s, metric)
                want_cut, want = slow_threshold(y, s, metric)
                self.assertAlmostEqual(value, want)
                self.assertEqual(cut, want_cut)
                self.assertAlmostEqual(score(y, s, metric, cut), want)


class ExperimentTests(unittest.TestCase):
    def spy_data(self):
        """Feature 0 almost equals the label, and feature 1 is the row number."""
        y = [int(i % 3 == 0) for i in range(60)]
        return [[0.2 + 0.1 * label, i] for i, label in enumerate(y)], y

    def test_cross_validate_never_scores_a_training_row(self):
        X, y = self.spy_data()
        log = []
        mean, held_out = cross_validate(lambda: Spy(log, "a"), X, y, "roc_auc", 5, 0)
        self.assertEqual(mean, 1.0)
        self.assertEqual(held_out, [row[0] for row in X])
        fits = [set(rows) for _, kind, rows in log if kind == "fit"]
        predicts = [set(rows) for _, kind, rows in log if kind == "predict"]
        self.assertEqual((len(fits), len(predicts)), (5, 5))
        for a, b in zip(fits, predicts):
            self.assertFalse(a & b)
            self.assertEqual(a | b, set(range(60)))

    def test_cross_validate_mean_uses_half(self):
        X, y = self.spy_data()  # all scores are below 0.5, so F1 at 0.5 is zero
        self.assertEqual(cross_validate(lambda: Spy([], "a"), X, y, "f1")[0], 0.0)

    def test_test_rows_are_used_once(self):
        X, y = self.spy_data()
        log = []
        report = run_experiment(X, y, {"bad": lambda: Spy(log, "bad", -1),
                                       "good": lambda: Spy(log, "good")}, "roc_auc")
        self.assertEqual(sorted(report.train_indices + report.test_indices), list(range(60)))
        held = set(report.test_indices)
        for _, kind, rows in log:
            if kind == "fit":
                self.assertFalse(held & set(rows))
        touched = [(name, set(rows)) for name, kind, rows in log
                   if kind == "predict" and held & set(rows)]
        self.assertEqual(sorted(name for name, _ in touched), ["bad", "good"])
        for _, rows in touched:
            self.assertEqual(rows, held)
        self.assertEqual(report.best_name, "good")
        self.assertEqual((report.baseline_test, report.final_test), (0.0, 1.0))
        self.assertEqual(report.threshold, 0.5)

    def test_threshold_is_tuned(self):
        X, y = self.spy_data()
        report = run_experiment(X, y, {"only": lambda: Spy([], "only")}, "f1")
        self.assertAlmostEqual(report.threshold, 0.25)
        self.assertEqual((report.baseline_test, report.final_test), (0.0, 1.0))

    def test_tie_keeps_the_first_candidate(self):
        X, y = self.spy_data()
        same = {"first": lambda: Spy([], "x"), "second": lambda: Spy([], "x")}
        self.assertEqual(run_experiment(X, y, same, "roc_auc").best_name, "first")

    def test_ring_improves(self):
        X, y = ring_data()
        report = run_experiment(X, y, metric="f1", seed=0)
        names = list(default_candidates())
        self.assertEqual(set(report.cv_scores), set(names))
        self.assertNotEqual(report.best_name, names[0])
        self.assertEqual(report.cv_scores[report.best_name], max(report.cv_scores.values()))
        self.assertGreater(report.final_test, 0.8)
        self.assertGreater(report.final_test, report.baseline_test + 0.2)
        self.assertEqual(report, run_experiment(X, y, metric="f1", seed=0))

    def test_line_baseline_is_already_good(self):
        X, y = line_data()
        report = run_experiment(X, y, metric="accuracy")
        self.assertGreaterEqual(report.baseline_test, 0.95)

    def test_units_do_not_matter(self):
        X, y = ring_data(n=80, seed=2)
        scaled = [[a * 1024, b / 1024] for a, b in X]
        for name, make in default_candidates().items():
            with self.subTest(name=name):
                p = make().fit(X, y).predict_proba(X)
                q = make().fit(scaled, y).predict_proba(scaled)
                for a, b in zip(p, q):
                    self.assertTrue(0 <= a <= 1)
                    self.assertAlmostEqual(a, b, places=6)

    def test_extreme_units(self):
        X, y = ring_data(n=60, seed=3)
        for factor in (2.0 ** 700, 2.0 ** -700, -2.0 ** 900):
            scaled = [[a * factor, b] for a, b in X]
            for name, make in default_candidates().items():
                with self.subTest(name=name, factor=factor):
                    p = make().fit(X, y).predict_proba(X)
                    q = make().fit(scaled, y).predict_proba(scaled)
                    for a, b in zip(p, q):
                        self.assertAlmostEqual(a, b, places=6)

    def test_tiny_data_set(self):
        X, y = line_data(n=12)
        report = run_experiment(X, y, k=2, metric="accuracy")
        self.assertEqual(set(report.cv_scores), set(default_candidates()))

    def test_constant_column(self):
        X, y = line_data(n=60)
        padded = [row + [0.1] for row in X]
        for name, make in default_candidates().items():
            with self.subTest(name=name):
                probabilities = make().fit(padded, y).predict_proba(padded)
                self.assertGreaterEqual(score(y, probabilities, "accuracy"), 0.85)

    def test_experiment_errors(self):
        X, y = ring_data(n=40)
        make = next(iter(default_candidates().values()))
        bad_calls = [
            lambda: run_experiment(X, y[:-1]),
            lambda: run_experiment(X, y, metric="loss"),
            lambda: run_experiment(X, y, candidates={}),
            lambda: run_experiment([], []),
            lambda: run_experiment(X[:-1] + [[1.0]], y),
            lambda: run_experiment(X[:-1] + [[1.0, math.nan]], y),
            lambda: run_experiment(X, y[:-1] + [-1]),
            lambda: cross_validate(make, X, y[:-1]),
            lambda: run_experiment(X, [1, 1] + [0] * 38),
        ]
        for i, call in enumerate(bad_calls):
            with self.subTest(i=i), self.assertRaises(ValueError):
                call()


if __name__ == "__main__":
    unittest.main()
