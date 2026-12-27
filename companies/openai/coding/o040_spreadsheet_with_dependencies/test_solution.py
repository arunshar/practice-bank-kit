"""Tests for o040. Every expected value is a literal or comes from the brute force below."""
import random
import unittest

from solution import (CYCLE_TEXT, DIVISION_TEXT, OVERFLOW_TEXT, CycleError, OpenSheet,
                      ReadHeavySheet, WriteHeavySheet, evaluate_sheet)

# Factories, so that nothing is built at import time.
ALL_SHEETS = (OpenSheet, ReadHeavySheet, WriteHeavySheet)
REFUSING_SHEETS = (ReadHeavySheet, WriteHeavySheet)


# ---------------------------------------------------------------- brute force
# A formula is a tree: ("num", x), ("ref", name), ("neg", t) or (operator, left, right).

RANK = {"+": 1, "-": 1, "*": 2, "/": 2, "neg": 3, "num": 4, "ref": 4}


def show(tree, rng):
    """Write a tree as text with only the parentheses that it needs."""
    kind = tree[0]
    if kind == "num":
        return tree[1]
    if kind == "ref":
        return tree[1]

    def wrap(child, needs):
        text = show(child, rng)
        return "(" + text + ")" if needs else text

    if kind == "neg":
        return "-" + wrap(tree[1], RANK[tree[1][0]] < 3)
    gap = rng.choice(("", " "))
    left = wrap(tree[1], RANK[tree[1][0]] < RANK[kind])
    right = wrap(tree[2], RANK[tree[2][0]] <= RANK[kind])
    return left + gap + kind + gap + right


def names_in(tree):
    if tree[0] == "ref":
        return {tree[1]}
    if tree[0] == "num":
        return set()
    return set().union(*(names_in(child) for child in tree[1:]))


def reaches_cycle(sheet, name, path=()):
    if name in path:
        return True
    content = sheet.get(name, 0.0)
    if isinstance(content, float):
        return False
    return any(reaches_cycle(sheet, ref, path + (name,)) for ref in names_in(content))


def brute_value(sheet, name):
    content = sheet.get(name, 0.0)
    return content if isinstance(content, float) else brute_tree(sheet, content)


def brute_tree(sheet, tree):
    kind = tree[0]
    if kind == "num":
        return float(tree[1])
    if kind == "ref":
        return brute_value(sheet, tree[1])
    if kind == "neg":
        return -brute_tree(sheet, tree[1])
    left = brute_tree(sheet, tree[1])
    right = brute_tree(sheet, tree[2])
    if kind == "+":
        return left + right
    if kind == "-":
        return left - right
    if kind == "*":
        return left * right
    return left / right


def random_tree(rng, names, depth):
    roll = rng.random()
    if depth == 0 or roll < 0.2:
        if rng.random() < 0.7:
            return ("ref", rng.choice(names))
        return ("num", rng.choice(("0", "1", "2", "0.5", "3")))
    if roll < 0.3:
        return ("neg", random_tree(rng, names, depth - 1))
    return (rng.choice("+-*/"), random_tree(rng, names, depth - 1),
            random_tree(rng, names, depth - 1))


def read(sheet, name):
    """The value, or the name of the error that the read raises."""
    try:
        return sheet.get_cell(name)
    except CycleError:
        return "cycle"
    except ZeroDivisionError:
        return "zero"


def expected(model, name):
    if reaches_cycle(model, name):
        return "cycle"
    try:
        return brute_value(model, name)
    except ZeroDivisionError:
        return "zero"


