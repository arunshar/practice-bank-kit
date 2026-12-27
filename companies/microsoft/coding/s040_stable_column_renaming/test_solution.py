import itertools
import random
import time
import unittest

from solution import ColumnRenamer, make_unique_names


def brute_name(name, taken):
    """Try the plain name, then _1, _2, ... from the start, with linear scans."""
    base = "".join("_" if ch == "." else ch for ch in name)
    candidate, number = base, 0
    while any(candidate.casefold() == other.casefold() for other in taken):
        number += 1
        candidate = base + "_" + str(number)
    return candidate


class BruteRenamer:
    """One flat history of (table, original name, effective name) rows."""

    def __init__(self, case_sensitive=False, literal_first=False):
        self.case_sensitive = case_sensitive
        self.literal_first = literal_first
        self.rows = []

    def same(self, a, b):
        return a == b if self.case_sensitive else a.casefold() == b.casefold()

    def find(self, table, name):
        for row_table, original, effective in self.rows:
            if row_table == table and self.same(original, name):
                return effective
        return None

    def taken(self, table):
        return [row[2] for row in self.rows if row[0] == table]

    def rename_columns(self, table, names):
        if self.literal_first:
            for name in names:
                if self.find(table, name) is None and "." not in name:
                    if brute_name(name, self.taken(table)) == name:
                        self.rows.append((table, name, name))
        for name in names:
            if self.find(table, name) is None:
                self.rows.append((table, name, brute_name(name, self.taken(table))))
        return [self.find(table, name) for name in names]


def random_call(rng, case_sensitive):
    """Short names over a tiny alphabet, so collisions are frequent."""
    names, seen = [], set()
    for _ in range(rng.randint(0, 7)):
        name = "".join(rng.choice("aA._1") for _ in range(rng.randint(1, 4)))
        if rng.random() < 0.4:
            name += rng.choice(["_1", "_2", ".1", "_1_1", "_01"])
        key = name if case_sensitive else name.casefold()
        if key not in seen:
            seen.add(key)
            names.append(name)
    return names


def same_base_names(length):
    """All 2**length strings of dots and underscores. They share one base."""
    return ["".join(chars) for chars in itertools.product("._", repeat=length)]


class ExampleTests(unittest.TestCase):
    def run_calls(self, renamer, calls):
        for names, expected in calls:
            self.assertEqual(renamer.rename_columns("T", names), expected)

    def test_example_1_source(self):
        self.run_calls(ColumnRenamer(), [
            (["colB", "colB_1", "col.B"], ["colB", "colB_1", "col_B"]),
            (["col.B", "colB", "new.col"], ["col_B", "colB", "new_col"]),
            (["colB_1", "col.B", "col_B"], ["colB_1", "col_B", "col_B_1"]),
        ])

    def test_example_2_literal_looks_numbered(self):
        self.run_calls(ColumnRenamer(), [
            (["a.b", "a_b_1", "a_b"], ["a_b", "a_b_1", "a_b_2"]),
        ])

    def test_example_3_dropped_column_returns(self):
        self.run_calls(ColumnRenamer(), [
            (["a.b"], ["a_b"]),
            (["a_b"], ["a_b_1"]),
            (["a_b", "a.b"], ["a_b_1", "a_b"]),
        ])

    def test_example_4_case_only_change(self):
        self.run_calls(ColumnRenamer(), [
            (["Col.B"], ["Col_B"]),
            (["col.b"], ["Col_B"]),
        ])


