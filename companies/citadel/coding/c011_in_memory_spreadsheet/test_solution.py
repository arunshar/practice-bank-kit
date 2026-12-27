"""Tests for c011. Every expected value is a literal or comes from the brute force below."""
import random
import unittest

from solution import CycleError, ReadHeavySpreadsheet, Spreadsheet, WriteHeavySpreadsheet

# Factories, so that nothing is built at import time.
ALL_SHEETS = (Spreadsheet, ReadHeavySpreadsheet, WriteHeavySpreadsheet)
REFUSING_SHEETS = (ReadHeavySpreadsheet, WriteHeavySpreadsheet)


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
            sheet.set_cell("A", 3)
            sheet.set_formula("L", "A + 1")
            sheet.set_formula("R", "A * 2")
            sheet.set_formula("T", "L + R")
            self.assertEqual(sheet.get_cell("T"), 10)
            sheet.set_cell("A", 4)
            self.assertEqual(sheet.get_cell("T"), 13)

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
            sheet.set_formula("C", "B + 1")
            self.assertEqual(sheet.get_cell("C"), 1)
            sheet.set_formula("B", "A * 2")
            sheet.set_cell("A", 5)
            self.assertEqual(sheet.get_cell("C"), 11)

    def test_values_come_back_as_floats(self):
        for sheet in self.each():
            sheet.set_cell("A", 3)
            sheet.set_formula("B", "A")
            for name in ("A", "B", "unset"):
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
                sheet.set_formula("A", text)
                self.assertEqual(sheet.get_cell("A"), value, text)

    def test_names(self):
        for sheet in self.each():
            sheet.set_cell("cash_usd", 2)
            sheet.set_cell("Cash_usd", 3)  # case matters
            sheet.set_cell("_x1", 4)
            sheet.set_cell("\u00e9t\u00e91", 5)  # letters are not limited to a to z
            sheet.set_formula("T", "cash_usd + 10*Cash_usd + 100*_x1 + 1000*\u00e9t\u00e91")
            self.assertEqual(sheet.get_cell("T"), 5432)

    def test_bad_names_are_rejected_everywhere(self):
        bad = ("", "1A", "A 1", " A", "A-1", "A.1", "A\u0663", "A\u00b2", None, 5)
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
            sheet.set_cell("A", 1)
            sheet.set_formula("B", "A + 1")
            for value in bad:
                with self.assertRaises(ValueError):
                    sheet.set_cell("B", value)
            sheet.set_cell("A", 6)
            self.assertEqual(sheet.get_cell("B"), 7)

    def test_bad_formulas_keep_the_old_content(self):
        bad = ("", "  ", "=", "==1", "1 +", "* 2", "1 2", "A B", "2A", "A(1)", "(1)(2)",
               "(1", "1)", "()", "1 + ()", "1 * / 2", "1..2", ".", "1e3", "A ^ 2", "A % 2",
               "\u0663", "2\u00b2", "9" * 400, None, 3)
        for sheet in self.each():
            sheet.set_cell("A", 1)
            sheet.set_formula("B", "A + 1")
            for text in bad:
                with self.assertRaises(ValueError, msg=repr(text)):
                    sheet.set_formula("B", text)
            sheet.set_cell("A", 6)
            self.assertEqual(sheet.get_cell("B"), 7)

    def test_negative_zero_is_still_a_zero_divisor(self):
        for sheet in self.each():
            sheet.set_cell("Z", -0.0)
            for text in ("7 / Z", "7 / -0", "0 / (0 * -1)", "7 / -(3 - 3)"):
                sheet.set_formula("Q", text)
                with self.assertRaises(ZeroDivisionError, msg=text):
                    sheet.get_cell("Q")

    def test_overflow_is_an_error_and_not_infinity(self):
        for sheet in self.each():
            sheet.set_cell("A", 1e308)
            for text in ("A * 10", "A + A", "-A - A", "A / 0.1"):
                sheet.set_formula("B", text)
                with self.assertRaises(OverflowError, msg=text):
                    sheet.get_cell("B")

    def test_first_error_from_the_left_wins(self):
        for sheet in self.each():
            sheet.set_formula("Zero", "1 / 0")
            sheet.set_cell("Big", 1e308)
            sheet.set_formula("Over", "Big * 10")
            sheet.set_formula("X", "Zero + Over")
            sheet.set_formula("Y", "Over + Zero")
            with self.assertRaises(ZeroDivisionError):
                sheet.get_cell("X")
            with self.assertRaises(OverflowError):
                sheet.get_cell("Y")

    def test_overwriting_drops_the_old_references(self):
        for sheet in self.each():
            sheet.set_cell("A", 1)
            sheet.set_cell("C", 100)
            sheet.set_formula("B", "A + 1")
            self.assertEqual(sheet.get_cell("B"), 2)
            sheet.set_formula("B", "C + 1")
            sheet.set_cell("A", 50)
            self.assertEqual(sheet.get_cell("B"), 101)
            sheet.set_cell("B", 7)
            sheet.set_cell("C", 0)
            self.assertEqual(sheet.get_cell("B"), 7)
            sheet.set_formula("A", "B * 2")  # B no longer reads A, so this is no cycle
            self.assertEqual(sheet.get_cell("A"), 14)

    def test_long_chain_and_deep_nesting(self):
        n = 20_000
        for sheet in self.each():
            sheet.set_cell("X0", 1)
            for i in range(1, n + 1):
                sheet.set_formula(f"X{i}", f"X{i - 1} + 1")
            self.assertEqual(sheet.get_cell(f"X{n}"), n + 1)
            sheet.set_cell("X0", 5)
            self.assertEqual(sheet.get_cell(f"X{n}"), n + 5)
            sheet.set_formula("P", "(" * n + "X0" + ")" * n)
            sheet.set_formula("M", "-" * n + "X0")
            self.assertEqual(sheet.get_cell("P"), 5)
            self.assertEqual(sheet.get_cell("M"), 5)

    def test_shared_inputs_do_not_multiply_the_work(self):
        # Each level reads the level below twice through two cells, so the number of
        # routes doubles 60 times.
        for sheet in self.each():
            sheet.set_cell("S0", 1)
            for i in range(1, 61):
                sheet.set_formula(f"L{i}", f"S{i - 1} / 2")
                sheet.set_formula(f"R{i}", f"S{i - 1} / 2")
                sheet.set_formula(f"S{i}", f"L{i} + R{i}")
            self.assertEqual(sheet.get_cell("S60"), 1)
            before = sheet.formula_evaluations
            sheet.set_cell("S0", 3)
            self.assertEqual(sheet.get_cell("S60"), 3)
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
        sheet = Spreadsheet()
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
        sheet = Spreadsheet()
        sheet.set_formula("A", "B")
        sheet.set_formula("B", "A")
        sheet.set_formula("Out", "A * 0")
        sheet.set_formula("Fine", "2 * 3")
        with self.assertRaises(CycleError):
            sheet.get_cell("Out")
        self.assertEqual(sheet.get_cell("Fine"), 6)

    def test_a_circle_wins_over_an_arithmetic_error(self):
        sheet = Spreadsheet()
        sheet.set_formula("A", "1 / 0 + A")
        with self.assertRaises(CycleError):
            sheet.get_cell("A")

    def test_long_circle(self):
        n = 20_000
        sheet = Spreadsheet()
        for i in range(n):
            sheet.set_formula(f"X{i}", f"X{(i + 1) % n}")
        with self.assertRaises(CycleError):
            sheet.get_cell("X0")

    def test_one_read_evaluates_each_formula_once(self):
        sheet = Spreadsheet()
        sheet.set_formula("A", "1 + 1")
        sheet.set_formula("B", "A + A")
        sheet.set_formula("C", "A + B + B")
        sheet.set_formula("Unrelated", "C + 1")
        self.assertEqual(sheet.formula_evaluations, 0)
        self.assertEqual(sheet.get_cell("C"), 10)
        self.assertEqual(sheet.formula_evaluations, 3)


