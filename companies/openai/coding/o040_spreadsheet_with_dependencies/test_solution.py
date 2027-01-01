"""Tests for o040. Every expected value is a literal or comes from the brute force below."""
import json
import random
import time
import unittest

from solution import (CYCLE_TEXT, DIVISION_TEXT, OVERFLOW_TEXT, CycleError, HistorySpreadsheet,
                      OptimizedSpreadsheet, Spreadsheet, WriteHeavySheet, evaluate_sheet)

# Factories, so that nothing is built at import time.
ALL_SHEETS = (Spreadsheet, OptimizedSpreadsheet, HistorySpreadsheet, WriteHeavySheet)
REFUSING_SHEETS = (OptimizedSpreadsheet, HistorySpreadsheet, WriteHeavySheet)


def filled(make, **cells):
    sheet = make()
    for key, value in cells.items():
        sheet.setCell(key, value)
    return sheet


# ---------------------------------------------------------------- brute force
# A formula is a tree: ("num", text), ("ref", name) or (operator, left, right).

RANK = {"+": 1, "-": 1, "*": 2, "/": 2, "num": 3, "ref": 3}


def show(tree, rng):
    """Write a tree as text with only the brackets that it needs."""
    kind = tree[0]
    if kind in ("num", "ref"):
        return tree[1]

    def wrap(child, needs):
        text = show(child, rng)
        return "(" + text + ")" if needs else text

    gap = rng.choice(("", " "))
    left = wrap(tree[1], RANK[tree[1][0]] < RANK[kind])
    right = wrap(tree[2], RANK[tree[2][0]] <= RANK[kind])
    return left + gap + kind + gap + right


def names_in(tree):
    if tree[0] == "ref":
        return {tree[1]}
    if tree[0] == "num":
        return set()
    return names_in(tree[1]) | names_in(tree[2])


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
    left = brute_tree(sheet, tree[1])
    right = brute_tree(sheet, tree[2])
    if kind == "+":
        return left + right
    if kind == "-":
        return left - right
    if kind == "*":
        return left * right
    return left / right


def random_leaf(rng, names):
    if rng.random() < 0.7:
        return ("ref", rng.choice(names))
    return ("num", rng.choice(("0", "1", "2", "0.5", "3")))


def flat_tree(rng, names, terms):
    """A tree whose text needs no brackets: sums and differences of products and quotients."""
    total = None
    for _ in range(terms):
        product = random_leaf(rng, names)
        for _ in range(rng.randint(0, 2)):
            product = (rng.choice("*/"), product, random_leaf(rng, names))
        total = product if total is None else (rng.choice("+-"), total, product)
    return total


def bracket_tree(rng, names, depth):
    if depth == 0 or rng.random() < 0.2:
        return random_leaf(rng, names)
    return (rng.choice("+-*/"), bracket_tree(rng, names, depth - 1),
            bracket_tree(rng, names, depth - 1))


def read(sheet, name):
    """The value, or the name of the error that the read raises."""
    try:
        return sheet.getCell(name)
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


# HistorySpreadsheet is left out of the long inputs, which keeps the tests fast.
LARGE_SHEETS = (Spreadsheet, OptimizedSpreadsheet, WriteHeavySheet)


class EachSheet(unittest.TestCase):
    def each(self, sheets=ALL_SHEETS):
        for make in sheets:
            with self.subTest(sheet=make.__name__):
                try:
                    yield make
                except GeneratorExit:  # the test failed inside the loop, so end it quietly
                    return

    def compare_at_random(self, make_tree, seed):
        rng = random.Random(seed)
        names = ["A1", "B1", "C1", "D1", "E1"]
        seen = {"cycle": 0, "zero": 0, "value": 0}
        for make in ALL_SHEETS:
            refuses = make in REFUSING_SHEETS
            for _ in range(90):
                sheet, model = make(), {}
                for _ in range(14):
                    name = rng.choice(names)
                    if rng.random() < 0.35:
                        value = rng.choice(("0", "1", "2", "-3", "0.25"))
                        sheet.setCell(name, value)
                        model[name] = float(value)
                    else:
                        tree = make_tree(rng, names)
                        text = "=" + show(tree, rng)
                        trial = {**model, name: tree}
                        if refuses and reaches_cycle(trial, name):
                            with self.assertRaises(CycleError):
                                sheet.setCell(name, text)
                        else:
                            sheet.setCell(name, text)
                            model = trial
                    for target in rng.sample(names, rng.randint(0, 3)):
                        want = expected(model, target)
                        self.assertEqual(read(sheet, target), want, (make.__name__, model, target))
                        seen[want if isinstance(want, str) else "value"] += 1
        self.assertTrue(all(count > 100 for count in seen.values()), seen)