class BaseRuleTests(unittest.TestCase):
    def test_empty_call_and_empty_name(self):
        renamer = ColumnRenamer()
        self.assertEqual(renamer.rename_columns("T", []), [])
        self.assertEqual(renamer.rename_columns("T", [""]), [""])
        self.assertEqual(renamer.rename_columns("T", ["_1", ""]), ["_1", ""])

    def test_every_dot_is_replaced(self):
        self.assertEqual(ColumnRenamer().rename_columns("T", ["a..b.c."]), ["a__b_c_"])

    def test_tables_are_separate(self):
        renamer = ColumnRenamer()
        self.assertEqual(renamer.rename_columns("T", ["a.b", "a_b"]), ["a_b", "a_b_1"])
        self.assertEqual(renamer.rename_columns("U", ["a_b", "a.b"]), ["a_b", "a_b_1"])
        self.assertEqual(renamer.rename_columns("t", ["a_b"]), ["a_b"])
        self.assertEqual(renamer.rename_columns("T", ["a_b"]), ["a_b_1"])

    def test_two_objects_are_separate(self):
        self.assertEqual(ColumnRenamer().rename_columns("T", ["a.b"]), ["a_b"])
        self.assertEqual(ColumnRenamer().rename_columns("T", ["a_b"]), ["a_b"])

    def test_conflict_ignores_case_and_keeps_own_spelling(self):
        self.assertEqual(
            ColumnRenamer().rename_columns("T", ["Col.B", "cOL_b"]), ["Col_B", "cOL_b_1"]
        )

    def test_generated_name_blocks_a_later_literal(self):
        renamer = ColumnRenamer()
        self.assertEqual(renamer.rename_columns("T", ["x.y", "x_y"]), ["x_y", "x_y_1"])
        # The literal ending _1 is ordinary text, so the result is x_y_1_1.
        self.assertEqual(renamer.rename_columns("T", ["X_Y_1"]), ["X_Y_1_1"])

    def test_number_taken_by_a_literal_between_calls(self):
        renamer = ColumnRenamer()
        self.assertEqual(renamer.rename_columns("T", ["a.b.c", "a_b.c"]), ["a_b_c", "a_b_c_1"])
        self.assertEqual(renamer.rename_columns("T", ["a_b_c_2"]), ["a_b_c_2"])
        self.assertEqual(renamer.rename_columns("T", ["a.b_c"]), ["a_b_c_3"])

    def test_gap_in_numbers_is_filled(self):
        renamer = ColumnRenamer()
        renamer.rename_columns("T", ["a.b", "a_b_2"])
        self.assertEqual(renamer.rename_columns("T", ["a_b"]), ["a_b_1"])

    def test_literals_that_look_numbered_twice(self):
        self.assertEqual(
            ColumnRenamer().rename_columns("T", ["a.b", "a_b", "a_b_1", "a_b_1_1", "a_b.1"]),
            ["a_b", "a_b_1", "a_b_1_1", "a_b_1_1_1", "a_b_1_2"],
        )

    def test_generated_name_blocks_a_literal_in_another_case(self):
        renamer = ColumnRenamer()
        self.assertEqual(renamer.rename_columns("T", ["K.x", "k_X"]), ["K_x", "k_X_1"])
        self.assertEqual(renamer.rename_columns("T", ["k_x.1", "K.X"]), ["k_x_1_1", "K_x"])

    def test_leading_zero_is_not_a_generated_number(self):
        self.assertEqual(
            ColumnRenamer().rename_columns("T", ["a.b", "a_b_01", "a_b"]),
            ["a_b", "a_b_01", "a_b_1"],
        )

    def test_unicode_case(self):
        renamer = ColumnRenamer()
        self.assertEqual(renamer.rename_columns("T", ["Stra\u00dfe"]), ["Stra\u00dfe"])
        self.assertEqual(renamer.rename_columns("T", ["STRASSE"]), ["Stra\u00dfe"])
        # Different columns whose shown names match only under full case folding.
        self.assertEqual(renamer.rename_columns("U", ["\u00df.x", "SS_x"]), ["\u00df_x", "SS_x_1"])

    def test_input_list_is_not_changed_and_results_are_fresh(self):
        renamer = ColumnRenamer()
        names = ["a.b", "c"]
        first = renamer.rename_columns("T", names)
        self.assertEqual(names, ["a.b", "c"])
        first[0] = "changed"
        self.assertEqual(renamer.rename_columns("T", names), ["a_b", "c"])


class ErrorTests(unittest.TestCase):
    def test_repeated_column_raises_and_changes_nothing(self):
        renamer = ColumnRenamer()
        with self.assertRaises(ValueError):
            renamer.rename_columns("T", ["a.b", "x", "X"])
        self.assertEqual(renamer.rename_columns("T", ["a_b"]), ["a_b"])

    def test_repeat_of_a_known_column_raises(self):
        renamer = ColumnRenamer()
        renamer.rename_columns("T", ["a"])
        with self.assertRaises(ValueError):
            renamer.rename_columns("T", ["a", "a"])

    def test_wrong_types(self):
        renamer = ColumnRenamer()
        for table, names in [("T", "abc"), ("T", ["a.b", None]), ("T", [1]), (None, ["a"])]:
            with self.subTest(table=table, names=names):
                with self.assertRaises(ValueError):
                    renamer.rename_columns(table, names)
        self.assertEqual(renamer.rename_columns("T", ["a_b"]), ["a_b"])
        with self.assertRaises(ValueError):
            make_unique_names("abc")
        with self.assertRaises(ValueError):
            make_unique_names(["a", 2])


