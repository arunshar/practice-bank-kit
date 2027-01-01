"""Tests for u109. Run: practicebank test u109 --target solution"""

import math
import random
import unittest

from solution import (
    FixedEquationService,
    GrowingEquationService,
    RepeatQueryService,
    evaluate_queries,
    first_contradiction,
)


def ask_repeat(equations, values, queries):
    service = RepeatQueryService(equations, values, 3)
    return [service.query(x, y) for x, y in queries]


def ask_fixed(equations, values, queries):
    service = FixedEquationService(equations, values)
    return [service.query(x, y) for x, y in queries]


def ask_growing(equations, values, queries):
    service = GrowingEquationService()
    for (a, b), value in zip(equations, values):
        service.add_equation(a, b, value)
    return [service.query(x, y) for x, y in queries]


ALL_WAYS = [evaluate_queries, ask_repeat, ask_fixed, ask_growing]


def brute_force(names, links, hidden, queries):
    """Merge sets of linked names until stable, then divide the hidden sizes."""
    groups = [{a, b} for a, b in links]
    changed = True
    while changed:
        changed = False
        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                if groups[i] & groups[j]:
                    groups[i] |= groups.pop(j)
                    changed = True
                    break
            if changed:
                break
    return [
        hidden[x] / hidden[y] if any(x in g and y in g for g in groups) else -1.0
        for x, y in queries
    ]


class Base(unittest.TestCase):
    def assert_ratios(self, actual, expected):
        self.assertEqual(len(actual), len(expected))
        for got, want in zip(actual, expected):
            self.assertTrue(math.isclose(got, want, rel_tol=1e-9), (actual, expected))

    def check_all(self, equations, values, queries, expected):
        for way in ALL_WAYS:
            with self.subTest(way=way.__name__):
                self.assert_ratios(way(equations, values, queries), expected)


class ExampleTests(Base):
    def test_source_example(self):
        self.check_all([["a", "b"], ["b", "c"]], [2.0, 4.0],
                       [["a", "c"], ["c", "a"], ["a", "e"]], [8.0, 0.125, -1.0])

    def test_chain_and_unknown_names(self):
        self.check_all(
            [["apple", "pear"], ["pear", "plum"]], [4.0, 0.5],
            [["apple", "plum"], ["plum", "pear"], ["pear", "apple"],
             ["apple", "apple"], ["kiwi", "kiwi"], ["apple", "kiwi"]],
            [2.0, 2.0, 0.25, 1.0, -1.0, -1.0])

    def test_two_separate_groups(self):
        self.check_all([["a", "b"], ["c", "d"]], [2.0, 5.0],
                       [["b", "a"], ["d", "c"], ["a", "d"]], [0.5, 0.2, -1.0])

    def test_loop_of_agreeing_equations(self):
        self.check_all([["p", "q"], ["q", "r"], ["p", "r"]], [2.0, 3.0, 6.0],
                       [["r", "p"], ["p", "r"]], [1 / 6, 6.0])

    def test_no_equations(self):
        self.check_all([], [], [["x", "x"]], [-1.0])


class EdgeTests(Base):
    def test_no_queries(self):
        self.assertEqual(evaluate_queries([["a", "b"]], [2.0], []), [])

    def test_unknown_name_on_either_side(self):
        self.check_all([["a", "b"]], [2.0], [["z", "a"], ["a", "z"]], [-1.0, -1.0])

    def test_self_equation_makes_a_name_known(self):
        self.check_all([["a", "a"]], [1.0], [["a", "a"], ["a", "b"]], [1.0, -1.0])

    def test_repeated_and_reversed_facts(self):
        self.check_all([["a", "b"], ["a", "b"], ["b", "a"]], [4, 4, 0.25],
                       [["a", "b"], ["b", "a"]], [4.0, 0.25])

    def test_names_are_case_sensitive_and_may_be_long_or_non_ascii(self):
        self.check_all([["A", "a"], ["größe", "a"]], [3.0, 6.0],
                       [["a", "A"], ["größe", "A"], ["B", "b"]], [1 / 3, 2.0, -1.0])

    def test_merging_two_groups_through_inner_names(self):
        # Hidden sizes: a=12, b=6, c=2, d=30, e=10, f=5.
        self.check_all(
            [["a", "b"], ["b", "c"], ["d", "e"], ["e", "f"], ["c", "e"]],
            [2.0, 3.0, 3.0, 2.0, 0.2],
            [["a", "f"], ["f", "a"], ["d", "b"], ["b", "d"]],
            [12 / 5, 5 / 12, 5.0, 0.2])

    def test_deep_chain(self):
        size = 20_000
        equations = [[f"v{i}", f"v{i + 1}"] for i in range(size)]
        values = [2.0 if i % 2 == 0 else 0.5 for i in range(size)]
        self.check_all(equations, values,
                       [["v0", f"v{size}"], [f"v{size}", "v1"]], [1.0, 2.0])

    def test_input_is_not_changed(self):
        equations, values, queries = [["a", "b"]], [2.0], [["b", "a"]]
        for way in ALL_WAYS:
            way(equations, values, queries)
        self.assertEqual((equations, values, queries), ([["a", "b"]], [2.0], [["b", "a"]]))


