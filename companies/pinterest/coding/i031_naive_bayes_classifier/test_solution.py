"""Tests for i031. The oracles below multiply probabilities in high precision."""

import math
import random
import unittest
from decimal import Decimal, localcontext
from fractions import Fraction

from solution import (
    CategoricalNaiveBayes,
    GaussianNaiveBayes,
    class_priors,
    feature_statistics,
    gaussian_density,
)

PI = Decimal("3.14159265358979323846264338327950288419716939937510582097494")


def to_decimal(fraction):
    return Decimal(fraction.numerator) / Decimal(fraction.denominator)


def brute_gaussian(rows, labels, query, floor):
    """Multiply the given formulas directly with 60 digits."""
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.Emin, ctx.Emax = -10**9, 10**9
        joint = {}
        for label in dict.fromkeys(labels):
            members = [r for r, y in zip(rows, labels) if y == label]
            product = Decimal(len(members)) / Decimal(len(rows))
            for j, x in enumerate(query):
                column = [Fraction(r[j]) for r in members]
                mean = sum(column) / len(column)
                var = sum((v - mean) ** 2 for v in column) / len(column)
                var = max(var, Fraction(floor))
                power = to_decimal(-((Fraction(x) - mean) ** 2) / (2 * var))
                product *= power.exp() / (2 * PI * to_decimal(var)).sqrt()
            joint[label] = product
        total = sum(joint.values())
        return {label: float(p / total) for label, p in joint.items()}


def brute_categorical(rows, labels, query, alpha):
    """Multiply the smoothed fractions exactly."""
    alpha = Fraction(alpha)
    joint = {}
    for label in dict.fromkeys(labels):
        members = [r for r, y in zip(rows, labels) if y == label]
        product = Fraction(len(members), len(rows))
        for j, x in enumerate(query):
            values = {r[j] for r in rows}
            if x in values:
                hits = sum(r[j] == x for r in members)
                product *= (hits + alpha) / (len(members) + alpha * len(values))
        joint[label] = product
    total = sum(joint.values())
    return {label: float(p / total) for label, p in joint.items()}


class Base(unittest.TestCase):
    def assertPosterior(self, got, want, places=6):
        self.assertEqual(list(got), list(want))  # same classes, same order
        for label in want:
            self.assertAlmostEqual(got[label], want[label], places=places)


class TestFormulas(Base):
    def test_priors(self):
        self.assertEqual(class_priors(["a", "a", "b", "b"]), {"a": 0.5, "b": 0.5})
        self.assertEqual(class_priors([3, -1, 3, 0]), {3: 0.5, -1: 0.25, 0: 0.25})
        self.assertEqual(list(class_priors([3, -1, 3, 0])), [3, -1, 0])

    def test_statistics(self):
        got = feature_statistics([[1], [3], [7], [9]], ["a", "a", "b", "b"])
        self.assertEqual(got, {"a": [(2, 1)], "b": [(8, 1)]})
        got = feature_statistics([[1, 5], [4, 5], [7, 5]], [0, 0, 0])
        self.assertEqual(got, {0: [(4, 6), (5, 0)]})

    def test_single_row_has_zero_raw_variance(self):
        self.assertEqual(feature_statistics([[4, -2]], [1]), {1: [(4, 0), (-2, 0)]})

    def test_constant_large_feature_has_zero_variance(self):
        # The rounded mean of these copies differs from the value itself.
        x = 12146388751124.129
        self.assertEqual(feature_statistics([[x]] * 6, [0] * 6), {0: [(x, 0)]})
        rng = random.Random(8)
        for _ in range(500):
            x, n = rng.uniform(-2e13, 2e13), rng.randint(1, 9)
            self.assertEqual(feature_statistics([[x]] * n, [0] * n), {0: [(x, 0)]})

    def test_density(self):
        self.assertAlmostEqual(gaussian_density(0, 0, 1), 0.3989422804014327)
        self.assertAlmostEqual(gaussian_density(5, 3, 4), 0.12098536225957168)
        self.assertEqual(gaussian_density(1, 3, 4), gaussian_density(5, 3, 4))
        for bad in (0, -1, float("nan")):
            with self.assertRaises(ValueError):
                gaussian_density(0, 0, bad)