class VariantTests(unittest.TestCase):
    def test_one_call_only(self):
        self.assertEqual(make_unique_names(["a", "a", "A"]), ["a", "a_1", "A_2"])
        self.assertEqual(make_unique_names(["a", "a_1", "a", "a"]), ["a", "a_1", "a_2", "a_3"])
        self.assertEqual(make_unique_names(["a", "a", "a_1"]), ["a", "a_1", "a_1_1"])
        self.assertEqual(make_unique_names([]), [])

    def test_case_sensitive_identity(self):
        renamer = ColumnRenamer(case_sensitive_identity=True)
        self.assertEqual(
            renamer.rename_columns("T", ["colB", "colB_1", "colb"]), ["colB", "colB_1", "colb_2"]
        )
        self.assertEqual(renamer.rename_columns("T", ["colb", "colB"]), ["colb_2", "colB"])
        with self.assertRaises(ValueError):
            renamer.rename_columns("T", ["q", "q"])

    def test_literal_names_first(self):
        renamer = ColumnRenamer(literal_names_first=True)
        self.assertEqual(
            renamer.rename_columns("T", ["a.b", "a_b", "a_b_1"]), ["a_b_2", "a_b", "a_b_1"]
        )
        # A name from an earlier call still wins over a new literal.
        self.assertEqual(renamer.rename_columns("T", ["a_b_2", "a.b"]), ["a_b_2_1", "a_b_2"])

    def test_both_options(self):
        renamer = ColumnRenamer(case_sensitive_identity=True, literal_names_first=True)
        # "A" loses to "a", but it must not take the free literal "a_1".
        self.assertEqual(renamer.rename_columns("T", ["a", "A", "a_1"]), ["a", "A_2", "a_1"])


class RandomTests(unittest.TestCase):
    def test_histories_match_brute_force(self):
        rng = random.Random(40)
        for case_sensitive, literal_first in itertools.product([False, True], repeat=2):
            for _ in range(250):
                fast = ColumnRenamer(
                    case_sensitive_identity=case_sensitive, literal_names_first=literal_first
                )
                slow = BruteRenamer(case_sensitive, literal_first)
                for _ in range(rng.randint(1, 8)):
                    table = rng.choice(["T", "U"])
                    names = random_call(rng, case_sensitive)
                    got = fast.rename_columns(table, names)
                    self.assertEqual(got, slow.rename_columns(table, names), names)
                    self.assertEqual(len({g.casefold() for g in got}), len(names))

    def test_one_call_matches_brute_force(self):
        rng = random.Random(41)
        for _ in range(500):
            names = [
                rng.choice(["a", "A", "a_1", "a.1", "a_1_1", "b", "a_2"])
                for _ in range(rng.randint(0, 12))
            ]
            expected = []
            for name in names:
                expected.append(brute_name(name, expected))
            self.assertEqual(make_unique_names(names), expected)


class ScaleTests(unittest.TestCase):
    def test_many_columns_with_one_base(self):
        names = same_base_names(14)  # 16384 columns that all want one name
        base = "_" * 14
        expected = [base] + [f"{base}_{i}" for i in range(1, len(names))]
        renamer = ColumnRenamer()
        start = time.perf_counter()
        got = [renamer.rename_columns("T", [name])[0] for name in names]
        elapsed = time.perf_counter() - start
        self.assertEqual(got, expected)
        self.assertEqual(renamer.rename_columns("T", names[::-1]), expected[::-1])
        self.assertLess(elapsed, 4.0)

    def test_largest_call(self):
        names = [f"c.{i}" for i in range(100_000)]
        self.assertEqual(
            ColumnRenamer().rename_columns("T", names), [f"c_{i}" for i in range(100_000)]
        )


if __name__ == "__main__":
    unittest.main()