class Shared(unittest.TestCase):
    """Rules that hold for the base problem and for both variants."""

    def each(self):
        for make in ALL_SHEETS:
            with self.subTest(sheet=make.__name__):
                yield make()

    def test_example_1_values_and_one_formula(self):
        for sheet in self.each():
            sheet.set_cell("A1", 10)
            sheet.set_cell("B1", 4)
            sheet.set_formula("C1", "A1 + B1 * 2")
            self.assertEqual(sheet.get_cell("A1"), 10)
            self.assertEqual(sheet.get_cell("C1"), 18)

    def test_example_2_nested_formula_follows_a_change(self):
        for sheet in self.each():
            sheet.set_cell("A1", 10)
            sheet.set_cell("B1", 4)
            sheet.set_formula("C1", "A1 + B1 * 2")
            sheet.set_formula("D1", "C1 / B1 - A1")
            self.assertEqual(sheet.get_cell("D1"), -5.5)
            sheet.set_cell("B1", 5)
            self.assertEqual(sheet.get_cell("C1"), 20)
            self.assertEqual(sheet.get_cell("D1"), -6)

    def test_example_3_repeated_references_are_legal(self):
        for sheet in self.each():
            sheet.set_cell("A1", 10)
            sheet.set_formula("E1", "A1 * A1 + A1")
            sheet.set_formula("F1", "E1 - E1 + A1")
            self.assertEqual(sheet.get_cell("E1"), 110)
            self.assertEqual(sheet.get_cell("F1"), 10)

    def test_two_routes_to_one_cell_are_not_a_cycle(self):
        for sheet in self.each():
            sheet.set_cell("A1", 3)
            sheet.set_formula("L1", "A1 + 1")
            sheet.set_formula("R1", "A1 * 2")
            sheet.set_formula("T1", "L1 + R1")
            self.assertEqual(sheet.get_cell("T1"), 10)
            sheet.set_cell("A1", 4)
            self.assertEqual(sheet.get_cell("T1"), 13)

    def test_example_5_unset_cells_and_division_by_zero(self):
        for sheet in self.each():
            self.assertEqual(sheet.get_cell("Z9"), 0)
            sheet.set_formula("Q1", "7 / Z9")
            sheet.set_formula("Q2", "Q1 * 0")
            for name in ("Q1", "Q2", "Q1"):
                with self.assertRaises(ZeroDivisionError):
                    sheet.get_cell(name)
            sheet.set_cell("Z9", 2)
            self.assertEqual(sheet.get_cell("Q1"), 3.5)
            self.assertEqual(sheet.get_cell("Q2"), 0)

    def test_a_formula_may_come_before_its_inputs(self):
        for sheet in self.each():
            sheet.set_formula("C1", "B1 + 1")
            self.assertEqual(sheet.get_cell("C1"), 1)
            sheet.set_formula("B1", "A1 * 2")
            sheet.set_cell("A1", 5)
            self.assertEqual(sheet.get_cell("C1"), 11)

    def test_values_come_back_as_floats(self):
        for sheet in self.each():
            sheet.set_cell("A1", 3)
            sheet.set_formula("B1", "A1")
            for name in ("A1", "B1", "UNSET1"):
                self.assertIsInstance(sheet.get_cell(name), float)

    def test_precedence_grouping_and_signs(self):
        cases = {
            "2 + 3 * 4": 14, "(2 + 3) * 4": 20, "8 - 3 - 2": 3, "8 - (3 - 2)": 7,
            "8 / 4 / 2": 1, "8 / (4 / 2)": 4, "8 / 4 * 2": 4, "2 - 3 + 4": 3,
            "-3 + 5": 2, "2 * -3": -6, "2--3": 5, "--4": 4, "-(1 + 2) * 2": -6,
            "+7": 7, "6 / -3": -2, ".5 + 5.": 5.5, "=1+1": 2, "  = 1\t+ 1\n": 2,
            "((((9))))": 9, "7": 7, "0 / 5": 0, "2 - -(3)": 5,
        }
        for sheet in self.each():
            for text, value in cases.items():
                sheet.set_formula("A1", text)
                self.assertEqual(sheet.get_cell("A1"), value, text)

    def test_a_sign_after_an_operator_keeps_the_grouping(self):
        cases = {"2 - -3 * 4": 14, "8 / -2 / 2": -2, "-2 * -3 - -4": 10,
                 "1 - +2 - 3": -4, "- - (2 - 5) * 2": -6}
        for sheet in self.each():
            for text, value in cases.items():
                sheet.set_formula("A1", text)
                self.assertEqual(sheet.get_cell("A1"), value, text)

    def test_names(self):
        for sheet in self.each():
            sheet.set_cell("A1", 2)
            sheet.set_cell("A10", 3)
            sheet.set_cell("AA1", 4)
            sheet.set_cell("ZZZ1048577", 5)  # this sheet has no last column or row
            sheet.set_formula("T1", "A1 + 10*A10 + 100*AA1 + 1000*ZZZ1048577")
            self.assertEqual(sheet.get_cell("T1"), 5432)

    def test_bad_names_are_rejected_everywhere(self):
        bad = ("", "A", "1", "1A", "A 1", " A1", "A1 ", "A1\n", "A-1", "A.1", "A0", "A01", "A1B",
               "a1", "A$1", "\u00c91", "A\u0663", "A\u00b2", None, 5)
        for sheet in self.each():
            for name in bad:
                with self.assertRaises(ValueError, msg=repr(name)):
                    sheet.set_cell(name, 1)
                with self.assertRaises(ValueError, msg=repr(name)):
                    sheet.set_formula(name, "1")
                with self.assertRaises(ValueError, msg=repr(name)):
                    sheet.get_cell(name)

    def test_bad_values_keep_the_old_content(self):
        bad = (True, "5", None, float("nan"), float("inf"), float("-inf"), 10 ** 400)
        for sheet in self.each():
            sheet.set_cell("A1", 1)
            sheet.set_formula("B1", "A1 + 1")
            for value in bad:
                with self.assertRaises(ValueError):
                    sheet.set_cell("B1", value)
            sheet.set_cell("A1", 6)
            self.assertEqual(sheet.get_cell("B1"), 7)

    def test_bad_formulas_keep_the_old_content(self):
        bad = ("", "  ", "=", "==1", "1 +", "* 2", "1 2", "A1 B1", "2A1", "A1(1)", "(1)(2)",
               "(1", "1)", "()", "1 + ()", "1 * / 2", "1..2", ".", "1e3", "A1 ^ 2", "A1 % 2",
               "A", "a1", "A0", "A01", "A1B2", "A1:B2", "A\u0663",
               "\u0663", "2\u00b2", "9" * 400, None, 3)
        for sheet in self.each():
            sheet.set_cell("A1", 1)
            sheet.set_formula("B1", "A1 + 1")
            for text in bad:
                with self.assertRaises(ValueError, msg=repr(text)):
                    sheet.set_formula("B1", text)
            sheet.set_cell("A1", 6)
            self.assertEqual(sheet.get_cell("B1"), 7)

    def test_negative_zero_is_still_a_zero_divisor(self):
        for sheet in self.each():
            sheet.set_cell("Z1", -0.0)
            for text in ("7 / Z1", "7 / -0", "0 / (0 * -1)", "7 / -(3 - 3)"):
                sheet.set_formula("Q1", text)
                with self.assertRaises(ZeroDivisionError, msg=text):
                    sheet.get_cell("Q1")

    def test_overflow_is_an_error_and_not_infinity(self):
        for sheet in self.each():
            sheet.set_cell("A1", 1e308)
            for text in ("A1 * 10", "A1 + A1", "-A1 - A1", "A1 / 0.1"):
                sheet.set_formula("B1", text)
                with self.assertRaises(OverflowError, msg=text):
                    sheet.get_cell("B1")

    def test_first_error_from_the_left_wins(self):
        for sheet in self.each():
            sheet.set_formula("ZERO1", "1 / 0")
            sheet.set_cell("BIG1", 1e308)
            sheet.set_formula("OVER1", "BIG1 * 10")
            sheet.set_formula("X1", "ZERO1 + OVER1")
            sheet.set_formula("Y1", "OVER1 + ZERO1")
            with self.assertRaises(ZeroDivisionError):
                sheet.get_cell("X1")
            with self.assertRaises(OverflowError):
                sheet.get_cell("Y1")

    def test_overwriting_drops_the_old_references(self):
        for sheet in self.each():
            sheet.set_cell("A1", 1)
            sheet.set_cell("C1", 100)
            sheet.set_formula("B1", "A1 + 1")
            self.assertEqual(sheet.get_cell("B1"), 2)
            sheet.set_formula("B1", "C1 + 1")
            sheet.set_cell("A1", 50)
            self.assertEqual(sheet.get_cell("B1"), 101)
            sheet.set_cell("B1", 7)
            sheet.set_cell("C1", 0)
            self.assertEqual(sheet.get_cell("B1"), 7)
            sheet.set_formula("A1", "B1 * 2")  # B1 no longer reads A1, so this is no cycle
            self.assertEqual(sheet.get_cell("A1"), 14)

    def test_long_chain_and_deep_nesting(self):
        n = 20_000
        for sheet in self.each():
            sheet.set_cell("X1", 1)
            for row in range(2, n + 1):
                sheet.set_formula(f"X{row}", f"X{row - 1} + 1")
            self.assertEqual(sheet.get_cell(f"X{n}"), n)
            sheet.set_cell("X1", 5)
            self.assertEqual(sheet.get_cell(f"X{n}"), n + 4)
            sheet.set_formula("P1", "(" * n + "X1" + ")" * n)
            sheet.set_formula("M1", "-" * n + "X1")
            self.assertEqual(sheet.get_cell("P1"), 5)
            self.assertEqual(sheet.get_cell("M1"), 5)

    def test_shared_inputs_do_not_multiply_the_work(self):
        # Each level reads the level below twice through two cells, so the number of
        # routes doubles 60 times.
        for sheet in self.each():
            sheet.set_cell("S1", 1)
            for row in range(2, 62):
                sheet.set_formula(f"L{row}", f"S{row - 1} / 2")
                sheet.set_formula(f"R{row}", f"S{row - 1} / 2")
                sheet.set_formula(f"S{row}", f"L{row} + R{row}")
            self.assertEqual(sheet.get_cell("S61"), 1)
            before = sheet.formula_evaluations
            sheet.set_cell("S1", 3)
            self.assertEqual(sheet.get_cell("S61"), 3)
            self.assertEqual(sheet.formula_evaluations - before, 180)

    def test_random_against_brute_force(self):
        rng = random.Random(11)
        names = ["A1", "B1", "C1", "D1", "E1"]
        seen = {"cycle": 0, "zero": 0, "value": 0}
        for make in ALL_SHEETS:
            refuses = make in REFUSING_SHEETS
            for _ in range(250):
                sheet, model = make(), {}
                for _ in range(14):
                    name = rng.choice(names)
                    if rng.random() < 0.35:
                        value = rng.choice((0, 1, 2, -3, 0.25))
                        sheet.set_cell(name, value)
                        model[name] = float(value)
                    else:
                        tree = random_tree(rng, names, 2)
                        text = show(tree, rng)
                        trial = {**model, name: tree}
                        if refuses and reaches_cycle(trial, name):
                            with self.assertRaises(CycleError):
                                sheet.set_formula(name, text)
                        else:
                            sheet.set_formula(name, text)
                            model = trial
                    for target in rng.sample(names, rng.randint(0, 3)):
                        want = expected(model, target)
                        self.assertEqual(read(sheet, target), want, (make.__name__, model, target))
                        seen[want if isinstance(want, str) else "value"] += 1
        self.assertTrue(all(count > 100 for count in seen.values()), seen)


