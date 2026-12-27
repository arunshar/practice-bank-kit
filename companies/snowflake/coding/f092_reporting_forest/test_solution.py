import io
import itertools
import random
import unittest

from solution import (
    iter_forest_lines,
    main,
    parse_pairs,
    reporting_forest,
    reports_under,
    run,
)

SOURCE_INPUT = (
    "6\nAlice Bob\nCarol Bob\nBob David\nEve David\nFrank Grace\nHenry Grace\n"
)
SOURCE_OUTPUT = (
    "David\n  Bob\n    Alice\n    Carol\n  Eve\nGrace\n  Frank\n  Henry\n"
)
SOURCE_PAIRS = [
    ("Alice", "Bob"), ("Carol", "Bob"), ("Bob", "David"),
    ("Eve", "David"), ("Frank", "Grace"), ("Henry", "Grace"),
]


def slow_lines(pairs, name, depth):
    """Brute force: rescan every pair to find the reports of one person."""
    lines = ["  " * depth + name]
    for child in sorted({e for e, m in pairs if m == name}):
        lines += slow_lines(pairs, child, depth + 1)
    return lines


def slow_forest(pairs):
    employees = {e for e, _ in pairs}
    lines = []
    for root in sorted({m for _, m in pairs} - employees):
        lines += slow_lines(pairs, root, 0)
    return lines


def random_pairs(rng):
    alphabet = "aAbB19_"
    names = set()
    size = rng.randint(2, 14)
    while len(names) < size:
        names.add("".join(rng.choice(alphabet) for _ in range(rng.randint(1, 3))))
    order = sorted(names)
    rng.shuffle(order)
    pairs = []
    for i in range(1, size):
        if rng.random() < 0.8:
            pairs.append((order[i], order[rng.randrange(i)]))
    if pairs and rng.random() < 0.3:
        pairs.append(rng.choice(pairs))
    rng.shuffle(pairs)
    return pairs


class ExampleTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(run(SOURCE_INPUT), SOURCE_OUTPUT)
        self.assertEqual(
            reporting_forest(SOURCE_PAIRS), SOURCE_OUTPUT.splitlines()
        )

    def test_string_order(self):
        self.assertEqual(
            run("3\nemp2 boss\nemp10 boss\nZed boss\n"),
            "boss\n  Zed\n  emp10\n  emp2\n",
        )

    def test_roots_are_ordered(self):
        self.assertEqual(
            reporting_forest([("x", "b"), ("y", "a"), ("z", "C")]),
            ["C", "  z", "a", "  y", "b", "  x"],
        )

    def test_main_uses_streams(self):
        sink = io.StringIO()
        main(io.StringIO(SOURCE_INPUT), sink)
        self.assertEqual(sink.getvalue(), SOURCE_OUTPUT)


class EdgeTests(unittest.TestCase):
    def test_single_pair(self):
        self.assertEqual(reporting_forest([("a", "b")]), ["b", "  a"])

    def test_empty(self):
        self.assertEqual(reporting_forest([]), [])
        self.assertEqual(run("0\n"), "")

    def test_repeated_pair_counts_once(self):
        self.assertEqual(reporting_forest([("a", "b"), ("a", "b")]), ["b", "  a"])

    def test_two_managers(self):
        with self.assertRaises(ValueError):
            reporting_forest([("a", "b"), ("a", "c")])

    def test_cycles(self):
        for pairs in (
            [("a", "a")],
            [("a", "b"), ("b", "a")],
            [("a", "b"), ("b", "c"), ("c", "a")],
            # A valid tree next to a cycle must not hide the cycle.
            [("x", "root"), ("a", "b"), ("b", "a"), ("d", "a")],
        ):
            with self.assertRaises(ValueError, msg=pairs):
                reporting_forest(pairs)

    def test_bad_names(self):
        for bad in ("", " ", "a b", "a\tb", "a\n"):
            for pair in ((bad, "m"), ("e", bad)):
                with self.assertRaises(ValueError, msg=pair):
                    reporting_forest([pair])

    def test_errors_raise_at_the_call(self):
        with self.assertRaises(ValueError):
            iter_forest_lines([("a", "a")])


