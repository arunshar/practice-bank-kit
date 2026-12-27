import random
import sqlite3
import unittest
from fractions import Fraction

from solution import (HEADER, TOP_DEPARTMENT_SQL, PriceBoard,
                      department_averages, highest_average_department,
                      solve_text)

HEAD = ["item", "department", "price"]

SOURCE_ROWS = [
    ["apple", "fruit", 3.5],
    ["broccoli", "vegetable", 2],
    ["banana", "fruit", 2.5],
    ["carrot", "vegetable", 1],
]

SOURCE_TEXT = """4
apple fruit 3.5
broccoli vegetable 2
banana fruit 2.5
carrot vegetable 1
"""


def table(*rows):
    return [list(HEAD)] + [list(r) for r in rows]


def brute(rows):
    """Quadratic reference on integer cents, written without the solution."""
    names = []
    for _, dept, _ in rows:
        if dept not in names:
            names.append(dept)
    means = []
    for name in names:
        cents = [round(p * 100) for _, d, p in rows if d == name]
        means.append((name, Fraction(sum(cents), 100 * len(cents))))
    ranked = []
    left = list(means)
    while left:
        top = left[0]
        for pair in left[1:]:
            if pair[1] > top[1]:
                top = pair
        left.remove(top)
        ranked.append((top[0], float(top[1])))
    return ranked[0], ranked


def run_sql(rows):
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, item TEXT, "
               "department TEXT, price_cents INTEGER)")
    db.executemany(
        "INSERT INTO items (item, department, price_cents) VALUES (?, ?, ?)",
        [(i, d, round(p * 100)) for i, d, p in rows])
    result = db.execute(TOP_DEPARTMENT_SQL).fetchone()
    db.close()
    return result


class SourceExamples(unittest.TestCase):
    def test_list_example(self):
        self.assertEqual(highest_average_department(table(*SOURCE_ROWS)),
                         ("fruit", 3.0))

    def test_text_example(self):
        self.assertEqual(solve_text(SOURCE_TEXT), "('fruit', 3.0)")

    def test_sql_example(self):
        self.assertEqual(run_sql(SOURCE_ROWS), ("fruit", 3.0))

    def test_header_constant(self):
        self.assertEqual(list(HEADER), HEAD)


class Rules(unittest.TestCase):
    def test_single_item(self):
        self.assertEqual(highest_average_department(table(("x", "d", 7))),
                         ("d", 7.0))

    def test_average_not_sum_and_not_max(self):
        t = table(("a", "many", 5), ("b", "many", 5), ("c", "many", 5),
                  ("d", "spiky", 10), ("e", "spiky", 0), ("f", "one", 6))
        self.assertEqual(highest_average_department(t), ("one", 6.0))

    def test_tie_goes_to_first_appearance(self):
        rows = [("a", "zeta", 1), ("b", "alpha", 2), ("c", "zeta", 3)]
        self.assertEqual(highest_average_department(table(*rows)),
                         ("zeta", 2.0))
        self.assertEqual(run_sql(rows), ("zeta", 2.0))

    def test_tie_order_is_first_row_not_last_row(self):
        rows = [("a", "first", 4), ("b", "second", 4), ("c", "first", 4)]
        self.assertEqual(highest_average_department(table(*rows))[0], "first")

    def test_decimal_tie_that_float_sums_get_wrong(self):
        # 0.1 + 0.2 + 0.3 is 0.6000000000000001 in binary floating point.
        rows = [("a", "bakery", 0.2), ("b", "dairy", 0.1),
                ("c", "dairy", 0.2), ("d", "dairy", 0.3)]
        self.assertEqual(highest_average_department(table(*rows)),
                         ("bakery", 0.2))
        text = ("4\na bakery 0.2\nb dairy 0.1\nc dairy 0.2\n"
                "d dairy 0.3\n")
        self.assertEqual(solve_text(text), "('bakery', 0.2)")
        self.assertEqual(run_sql(rows), ("bakery", 0.2))

    def test_tiny_real_difference_is_not_a_tie(self):
        t = table(("a", "low", 1000000.00), ("b", "high", 1000000.01))
        self.assertEqual(highest_average_department(t)[0], "high")

    def test_all_free(self):
        t = table(("a", "p", 0), ("b", "q", 0.0))
        self.assertEqual(highest_average_department(t), ("p", 0.0))

    def test_names_are_case_sensitive(self):
        t = table(("a", "Fruit", 1), ("b", "fruit", 9))
        self.assertEqual(highest_average_department(t), ("fruit", 9.0))

    def test_same_item_twice_counts_twice(self):
        t = table(("a", "d", 1), ("a", "d", 1), ("b", "d", 4), ("c", "e", 2.5))
        self.assertEqual(highest_average_department(t), ("e", 2.5))

    def test_tuple_rows_and_input_unchanged(self):
        t = [HEADER, ("a", "d", 2)]
        copy = list(t)
        self.assertEqual(highest_average_department(t), ("d", 2.0))
        self.assertEqual(t, copy)