class BaseCycles(unittest.TestCase):
    """The base sheet stores a circular formula and reports it on a read."""

    def test_example_4_direct_and_indirect(self):
        sheet = OpenSheet()
        sheet.set_formula("G1", "G1 + 1")
        with self.assertRaises(CycleError):
            sheet.get_cell("G1")
        sheet.set_formula("H1", "I1 + 1")
        sheet.set_formula("I1", "J1 * 2")
        sheet.set_formula("J1", "H1 - 3")
        for name in ("H1", "I1", "J1"):
            with self.assertRaises(CycleError):
                sheet.get_cell(name)
        sheet.set_cell("J1", 4)  # this breaks the circle
        self.assertEqual(sheet.get_cell("H1"), 9)

    def test_a_cell_outside_the_circle_that_reads_it_also_fails(self):
        sheet = OpenSheet()
        sheet.set_formula("A1", "B1")
        sheet.set_formula("B1", "A1")
        sheet.set_formula("OUT1", "A1 * 0")
        sheet.set_formula("FINE1", "2 * 3")
        with self.assertRaises(CycleError):
            sheet.get_cell("OUT1")
        self.assertEqual(sheet.get_cell("FINE1"), 6)

    def test_a_circle_wins_over_an_arithmetic_error(self):
        sheet = OpenSheet()
        sheet.set_formula("A1", "1 / 0 + A1")
        with self.assertRaises(CycleError):
            sheet.get_cell("A1")

    def test_long_circle(self):
        n = 20_000
        sheet = OpenSheet()
        for row in range(1, n + 1):
            sheet.set_formula(f"X{row}", f"X{row % n + 1}")
        with self.assertRaises(CycleError):
            sheet.get_cell("X1")

    def test_a_failed_read_still_counts_its_evaluations(self):
        sheet = OpenSheet()
        sheet.set_formula("B1", "1 + 1")
        sheet.set_formula("A1", "B1 + A1")
        with self.assertRaises(CycleError):
            sheet.get_cell("A1")
        self.assertEqual(sheet.formula_evaluations, 1)

    def test_one_read_evaluates_each_formula_once(self):
        sheet = OpenSheet()
        sheet.set_formula("A1", "1 + 1")
        sheet.set_formula("B1", "A1 + A1")
        sheet.set_formula("C1", "A1 + B1 + B1")
        sheet.set_formula("UNRELATED1", "C1 + 1")
        self.assertEqual(sheet.formula_evaluations, 0)
        self.assertEqual(sheet.get_cell("C1"), 10)
        self.assertEqual(sheet.formula_evaluations, 3)


