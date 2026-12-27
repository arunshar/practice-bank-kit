import random
import unittest

from solution import ExcelSumSheet, FastReadSpreadsheet, PairSumSheet, Spreadsheet

BOTH = (Spreadsheet, FastReadSpreadsheet)


class Model:
    """Brute force: store the text, and evaluate everything again on each read."""

    def __init__(self):
        self.cells = {}  # name -> int or list of terms (int or name)

    def depends_on(self, start, target):
        """True if start is target or reaches it by following its formula."""
        if start == target:
            return True
        content = self.cells.get(start, 0)
        return isinstance(content, list) and any(
            isinstance(t, str) and self.depends_on(t, target) for t in content)

    def value(self, name):
        content = self.cells.get(name, 0)
        return content if isinstance(content, int) else self.total(content)

    def total(self, terms):
        return sum(t if isinstance(t, int) else self.value(t) for t in terms)


class BaseSheetTests(unittest.TestCase):
    def each(self, rows=5, columns=5):
        """Return one empty sheet of each class."""
        return [cls(rows, columns) for cls in BOTH]

    def test_example_1_live_formula(self):
        for s in self.each():
            s.set("A1", 4)
            s.set("B1", 6)
            s.set_formula("C1", "=A1+B1+10")
            self.assertEqual(s.get("C1"), 20)
            s.set("A1", 1)
            self.assertEqual(s.get("C1"), 17)

    def test_example_2_chain_and_overwrite(self):
        for s in self.each():
            s.set("A1", 2)
            s.set_formula("B1", "=A1+A1")
            s.set_formula("C1", "=B1+1")
            self.assertEqual(s.get("C1"), 5)
            s.set("B1", 7)
            self.assertEqual(s.get("C1"), 8)
            s.set("A1", 100)
            self.assertEqual((s.get("B1"), s.get("C1")), (7, 8))

    def test_example_3_range_and_repeat(self):
        for s in self.each():
            s.set("A1", 1)
            s.set("A2", 2)
            s.set("B2", 5)
            s.set_formula("D4", "=A1:B2+A1")
            self.assertEqual(s.get("D4"), 9)
            s.set("A1", 10)
            self.assertEqual(s.get("D4"), 27)

    def test_example_4_cycle_rejected_and_sheet_unchanged(self):
        for s in self.each():
            s.set("B1", 3)
            s.set_formula("A1", "=B1")
            with self.assertRaises(ValueError):
                s.set_formula("B1", "=A1+1")
            self.assertEqual((s.get("A1"), s.get("B1")), (3, 3))
            s.set("B1", 9)
            self.assertEqual(s.get("A1"), 9)

    def test_empty_cells_and_evaluate(self):
        for s in self.each():
            self.assertEqual(s.get("E5"), 0)
            self.assertEqual(s.evaluate("=5+7"), 12)
            self.assertEqual(s.evaluate("=A1:E5"), 0)
            s.set("A1", -4)
            s.set_formula("A2", "=A1+A1")
            self.assertEqual(s.evaluate("=A2+A1+007"), -5)
            self.assertEqual(s.evaluate("=0"), 0)

    def test_evaluate_does_not_store(self):
        for s in self.each():
            s.set("A1", 1)
            self.assertEqual(s.evaluate("=A1+1"), 2)
            self.assertEqual(s.get("A1"), 1)

    def test_reference_to_empty_cell_stays_live(self):
        for s in self.each():
            s.set_formula("A1", "=B1")
            self.assertEqual(s.get("A1"), 0)
            s.set("B1", 3)
            self.assertEqual(s.get("A1"), 3)
            s.clear("B1")
            self.assertEqual(s.get("A1"), 0)
            s.set("B1", 8)
            self.assertEqual(s.get("A1"), 8)

    def test_clear_formula_cell(self):
        for s in self.each():
            s.set("A1", 5)
            s.set_formula("B1", "=A1")
            s.set_formula("C1", "=B1")
            self.assertEqual(s.get("C1"), 5)
            s.clear("B1")
            self.assertEqual((s.get("B1"), s.get("C1")), (0, 0))
            s.set("A1", 6)
            self.assertEqual((s.get("B1"), s.get("C1")), (0, 0))
            s.clear("B1")  # clearing an empty cell is allowed
            self.assertEqual(s.get("B1"), 0)

    def test_replaced_formula_drops_old_links(self):
        for s in self.each():
            s.set_formula("A1", "=B1")
            s.set_formula("A1", "=C1")
            s.set_formula("B1", "=A1")  # legal, because A1 no longer uses B1
            s.set("C1", 4)
            self.assertEqual((s.get("A1"), s.get("B1")), (4, 4))
            s.set("A1", 1)
            s.set_formula("C1", "=B1")
            self.assertEqual(s.get("C1"), 1)

    def test_formula_of_plain_numbers(self):
        for s in self.each():
            s.set_formula("A1", "=2+3")
            s.set_formula("B1", "=A1")
            self.assertEqual(s.get("B1"), 5)

    def test_cycles_of_every_length(self):
        for s in self.each():
            for bad in ("=A1", "=A1:A1", "=3+A1:C3"):
                with self.assertRaises(ValueError):
                    s.set_formula("A1", bad)
            s.set_formula("A1", "=B1")
            s.set_formula("B1", "=C1")
            s.set_formula("C1", "=D1")
            with self.assertRaises(ValueError):
                s.set_formula("D1", "=E1+A1")
            s.set("E1", 50)
            self.assertEqual((s.get("D1"), s.get("A1")), (0, 0))
            s.set("D1", 6)
            self.assertEqual(s.get("A1"), 6)

    def test_range_corner_rules(self):
        for s in self.each():
            s.set("B2", 7)
            self.assertEqual(s.evaluate("=B2:B2"), 7)
            self.assertEqual(s.evaluate("=A1:B2+B2:E5"), 14)
            self.assertEqual(s.evaluate("=A1:A5"), 0)
            for bad in ("=B2:A1", "=A2:B1", "=B1:A2"):
                with self.assertRaises(ValueError):
                    s.evaluate(bad)

    def test_invalid_cell_names(self):
        bad_names = ("", "A", "1", "A0", "A01", "A6", "F1", "a1", "1A", "A-1", " A1",
                     "A1 ", "A1B", "$A$1", "A\u0661", "\u00c91", "A1:A2", None, 11, ("A", 1))
        for s in self.each():
            s.set("E5", 1)  # the last corner is valid
            self.assertEqual(s.get("E5"), 1)
            for bad in bad_names:
                for call in (s.get, s.clear, lambda c: s.set(c, 1),
                             lambda c: s.set_formula(c, "=1")):
                    with self.assertRaises(ValueError, msg=repr(bad)):
                        call(bad)

    def test_invalid_formulas_leave_the_cell_alone(self):
        bad_formulas = ("", "=", "A1", "5", "=A1+", "=+A1", "=A1++B1", "=A1-B1", "=-1",
                        "= A1", "=A1 + B1", "=F1", "=A6", "=A0", "=A1:", "=:A1",
                        "=A1:A2:A3", "=A1:F1", "=1.5", "=\u0663", "=1:2", "==A1", None, 5)
        for s in self.each():
            s.set("C3", 12)
            for bad in bad_formulas:
                with self.assertRaises(ValueError, msg=repr(bad)):
                    s.set_formula("C3", bad)
                with self.assertRaises(ValueError, msg=repr(bad)):
                    s.evaluate(bad)
            self.assertEqual(s.get("C3"), 12)

    def test_invalid_values_and_sizes(self):
        for s in self.each():
            s.set("A1", 2)
            for bad in (True, 1.0, "3", None):
                with self.assertRaises(ValueError):
                    s.set("A1", bad)
            self.assertEqual(s.get("A1"), 2)
        for cls in BOTH:
            for rows, columns in ((0, 1), (1, 0), (-1, 3), (True, 1), (2.0, 2), ("2", 2)):
                with self.assertRaises(ValueError):
                    cls(rows, columns)

    def test_two_letter_columns(self):
        for s in self.each(2, 28):
            for value, name in enumerate(("Z1", "AA1", "AB1"), start=1):
                s.set(name, value)
            self.assertEqual([s.get(n) for n in ("A1", "Z1", "AA1", "AB1")], [0, 1, 2, 3])
            self.assertEqual(s.evaluate("=Z1:AB2"), 6)
            with self.assertRaises(ValueError):
                s.get("AC1")

    def test_rejected_formula_keeps_the_old_formula_live(self):
        for s in self.each():
            s.set_formula("A1", "=B1+B1")
            s.set_formula("C1", "=A1")
            for bad in ("=C1+D1", "=D1+A1:B2", "=D1+Z9"):
                with self.assertRaises(ValueError):
                    s.set_formula("A1", bad)
            s.set("B1", 4)   # the old link still works
            s.set("D1", 50)  # no link from the refused formulas remains
            self.assertEqual((s.get("A1"), s.get("C1")), (8, 8))
            s.set_formula("D1", "=C1")  # legal, because A1 never used D1
            self.assertEqual(s.get("D1"), 8)

    def test_changes_that_cancel_or_meet_again(self):
        for s in self.each():
            s.set_formula("B1", "=A1")
            s.set_formula("C1", "=A1+A1+B1")
            s.set_formula("D1", "=C1+B1+A1:C1")
            for value in (3, -3, 0, 0, 7):
                s.set("A1", value)
                self.assertEqual(s.get("D1"), 9 * value)
            s.set_formula("A1", "=7")  # same value, new kind of content
            self.assertEqual(s.get("D1"), 63)
            s.set_formula("A1", "=E1+7")
            s.set("E1", -7)
            self.assertEqual(s.get("D1"), 0)

    def test_long_chain(self):
        n = 20000
        for s in self.each(n, 1):
            for row in range(2, n + 1):
                s.set_formula(f"A{row}", f"=A{row - 1}+1")
            s.set("A1", 5)
            self.assertEqual(s.get(f"A{n}"), n + 4)
            s.set("A1", 0)
            self.assertEqual(s.get(f"A{n}"), n - 1)
            with self.assertRaises(ValueError):
                s.set_formula("A1", f"=A{n}")

    def test_shared_inputs_do_not_explode(self):
        # Each layer uses both cells of the layer above, so paths double per row.
        n = 60
        for s in self.each(n, 3):
            for row in range(2, n + 1):
                for col in "AB":
                    s.set_formula(f"{col}{row}", f"=A{row - 1}+B{row - 1}")
            s.set("A1", 1)
            self.assertEqual(s.get(f"A{n}"), 2 ** (n - 2))
            s.set("C1", 3)
            s.set_formula("A1", "=C1")
            self.assertEqual(s.get(f"B{n}"), 3 * 2 ** (n - 2))

    def test_random_against_model(self):
        names = [c + r for c in "ABC" for r in "123"]
        rejected = 0
        for seed in range(150):
            rng = random.Random(seed)
            sheets = [cls(3, 3) for cls in BOTH]
            model = Model()
            for _ in range(60):
                name = rng.choice(names)
                action = rng.random()
                if action < 0.3:
                    value = rng.randint(-9, 9)
                    model.cells[name] = value
                    for s in sheets:
                        s.set(name, value)
                elif action < 0.4:
                    model.cells.pop(name, None)
                    for s in sheets:
                        s.clear(name)
                elif action < 0.85:
                    text, terms = self.random_formula(rng)
                    if any(isinstance(t, str) and model.depends_on(t, name) for t in terms):
                        rejected += 1
                        for s in sheets:
                            with self.assertRaises(ValueError):
                                s.set_formula(name, text)
                    else:
                        model.cells[name] = terms
                        for s in sheets:
                            s.set_formula(name, text)
                else:
                    text, terms = self.random_formula(rng)
                    for s in sheets:
                        self.assertEqual(s.evaluate(text), model.total(terms))
                # Read only some cells, so that up-to-date and outdated ones mix.
                for read in rng.sample(names, rng.choice((0, 1, 2, 9))):
                    for s in sheets:
                        self.assertEqual(s.get(read), model.value(read), (seed, read))
        self.assertGreater(rejected, 100)

    @staticmethod
    def random_formula(rng):
        text, terms = [], []
        for _ in range(rng.randint(1, 3)):
            kind = rng.random()
            if kind < 0.2:
                number = rng.randint(0, 9)
                text.append(str(number))
                terms.append(number)
            elif kind < 0.85:
                name = rng.choice("ABC") + rng.choice("123")
                text.append(name)
                terms.append(name)
            else:
                left, right = sorted(rng.choices("ABC", k=2))
                top, bottom = sorted(rng.choices("123", k=2))
                text.append(f"{left}{top}:{right}{bottom}")
                terms += [c + r for c in "ABC" for r in "123"
                          if left <= c <= right and top <= r <= bottom]
        return "=" + "+".join(text), terms