class SourceCases(EachSheet):
    """The cases that the question page shows. They hold for Part 1 and Part 2."""

    def test_source_example_1(self):
        for make in self.each():
            sheet = filled(make, A1="1", A2="2", A3="=A1 + A2", A4="=A3 + A2", A5="=A3 + A4")
            self.assertEqual([sheet.getCell(k) for k in ("A3", "A4", "A5")], [3.0, 5.0, 8.0])
            sheet.setCell("A1", "10")
            self.assertEqual([sheet.getCell(k) for k in ("A3", "A5")], [12.0, 26.0])
            self.assertEqual(sheet.getCell("Z99"), 0)

    def test_source_basic_and_two_level_cases(self):
        for make in self.each():
            sheet = filled(make, A1="5")
            self.assertEqual(sheet.getCell("A1"), 5)
            sheet.setCell("A2", "=A1 + 3")
            self.assertEqual(sheet.getCell("A2"), 8)
            sheet.setCell("A1", "10")
            self.assertEqual(sheet.getCell("A2"), 13)
            sheet = filled(make, A1="1", A2="2", B1="=A1 + A2", B2="=B1 * 2", C1="=B1 + B2")
            self.assertEqual(sheet.getCell("C1"), 9)
            sheet.setCell("A1", "5")
            self.assertEqual(sheet.getCell("C1"), 21)

    def test_source_operators(self):
        for make in self.each():
            sheet = filled(make, A1="10", A2="3", B1="=A1 + A2", B2="=A1 - A2",
                           B3="=A1 * A2", B4="=A1 / A2")
            self.assertEqual([sheet.getCell(k) for k in ("B1", "B2", "B3")], [13, 7, 30])
            self.assertAlmostEqual(sheet.getCell("B4"), 10 / 3)

    def test_source_missing_cells(self):
        for make in self.each():
            sheet = filled(make, A1="=Z99 + 5")
            self.assertEqual(sheet.getCell("Z99"), 0)
            self.assertEqual(sheet.getCell("A1"), 5)

    def test_source_a1_is_not_part_of_a10(self):
        for make in self.each():
            sheet = filled(make, A1="5", A10="100", A2="=A1 + A10")
            self.assertEqual(sheet.getCell("A2"), 105)
            sheet.setCell("A1", "10")
            self.assertEqual(sheet.getCell("A2"), 110)

    def test_source_circles_in_part_1_fail_on_the_read(self):
        sheet = filled(Spreadsheet, A1="=A2 + 1", A2="=A3 + 1", A3="=A1 + 1", B1="=B1 + 1")
        for key in ("A1", "A2", "A3", "B1"):
            with self.assertRaises(ValueError):
                sheet.getCell(key)

    def test_source_circles_in_part_2_fail_on_the_write(self):
        for make in REFUSING_SHEETS:
            with self.subTest(sheet=make.__name__):
                sheet = make()
                with self.assertRaises(ValueError):
                    sheet.setCell("A1", "=A1 + 1")
                sheet.setCell("A1", "=A2")
                with self.assertRaises(ValueError):
                    sheet.setCell("A2", "=A1")
                sheet.setCell("B1", "=B2")
                sheet.setCell("B2", "=B3")
                with self.assertRaises(ValueError):
                    sheet.setCell("B3", "=B1")