class RefusedCycles(unittest.TestCase):
    """Both variants refuse a circular formula and change nothing."""

    def test_refusal_keeps_the_sheet(self):
        for make in REFUSING_SHEETS:
            with self.subTest(sheet=make.__name__):
                sheet = make()
                sheet.set_cell("A1", 1)
                sheet.set_formula("B1", "A1 + 1")
                sheet.set_formula("C1", "B1 + 1")
                for name, text in (("A1", "A1"), ("A1", "B1"), ("A1", "2 * C1"), ("B1", "A1 + C1"),
                                   ("NEW1", "NEW1 + 1")):
                    with self.assertRaises(CycleError, msg=(name, text)):
                        sheet.set_formula(name, text)
                self.assertEqual(sheet.get_cell("C1"), 3)
                sheet.set_cell("A1", 10)
                self.assertEqual(sheet.get_cell("C1"), 12)
                self.assertEqual(sheet.get_cell("NEW1"), 0)

    def test_circle_through_a_cell_that_was_never_read(self):
        for make in REFUSING_SHEETS:
            with self.subTest(sheet=make.__name__):
                sheet = make()
                sheet.set_formula("A1", "B1")
                sheet.set_formula("B1", "C1")
                with self.assertRaises(CycleError):
                    sheet.set_formula("C1", "A1")
                sheet.set_cell("B1", 1)
                sheet.set_formula("C1", "A1")
                self.assertEqual(sheet.get_cell("C1"), 1)

    def test_long_circle(self):
        for make in REFUSING_SHEETS:
            with self.subTest(sheet=make.__name__):
                sheet = make()
                for row in range(2, 20_001):
                    sheet.set_formula(f"X{row}", f"X{row - 1}")
                with self.assertRaises(CycleError):
                    sheet.set_formula("X1", "X20000")