class AdversarialTests(Base):
    def test_digit_names_from_two_scripts_are_different(self):
        # An ASCII one and an Arabic-Indic one are two names, even if int() agrees.
        self.check_all([["1", "\u0661"]], [4.0],
                       [["1", "\u0661"], ["\u0661", "1"], ["\u0662", "2"]],
                       [4.0, 0.25, -1.0])

    def test_a_dead_end_does_not_hide_a_longer_route(self):
        # Hidden sizes: s=60, t=5, m=30, n=10, and d1 to d3 hang off s.
        self.check_all(
            [["s", "d1"], ["s", "d2"], ["d3", "s"], ["m", "s"], ["m", "n"], ["t", "n"]],
            [2.0, 3.0, 4.0, 0.5, 3.0, 0.5],
            [["s", "t"], ["t", "s"], ["d1", "d3"], ["d3", "t"]],
            [12.0, 1 / 12, 0.125, 48.0])

    def test_two_stars_joined_through_their_leaves(self):
        # Hidden sizes: a0..a4 are 1, 2, 4, 8, 16, and b0..b3 are 3, 6, 12, 24.
        size = {f"a{i}": 2.0**i for i in range(5)} | {f"b{i}": 3 * 2.0**i for i in range(4)}
        pairs = [["a0", f"a{i}"] for i in range(1, 5)] + [[f"b{i}", "b0"] for i in range(1, 4)]
        pairs.append(["b3", "a4"])
        queries = [[x, y] for x in size for y in size]
        self.check_all(pairs, [size[a] / size[b] for a, b in pairs], queries,
                       [size[x] / size[y] for x, y in queries])

    def test_conflict_that_appears_only_after_two_groups_join(self):
        pairs = [["a", "b"], ["c", "d"], ["a", "c"], ["b", "d"], ["d", "b"]]
        # The first three facts imply b / d = 1.5.
        self.assertIsNone(first_contradiction(pairs, [2.0, 3.0, 1.0, 1.5, 2 / 3]))
        self.assertEqual(first_contradiction(pairs, [2.0, 3.0, 1.0, 1.5, 1.5]), 4)
        self.assertEqual(first_contradiction(pairs, [2.0, 3.0, 1.0, 1.6, 2 / 3]), 3)

    def test_integer_too_large_for_a_double_changes_nothing(self):
        service = GrowingEquationService()
        service.add_equation("a", "b", 2)
        with self.assertRaises(OverflowError):
            service.add_equation("b", "z", 10**400)
        self.assertEqual([service.query("z", "z"), service.query("a", "b")], [-1.0, 2.0])

    def test_repeat_service_ignores_later_changes_to_its_input(self):
        equations, values = [["a", "b"]], [2.0]
        service = RepeatQueryService(equations, values)
        equations[0][0] = "z"
        values[0] = 9.0
        self.assertEqual(service.query("a", "b"), 2.0)
        self.assertEqual(service.query("z", "b"), -1.0)