class Shared(EachSheet):
    """Rules of this bank that hold for every sheet class. No formula here has a bracket or a sign."""

    def test_repeated_references_are_legal(self):
        for make in self.each():
            sheet = filled(make, A1="10", E1="=A1 * A1 + A1", F1="=E1 - E1 + A1")
            self.assertEqual(sheet.getCell("E1"), 110)
            self.assertEqual(sheet.getCell("F1"), 10)

    def test_two_routes_to_one_cell_are_not_a_cycle(self):
        for make in self.each():
            sheet = filled(make, A1="3", L1="=A1 + 1", R1="=A1 * 2", T1="=L1 + R1")
            self.assertEqual(sheet.getCell("T1"), 10)
            sheet.setCell("A1", "4")
            self.assertEqual(sheet.getCell("T1"), 13)

    def test_a_short_and_a_long_route_use_the_new_value(self):
        for make in self.each():
            sheet = filled(make, A1="1", T1="=A1 + N3", N3="=N2 + 1", N2="=N1 + 1", N1="=A1 + 1")
            self.assertEqual(sheet.getCell("T1"), 5)
            sheet.setCell("A1", "10")
            self.assertEqual(sheet.getCell("T1"), 23)

    def test_division_by_zero_fails_on_the_read(self):
        for make in self.each():
            sheet = filled(make, Q1="=7 / Z9", Q2="=Q1 * 0")
            for key in ("Q1", "Q2", "Q1"):
                with self.assertRaises(ZeroDivisionError):
                    sheet.getCell(key)
            sheet.setCell("Z9", "2")
            self.assertEqual(sheet.getCell("Q1"), 3.5)
            self.assertEqual(sheet.getCell("Q2"), 0)

    def test_a_formula_may_come_before_its_inputs(self):
        for make in self.each():
            sheet = filled(make, C1="=B1 + 1")
            self.assertEqual(sheet.getCell("C1"), 1)
            sheet.setCell("B1", "=A1 * 2")
            sheet.setCell("A1", "5")
            self.assertEqual(sheet.getCell("C1"), 11)

    def test_values_come_back_as_floats(self):
        for make in self.each():
            sheet = filled(make, A1="3", B1="=A1")
            for key in ("A1", "B1", "UNSET1"):
                self.assertIsInstance(sheet.getCell(key), float)

    def test_number_texts(self):
        cases = {"42": 42, " 42 ": 42, "-5": -5, "+5": 5, "2.5": 2.5, ".5": 0.5, "5.": 5,
                 "-0.25": -0.25, "007": 7}
        for make in self.each():
            for text, value in cases.items():
                self.assertEqual(filled(make, A1=text).getCell("A1"), value, text)

    def test_precedence_and_grouping(self):
        cases = {"=2 + 3 * 4": 14, "=8 - 3 - 2": 3, "=8 / 4 / 2": 1, "=8 / 4 * 2": 4,
                 "=2 - 3 + 4": 3, "=10 - 2 * 3 - 1": 3, "=.5 + 5.": 5.5, " =1+1": 2,
                 "=  1\t+ 1\n": 2, "=7": 7, "=0 / 5": 0}
        for make in self.each():
            for text, value in cases.items():
                self.assertEqual(filled(make, A1=text).getCell("A1"), value, text)

    def test_a_negative_input_needs_no_sign_in_the_formula(self):
        for make in self.each():
            sheet = filled(make, A1="5", B1="-3", C1="=A1 - B1 * 2", D1="=A1 * B1")
            self.assertEqual(sheet.getCell("C1"), 11)
            self.assertEqual(sheet.getCell("D1"), -15)

    def test_names(self):
        for make in self.each():
            sheet = filled(make, A1="2", A10="3", AA1="4", ZZZ1048577="5", SUM1="6",
                           T1="=A1 + 10*A10 + 100*AA1 + 1000*ZZZ1048577 + 10000*SUM1")
            self.assertEqual(sheet.getCell("T1"), 65432)

    def test_bad_names_are_rejected_everywhere(self):
        bad = ("", "A", "1", "1A", "A 1", " A1", "A1 ", "A1\n", "A-1", "A.1", "A0", "A01", "A1B",
               "a1", "A$1", "\u00c91", "A\u0663", "A\u00b2", None, 5)
        for make in self.each():
            sheet = make()
            for key in bad:
                for value in ("1", "=1"):
                    with self.assertRaises(ValueError, msg=repr(key)):
                        sheet.setCell(key, value)
                with self.assertRaises(ValueError, msg=repr(key)):
                    sheet.getCell(key)

    def test_bad_contents_keep_the_old_content(self):
        bad = ("", "  ", "abc", "A1", "1 2", "1e3", "nan", "inf", "1_000", "1..2", ".", "- 5", "--5",
               "\u0663", "2\u00b2", "9" * 400, "=", "= ", "==1", "=1 +", "=* 2", "=1 2", "=A1 B1",
               "=2A1", "=1 * / 2", "=1..2", "=.", "=1e3", "=A1 ^ 2", "=A1 % 2", "=A", "=a1", "=A0",
               "=A01", "=A1B2", "=A\u0663", "=\u0663", "=" + "9" * 400, None, 3, 2.5, True)
        for make in self.each():
            sheet = filled(make, A1="1", B1="=A1 + 1")
            for value in bad:
                with self.assertRaises(ValueError, msg=repr(value)) as caught:
                    sheet.setCell("B1", value)
                self.assertNotIsInstance(caught.exception, CycleError)
            sheet.setCell("A1", "6")
            self.assertEqual(sheet.getCell("B1"), 7)

    def test_negative_zero_is_still_a_zero_divisor(self):
        for make in self.each():
            sheet = filled(make, Z1="-0", Q1="=7 / Z1")
            with self.assertRaises(ZeroDivisionError):
                sheet.getCell("Q1")

    def test_overflow_is_an_error_and_not_infinity(self):
        for make in self.each():
            sheet = filled(make, A1="1" + "0" * 308)
            for text in ("=A1 * 10", "=A1 + A1", "=0 - A1 - A1", "=A1 / 0.1"):
                sheet.setCell("B1", text)
                with self.assertRaises(OverflowError, msg=text):
                    sheet.getCell("B1")

    def test_first_error_from_the_left_wins(self):
        for make in self.each():
            sheet = filled(make, ZERO1="=1 / 0", BIG1="1" + "0" * 308, OVER1="=BIG1 * 10",
                           X1="=ZERO1 + OVER1", Y1="=OVER1 + ZERO1")
            with self.assertRaises(ZeroDivisionError):
                sheet.getCell("X1")
            with self.assertRaises(OverflowError):
                sheet.getCell("Y1")

    def test_overwriting_drops_the_old_references(self):
        for make in self.each():
            sheet = filled(make, A1="1", C1="100", B1="=A1 + 1")
            self.assertEqual(sheet.getCell("B1"), 2)
            sheet.setCell("B1", "=C1 + 1")
            sheet.setCell("A1", "50")
            self.assertEqual(sheet.getCell("B1"), 101)
            sheet.setCell("B1", "7")
            sheet.setCell("C1", "0")
            self.assertEqual(sheet.getCell("B1"), 7)
            sheet.setCell("A1", "=B1 * 2")  # B1 no longer reads A1, so this is no cycle
            self.assertEqual(sheet.getCell("A1"), 14)

    def test_long_chain(self):
        n = 20_000
        for make in self.each(LARGE_SHEETS):
            sheet = filled(make, X1="1")
            for row in range(2, n + 1):
                sheet.setCell(f"X{row}", f"=X{row - 1} + 1")
            self.assertEqual(sheet.getCell(f"X{n}"), n)
            sheet.setCell("X1", "5")
            self.assertEqual(sheet.getCell(f"X{n}"), n + 4)

    def test_shared_inputs_do_not_multiply_the_work(self):
        # Each level reads the level below through two cells, so the routes double 12 times.
        for make in self.each():
            sheet = filled(make, S1="1")
            for row in range(2, 14):
                sheet.setCell(f"L{row}", f"=S{row - 1} / 2")
                sheet.setCell(f"R{row}", f"=S{row - 1} / 2")
                sheet.setCell(f"S{row}", f"=L{row} + R{row}")
            self.assertEqual(sheet.getCell("S13"), 1)
            before = sheet.formula_evaluations
            sheet.setCell("S1", "3")
            self.assertEqual(sheet.getCell("S13"), 3)
            self.assertEqual(sheet.formula_evaluations - before, 36)

    def test_shared_inputs_stay_fast(self):
        # The counter could miss repeated work, so this test measures the time. The routes
        # double 21 times here, and one evaluation for each route takes more than a second.
        for make in self.each():
            sheet = filled(make, S1="1")
            for row in range(2, 23):
                sheet.setCell(f"L{row}", f"=S{row - 1} / 2")
                sheet.setCell(f"R{row}", f"=S{row - 1} / 2")
                sheet.setCell(f"S{row}", f"=L{row} + R{row}")
            began = time.perf_counter()
            self.assertEqual(sheet.getCell("S22"), 1)
            self.assertLess(time.perf_counter() - began, 0.4)

    def test_random_formulas_without_brackets(self):
        self.compare_at_random(lambda rng, names: flat_tree(rng, names, rng.randint(1, 3)), 11)