class WorkCounts(unittest.TestCase):
    """The evaluation limits that define the two variants."""

    def test_variant_1_reads_do_no_evaluation(self):
        sheet = ReadHeavySheet()
        sheet.set_cell("A1", 1)
        sheet.set_formula("B1", "A1 + 1")
        sheet.set_formula("C1", "A1 + B1")
        sheet.set_formula("D1", "B1 + C1")
        sheet.set_formula("OTHER1", "5 + 5")
        before = sheet.formula_evaluations
        for _ in range(10):
            self.assertEqual(sheet.get_cell("D1"), 5)
        self.assertEqual(sheet.formula_evaluations, before)
        sheet.set_cell("A1", 2)  # B1, C1 and D1 change, and OTHER1 does not
        self.assertEqual(sheet.formula_evaluations - before, 3)
        self.assertEqual(sheet.get_cell("D1"), 8)

    def test_variant_1_ignores_dropped_references(self):
        sheet = ReadHeavySheet()
        sheet.set_formula("B1", "A1 + 1")
        sheet.set_formula("B1", "C1 + 1")
        before = sheet.formula_evaluations
        sheet.set_cell("A1", 9)
        self.assertEqual(sheet.formula_evaluations, before)

    def test_variant_2_writes_do_no_evaluation(self):
        sheet = WriteHeavySheet()
        sheet.set_cell("A1", 0)
        sheet.set_formula("B1", "A1 + 1")
        sheet.set_formula("C1", "A1 + B1")
        sheet.set_formula("SIDE1", "A1 * 2")
        for tick in range(100):
            sheet.set_cell("A1", tick)
        self.assertEqual(sheet.formula_evaluations, 0)
        self.assertEqual(sheet.get_cell("C1"), 199)
        self.assertEqual(sheet.formula_evaluations, 2)  # SIDE1 was not needed
        self.assertEqual(sheet.get_cell("C1"), 199)
        self.assertEqual(sheet.get_cell("B1"), 100)
        self.assertEqual(sheet.formula_evaluations, 2)
        self.assertEqual(sheet.get_cell("SIDE1"), 198)
        self.assertEqual(sheet.formula_evaluations, 3)

    def test_variant_2_recomputes_only_what_changed(self):
        sheet = WriteHeavySheet()
        sheet.set_formula("L1", "A1 + 1")
        sheet.set_formula("R1", "B1 + 1")
        sheet.set_formula("T1", "L1 + R1")
        self.assertEqual(sheet.get_cell("T1"), 2)
        self.assertEqual(sheet.formula_evaluations, 3)
        sheet.set_cell("A1", 5)
        self.assertEqual(sheet.get_cell("T1"), 7)
        self.assertEqual(sheet.formula_evaluations, 5)  # L1 and T1, but not R1

    def test_variant_2_partial_reads_between_writes(self):
        sheet = WriteHeavySheet()
        sheet.set_formula("B1", "A1 + 1")
        sheet.set_formula("C1", "B1 + 1")
        sheet.set_formula("D1", "C1 + 1")
        self.assertEqual(sheet.get_cell("D1"), 3)
        sheet.set_cell("A1", 1)
        self.assertEqual(sheet.get_cell("B1"), 2)  # B1 is current again, C1 and D1 are not
        sheet.set_cell("A1", 2)
        self.assertEqual(sheet.get_cell("D1"), 5)
        self.assertEqual(sheet.get_cell("C1"), 4)

    def test_the_three_designs_agree_and_variant_2_never_works_more(self):
        rng = random.Random(110)
        names = ("A1", "B1", "C1", "D1", "E1", "F1", "G1")
        for _ in range(150):
            base, eager, stale = (make() for make in ALL_SHEETS)
            for _ in range(40):
                name, roll = rng.choice(names), rng.random()
                if roll < 0.25:
                    value = rng.randint(-2, 3)
                    for sheet in (base, eager, stale):
                        sheet.set_cell(name, value)
                elif roll < 0.6:
                    text = rng.choice(("{}+{}", "{}*{}-1", "{}/{}", "-{}+({}*{})")).format(
                        *(rng.choice(names) for _ in range(3)))
                    try:
                        eager.set_formula(name, text)
                    except CycleError:
                        with self.assertRaises(CycleError):
                            stale.set_formula(name, text)
                    else:
                        stale.set_formula(name, text)
                        base.set_formula(name, text)
                else:
                    self.assertEqual(read(base, name), read(eager, name))
                    self.assertEqual(read(base, name), read(stale, name))
                self.assertLessEqual(
                    stale.formula_evaluations,
                    min(base.formula_evaluations, eager.formula_evaluations))

    def test_stored_errors_count_as_results(self):
        sheet = WriteHeavySheet()
        sheet.set_formula("B1", "1 / A1")
        for _ in range(3):
            with self.assertRaises(ZeroDivisionError):
                sheet.get_cell("B1")
        self.assertEqual(sheet.formula_evaluations, 1)