class ValidationTests(unittest.TestCase):
    def assert_facts_rejected(self, equations, values, error=ValueError):
        for build in (lambda e, v: evaluate_queries(e, v, []), RepeatQueryService,
                      FixedEquationService, first_contradiction):
            with self.assertRaises(error):
                build(equations, values)

    def test_bad_values(self):
        for bad in (0, 0.0, -1.0, math.nan, math.inf, -math.inf, True, "2", None):
            with self.subTest(bad=bad):
                self.assert_facts_rejected([["a", "b"]], [bad])
                with self.assertRaises(ValueError):
                    GrowingEquationService().add_equation("a", "b", bad)

    def test_bad_equations(self):
        for bad in ("ab", ["a"], ["a", "b", "c"], ["", "b"], ["a", ""], [1, "b"], None):
            with self.subTest(bad=bad):
                self.assert_facts_rejected([bad], [2.0])

    def test_length_mismatch(self):
        self.assert_facts_rejected([["a", "b"]], [])
        self.assert_facts_rejected([], [1.0])

    def test_bad_queries(self):
        for bad in ("ab", ["a"], ["a", ""], ["", "a"], ["a", 1]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                evaluate_queries([["a", "b"]], [2.0], [bad])
        growing = GrowingEquationService()
        growing.add_equation("a", "b", 2.0)
        for service in (RepeatQueryService([["a", "b"]], [2.0]),
                        FixedEquationService([["a", "b"]], [2.0]), growing):
            for x, y in (("a", ""), ("", "a"), (1, "a"), ("a", None)):
                with self.assertRaises(ValueError):
                    service.query(x, y)

    def test_ratio_outside_the_float_range(self):
        self.assert_facts_rejected([["a", "b"]], [1e-310], OverflowError)
        for way in ALL_WAYS:
            for value in (1e200, 1e-200):
                with self.subTest(way=way.__name__), self.assertRaises(OverflowError):
                    way([["a", "b"], ["b", "c"]], [value, value], [["a", "c"]])


class RepeatQueryTests(Base):
    EQUATIONS = [["a", "b"], ["b", "c"], ["x", "y"]]
    VALUES = [2.0, 3.0, 7.0]

    def test_repeat_is_not_computed_again(self):
        service = RepeatQueryService(self.EQUATIONS, self.VALUES)
        self.assert_ratios([service.query("a", "c") for _ in range(5)], [6.0] * 5)
        self.assertEqual(service.computed_count, 1)

    def test_unlinked_known_names_are_saved_too(self):
        service = RepeatQueryService(self.EQUATIONS, self.VALUES)
        self.assertEqual([service.query("a", "x") for _ in range(3)], [-1.0] * 3)
        self.assertEqual(service.computed_count, 1)

    def test_two_directions_are_two_pairs(self):
        service = RepeatQueryService(self.EQUATIONS, self.VALUES)
        self.assert_ratios([service.query("a", "b"), service.query("b", "a")], [2.0, 0.5])
        self.assertEqual(service.computed_count, 2)

    def test_drops_the_least_recently_asked_pair(self):
        service = RepeatQueryService(self.EQUATIONS, self.VALUES, 2)
        service.query("a", "b")
        service.query("b", "c")
        service.query("a", "b")  # refreshes this pair
        self.assertEqual(service.computed_count, 2)
        service.query("a", "c")  # drops b / c
        self.assertEqual(service.computed_count, 3)
        service.query("a", "b")
        self.assertEqual(service.computed_count, 3)
        self.assert_ratios([service.query("b", "c")], [3.0])
        self.assertEqual(service.computed_count, 4)

    def test_unknown_and_same_name_queries_take_no_room(self):
        service = RepeatQueryService(self.EQUATIONS, self.VALUES, 1)
        service.query("a", "b")
        for i in range(10):
            self.assertEqual(service.query("a", f"junk{i}"), -1.0)
            self.assertEqual(service.query("c", "c"), 1.0)
        service.query("a", "b")
        self.assertEqual(service.computed_count, 1)

    def test_bad_limit(self):
        for bad in (0, -1, 1.5, True, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                RepeatQueryService([], [], bad)


class FixedEquationTests(Base):
    def test_many_queries_on_a_long_chain(self):
        size = 20_000
        service = FixedEquationService(
            [[f"v{i}", f"v{i + 1}"] for i in range(size)], [1.0] * size)
        rng = random.Random(1)
        for _ in range(50_000):
            x, y = rng.randint(0, size), rng.randint(0, size)
            self.assertEqual(service.query(f"v{x}", f"v{y}"), 1.0)

    def test_later_changes_to_the_input_lists_have_no_effect(self):
        equations, values = [["a", "b"]], [2.0]
        service = FixedEquationService(equations, values)
        equations[0][0] = "z"
        values[0] = 9.0
        self.assertEqual(service.query("a", "b"), 2.0)
        self.assertEqual(service.query("z", "b"), -1.0)


class GrowingEquationTests(Base):
    def test_answers_change_as_facts_arrive(self):
        service = GrowingEquationService()
        self.assertEqual(service.query("a", "a"), -1.0)
        self.assertTrue(service.add_equation("a", "b", 2.0))
        self.assertTrue(service.add_equation("c", "d", 5.0))
        self.assertEqual(service.query("a", "d"), -1.0)
        self.assertTrue(service.add_equation("b", "c", 3.0))
        self.assert_ratios([service.query("a", "d"), service.query("d", "a")],
                           [30.0, 1 / 30])

    def test_implied_fact_returns_false(self):
        service = GrowingEquationService()
        service.add_equation("a", "b", 2.0)
        service.add_equation("b", "c", 3.0)
        self.assertFalse(service.add_equation("a", "c", 6.0))
        self.assertFalse(service.add_equation("c", "a", 1 / 6))
        self.assertFalse(service.add_equation("a", "a", 1.0))

    def test_first_self_equation_is_new(self):
        service = GrowingEquationService()
        self.assertTrue(service.add_equation("a", "a", 1.0))
        self.assertFalse(service.add_equation("a", "a", 1.0))
        self.assertEqual(service.query("a", "a"), 1.0)

    def test_rejected_fact_changes_nothing(self):
        service = GrowingEquationService()
        service.add_equation("a", "b", 2.0)
        with self.assertRaises(ValueError):
            service.add_equation("a", "b", 3.0)
        with self.assertRaises(ValueError):
            service.add_equation("z", "z", 2.0)
        self.assertEqual(service.query("a", "b"), 2.0)
        self.assertEqual(service.query("z", "z"), -1.0)

    def test_out_of_range_value_changes_nothing(self):
        service = GrowingEquationService()
        service.add_equation("a", "b", 2.0)
        with self.assertRaises(OverflowError):
            service.add_equation("b", "z", 1e-310)
        self.assertEqual(service.query("z", "z"), -1.0)
        self.assertEqual(service.query("a", "b"), 2.0)

    def test_failed_link_keeps_earlier_answers(self):
        # Linking b to c would imply a / d = 1e600. The link may fail at once,
        # or the query for a / d may fail, but earlier answers must survive.
        for facts in ([("a", "b"), ("c", "d")], [("c", "d"), ("a", "b")],
                      [("a", "b"), ("a", "b2"), ("c", "d")],
                      [("a", "b"), ("c", "d"), ("c2", "d")]):
            service = GrowingEquationService()
            for a, b in facts:
                service.add_equation(a, b, 1e200)
            with self.subTest(facts=facts), self.assertRaises(OverflowError):
                service.add_equation("b", "c", 1e200)
                service.query("a", "d")
            for a, b in facts:
                self.assertTrue(math.isclose(service.query(a, b), 1e200))


class ContradictionTests(unittest.TestCase):
    def test_cases(self):
        loop = [["a", "b"], ["b", "c"], ["a", "c"]]
        self.assertIsNone(first_contradiction([], []))
        self.assertIsNone(first_contradiction(loop, [2.0, 3.0, 6.0]))
        self.assertEqual(first_contradiction(loop, [2.0, 3.0, 5.0]), 2)
        self.assertEqual(first_contradiction([["a", "a"]], [2.0]), 0)
        self.assertEqual(
            first_contradiction([["a", "b"], ["b", "a"], ["a", "b"]], [2.0, 2.0, 9.0]), 1)

    def test_tolerance(self):
        pair = [["a", "b"], ["a", "b"]]
        self.assertIsNone(first_contradiction(pair, [1.0, 1.0 + 5e-10]))
        self.assertEqual(first_contradiction(pair, [1.0, 1.0 + 2e-9]), 1)

    def test_bad_input_is_an_error_and_not_a_conflict(self):
        with self.assertRaises(ValueError):
            first_contradiction([["a", "b"], ["a", "b"]], [2.0, 0.0])


class RandomTests(Base):
    def test_against_brute_force(self):
        rng = random.Random(46)
        for _ in range(600):
            names = [f"n{i}" for i in range(rng.randint(1, 8))]
            hidden = {name: rng.randint(1, 30) for name in names}
            links = [[rng.choice(names), rng.choice(names)]
                     for _ in range(rng.randint(0, 9))]
            values = [hidden[a] / hidden[b] for a, b in links]
            queries = [[x, y] for x in names for y in names]
            rng.shuffle(queries)
            expected = brute_force(names, links, hidden, queries)
            self.check_all(links, values, queries, expected)
            self.assertIsNone(first_contradiction(links, values))

    def test_interleaved_growth(self):
        rng = random.Random(399)
        for _ in range(100):
            names = [f"n{i}" for i in range(10)]
            hidden = {name: rng.randint(1, 30) for name in names}
            service, links = GrowingEquationService(), []
            for _ in range(15):
                a, b = rng.choice(names), rng.choice(names)
                service.add_equation(a, b, hidden[a] / hidden[b])
                links.append([a, b])
                queries = [[rng.choice(names), rng.choice(names)] for _ in range(6)]
                self.assert_ratios([service.query(x, y) for x, y in queries],
                                   brute_force(names, links, hidden, queries))


if __name__ == "__main__":
    unittest.main()