class PartOne(unittest.TestCase):
    """Part 1 stores a circular formula and reports it on a read."""

    def test_a_circle_can_be_broken_again(self):
        sheet = filled(Spreadsheet, H1="=I1 + 1", I1="=J1 * 2", J1="=H1 - 3")
        for key in ("H1", "I1", "J1"):
            with self.assertRaises(CycleError):
                sheet.getCell(key)
        sheet.setCell("J1", "4")
        self.assertEqual(sheet.getCell("H1"), 9)

    def test_a_cell_outside_the_circle_that_reads_it_also_fails(self):
        sheet = filled(Spreadsheet, A1="=B1", B1="=A1", OUT1="=A1 * 0", FINE1="=2 * 3")
        with self.assertRaises(CycleError):
            sheet.getCell("OUT1")
        self.assertEqual(sheet.getCell("FINE1"), 6)

    def test_a_circle_wins_over_an_arithmetic_error(self):
        sheet = filled(Spreadsheet, A1="=1 / 0 + A1")
        with self.assertRaises(CycleError):
            sheet.getCell("A1")

    def test_long_circle(self):
        n = 20_000
        sheet = Spreadsheet()
        for row in range(1, n + 1):
            sheet.setCell(f"X{row}", f"=X{row % n + 1}")
        with self.assertRaises(CycleError):
            sheet.getCell("X1")

    def test_a_failed_read_still_counts_its_evaluations(self):
        sheet = filled(Spreadsheet, B1="=1 + 1", A1="=B1 + A1")
        with self.assertRaises(CycleError):
            sheet.getCell("A1")
        self.assertEqual(sheet.formula_evaluations, 1)

    def test_one_read_evaluates_each_formula_once(self):
        sheet = filled(Spreadsheet, A1="=1 + 1", B1="=A1 + A1", C1="=A1 + B1 + B1",
                       UNRELATED1="=C1 + 1")
        self.assertEqual(sheet.formula_evaluations, 0)
        self.assertEqual(sheet.getCell("C1"), 10)
        self.assertEqual(sheet.formula_evaluations, 3)


