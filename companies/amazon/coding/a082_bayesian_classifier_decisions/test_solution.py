"""Tests for a082. Every import comes from the module `solution`."""

import math
import random
import unittest
from fractions import Fraction

from solution import (
    BayesClassifier,
    GaussianBayesClassifier,
    Scenario,
    choose_action,
    decide_scenarios,
    flag_threshold,
)

ROWS = [
    ("mobile", "new"),
    ("mobile", "new"),
    ("desktop", "new"),
    ("desktop", "repeat"),
    ("mobile", "repeat"),
    ("mobile", "repeat"),
]
LABELS = ["valid", "valid", "valid", "valid", "invalid", "invalid"]
CLICK = ("mobile", "repeat")

BALANCED = {"charge": {"valid": 0, "invalid": 1}, "refuse": {"valid": 1, "invalid": 0}}
PROTECT = {"charge": {"valid": 0, "invalid": 1}, "refuse": {"valid": 5, "invalid": 0}}
REVIEW = {
    "charge": {"valid": 0, "invalid": 10},
    "refuse": {"valid": 10, "invalid": 0},
    "review": {"valid": 1, "invalid": 1},
}


def brute_posterior(rows, labels, row, alpha=1, priors=None):
    """Exact answer that recounts the raw rows for each factor and uses fractions."""
    order = list(dict.fromkeys(labels))
    alpha = Fraction(alpha)
    joint = {}
    for label in order:
        mine = [r for r, y in zip(rows, labels) if y == label]
        share = Fraction(len(mine), len(rows)) if priors is None else Fraction(priors[label])
        for j, value in enumerate(row):
            if value is None:
                continue
            slots = len({r[j] for r in rows if r[j] is not None}) + 1
            matches = sum(1 for r in mine if r[j] == value)
            filled = sum(1 for r in mine if r[j] is not None)
            share *= (matches + alpha) / (filled + alpha * slots)
        joint[label] = share
    total = sum(joint.values())
    return {label: share / total for label, share in joint.items()}


def brute_action(posterior, costs):
    """Exact smallest expected cost. The first action listed wins a tie."""
    best = None
    for action, by_label in costs.items():
        cost = sum(posterior[label] * by_label[label] for label in posterior)
        if best is None or cost < best[1]:
            best = (action, cost)
    return best


class Base(unittest.TestCase):
    def assertPosterior(self, got, want, places=10):
        self.assertEqual(list(got), list(want))
        for label in want:
            self.assertAlmostEqual(got[label], float(want[label]), places=places)


class ExampleTests(Base):
    def setUp(self):
        self.model = BayesClassifier().fit(ROWS, LABELS)

    def test_example_1_posterior(self):
        got = self.model.posterior(CLICK)
        self.assertPosterior(got, {"valid": Fraction(100, 247), "invalid": Fraction(147, 247)})
        self.assertEqual(self.model.predict(CLICK), "invalid")

    def test_example_2_scenarios(self):
        got = decide_scenarios(
            self.model,
            CLICK,
            {
                "balanced": Scenario(BALANCED),
                "protect": Scenario(PROTECT),
                "review": Scenario(REVIEW),
                "quiet": Scenario(BALANCED, {"valid": 0.95, "invalid": 0.05}),
            },
        )
        self.assertEqual(list(got), ["balanced", "protect", "review", "quiet"])
        self.assertEqual(
            [d.action for d in got.values()], ["refuse", "charge", "review", "charge"]
        )
        self.assertAlmostEqual(got["balanced"].expected_cost, 100 / 247)
        self.assertAlmostEqual(got["protect"].expected_cost, 147 / 247)
        self.assertAlmostEqual(got["review"].expected_cost, 1.0)
        self.assertAlmostEqual(got["quiet"].expected_cost, 147 / 1097)

    def test_example_3_unseen_value(self):
        got = self.model.posterior(("tablet", "new"))
        self.assertPosterior(got, {"valid": Fraction(200, 249), "invalid": Fraction(49, 249)})

    def test_example_4_missing_value(self):
        got = self.model.posterior((None, "repeat"))
        self.assertPosterior(got, {"valid": Fraction(20, 41), "invalid": Fraction(21, 41)})

    def test_example_5_threshold(self):
        self.assertAlmostEqual(flag_threshold(1, 1), 0.5)
        self.assertAlmostEqual(flag_threshold(5, 1), 5 / 6)

    def test_example_6_numeric(self):
        model = GaussianBayesClassifier().fit([[1], [3], [7], [9]], ["low", "low", "high", "high"])
        got = model.posterior([4])
        self.assertAlmostEqual(got["low"], 1 / (1 + math.exp(-6)))
        self.assertEqual(model.predict([4]), "low")