class Invalid(unittest.TestCase):
    def assert_bad(self, t):
        with self.assertRaises(ValueError):
            highest_average_department(t)

    def test_tables(self):
        self.assert_bad([])
        self.assert_bad([HEAD])
        self.assert_bad([["apple", "fruit", 3.5]])
        self.assert_bad([["item", "price", "department"], ["a", "d", 1]])
        self.assert_bad([HEAD, ["a", "d"]])
        self.assert_bad([HEAD, ["a", "d", 1, 2]])

    def test_prices(self):
        for price in (-1, -0.5, float("nan"), float("inf"), "3", None, True):
            with self.subTest(price=price):
                self.assert_bad(table(("a", "d", price)))

    def test_text(self):
        for text in ("", "0\n", "x\na d 1", "-1\na d 1", "2\na d 1",
                     "1\na d 1\nb e 2", "1\na d", "1\na d -1", "1\na d 1/2",
                     "1\na d nan", "1\na d 1e3", "1\na d \u0663",
                     "\u0661\na d 1", "1\nred apple fruit 1"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve_text(text)

    def test_text_windows_line_ends_and_trailing_blanks(self):
        self.assertEqual(solve_text("1\r\na d 1\r\n\r\n"), "('d', 1.0)")


class Extensions(unittest.TestCase):
    def test_ranking(self):
        t = table(("a", "low", 1), ("b", "tie1", 5), ("c", "top", 9),
                  ("d", "tie2", 5))
        self.assertEqual(department_averages(t),
                         [("top", 9.0), ("tie1", 5.0), ("tie2", 5.0),
                          ("low", 1.0)])

    def test_board_changes_over_time(self):
        board = PriceBoard()
        with self.assertRaises(ValueError):
            board.best()
        self.assertEqual(board.averages(), [])
        board.add("a", "x", 5)
        board.add("b", "y", 5)
        self.assertEqual(board.best(), ("x", 5.0))
        board.add("c", "y", 7)
        self.assertEqual(board.best(), ("y", 6.0))
        board.add("d", "y", 0)
        self.assertEqual(board.best(), ("x", 5.0))
        self.assertEqual(board.averages(), [("x", 5.0), ("y", 4.0)])

    def test_board_rejected_item_leaves_no_trace(self):
        board = PriceBoard()
        with self.assertRaises(ValueError):
            board.add("a", "ghost", -1)
        board.add("b", "real", 0)
        self.assertEqual(board.averages(), [("real", 0.0)])


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(132)
        depts = ["a", "b", "c", "d", "e"]
        for trial in range(400):
            # A few price levels make ties common.
            step = rng.choice([0.1, 0.01, 1, 0.5])
            rows = [("i%d" % k, rng.choice(depts),
                     round(rng.randrange(6) * step, 2))
                    for k in range(rng.randint(1, 14))]
            best, ranked = brute(rows)
            with self.subTest(trial=trial, rows=rows):
                self.assertEqual(highest_average_department(table(*rows)), best)
                self.assertEqual(department_averages(table(*rows)), ranked)
                self.assertEqual(run_sql(rows), best)
                text = str(len(rows)) + "\n" + "\n".join(
                    "%s %s %s" % r for r in rows)
                self.assertEqual(solve_text(text), repr(best))
                board = PriceBoard()
                for k, row in enumerate(rows):
                    board.add(*row)
                    self.assertEqual(board.best(), brute(rows[:k + 1])[0])

    def test_full_size(self):
        rows = [("i", "d%d" % (k % 1000), (k % 1000) / 100)
                for k in range(100_000)]
        self.assertEqual(highest_average_department(table(*rows)),
                         ("d999", 9.99))


class Adversarial(unittest.TestCase):
    def test_price_beyond_float_range_is_a_value_error(self):
        with self.assertRaises(ValueError):
            highest_average_department(table(("a", "d", 10**400)))
        with self.assertRaises(ValueError):
            solve_text("1\na d " + "9" * 400)
        board = PriceBoard()
        with self.assertRaises(ValueError):
            board.add("a", "ghost", 10**400)
        self.assertEqual(board.averages(), [])

    def test_largest_floats_and_non_ascii_names(self):
        huge = 1.7976931348623157e308
        t = table(("a", "\u00e9t\u00e9", huge), ("b", "\u00e9t\u00e9", huge))
        self.assertEqual(highest_average_department(t), ("\u00e9t\u00e9", huge))
    def test_price_limit_is_inclusive(self):
        limit = (2**53 - 1) * 2**971  # the largest finite float, as an int
        self.assertEqual(highest_average_department(table(("a", "d", limit))),
                         ("d", float(limit)))
        with self.assertRaises(ValueError):
            highest_average_department(table(("a", "d", limit + 1)))

if __name__ == "__main__":
    unittest.main()