class RefusedCircles(unittest.TestCase):
    """Part 2 and the classes built like it refuse a circular formula and change nothing."""

    def test_refusal_keeps_the_sheet(self):
        for make in REFUSING_SHEETS:
            with self.subTest(sheet=make.__name__):
                sheet = filled(make, A1="1", B1="=A1 + 1", C1="=B1 + 1")
                for key, text in (("A1", "=A1"), ("A1", "=B1"), ("A1", "=2 * C1"),
                                  ("B1", "=A1 + C1"), ("NEW1", "=NEW1 + 1")):
                    with self.assertRaises(CycleError, msg=(key, text)):
                        sheet.setCell(key, text)
                self.assertEqual(sheet.getCell("C1"), 3)
                sheet.setCell("A1", "10")
                self.assertEqual(sheet.getCell("C1"), 12)
                self.assertEqual(sheet.getCell("NEW1"), 0)

    def test_circle_through_a_cell_that_was_never_read(self):
        for make in REFUSING_SHEETS:
            with self.subTest(sheet=make.__name__):
                sheet = filled(make, A1="=B1", B1="=C1")
                with self.assertRaises(CycleError):
                    sheet.setCell("C1", "=A1")
                sheet.setCell("B1", "1")
                sheet.setCell("C1", "=A1")
                self.assertEqual(sheet.getCell("C1"), 1)

    def test_long_circle(self):
        for make in LARGE_SHEETS[1:]:
            with self.subTest(sheet=make.__name__):
                sheet = make()
                for row in range(2, 20_001):
                    sheet.setCell(f"X{row}", f"=X{row - 1}")
                with self.assertRaises(CycleError):
                    sheet.setCell("X1", "=X20000")


class PartTwo(unittest.TestCase):
    """Part 2 does its work in setCell."""

    def test_reads_do_no_evaluation(self):
        sheet = filled(OptimizedSpreadsheet, A1="1", B1="=A1 + 1", C1="=A1 + B1", D1="=B1 + C1",
                       OTHER1="=5 + 5")
        before = sheet.formula_evaluations
        for _ in range(10):
            self.assertEqual(sheet.getCell("D1"), 5)
        self.assertEqual(sheet.formula_evaluations, before)
        sheet.setCell("A1", "2")  # B1, C1 and D1 change, and OTHER1 does not
        self.assertEqual(sheet.formula_evaluations - before, 3)
        self.assertEqual(sheet.getCell("D1"), 8)

    def test_dropped_references_cause_no_work(self):
        sheet = filled(OptimizedSpreadsheet, B1="=A1 + 1")
        sheet.setCell("B1", "=C1 + 1")
        before = sheet.formula_evaluations
        sheet.setCell("A1", "9")
        self.assertEqual(sheet.formula_evaluations, before)


class RicherFormulas(EachSheet):
    """Follow-ups 1 and 2: signs, brackets, SUM and ranges."""

    def check(self, cases, **cells):
        for make in self.each():
            sheet = filled(make, **cells)
            for text, value in cases.items():
                sheet.setCell("T1", text)
                self.assertEqual(sheet.getCell("T1"), value, text)

    def test_brackets_and_signs(self):
        self.check({
            "=(2 + 3) * 4": 20, "=8 - (3 - 2)": 7, "=8 / (4 / 2)": 4, "=((((9))))": 9,
            "=-3 + 5": 2, "=2 * -3": -6, "=2--3": 5, "=--4": 4, "=-(1 + 2) * 2": -6, "=+7": 7,
            "=6 / -3": -2, "=2 - -(3)": 5, "=2 - -3 * 4": 14, "=8 / -2 / 2": -2,
            "=-2 * -3 - -4": 10, "=1 - +2 - 3": -4, "=- - (2 - 5) * 2": -6, "=-A1": -5,
        }, A1="5")

    def test_sum(self):
        self.check({
            "=SUM(A1:A3)": 6, "=SUM(A1:B2)": 33, "=SUM(B2:A1)": 33, "=SUM(B1:A2)": 33,
            "=SUM(A1:A1)": 1, "=SUM(A1, 2, A3 * 2)": 9, "=SUM(7)": 7, "=SUM(A1:A3, B1, -4)": 12,
            "=2 * SUM(A1:A3) - 1": 11, "=SUM(SUM(A1:A2), (A3 + 1) * 2)": 11, "=-SUM(A1:A2)": -3,
            "= SUM ( A1 : A3 )": 6, "=SUM(A1:A9)": 6, "=SUM(Z1:AB1)": 700, "=10 - SUM(1, 2) - 3": 4,
        }, A1="1", A2="2", A3="3", B1="10", B2="20", Z1="100", AA1="200", AB1="400")

    def test_a_range_follows_its_cells(self):
        for make in self.each():
            sheet = filled(make, A1="1", A2="2", A11="1000", T1="=SUM(A1:A10)", U1="=T1 * 2")
            self.assertEqual(sheet.getCell("U1"), 6)
            sheet.setCell("A10", "=A1 + 4")  # the last cell of the range was unset before
            self.assertEqual(sheet.getCell("U1"), 16)

    def test_first_error_of_a_range_goes_row_by_row(self):
        # B1 comes before A2 in the order of the range, and it comes after A2 by columns.
        for make in self.each():
            sheet = filled(make, B1="=1 / 0", A2="=9" + "9" * 307 + " * 10", T1="=SUM(A1:B2)")
            with self.assertRaises(ZeroDivisionError):
                sheet.getCell("T1")
            sheet.setCell("B1", "1")
            with self.assertRaises(OverflowError):
                sheet.getCell("T1")
            sheet.setCell("A2", "=B1 + 1")
            self.assertEqual(sheet.getCell("T1"), 3)

    def test_a_range_can_close_a_circle(self):
        sheet = filled(Spreadsheet, A2="=SUM(A1:A3)")
        with self.assertRaises(CycleError):
            sheet.getCell("A2")
        for make in REFUSING_SHEETS:
            with self.subTest(sheet=make.__name__):
                with self.assertRaises(CycleError):
                    make().setCell("A2", "=SUM(A1:A3)")

    def test_range_size_limit(self):
        for make in self.each((Spreadsheet, OptimizedSpreadsheet)):
            sheet = filled(make, A100000="5", T1="=SUM(A1:A100000)")
            self.assertEqual(sheet.getCell("T1"), 5)
            for text in ("=SUM(A1:A100001)", "=SUM(A1:B50001)"):
                with self.assertRaises(ValueError, msg=text):
                    sheet.setCell("T1", text)

    def test_bad_brackets_sums_and_ranges(self):
        bad = ("=(1", "=1)", "=()", "=1 + ()", "=A1(1)", "=(1)(2)", "=(1, 2)", "=1, 2", "=SUM()",
               "=SUM(1,)", "=SUM(,1)", "=SUM(1", "=SUM 1", "=SUM", "=sum(1)", "=MAX(1, 2)", "=A1:A2",
               "=(A1:A2)", "=SUM((A1:A2))", "=SUM(A1:A2 + 1)", "=SUM(1 + A1:A2)", "=SUM(-A1:A2)",
               "=SUM(A1:)", "=SUM(:A1)", "=SUM(A1:2)", "=SUM(A1:A2:A3)", "=SUM(A1:A0)", "=1 SUM(2)")
        for make in self.each():
            sheet = filled(make, T1="1")
            for text in bad:
                with self.assertRaises(ValueError, msg=text):
                    sheet.setCell("T1", text)
            self.assertEqual(sheet.getCell("T1"), 1)

    def test_deep_nesting(self):
        n = 20_000
        for make in self.each(LARGE_SHEETS):
            sheet = filled(make, X1="5", P1="=" + "(" * n + "X1" + ")" * n, M1="=" + "-" * n + "X1")
            self.assertEqual(sheet.getCell("P1"), 5)
            self.assertEqual(sheet.getCell("M1"), 5)

    def test_random_formulas_with_brackets(self):
        self.compare_at_random(lambda rng, names: bracket_tree(rng, names, 2), 12)