class TestGaussian(Base):
    def test_example_1(self):
        model = GaussianNaiveBayes().fit([[1], [3], [7], [9]], ["a", "a", "b", "b"])
        self.assertEqual(model.predict([[4], [6]]), ["a", "b"])
        self.assertPosterior(model.posterior([4]), {"a": 0.997527, "b": 0.002473})

    def test_example_1_tie_goes_to_first_seen(self):
        rows = [[1], [3], [7], [9]]
        model = GaussianNaiveBayes().fit(rows, ["a", "a", "b", "b"])
        self.assertEqual(model.posterior([5]), {"a": 0.5, "b": 0.5})
        self.assertEqual(model.predict([[5]]), ["a"])
        self.assertEqual(
            GaussianNaiveBayes().fit(rows, ["z", "z", "b", "b"]).predict([[5]]), ["z"]
        )

    def test_example_2(self):
        model = GaussianNaiveBayes().fit(
            [[1], [3], [1], [3], [5], [7]], ["a"] * 4 + ["b"] * 2
        )
        self.assertPosterior(model.posterior([4]), {"a": 2 / 3, "b": 1 / 3})
        self.assertEqual(model.predict([[4.1], [4.2]]), ["a", "b"])

    def test_variance_changes_the_answer(self):
        # Equal means and priors: the narrow class wins inside, the wide one outside.
        model = GaussianNaiveBayes().fit([[-1], [1], [-5], [5]], [0, 0, 1, 1])
        self.assertEqual(model.predict([[0], [4], [-4]]), [0, 1, 1])

    def test_many_features_far_away(self):
        # Every plain product of 2000 densities here is zero in floating point.
        d = 2000
        rows = [[0.0] * d, [2.0] * d, [10.0] * d, [12.0] * d]
        model = GaussianNaiveBayes().fit(rows, [0, 0, 1, 1])
        near_zero = [30.0] * (d // 2) + [-20.0] * (d // 2)
        self.assertEqual(model.predict([near_zero, [30.0] * d]), [0, 1])
        self.assertPosterior(model.posterior([30.0] * d), {0: 0.0, 1: 1.0})
        self.assertPosterior(model.posterior([6.0] * d), {0: 0.5, 1: 0.5})

    def test_many_narrow_features(self):
        # Here the plain product is too large for a float.
        d = 2000
        model = GaussianNaiveBayes().fit([[0.0] * d, [1.0] * d], [0, 1])
        self.assertPosterior(model.posterior([0.0] * d), {0: 1.0, 1: 0.0})

    def test_constant_feature_uses_floor(self):
        model = GaussianNaiveBayes(min_variance=0.5).fit(
            [[1, 2], [1, 4], [2, 2], [2, 4]], [0, 0, 1, 1]
        )
        # Only column 0 matters: exp(-0.36/1) against exp(-0.16/1).
        p1 = 1 / (1 + math.exp(-0.2))
        self.assertPosterior(model.posterior([1.6, 9]), {0: 1 - p1, 1: p1}, places=12)

    def test_floor_boundary(self):
        rows, labels = [[1], [3], [6], [6]], [0, 0, 1, 1]
        for floor in (0.25, 1.0, 2.0):  # below, equal to and above variance 1
            model = GaussianNaiveBayes(min_variance=floor).fit(rows, labels)
            want = brute_gaussian(rows, labels, [4], floor)
            self.assertPosterior(model.posterior([4]), want, places=12)

    def test_default_floor(self):
        rows, labels = [[0.0], [0.001]], [0, 1]
        model = GaussianNaiveBayes().fit(rows, labels)
        for x in (0.0005001, 0.0004999):
            want = brute_gaussian(rows, labels, [x], Fraction(1, 10**9))
            self.assertPosterior(model.posterior([x]), want, places=9)

    def test_constant_large_feature_uses_floor(self):
        x = 12146388751124.129
        rows, labels = [[x]] * 6 + [[x - 1], [x + 1]], [0] * 6 + [-1] * 2
        got = GaussianNaiveBayes().fit(rows, labels).posterior([x])
        self.assertPosterior(got, brute_gaussian(rows, labels, [x], 1e-9), places=12)

    def test_one_class_and_one_row(self):
        model = GaussianNaiveBayes().fit([[4, 2]], ["only"])
        self.assertEqual(model.predict([[4, 2], [-900, 3]]), ["only", "only"])
        self.assertEqual(model.posterior([-900, 3]), {"only": 1.0})

    def test_zero_and_negative_labels(self):
        model = GaussianNaiveBayes().fit([[0], [2], [10], [12]], [-1, -1, 0, 0])
        self.assertEqual(model.predict([[1], [11]]), [-1, 0])

    def test_large_magnitudes(self):
        model = GaussianNaiveBayes(1e-12).fit([[1e100], [-1e100]], ["hi", "lo"])
        self.assertEqual(model.predict([[1e100], [-1e100], [1e99]]), ["hi", "lo", "hi"])
        self.assertEqual(model.posterior([1e100]), {"hi": 1.0, "lo": 0.0})

    def test_random_against_brute(self):
        rng = random.Random(31)
        for _ in range(250):
            n, d, k = rng.randint(1, 12), rng.randint(1, 4), rng.randint(1, 4)
            rows = [[rng.randint(-8, 8) / 4 for _ in range(d)] for _ in range(n)]
            labels = [rng.randint(-1, k - 2) for _ in range(n)]
            floor = rng.choice([0.01, 0.25, 1.0])
            model = GaussianNaiveBayes(floor).fit(rows, labels)
            queries = [[rng.randint(-12, 12) / 4 for _ in range(d)] for _ in range(3)]
            for query, answer in zip(queries, model.predict(queries)):
                want = brute_gaussian(rows, labels, query, floor)
                self.assertPosterior(model.posterior(query), want, places=9)
                # Rounding may split a mathematical tie, so allow a tiny gap.
                self.assertGreaterEqual(want[answer], max(want.values()) - 1e-9)


class TestCategorical(Base):
    ROWS = [["sun", "hot"], ["sun", "mild"], ["rain", "mild"], ["rain", "mild"]]
    LABELS = ["no", "no", "yes", "yes"]

    def test_example_3(self):
        model = CategoricalNaiveBayes().fit(self.ROWS, self.LABELS)
        self.assertPosterior(
            model.posterior(["sun", "mild"]), {"no": 2 / 3, "yes": 1 / 3}, places=12
        )
        self.assertEqual(model.predict([["sun", "mild"]]), ["no"])

    def test_value_missing_from_one_class_keeps_positive_probability(self):
        got = CategoricalNaiveBayes().fit(self.ROWS, self.LABELS).posterior(
            ["rain", "hot"]
        )
        # no: 1/2 * 1/4 * 2/4, yes: 1/2 * 3/4 * 1/4
        self.assertPosterior(got, {"no": 0.4, "yes": 0.6}, places=12)

    def test_unseen_value_is_skipped(self):
        model = CategoricalNaiveBayes().fit([["x"], ["x"], ["y"]], [0, 0, 1])
        self.assertPosterior(model.posterior(["new"]), {0: 2 / 3, 1: 1 / 3}, places=12)

    def test_value_known_only_in_another_column_is_unseen(self):
        model = CategoricalNaiveBayes().fit([["x", "p"], ["y", "q"]], [0, 1])
        self.assertPosterior(model.posterior(["p", "x"]), {0: 0.5, 1: 0.5}, places=12)

    def test_tie_goes_to_first_seen(self):
        model = CategoricalNaiveBayes().fit([["x"], ["y"]], ["z", "a"])
        self.assertEqual(model.predict([["new"], ["y"]]), ["z", "a"])

    def test_many_features(self):
        d = 2000
        model = CategoricalNaiveBayes().fit([[0] * d, [1] * d], ["zero", "one"])
        query = [0] * 999 + [1] * 1001
        self.assertEqual(model.predict([query]), ["one"])
        self.assertPosterior(model.posterior(query), {"zero": 0.2, "one": 0.8}, 9)

    def test_random_against_brute(self):
        rng = random.Random(3100)
        for _ in range(300):
            n, d = rng.randint(1, 12), rng.randint(1, 4)
            rows = [[rng.randint(-1, 2) for _ in range(d)] for _ in range(n)]
            labels = [rng.choice(["p", "q", "r"]) for _ in range(n)]
            alpha = rng.choice([0.125, 0.5, 1, 3])
            model = CategoricalNaiveBayes(alpha).fit(rows, labels)
            query = [rng.randint(-1, 3) for _ in range(d)]
            want = brute_categorical(rows, labels, query, alpha)
            self.assertPosterior(model.posterior(query), want, places=9)
            answer = model.predict([query])[0]
            self.assertGreaterEqual(want[answer], max(want.values()) - 1e-9)


class TestRules(Base):
    MAKERS = (GaussianNaiveBayes, CategoricalNaiveBayes)

    def test_bad_tables(self):
        cases = [
            ([], []),
            ([[1]], []),
            ([[1]], [0, 1]),
            ([[1], [2]], [0]),
            ([[]], [0]),
            ([[1, 2], [3]], [0, 1]),
            ([[1], [2, 3]], [0, 1]),
        ]
        for make in self.MAKERS:
            for rows, labels in cases:
                with self.subTest(make=make, rows=rows), self.assertRaises(ValueError):
                    make().fit(rows, labels)

    def test_bad_labels(self):
        for bad in (True, 1.0, None, float("nan"), (1,)):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    class_priors([0, bad])
                for make in self.MAKERS:
                    with self.assertRaises(ValueError):
                        make().fit([[1], [2]], [0, bad])
        with self.assertRaises(ValueError):
            class_priors([])

    def test_bad_numbers(self):
        model = GaussianNaiveBayes().fit([[1], [2]], [0, 1])
        for bad in (float("nan"), float("inf"), -float("inf"), 1e101, "3", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    feature_statistics([[1], [bad]], [0, 1])
                with self.assertRaises(ValueError):
                    model.predict([[bad]])
                with self.assertRaises(ValueError):
                    model.posterior([bad])

    def test_bad_categories(self):
        model = CategoricalNaiveBayes().fit([[1], [2]], [0, 1])
        for bad in (True, 1.0, None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    CategoricalNaiveBayes().fit([[1], [bad]], [0, 1])
                with self.assertRaises(ValueError):
                    model.predict([[bad]])

    def test_bad_parameters(self):
        for bad in (0, -1, 1e-13, 1e101, float("nan"), float("inf")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                GaussianNaiveBayes(min_variance=bad)
        for bad in (0, -1, 1e101, float("nan"), float("inf")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                CategoricalNaiveBayes(alpha=bad)

    def test_calls_before_fit(self):
        for make in self.MAKERS:
            with self.assertRaises(ValueError):
                make().posterior([1])
            with self.assertRaises(ValueError):
                make().predict([])

    def test_wrong_width_and_empty_batch(self):
        for make in self.MAKERS:
            model = make()
            self.assertIs(model.fit([[1, 2], [3, 4]], [0, 1]), model)
            self.assertEqual(model.predict([]), [])
            for row in ([], [1], [1, 2, 3]):
                with self.assertRaises(ValueError):
                    model.posterior(row)
                with self.assertRaises(ValueError):
                    model.predict([[1, 2], row])

    def test_refit(self):
        for make in self.MAKERS:
            model = make().fit([[1], [2]], ["old", "older"])
            before = model.posterior([1])
            for rows, labels in (([[1, 2], [None, 3]], [0, 1]), ([[1], [2]], [0, 1.5])):
                with self.assertRaises(ValueError):
                    model.fit(rows, labels)
                self.assertEqual(model.posterior([1]), before)
            model.fit([[5, 1], [6, 2]], ["new", "newer"])
            self.assertEqual(model.predict([[5, 1], [6, 2]]), ["new", "newer"])
            self.assertEqual(list(model.posterior([5, 1])), ["new", "newer"])

    def test_inputs_are_not_changed(self):
        for make in self.MAKERS:
            rows, labels = [[1, 2], [3, 4], [1, 5]], [0, 1, 0]
            make().fit(rows, labels).predict(rows)
            self.assertEqual((rows, labels), ([[1, 2], [3, 4], [1, 5]], [0, 1, 0]))


if __name__ == "__main__":
    unittest.main()