class PosteriorTests(Base):
    def test_all_missing_or_no_features_gives_the_prior(self):
        model = BayesClassifier().fit(ROWS, LABELS)
        self.assertPosterior(model.posterior((None, None)), {"valid": 2 / 3, "invalid": 1 / 3})
        empty = BayesClassifier().fit([(), (), ()], ["a", "b", "b"])
        self.assertPosterior(empty.posterior(()), {"a": 1 / 3, "b": 2 / 3})

    def test_missing_training_values_do_not_count(self):
        rows = [("x",), (None,), (None,), ("y",)]
        labels = ["a", "a", "a", "b"]
        got = BayesClassifier().fit(rows, labels).posterior(("x",))
        # a: 3/4 * 2/4, and b: 1/4 * 1/4
        self.assertPosterior(got, {"a": Fraction(6, 7), "b": Fraction(1, 7)})

    def test_one_label(self):
        model = BayesClassifier().fit([("x",)], ["only"])
        self.assertEqual(model.posterior(("z",)), {"only": 1.0})

    def test_many_features(self):
        width = 3000
        rows = [["p"] * width, ["q"] * width]
        model = BayesClassifier().fit(rows, ["a", "b"])
        got = model.posterior(["p"] * width)
        self.assertAlmostEqual(got["a"], 1.0)
        self.assertAlmostEqual(got["b"], 0.0)
        half = ["p"] * (width // 2) + ["q"] * (width // 2)
        self.assertPosterior(model.posterior(half), {"a": 0.5, "b": 0.5}, places=7)
        # Extreme evidence must still combine with a prior that rules out label a.
        self.assertEqual(model.predict(["p"] * width, {"a": 0.0, "b": 1.0}), "b")

    def test_strong_evidence_still_reacts_to_new_priors(self):
        rows = [["p"] * 3000, ["q"] * 3000]
        model = BayesClassifier().fit(rows, ["a", "b"])
        costs = {"pick_a": {"a": 0, "b": 1}, "pick_b": {"a": 1, "b": 0}}
        got = decide_scenarios(
            model,
            ["p"] * 3000,
            {"usual": Scenario(costs), "only_b": Scenario(costs, {"a": 0.0, "b": 1.0})},
        )
        self.assertEqual([d.action for d in got.values()], ["pick_a", "pick_b"])

    def test_label_tie_goes_to_first_seen(self):
        rows = [("x",), ("x",)]
        self.assertEqual(BayesClassifier().fit(rows, ["z", "a"]).predict(("x",)), "z")
        self.assertEqual(BayesClassifier().fit(rows, ["a", "z"]).predict(("x",)), "a")
        # The only feature is missing, so each posterior equals the priors that are passed.
        model = BayesClassifier().fit([("x",)] * 3, ["u", "v", "w"])
        self.assertEqual(model.predict((None,), {"u": 0.2, "v": 0.4, "w": 0.4}), "v")
        model = BayesClassifier().fit([("x",)] * 2, ["u", "v"])
        self.assertEqual(model.predict((None,), {"u": 0.5 - 1e-12, "v": 0.5 + 1e-12}), "u")
        self.assertEqual(model.predict((None,), {"u": 0.5 - 1e-6, "v": 0.5 + 1e-6}), "v")

    def test_input_is_not_changed(self):
        rows = [["x", None], ["y", "k"]]
        labels = ["a", "b"]
        BayesClassifier().fit(rows, labels).posterior(["x", "k"])
        self.assertEqual((rows, labels), ([["x", None], ["y", "k"]], ["a", "b"]))


class TrainingTests(Base):
    def test_update_matches_one_fit(self):
        whole = BayesClassifier().fit(ROWS, LABELS)
        parts = BayesClassifier()
        for cut in ((0, 2), (2, 2), (2, 6)):
            parts.update(ROWS[slice(*cut)], LABELS[slice(*cut)])
        for row in (CLICK, ("desktop", "new"), ("tablet", None)):
            self.assertPosterior(parts.posterior(row), whole.posterior(row))

    def test_update_can_add_a_label(self):
        model = BayesClassifier().fit(ROWS, LABELS).update([("tablet", "new")], ["bot"])
        want = brute_posterior(ROWS + [("tablet", "new")], LABELS + ["bot"], CLICK)
        self.assertPosterior(model.posterior(CLICK), want)

    def test_fit_starts_again(self):
        model = BayesClassifier().fit([("a", "b", "c")], ["old"]).fit(ROWS, LABELS)
        self.assertPosterior(model.posterior(CLICK), {"valid": 100 / 247, "invalid": 147 / 247})

    def test_failed_call_leaves_the_model_alone(self):
        model = BayesClassifier().fit(ROWS, LABELS)
        for method in (model.fit, model.update):
            with self.assertRaises(ValueError):
                method([("mobile", "new"), ("mobile",)], ["valid", "valid"])
            with self.assertRaises(ValueError):
                method([("mobile", "new"), ("mobile", [])], ["valid", "valid"])
        self.assertPosterior(model.posterior(CLICK), {"valid": 100 / 247, "invalid": 147 / 247})


class DecisionTests(Base):
    def test_action_tie_goes_to_first_listed(self):
        half = {"p": 0.5, "n": 0.5}
        flag, ignore = {"p": 0, "n": 1}, {"p": 1, "n": 0}
        self.assertEqual(choose_action(half, {"flag": flag, "ignore": ignore}).action, "flag")
        self.assertEqual(choose_action(half, {"ignore": ignore, "flag": flag}).action, "ignore")

    def test_tie_survives_rounding(self):
        # Both actions cost 0.3 on paper, although 0.1 * 3 is not 0.3 in floats.
        posterior = {"p": 0.1, "n": 0.9}
        costs = {"first": {"p": 3, "n": 0}, "second": {"p": 0.3, "n": 0.3}}
        self.assertEqual(choose_action(posterior, costs).action, "first")
        costs = {"second": costs["second"], "first": costs["first"]}
        self.assertEqual(choose_action(posterior, costs).action, "second")

    def test_near_tie_is_not_a_tie(self):
        posterior = {"p": 0.5 + 1e-6, "n": 0.5 - 1e-6}
        costs = {"ignore": {"p": 1, "n": 0}, "flag": {"p": 0, "n": 1}}
        self.assertEqual(choose_action(posterior, costs).action, "flag")

    def test_negative_costs_are_gains(self):
        got = choose_action({"p": 0.5, "n": 0.5}, {"skip": {"p": 0, "n": 0}, "bid": {"p": -4, "n": 1}})
        self.assertEqual(got.action, "bid")
        self.assertAlmostEqual(got.expected_cost, -1.5)

    def test_adding_a_constant_per_label_keeps_the_action(self):
        moved = {a: {"valid": c["valid"] + 7, "invalid": c["invalid"] - 3} for a, c in REVIEW.items()}
        for p in (0.02, 0.4, 0.97):
            posterior = {"valid": 1 - p, "invalid": p}
            self.assertEqual(
                choose_action(posterior, REVIEW).action, choose_action(posterior, moved).action
            )

    def test_threshold_agrees_with_expected_cost(self):
        for false_alarm, miss in ((1, 4), (3, 1), (0, 2), (2, 0), (1e308, 1e308)):
            cut = flag_threshold(false_alarm, miss)
            self.assertAlmostEqual(cut, float(Fraction(false_alarm) / (Fraction(false_alarm) + Fraction(miss))))
            costs = {"flag": {"p": 0, "n": false_alarm}, "ignore": {"p": miss, "n": 0}}
            for step in range(101):
                p = step / 100
                if abs(p - cut) < 1e-6:
                    continue
                want = "flag" if p > cut else "ignore"
                self.assertEqual(choose_action({"p": p, "n": 1 - p}, costs).action, want)

    def test_no_scenarios(self):
        self.assertEqual(decide_scenarios(BayesClassifier().fit(ROWS, LABELS), CLICK, {}), {})


class NumericTests(Base):
    def test_matches_direct_density(self):
        rows = [[1.0, 5.0], [2.0, 7.0], [4.0, 6.0], [6.0, 1.0], [9.0, 2.0]]
        labels = ["a", "a", "a", "b", "b"]
        point = [4.5, 4.0]
        joint = {}
        for label in ("a", "b"):
            mine = [r for r, y in zip(rows, labels) if y == label]
            value = len(mine) / len(rows)
            for j, x in enumerate(point):
                mean = sum(r[j] for r in mine) / len(mine)
                var = sum((r[j] - mean) ** 2 for r in mine) / len(mine)
                value *= math.exp(-((x - mean) ** 2) / (2 * var)) / math.sqrt(2 * math.pi * var)
            joint[label] = value
        total = sum(joint.values())
        got = GaussianBayesClassifier().fit(rows, labels).posterior(point)
        self.assertPosterior(got, {k: v / total for k, v in joint.items()})

    def test_unequal_spread_matters(self):
        # Both classes have mean 0, so only the spread can separate them.
        model = GaussianBayesClassifier().fit([[-1], [1], [-10], [10]], ["tight", "tight", "wide", "wide"])
        self.assertEqual(model.predict([0]), "tight")
        self.assertEqual(model.predict([8]), "wide")

    def test_constant_feature_far_point_and_missing(self):
        model = GaussianBayesClassifier().fit([[5.0], [5.0], [6.0]], ["a", "a", "b"])
        self.assertEqual(model.predict([5.0]), "a")
        self.assertEqual(model.predict([1e6]), "b")
        self.assertPosterior(model.posterior([None]), {"a": 2 / 3, "b": 1 / 3})

    def test_scenarios_work_with_numeric_model(self):
        model = GaussianBayesClassifier().fit([[1], [3], [7], [9]], ["valid", "valid", "invalid", "invalid"])
        got = decide_scenarios(
            model, [5], {"balanced": Scenario(BALANCED), "protect": Scenario(PROTECT),
                         "risky": Scenario(BALANCED, {"valid": 0.1, "invalid": 0.9})}
        )
        self.assertEqual([d.action for d in got.values()], ["charge", "charge", "refuse"])

    def test_bad_numbers(self):
        for bad in ("3", True, math.nan, math.inf, 1e101, 10**400):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                GaussianBayesClassifier().fit([[bad]], ["a"])
        with self.assertRaises(ValueError):
            GaussianBayesClassifier().fit([[1, None], [2, 3]], ["a", "b"])
        with self.assertRaises(ValueError):
            GaussianBayesClassifier().posterior([1])
        for bad in (0, -1, math.nan):
            with self.assertRaises(ValueError):
                GaussianBayesClassifier(bad)


class ValidationTests(Base):
    def test_bad_training(self):
        cases = [
            ([], []),
            ([("x",)], []),
            ([("x",), ("x", "y")], ["a", "b"]),
            (["xy"], ["a"]),
            ([("x",)], [None]),
            ([("x",)], [["a"]]),
            ([(["x"],)], ["a"]),
            ([(math.nan,)], ["a"]),
        ]
        for rows, labels in cases:
            with self.subTest(rows=rows, labels=labels), self.assertRaises(ValueError):
                BayesClassifier().fit(rows, labels)

    def test_bad_alpha(self):
        for alpha in (0, -1, math.nan, math.inf, True, "1"):
            with self.subTest(alpha=alpha), self.assertRaises(ValueError):
                BayesClassifier(alpha)

    def test_bad_query(self):
        with self.assertRaises(ValueError):
            BayesClassifier().posterior(("x",))
        model = BayesClassifier().fit(ROWS, LABELS)
        for row in (("mobile",), ("mobile", "new", "x"), "ab", ("mobile", [])):
            with self.subTest(row=row), self.assertRaises(ValueError):
                model.posterior(row)

    def test_bad_priors(self):
        model = BayesClassifier().fit(ROWS, LABELS)
        for priors in (
            {"valid": 1.0},
            {"valid": 0.5, "invalid": 0.5, "bot": 0.0},
            {"valid": 0.5, "invalid": 0.4},
            {"valid": 1.5, "invalid": -0.5},
            {"valid": math.nan, "invalid": 1.0},
        ):
            with self.subTest(priors=priors), self.assertRaises(ValueError):
                model.posterior(CLICK, priors)

    def test_bad_costs(self):
        half = {"p": 0.5, "n": 0.5}
        for costs in ({}, {"x": {"p": 1}}, {"x": {"p": 1, "n": 1, "q": 1}},
                      {"x": {"p": math.inf, "n": 0}}, {"x": {"p": "1", "n": 0}}):
            with self.subTest(costs=costs), self.assertRaises(ValueError):
                choose_action(half, costs)
        with self.assertRaises(ValueError):
            choose_action({"p": 0.5, "n": 0.6}, {"x": {"p": 1, "n": 1}})
        for pair in ((0, 0), (-1, 2), (1, math.nan)):
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                flag_threshold(*pair)


class RandomizedTests(Base):
    def test_against_exact_brute_force(self):
        rng = random.Random(82)
        for _ in range(500):
            width = rng.randint(0, 4)
            count = rng.randint(1, 12)
            values = ["r", "s", "t", None]
            rows = [tuple(rng.choice(values) for _ in range(width)) for _ in range(count)]
            labels = [rng.choice("abc") for _ in range(count)]
            order = list(dict.fromkeys(labels))
            alpha = rng.choice([1, 2, 0.5])
            row = tuple(rng.choice(values + ["unseen"]) for _ in range(width))
            model = BayesClassifier(alpha).fit(rows, labels)
            scenarios, exact = {}, {}
            for name in ("one", "two", "three"):
                priors = None
                if rng.random() < 0.6:
                    cuts = [0] + sorted(rng.randint(0, 8) for _ in order[1:]) + [8]
                    # Eighths are exact in floats, and some priors are 0.
                    priors = {y: (cuts[i + 1] - cuts[i]) / 8 for i, y in enumerate(order)}
                costs = {
                    action: {y: rng.randint(-5, 9) for y in order}
                    for action in rng.sample(["w", "x", "y", "z"], rng.randint(1, 4))
                }
                scenarios[name] = Scenario(costs, priors)
                posterior = brute_posterior(rows, labels, row, alpha, priors)
                self.assertPosterior(model.posterior(row, priors), posterior)
                top = max(posterior.values())
                self.assertEqual(
                    model.predict(row, priors), next(y for y in order if posterior[y] == top)
                )
                exact[name] = brute_action(posterior, costs)
            got = decide_scenarios(model, row, scenarios)
            self.assertEqual(list(got), list(scenarios))
            for name, (action, cost) in exact.items():
                self.assertEqual(got[name].action, action)
                self.assertAlmostEqual(got[name].expected_cost, float(cost), places=9)


class AdversarialTests(Base):
    def test_extreme_alpha(self):
        rows, labels = [("x",), ("y",), ("y",)], ["a", "b", "b"]
        # A huge alpha hides the counts, so only the prior is left.
        for alpha in (1e308, 10**308):
            got = BayesClassifier(alpha).fit(rows, labels).posterior(("x",))
            self.assertPosterior(got, {"a": 1 / 3, "b": 2 / 3})
        got = BayesClassifier(1e-300).fit(rows, labels).posterior(("x",))
        self.assertPosterior(got, {"a": 1.0, "b": 0.0})

    def test_exact_tie_survives_many_features(self):
        width = 3000
        row = ["p", "q"] * (width // 2)
        random.Random(5).shuffle(row)
        for labels in (["z", "a"], ["a", "z"]):
            model = BayesClassifier().fit([["p"] * width, ["q"] * width], labels)
            self.assertEqual(model.predict(row), labels[0])

    def test_non_ascii_digit_is_another_value(self):
        model = BayesClassifier().fit([("3",), ("\u0663",)], ["ascii", "arabic"])
        self.assertEqual(model.predict(("3",)), "ascii")
        self.assertEqual(model.predict(("\u0663",)), "arabic")

    def test_zero_and_false_like_labels(self):
        model = BayesClassifier().fit([("x",), ("y",)], [0, -1])
        self.assertEqual(model.predict(("x",)), 0)
        self.assertEqual(model.predict(("y",)), -1)

    def test_density_that_rounds_to_zero_everywhere(self):
        model = GaussianBayesClassifier(1e-300).fit([[0], [1]], ["a", "b"])
        with self.assertRaises(ValueError):
            model.posterior([1e60])


if __name__ == "__main__":
    unittest.main()