class RefusedCycles(unittest.TestCase):
    """Both variants refuse a circular formula and change nothing."""

    def test_refusal_keeps_the_sheet(self):
        for make in REFUSING_SHEETS:
            with self.subTest(sheet=make.__name__):
                sheet = make()
                sheet.set_cell("A", 1)
                sheet.set_formula("B", "A + 1")
                sheet.set_formula("C", "B + 1")
                for name, text in (("A", "A"), ("A", "B"), ("A", "2 * C"), ("B", "A + C"),
                                   ("New", "New + 1")):
                    with self.assertRaises(CycleError, msg=(name, text)):
                        sheet.set_formula(name, text)
                self.assertEqual(sheet.get_cell("C"), 3)
                sheet.set_cell("A", 10)
                self.assertEqual(sheet.get_cell("C"), 12)
                self.assertEqual(sheet.get_cell("New"), 0)

    def test_circle_through_a_cell_that_was_never_read(self):
        for make in REFUSING_SHEETS:
            with self.subTest(sheet=make.__name__):
                sheet = make()
                sheet.set_formula("A", "B")
                sheet.set_formula("B", "C")
                with self.assertRaises(CycleError):
                    sheet.set_formula("C", "A")
                sheet.set_cell("B", 1)
                sheet.set_formula("C", "A")
                self.assertEqual(sheet.get_cell("C"), 1)

    def test_long_circle(self):
        for make in REFUSING_SHEETS:
            with self.subTest(sheet=make.__name__):
                sheet = make()
                for i in range(1, 20_001):
                    sheet.set_formula(f"X{i}", f"X{i - 1}")
                with self.assertRaises(CycleError):
                    sheet.set_formula("X0", "X20000")