class ExcelSumSheetTests(unittest.TestCase):
    def test_public_example(self):
        s = ExcelSumSheet(3, "C")
        s.set(1, "A", 2)
        self.assertEqual(s.sum(3, "C", ["A1", "A1:B2"]), 4)
        s.set(2, "B", 2)
        self.assertEqual(s.get(3, "C"), 6)

    def test_sum_is_replaced_by_set_and_by_sum(self):
        s = ExcelSumSheet(3, "C")
        s.set(1, "A", 5)
        self.assertEqual(s.sum(1, "B", ["A1", "A1"]), 10)
        self.assertEqual(s.sum(1, "C", ["B1"]), 10)
        s.set(1, "B", 1)
        s.set(1, "A", 100)
        self.assertEqual((s.get(1, "B"), s.get(1, "C")), (1, 1))
        self.assertEqual(s.sum(1, "B", ("A1:A3",)), 100)
        self.assertEqual(s.get(1, "C"), 100)

    def test_errors_leave_the_sheet_unchanged(self):
        s = ExcelSumSheet(3, "C")
        s.set(1, "A", 5)
        s.sum(1, "B", ["A1"])
        for numbers in (["B1"], ["A1:C3"], [], "A1", None, ["5"], ["A4"], ["D1"],
                        ["B1:A1"], ["A1+A2"], ["A1", 3]):
            with self.assertRaises(ValueError, msg=repr(numbers)):
                s.sum(1, "A", numbers)
        self.assertEqual((s.get(1, "A"), s.get(1, "B")), (5, 5))

    def test_invalid_positions_values_and_sizes(self):
        s = ExcelSumSheet(3, "C")
        for row, column in ((0, "A"), (-1, "A"), (4, "A"), (1, "D"), (1, "a"), (1, ""),
                            (1, "A1"), (1, 1), ("1", "A"), (True, "A"), (1, None)):
            for call in (lambda: s.get(row, column), lambda: s.set(row, column, 1),
                         lambda: s.sum(row, column, ["A1"])):
                with self.assertRaises(ValueError, msg=repr((row, column))):
                    call()
        for bad in (True, 2.5, "1", None):
            with self.assertRaises(ValueError):
                s.set(1, "A", bad)
        for height, width in ((0, "A"), (-2, "A"), (3, ""), (3, "c"), (3, 3), ("3", "C")):
            with self.assertRaises(ValueError):
                ExcelSumSheet(height, width)