class History(unittest.TestCase):
    """Follow-ups 4 and 5: saving, undo and redo."""

    def test_undo_and_redo(self):
        sheet = filled(HistorySpreadsheet, A1="1", B1="=A1 + 1")
        sheet.setCell("A1", "5")
        self.assertEqual(sheet.getCell("B1"), 6)
        self.assertTrue(sheet.undo())
        self.assertEqual(sheet.getCell("B1"), 2)
        self.assertTrue(sheet.undo())  # B1 is unset again
        self.assertEqual(sheet.getCell("B1"), 0)
        self.assertTrue(sheet.undo())
        self.assertFalse(sheet.undo())
        self.assertEqual(sheet.getCell("A1"), 0)
        for want in (0, 2, 6):
            self.assertTrue(sheet.redo())
            self.assertEqual(sheet.getCell("B1"), want)
        self.assertFalse(sheet.redo())

    def test_a_new_change_clears_redo(self):
        sheet = filled(HistorySpreadsheet, A1="1")
        sheet.setCell("A1", "2")
        sheet.undo()
        sheet.setCell("A1", "3")
        self.assertFalse(sheet.redo())
        self.assertEqual(sheet.getCell("A1"), 3)
        sheet.undo()
        self.assertEqual(sheet.getCell("A1"), 1)

    def test_a_refused_change_leaves_both_histories_alone(self):
        sheet = filled(HistorySpreadsheet, A1="1", B1="=A1")
        sheet.setCell("A1", "2")
        sheet.undo()
        for key, value in (("A1", "=B1"), ("A1", "=1 +"), ("a1", "1")):
            with self.assertRaises(ValueError):
                sheet.setCell(key, value)
        self.assertTrue(sheet.redo())
        self.assertEqual(sheet.getCell("B1"), 2)

    def test_undo_turns_a_reference_around(self):
        sheet = filled(HistorySpreadsheet, A1="=B1", B1="4")
        sheet.setCell("A1", "3")
        sheet.setCell("B1", "=A1 * 2")
        self.assertEqual(sheet.getCell("B1"), 6)
        sheet.undo()
        sheet.undo()
        self.assertEqual(sheet.getCell("A1"), 4)
        with self.assertRaises(CycleError):
            sheet.setCell("B1", "=A1")

    def test_undo_at_random(self):
        rng = random.Random(5)
        names = ("A1", "B1", "C1", "D1")
        for _ in range(60):
            sheet = HistorySpreadsheet()
            views = [[sheet.getCell(k) for k in names]]  # the sheet after each accepted change
            at = 0
            for _ in range(40):
                roll = rng.random()
                if roll < 0.5:
                    text = rng.choice(("{}", "=Z1+{}", "=C1*{}", "=D1-A1+{}", "=B1+{}"))
                    try:
                        sheet.setCell(rng.choice(names), text.format(rng.randint(1, 3)))
                    except CycleError:
                        pass
                    else:
                        del views[at + 1:]
                        views.append([sheet.getCell(k) for k in names])
                        at += 1
                elif roll < 0.8:
                    self.assertEqual(sheet.undo(), at > 0)
                    at = max(at - 1, 0)
                else:
                    self.assertEqual(sheet.redo(), at < len(views) - 1)
                    at = min(at + 1, len(views) - 1)
                self.assertEqual([sheet.getCell(k) for k in names], views[at])

    def test_save_and_load(self):
        sheet = filled(HistorySpreadsheet, C1="=SUM(A1:B1) / 4", A1="0.1", B1="=A1 * 3", Q1="=1 / Z1")
        copy = HistorySpreadsheet.from_json(sheet.to_json())
        self.assertEqual(copy.to_json(), sheet.to_json())
        self.assertEqual(copy.getCell("C1"), sheet.getCell("C1"))
        with self.assertRaises(ZeroDivisionError):
            copy.getCell("Q1")
        self.assertFalse(copy.undo())
        copy.setCell("A1", "1")
        self.assertEqual(copy.getCell("C1"), 1)
        self.assertEqual(sheet.getCell("A1"), 0.1)
        self.assertEqual(json.loads(HistorySpreadsheet().to_json()), {"version": 1, "cells": {}})

    def test_loading_evaluates_each_formula_once(self):
        n = 2_000
        cells = {f"X{row}": f"=X{row - 1}+1" for row in range(n, 1, -1)}
        cells["X1"] = "1"
        sheet = HistorySpreadsheet.from_json(json.dumps({"version": 1, "cells": cells}))
        self.assertEqual(sheet.getCell(f"X{n}"), n)
        self.assertEqual(sheet.formula_evaluations, n - 1)

    def test_bad_saved_texts(self):
        bad = ("", "{", "[]", "3", "{}", '{"version": 2, "cells": {}}', '{"version": 1}',
               '{"version": 1, "cells": []}', '{"version": 1, "cells": {"a1": "1"}}',
               '{"version": 1, "cells": {"A1": 1}}', '{"version": true, "cells": {}}', '{"version": 1, "cells": {"A1": "=1+"}}',
               "[" * 200_000)
        for text in bad:
            with self.assertRaises(ValueError, msg=text[:60]):
                HistorySpreadsheet.from_json(text)
        with self.assertRaises(CycleError):
            HistorySpreadsheet.from_json('{"version": 1, "cells": {"A1": "=B1", "B1": "=A1", "C1": "2"}}')


