import math
import random
import unittest
from fractions import Fraction

from solution import (
    MAX_FACTOR,
    MOD,
    NOT_CONVERTIBLE,
    UnitConverter,
    base_unit_amounts,
    convert_queries,
    format_multiplier,
    modular_ratio_queries,
    solve_conversion_text,
)

SOURCE_TEXT = """4
m cm 100
km m 1000
celsius fahrenheit 1.8
fahrenheit rankine 1
5
km cm
cm km
celsius rankine
m celsius
meter meter
"""


def name_of(index):
    """Spell an index with letters only, so that it is a legal unit name."""
    letters = ""
    index += 1
    while index:
        index, digit = divmod(index - 1, 26)
        letters = chr(97 + digit) + letters
    return letters


def random_tree(rng, n, top):
    """Return shuffled conversions of a random tree with shuffled labels."""
    labels = list(range(1, n))
    rng.shuffle(labels)
    labels = [0] + labels
    edges = [
        [labels[rng.randrange(i)], labels[i], rng.randint(1, top)]
        for i in range(1, n)
    ]
    rng.shuffle(edges)
    return edges


def brute_amounts(n, conversions):
    """Exact integers, found by scanning all conversions until nothing changes."""
    exact = {0: 1}
    while len(exact) < n:
        for source, target, factor in conversions:
            if source in exact:
                exact[target] = exact[source] * factor
    return [exact[i] for i in range(n)]


def brute_convert(relations, source, target):
    """Exact fraction by spreading from source, or None."""
    if not any(source in (a, b) for a, b, _ in relations):
        return None
    known = {source: Fraction(1)}
    changed = True
    while changed:
        changed = False
        for a, b, factor in relations:
            if a in known and b not in known:
                known[b] = known[a] * factor
                changed = True
            elif b in known and a not in known:
                known[a] = known[b] / factor
                changed = True
    return known.get(target)


class Checks(unittest.TestCase):
    def assertClose(self, got, want):
        self.assertTrue(math.isclose(got, want, rel_tol=1e-9), f"{got} != {want}")


class BaseUnitAmountsTest(Checks):
    def test_source_example(self):
        self.assertEqual(
            base_unit_amounts(4, [[0, 1, 2], [1, 2, 3], [1, 3, 5]]), [1, 2, 6, 10])

    def test_single_unit(self):
        self.assertEqual(base_unit_amounts(1, []), [1])

    def test_conversions_in_any_order(self):
        self.assertEqual(
            base_unit_amounts(4, [[1, 3, 5], [2, 1, 7], [0, 2, 3]]), [1, 21, 3, 105])

    def test_modulo_is_applied(self):
        top = 10 ** 9
        self.assertEqual(
            base_unit_amounts(3, [[0, 1, top], [1, 2, top]]), [1, top, 49])

    def test_deep_chain(self):
        n = 100_000
        got = base_unit_amounts(n, [[i, i + 1, 2] for i in range(n - 1)])
        self.assertEqual(got[-1], pow(2, n - 1, MOD))

    def test_bad_input(self):
        cases = [
            (0, []),
            (-1, []),
            (2, []),
            (2, [[0, 1, 2], [0, 1, 2]]),
            (2, [[0, -1, 2]]),
            (2, [[-2, 1, 2]]),
            (2, [[0, 2, 2]]),
            (2, [[2, 1, 2]]),
            (2, [[0, 1, 0]]),
            (2, [[0, 1, -3]]),
            (2, [[0, 1, MAX_FACTOR + 1]]),
            (2, [[0, 1, 1.5]]),
            (2, [[1, 0, 2]]),               # points toward unit 0
            (3, [[0, 1, 2], [0, 1, 2]]),    # unit 2 is missing
            (3, [[1, 2, 2], [2, 1, 2]]),    # cycle away from unit 0
            (2, [[0, 0, 1]]),
        ]
        for n, conversions in cases:
            with self.subTest(n=n, conversions=conversions):
                with self.assertRaises(ValueError):
                    base_unit_amounts(n, conversions)

    def test_largest_factor_is_accepted(self):
        self.assertEqual(base_unit_amounts(2, [[0, 1, MAX_FACTOR]]), [1, MAX_FACTOR])

    def test_random_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(300):
            n = rng.randint(1, 12)
            edges = random_tree(rng, n, rng.choice([5, 10 ** 9]))
            want = [value % MOD for value in brute_amounts(n, edges)]
            self.assertEqual(base_unit_amounts(n, edges), want)