class WorkCounts(unittest.TestCase):
    """The evaluation limits that define the two variants."""

    def test_variant_1_reads_do_no_evaluation(self):
        sheet = ReadHeavySpreadsheet()
        sheet.set_cell("A", 1)
        sheet.set_formula("B", "A + 1")
        sheet.set_formula("C", "A + B")
        sheet.set_formula("D", "B + C")
        sheet.set_formula("Other", "5 + 5")
        before = sheet.formula_evaluations
        for _ in range(10):
            self.assertEqual(sheet.get_cell("D"), 5)
        self.assertEqual(sheet.formula_evaluations, before)
        sheet.set_cell("A", 2)  # B, C and D change, and Other does not
        self.assertEqual(sheet.formula_evaluations - before, 3)
        self.assertEqual(sheet.get_cell("D"), 8)

    def test_variant_1_ignores_dropped_references(self):
        sheet = ReadHeavySpreadsheet()
        sheet.set_formula("B", "A + 1")
        sheet.set_formula("B", "C + 1")
        before = sheet.formula_evaluations
        sheet.set_cell("A", 9)
        self.assertEqual(sheet.formula_evaluations, before)

    def test_variant_2_writes_do_no_evaluation(self):
        sheet = WriteHeavySpreadsheet()
        sheet.set_cell("A", 0)
        sheet.set_formula("B", "A + 1")
        sheet.set_formula("C", "A + B")
        sheet.set_formula("Side", "A * 2")
        for tick in range(100):
            sheet.set_cell("A", tick)
        self.assertEqual(sheet.formula_evaluations, 0)
        self.assertEqual(sheet.get_cell("C"), 199)
        self.assertEqual(sheet.formula_evaluations, 2)  # Side was not needed
        self.assertEqual(sheet.get_cell("C"), 199)
        self.assertEqual(sheet.get_cell("B"), 100)
        self.assertEqual(sheet.formula_evaluations, 2)
        self.assertEqual(sheet.get_cell("Side"), 198)
        self.assertEqual(sheet.formula_evaluations, 3)

    def test_variant_2_recomputes_only_what_changed(self):
        sheet = WriteHeavySpreadsheet()
        sheet.set_formula("L", "A + 1")
        sheet.set_formula("R", "B + 1")
        sheet.set_formula("T", "L + R")
        self.assertEqual(sheet.get_cell("T"), 2)
        self.assertEqual(sheet.formula_evaluations, 3)
        sheet.set_cell("A", 5)
        self.assertEqual(sheet.get_cell("T"), 7)
        self.assertEqual(sheet.formula_evaluations, 5)  # L and T, but not R

    def test_variant_2_partial_reads_between_writes(self):
        sheet = WriteHeavySpreadsheet()
        sheet.set_formula("B", "A + 1")
        sheet.set_formula("C", "B + 1")
        sheet.set_formula("D", "C + 1")
        self.assertEqual(sheet.get_cell("D"), 3)
        sheet.set_cell("A", 1)
        self.assertEqual(sheet.get_cell("B"), 2)  # B is current again, C and D are not
        sheet.set_cell("A", 2)
        self.assertEqual(sheet.get_cell("D"), 5)
        self.assertEqual(sheet.get_cell("C"), 4)

    def test_the_three_designs_agree_and_variant_2_never_works_more(self):
        rng = random.Random(110)
        names = "abcdefg"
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
        sheet = WriteHeavySpreadsheet()
        sheet.set_formula("B", "1 / A")
        for _ in range(3):
            with self.assertRaises(ZeroDivisionError):
                sheet.get_cell("B")
        self.assertEqual(sheet.formula_evaluations, 1)


if __name__ == "__main__":
    unittest.main()