class RepeatedReads(EachSheet):
    def test_a_second_read_of_a_large_sum_is_a_lookup(self):
        # One evaluation reads 20,000 cells, so 400 repeated evaluations would be slow.
        for make in self.each(REFUSING_SHEETS):
            sheet = filled(make, A20000="5", T1="=SUM(A1:A20000)")
            self.assertEqual(sheet.getCell("T1"), 5)
            began = time.perf_counter()
            for _ in range(400):
                sheet.getCell("T1")
            self.assertLess(time.perf_counter() - began, 0.3)


class WriteHeavy(unittest.TestCase):
    """The bank's own variant: setCell does no formula evaluation."""

    def test_writes_do_no_evaluation(self):
        sheet = filled(WriteHeavySheet, A1="0", B1="=A1 + 1", C1="=A1 + B1", SIDE1="=A1 * 2")
        for tick in range(100):
            sheet.setCell("A1", str(tick))
        self.assertEqual(sheet.formula_evaluations, 0)
        self.assertEqual(sheet.getCell("C1"), 199)
        self.assertEqual(sheet.formula_evaluations, 2)  # SIDE1 was not needed
        self.assertEqual(sheet.getCell("C1"), 199)
        self.assertEqual(sheet.getCell("B1"), 100)
        self.assertEqual(sheet.formula_evaluations, 2)
        self.assertEqual(sheet.getCell("SIDE1"), 198)
        self.assertEqual(sheet.formula_evaluations, 3)

    def test_only_changed_formulas_run_again(self):
        sheet = filled(WriteHeavySheet, L1="=A1 + 1", R1="=B1 + 1", T1="=L1 + R1")
        self.assertEqual(sheet.getCell("T1"), 2)
        self.assertEqual(sheet.formula_evaluations, 3)
        sheet.setCell("A1", "5")
        self.assertEqual(sheet.getCell("T1"), 7)
        self.assertEqual(sheet.formula_evaluations, 5)  # L1 and T1, but not R1

    def test_partial_reads_between_writes(self):
        sheet = filled(WriteHeavySheet, B1="=A1 + 1", C1="=B1 + 1", D1="=C1 + 1")
        self.assertEqual(sheet.getCell("D1"), 3)
        sheet.setCell("A1", "1")
        self.assertEqual(sheet.getCell("B1"), 2)  # B1 is current again, C1 and D1 are not
        sheet.setCell("A1", "2")
        self.assertEqual(sheet.getCell("D1"), 5)
        self.assertEqual(sheet.getCell("C1"), 4)

    def test_the_designs_agree_and_this_one_never_works_more(self):
        rng = random.Random(110)
        names = ("A1", "B1", "C1", "D1", "E1", "F1", "G1")
        for _ in range(80):
            base, eager, stale = Spreadsheet(), OptimizedSpreadsheet(), WriteHeavySheet()
            for _ in range(40):
                name, roll = rng.choice(names), rng.random()
                if roll < 0.25:
                    value = str(rng.randint(-2, 3))
                    for sheet in (base, eager, stale):
                        sheet.setCell(name, value)
                elif roll < 0.6:
                    text = rng.choice(("={}+{}", "={}*{}-1", "={}/{}", "={}-{}*{}")).format(
                        *(rng.choice(names) for _ in range(3)))
                    try:
                        eager.setCell(name, text)
                    except CycleError:
                        with self.assertRaises(CycleError):
                            stale.setCell(name, text)
                    else:
                        stale.setCell(name, text)
                        base.setCell(name, text)
                else:
                    self.assertEqual(read(base, name), read(eager, name))
                    self.assertEqual(read(base, name), read(stale, name))
                self.assertLessEqual(
                    stale.formula_evaluations,
                    min(base.formula_evaluations, eager.formula_evaluations))

    def test_stored_errors_count_as_results(self):
        sheet = filled(WriteHeavySheet, B1="=1 / A1")
        for _ in range(3):
            with self.assertRaises(ZeroDivisionError):
                sheet.getCell("B1")
        self.assertEqual(sheet.formula_evaluations, 1)