class ModularRatioQueriesTest(unittest.TestCase):
    EDGES = [[0, 1, 2], [1, 2, 3], [1, 3, 5]]

    def test_whole_and_fractional_ratios(self):
        got = modular_ratio_queries(4, self.EDGES, [[0, 2], [1, 3], [2, 2], [2, 3], [1, 0]])
        self.assertEqual(got[:3], [6, 5, 1])
        self.assertEqual(got[3] * 3 % MOD, 5)     # 1 unit 2 = 5/3 unit 3
        self.assertEqual(got[4], 500_000_004)     # one half

    def test_no_queries(self):
        self.assertEqual(modular_ratio_queries(4, self.EDGES, []), [])

    def test_bad_query_label(self):
        for query in ([-1, 0], [0, -1], [4, 0], [0, 4]):
            with self.subTest(query=query), self.assertRaises(ValueError):
                modular_ratio_queries(4, self.EDGES, [query])

    def test_random_against_exact_fractions(self):
        rng = random.Random(11)
        for _ in range(150):
            n = rng.randint(1, 10)
            edges = random_tree(rng, n, 10 ** 9)
            exact = brute_amounts(n, edges)
            queries = [[a, b] for a in range(n) for b in range(n)]
            got = modular_ratio_queries(n, edges, queries)
            for (a, b), value in zip(queries, got):
                ratio = Fraction(exact[b], exact[a])
                self.assertTrue(0 <= value < MOD)
                self.assertEqual(
                    value * ratio.denominator % MOD, ratio.numerator % MOD)


class ConvertQueriesTest(Checks):
    RELATIONS = [
        ("m", "cm", 100.0), ("km", "m", 1000.0),
        ("celsius", "fahrenheit", 1.8), ("fahrenheit", "rankine", 1.0),
    ]

    def ask(self, relations, queries):
        return convert_queries(relations, queries)

    def test_source_example(self):
        got = self.ask(self.RELATIONS, [
            ("km", "cm"), ("cm", "km"), ("celsius", "rankine"),
            ("m", "celsius"), ("meter", "meter")])
        for value, want in zip(got, [100000, 0.00001, 1.8, -1, -1]):
            self.assertClose(value, want)
        self.assertEqual(len(got), 5)

    def test_same_unit(self):
        self.assertEqual(
            self.ask(self.RELATIONS, [("m", "m"), ("mile", "mile")]),
            [1.0, NOT_CONVERTIBLE])

    def test_one_unknown_unit(self):
        self.assertEqual(
            self.ask(self.RELATIONS, [("m", "mile"), ("mile", "m")]),
            [NOT_CONVERTIBLE] * 2)

    def test_no_relations(self):
        self.assertEqual(self.ask([], [("m", "m")]), [NOT_CONVERTIBLE])
        self.assertEqual(self.ask(self.RELATIONS, []), [])

    def test_names_are_case_sensitive(self):
        self.assertEqual(self.ask(self.RELATIONS, [("M", "cm")]), [NOT_CONVERTIBLE])

    def test_repeated_reversed_and_self_relations(self):
        relations = [("a", "b", 4), ("a", "b", 4), ("b", "a", 0.25), ("z", "z", 1)]
        got = self.ask(relations, [("a", "b"), ("b", "a"), ("z", "z"), ("z", "a")])
        self.assertEqual(got, [4.0, 0.25, 1.0, NOT_CONVERTIBLE])

    def test_long_chain_whose_total_leaves_the_float_range(self):
        size = 10_000
        names = [name_of(i) for i in range(size + 1)]
        relations = [(names[i], names[i + 1], 1000.0) for i in range(size)]
        queries = [(names[i], names[i + 1]) for i in range(size)]
        got = self.ask(relations, queries + [
            (names[size], names[size - 2]),
            (names[0], names[size]), (names[size], names[0])])
        for value in got[:size]:
            self.assertClose(value, 1000.0)
        self.assertClose(got[size], 1e-6)
        self.assertEqual(got[size + 1:], [math.inf, 0.0])

    def test_partial_product_may_overflow(self):
        relations = [("a", "b", 1e300), ("b", "c", 1e300), ("c", "d", 1e-300)]
        self.assertClose(self.ask(relations, [("a", "d")])[0], 1e300)

    def test_smallest_and_largest_float_factors(self):
        # 5e-324 is the smallest positive float, and its reciprocal is not a float.
        relations = [("a", "b", 5e-324), ("b", "c", 1.7e308), ("d", "c", 5e-324)]
        got = self.ask(relations, [("a", "b"), ("a", "d"), ("d", "a"), ("b", "a")])
        self.assertEqual(got[0], 5e-324)
        self.assertClose(got[1], 1.7e308)
        self.assertClose(got[2] * 1.7e308, 1.0)
        self.assertEqual(got[3], math.inf)

    def test_factors_of_one_keep_systems_apart(self):
        # Every amount is 1, so only the system number can separate a from c.
        relations = [("a", "b", 1), ("c", "d", 1)]
        got = self.ask(relations, [("a", "c"), ("d", "b"), ("b", "a")])
        self.assertEqual(got, [NOT_CONVERTIBLE, NOT_CONVERTIBLE, 1.0])

    def test_bad_factor_or_name(self):
        for factor in (0, -1.0, math.inf, math.nan, 10 ** 400):
            with self.subTest(factor=factor), self.assertRaises(ValueError):
                self.ask([("a", "b", factor)], [])
        for name in ("", "m2", "\u00b5m", "a b"):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    self.ask([(name, "b", 2)], [])
                with self.assertRaises(ValueError):
                    self.ask([("b", name, 2)], [])
                with self.assertRaises(ValueError):
                    self.ask([], [(name, "b")])
                with self.assertRaises(ValueError):
                    self.ask([], [("b", name)])

    def test_random_against_brute_force(self):
        rng = random.Random(23)
        for _ in range(250):
            count = rng.randint(2, 8)
            names = [name_of(i) for i in range(count)]
            # Hidden sizes make every relation, cycles included, consistent.
            size = {u: Fraction(rng.randint(1, 50), rng.randint(1, 50)) for u in names}
            exact = []
            for _ in range(rng.randint(0, 9)):
                a, b = rng.choice(names), rng.choice(names)
                exact.append((a, b, size[a] / size[b]))
            queries = [(a, b) for a in names for b in names]
            got = self.ask([(a, b, float(f)) for a, b, f in exact], queries)
            self.assertEqual(len(got), len(queries))
            for (a, b), value in zip(queries, got):
                want = brute_convert(exact, a, b)
                self.assertClose(value, -1.0 if want is None else float(want))