class PairSumSheetTests(unittest.TestCase):
    def test_public_example(self):
        s = PairSumSheet(3)
        self.assertEqual(s.get_value("=5+7"), 12)
        s.set_cell("A1", 10)
        self.assertEqual(s.get_value("=A1+6"), 16)
        s.set_cell("B2", 15)
        self.assertEqual(s.get_value("=A1+B2"), 25)
        s.reset_cell("A1")
        self.assertEqual(s.get_value("=A1+B2"), 15)

    def test_edges(self):
        s = PairSumSheet(1000)
        s.set_cell("Z1000", 4)
        self.assertEqual(s.get_value("=Z1000+Z1000"), 8)
        s.reset_cell("C5")  # resetting an unset cell is allowed
        self.assertEqual(s.get_value("=C5+0"), 0)

    def test_invalid_input(self):
        s = PairSumSheet(3)
        for bad in ("A1+B1", "=A1", "=A1+B1+C1", "=A1+", "=A4+1", "=A0+1", "=AA1+1",
                    "=a1+1", "=A1:A2+1", "=\u0661+1", "", None):
            with self.assertRaises(ValueError, msg=repr(bad)):
                s.get_value(bad)
        for bad in ("A0", "A4", "AA1", "a1", "", None):
            with self.assertRaises(ValueError):
                s.set_cell(bad, 1)
            with self.assertRaises(ValueError):
                s.reset_cell(bad)
        for bad in (True, 1.5, "1", None):
            with self.assertRaises(ValueError):
                s.set_cell("A1", bad)
        for bad in (0, -1, True, "3"):
            with self.assertRaises(ValueError):
                PairSumSheet(bad)


if __name__ == "__main__":
    unittest.main()