class WholeSheet(unittest.TestCase):
    """The bank's own variant: one call works out every listed cell."""

    def test_example_values_and_error_texts(self):
        result = evaluate_sheet({
            "C1": "=B1*2", "B1": "=A1+1", "A1": "5", "D1": "=1/E1",
            "F1": "=G1", "G1": "=F1", "H1": "=F1+A1", "I1": "=D1+1",
        })
        self.assertEqual(result, {
            "C1": 12, "B1": 6, "A1": 5, "D1": DIVISION_TEXT,
            "F1": CYCLE_TEXT, "G1": CYCLE_TEXT, "H1": CYCLE_TEXT, "I1": DIVISION_TEXT,
        })
        self.assertEqual(list(result), ["C1", "B1", "A1", "D1", "F1", "G1", "H1", "I1"])

    def test_error_texts_are_the_stated_ones(self):
        self.assertEqual((CYCLE_TEXT, DIVISION_TEXT, OVERFLOW_TEXT), ("#CYCLE!", "#DIV/0!", "#NUM!"))
        big = "1" + "0" * 308
        self.assertEqual(evaluate_sheet({"A1": big, "B1": "=A1*10"}), {"A1": 1e308, "B1": OVERFLOW_TEXT})

    def test_small_cases(self):
        self.assertEqual(evaluate_sheet({}), {})
        self.assertEqual(evaluate_sheet({"A1": "=7"}), {"A1": 7})
        self.assertEqual(evaluate_sheet({"A1": "=A1"}), {"A1": CYCLE_TEXT})
        self.assertEqual(evaluate_sheet({"A1": "=B1*B1+B1"}), {"A1": 0})  # B1 is not listed
        self.assertEqual(evaluate_sheet({"A1": "=1/0+A1"}), {"A1": CYCLE_TEXT})
        self.assertIsInstance(evaluate_sheet({"A1": "3"})["A1"], float)

    def test_a_cell_that_a_circle_reads_is_fine(self):
        self.assertEqual(evaluate_sheet({"A1": "=2+3", "B1": "=A1+C1", "C1": "=B1", "D1": "=A1"}),
                         {"A1": 5, "B1": CYCLE_TEXT, "C1": CYCLE_TEXT, "D1": 5})

    def test_bad_input(self):
        for contents in ({"A0": "1"}, {"a1": "1"}, {"A1": "=1+"}, {"A1": ""}, {"A1": 5},
                         {"A1": None}, {"A1": "nan"}, {"A1": "1", "B1": "=A"}):
            with self.assertRaises(ValueError, msg=repr(contents)):
                evaluate_sheet(contents)

    def test_long_chain_in_the_worst_order(self):
        n = 20_000
        contents = {f"X{row}": f"=X{row - 1}+1" for row in range(n, 1, -1)}
        contents["X1"] = "1"
        result = evaluate_sheet(contents)
        self.assertTrue(all(result[f"X{row}"] == row for row in range(1, n + 1)))

    def test_random_against_brute_force(self):
        rng = random.Random(40)
        names = ["A1", "B1", "C1", "D1", "E1", "F1"]
        texts = {"cycle": CYCLE_TEXT, "zero": DIVISION_TEXT}
        seen = {"cycle": 0, "zero": 0, "value": 0}
        for _ in range(800):
            model, contents = {}, {}
            for name in rng.sample(names, rng.randint(1, 6)):
                if rng.random() < 0.4:
                    contents[name] = rng.choice(("0", "1", "2", "-3", "0.25"))
                    model[name] = float(contents[name])
                else:
                    model[name] = flat_tree(rng, names, 1)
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