class UnitConverterTest(ConvertQueriesTest):
    """Run every convert_queries test on the class, then its own tests."""

    def ask(self, relations, queries):
        converter = UnitConverter()
        for a, b, factor in relations:
            self.assertTrue(converter.add_relation(a, b, factor))
        return [converter.convert(a, b) for a, b in queries]

    def test_queries_between_relations(self):
        converter = UnitConverter()
        self.assertEqual(converter.convert("a", "d"), NOT_CONVERTIBLE)
        converter.add_relation("a", "b", 2)
        converter.add_relation("c", "d", 5)
        self.assertEqual(converter.convert("a", "d"), NOT_CONVERTIBLE)
        converter.add_relation("d", "b", 4)
        self.assertClose(converter.convert("a", "d"), 0.5)
        self.assertClose(converter.convert("c", "a"), 10)

    def test_contradiction_changes_nothing(self):
        converter = UnitConverter()
        converter.add_relation("a", "b", 2)
        converter.add_relation("b", "c", 3)
        self.assertFalse(converter.add_relation("a", "c", 7))
        self.assertFalse(converter.add_relation("c", "a", 6))
        self.assertTrue(converter.add_relation("c", "a", 1 / 6))
        self.assertClose(converter.convert("a", "c"), 6)

    def test_self_relation(self):
        converter = UnitConverter()
        self.assertFalse(converter.add_relation("a", "a", 2))
        self.assertEqual(converter.convert("a", "a"), NOT_CONVERTIBLE)
        self.assertTrue(converter.add_relation("a", "a", 1))
        self.assertEqual(converter.convert("a", "a"), 1.0)


class TextTest(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(
            solve_conversion_text(SOURCE_TEXT), "100000\n0.00001\n1.8\n-1\n-1")

    def test_zero_relations(self):
        self.assertEqual(solve_conversion_text("0\n1\nm m\n"), "-1")

    def test_number_shapes(self):
        self.assertEqual(
            solve_conversion_text("3 a b 2. c d .5 e f 1.5e2 3 a b c d e f"),
            "2\n0.5\n150")

    def test_malformed(self):
        for text in (
            "", "1", "1 a b", "1 a b 2", "0 1 a", "0 1 a b c", "-1 0",
            "\u0661 a b 2 0", "1 a b \u0662 0", "1 a b 1_0 0", "1 a b nan 0",
            "1 a b -2 0", "1 a b 0 0", "1 a1 b 2 0", "x 0",
        ):
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve_conversion_text(text)

    def test_format(self):
        cases = {
            100000.0: "100000", 0.00001: "0.00001", 1.8000000000000003: "1.8",
            -1.0: "-1", 1.0: "1", 1 / 3: "0.3333333333", 1e20: "1" + "0" * 20,
            0.0: "0", math.inf: "inf",
        }
        for value, want in cases.items():
            with self.subTest(value=value):
                self.assertEqual(format_multiplier(value), want)


if __name__ == "__main__":
    unittest.main()