class ParseTests(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse_pairs("2\r\na b\r\n c  b \r\n\r\n"),
                         [("a", "b"), ("c", "b")])
        self.assertEqual(parse_pairs("1\na b"), [("a", "b")])

    def test_bad_input(self):
        for text in (
            "", "\n", "x\na b\n", "-1\n", "+1\na b\n", "1.0\na b\n",
            "\u0661\na b\n",  # an Arabic-Indic digit one
            "2\na b\n", "1\na b\nc d\n", "1\na\n", "1\na b c\n",
            "2\na b\n\nc d\n",
        ):
            with self.assertRaises(ValueError, msg=repr(text)):
                parse_pairs(text)


class SubtreeTests(unittest.TestCase):
    def test_middle_leaf_and_root(self):
        self.assertEqual(
            reports_under(SOURCE_PAIRS, "Bob"), ["Bob", "  Alice", "  Carol"]
        )
        self.assertEqual(reports_under(SOURCE_PAIRS, "Eve"), ["Eve"])
        self.assertEqual(
            reports_under(SOURCE_PAIRS, "Grace"), ["Grace", "  Frank", "  Henry"]
        )

    def test_accepts_a_one_pass_iterable(self):
        self.assertEqual(reports_under(iter(SOURCE_PAIRS), "Eve"), ["Eve"])

    def test_unknown_or_invalid(self):
        for name in ("Zoe", "", "bob"):
            with self.assertRaises(ValueError, msg=name):
                reports_under(SOURCE_PAIRS, name)
        with self.assertRaises(ValueError):
            reports_under([("a", "a")], "a")


class ScaleTests(unittest.TestCase):
    def test_deep_chain(self):
        depth = 3000
        pairs = [(f"p{i + 1}", f"p{i}") for i in range(depth)]
        lines = reporting_forest(pairs)
        self.assertEqual(len(lines), depth + 1)
        self.assertEqual(lines[-1], "  " * depth + f"p{depth}")

    def test_longest_chain_starts_without_building_everything(self):
        pairs = [(f"p{i + 1}", f"p{i}") for i in range(200_000)]
        first = list(itertools.islice(iter_forest_lines(pairs), 3))
        self.assertEqual(first, ["p0", "  p1", "    p2"])

    def test_wide_tree(self):
        pairs = [(f"e{i:06d}", "boss") for i in range(200_000)]
        pairs.reverse()
        lines = reporting_forest(pairs)
        self.assertEqual(len(lines), 200_001)
        self.assertEqual(lines[1], "  e000000")
        self.assertEqual(lines[-1], "  e199999")


class AdversarialTests(unittest.TestCase):
    def test_labels_that_look_like_numbers_stay_strings(self):
        # "-1" and "0" are names. A non-ASCII name sorts by code point.
        pairs = [("\u00e9", "z"), ("e", "z"), ("-1", "0"), ("0", "z")]
        self.assertEqual(
            reporting_forest(pairs),
            ["z", "  0", "    -1", "  e", "  \u00e9"],
        )

    def test_count_with_a_superscript_digit(self):
        # "\u00b2".isdigit() is true, so isdigit alone would not reject it.
        with self.assertRaises(ValueError):
            parse_pairs("\u00b2\na b\nc b\n")

    def test_unknown_name_on_empty_input(self):
        with self.assertRaises(ValueError):
            reports_under([], "a")


class SmallCycleTests(unittest.TestCase):
    def test_small_cycle_beside_many_trees(self):
        # The cycle has fewer people than there are top-level managers.
        pairs = [("x", "r1"), ("y", "r2"), ("z", "r3"), ("a", "b"), ("b", "a")]
        with self.assertRaises(ValueError):
            reporting_forest(pairs)
        with self.assertRaises(ValueError):
            reporting_forest([("x", "r1"), ("y", "r2"), ("a", "a")])


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(92)
        for _ in range(600):
            pairs = random_pairs(rng)
            self.assertEqual(reporting_forest(pairs), slow_forest(pairs), pairs)
            if pairs:
                name = rng.choice(rng.choice(pairs))
                self.assertEqual(
                    reports_under(pairs, name), slow_lines(pairs, name, 0), pairs
                )


if __name__ == "__main__":
    unittest.main()