class WholeSheet(unittest.TestCase):
    """Variant 3: one call works out every listed cell."""

    def test_example_6_values_and_error_texts(self):
        result = evaluate_sheet({
            "C1": "=B1*2", "B1": "=A1+1", "A1": 5, "D1": "=1/E1",
            "F1": "=G1", "G1": "=F1", "H1": "=F1+A1", "I1": "=D1+1",
        })
        self.assertEqual(result, {
            "C1": 12, "B1": 6, "A1": 5, "D1": DIVISION_TEXT,
            "F1": CYCLE_TEXT, "G1": CYCLE_TEXT, "H1": CYCLE_TEXT, "I1": DIVISION_TEXT,
        })
        self.assertEqual(list(result), ["C1", "B1", "A1", "D1", "F1", "G1", "H1", "I1"])

    def test_error_texts_are_the_stated_ones(self):
        self.assertEqual((CYCLE_TEXT, DIVISION_TEXT, OVERFLOW_TEXT), ("#CYCLE!", "#DIV/0!", "#NUM!"))
        self.assertEqual(evaluate_sheet({"A1": 1e308, "B1": "=A1*10"}),
                         {"A1": 1e308, "B1": OVERFLOW_TEXT})

    def test_small_cases(self):
        self.assertEqual(evaluate_sheet({}), {})
        self.assertEqual(evaluate_sheet({"A1": "7"}), {"A1": 7})
        self.assertEqual(evaluate_sheet({"A1": "=A1"}), {"A1": CYCLE_TEXT})
        self.assertEqual(evaluate_sheet({"A1": "=B1*B1+B1"}), {"A1": 0})  # B1 is not listed
        self.assertEqual(evaluate_sheet({"A1": "=1/0+A1"}), {"A1": CYCLE_TEXT})
        self.assertIsInstance(evaluate_sheet({"A1": 3})["A1"], float)

    def test_a_cell_that_a_circle_reads_is_fine(self):
        self.assertEqual(evaluate_sheet({"A1": "=2+3", "B1": "=A1+C1", "C1": "=B1", "D1": "=A1"}),
                         {"A1": 5, "B1": CYCLE_TEXT, "C1": CYCLE_TEXT, "D1": 5})

    def test_bad_input(self):
        for contents in ({"A0": 1}, {"a1": 1}, {"A1": "=1+"}, {"A1": ""}, {"A1": True},
                         {"A1": None}, {"A1": float("nan")}, {"A1": 1, "B1": "=A"}):
            with self.assertRaises(ValueError, msg=repr(contents)):
                evaluate_sheet(contents)

    def test_long_chain_in_the_worst_order(self):
        n = 20_000
        contents = {f"X{row}": f"=X{row - 1}+1" for row in range(n, 1, -1)}
        contents["X1"] = 1
        result = evaluate_sheet(contents)
        self.assertTrue(all(result[f"X{row}"] == row for row in range(1, n + 1)))

    def test_random_against_brute_force(self):
        rng = random.Random(40)
        names = ["A1", "B1", "C1", "D1", "E1", "F1"]
        texts = {"cycle": CYCLE_TEXT, "zero": DIVISION_TEXT}
        seen = {"cycle": 0, "zero": 0, "value": 0}
        for _ in range(1500):
            model, contents = {}, {}
            for name in rng.sample(names, rng.randint(1, 6)):
                if rng.random() < 0.4:
                    contents[name] = rng.choice((0, 1, 2, -3, 0.25))
                    model[name] = float(contents[name])
                else:
                    model[name] = random_tree(rng, names, 1)
                    contents[name] = "=" + show(model[name], rng)
            result = evaluate_sheet(contents)
            self.assertEqual(list(result), list(contents))
            for name in contents:
                want = expected(model, name)
                self.assertEqual(result[name], texts.get(want, want), (contents, name))
                seen[want if isinstance(want, str) else "value"] += 1
        self.assertTrue(all(count > 100 for count in seen.values()), seen)


if __name__ == "__main__":
    unittest.main()
