"""Tests for u025. Run: practicebank test u025 --target solution"""

import random
import unittest
from collections import Counter
from itertools import product
from math import perm

from solution import BLANK, BingoBoardGenerator, BoardRules, is_valid_board

GOOD = [
    [1, 0, 21, 0, 41, 0, 61, 0, 81],
    [0, 12, 0, 32, 42, 0, 0, 72, 90],
    [10, 20, 0, 0, 43, 55, 0, 80, 0],
]


def changed(board, *edits):
    """Copy a board and apply (row, column, value) edits."""
    copy = [list(row) for row in board]
    for row, column, value in edits:
        copy[row][column] = value
    return copy


def brute_boards(rows, columns, per_row, values, minimum, ordered):
    """List every valid board by trying every value in every cell."""
    choices = [
        [0] + list(range(c * values + 1, (c + 1) * values + 1)) for c in range(columns)
    ]
    found = set()
    for cells in product(*(choices * rows)):
        grid = [cells[r * columns:(r + 1) * columns] for r in range(rows)]
        if any(columns - row.count(0) != per_row for row in grid):
            continue
        ok = True
        for column in zip(*grid):
            kept = [v for v in column if v != 0]
            if len(kept) < minimum or len(kept) != len(set(kept)):
                ok = False
            if ordered and any(a >= b for a, b in zip(kept, kept[1:])):
                ok = False
        if ok:
            found.add(tuple(grid))
    return found


def freeze(board):
    return tuple(tuple(row) for row in board)


class ValidityTests(unittest.TestCase):
    def test_examples(self):
        self.assertTrue(is_valid_board(GOOD))
        # Four numbers in row 0.
        self.assertFalse(is_valid_board(changed(GOOD, (0, 0, 0))))
        # Six numbers in row 0.
        self.assertFalse(is_valid_board(changed(GOOD, (0, 1, 11))))
        # The value 11 belongs to column 1, and 80 belongs to column 7.
        self.assertFalse(is_valid_board(changed(GOOD, (0, 0, 11))))
        self.assertFalse(is_valid_board(changed(GOOD, (0, 8, 80))))
        # The value 41 appears twice.
        self.assertFalse(is_valid_board(changed(GOOD, (1, 4, 41))))

    def test_range_ends(self):
        self.assertFalse(is_valid_board(changed(GOOD, (1, 1, 10))))
        self.assertTrue(is_valid_board(changed(GOOD, (1, 1, 11))))
        self.assertFalse(is_valid_board(changed(GOOD, (1, 8, 91))))
        self.assertFalse(is_valid_board(changed(GOOD, (0, 0, -1))))

    def test_order_rule(self):
        swapped = changed(GOOD, (0, 4, 42), (1, 4, 41))
        self.assertTrue(is_valid_board(swapped))
        self.assertFalse(is_valid_board(swapped, BoardRules(sorted_columns=True)))
        self.assertTrue(is_valid_board(GOOD, BoardRules(sorted_columns=True)))

    def test_min_per_column_rule(self):
        self.assertTrue(is_valid_board(GOOD, BoardRules(min_per_column=1)))
        # Row 0 moves its number from column 6 to column 5, so 6 is empty.
        empty = changed(GOOD, (0, 6, 0), (0, 5, 51))
        self.assertTrue(is_valid_board(empty))
        self.assertFalse(is_valid_board(empty, BoardRules(min_per_column=1)))

    def test_wrong_shapes_and_types(self):
        for bad in (None, [], GOOD[:2], GOOD + [GOOD[0]], [r[:8] for r in GOOD],
                    [None] * 3, changed(GOOD, (0, 0, True)),
                    changed(GOOD, (0, 0, 1.0)), changed(GOOD, (0, 1, None))):
            self.assertFalse(is_valid_board(bad))


class RulesTests(unittest.TestCase):
    def test_bad_rules(self):
        bad = [
            dict(rows=0), dict(rows=-1), dict(columns=0), dict(numbers_per_row=0),
            dict(values_per_column=0), dict(rows=3.0), dict(rows=True),
            dict(min_per_column=-1), dict(min_per_column=True),
            dict(sorted_columns=1), dict(numbers_per_row=10), dict(rows=11),
            dict(min_per_column=4, columns=2, numbers_per_row=2),
            dict(min_per_column=2),
        ]
        for fields in bad:
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                BoardRules(**fields)
        with self.assertRaises(ValueError):
            BingoBoardGenerator({"rows": 3})

    def test_limits_that_are_allowed(self):
        for fields in (
            dict(numbers_per_row=9),
            dict(rows=10, numbers_per_row=1),
            dict(rows=1, columns=1, numbers_per_row=1, values_per_column=1),
            dict(rows=3, columns=5, numbers_per_row=5, min_per_column=3),
            dict(rows=3, columns=3, numbers_per_row=1, min_per_column=1),
            dict(rows=3, values_per_column=3),
        ):
            rules = BoardRules(**fields)
            generator = BingoBoardGenerator(rules, random.Random(3))
            for _ in range(30):
                self.assertTrue(is_valid_board(generator.generate(), rules))

    def test_wide_board(self):
        rules = BoardRules(rows=1, columns=3000, numbers_per_row=2)
        generator = BingoBoardGenerator(rules, random.Random(3))
        self.assertTrue(is_valid_board(generator.generate(), rules))
        self.assertTrue(is_valid_board(generator.generate_uniform(), rules))


class GenerateTests(unittest.TestCase):
    def test_many_boards_are_valid(self):
        for minimum, ordered in product((0, 1), (False, True)):
            rules = BoardRules(min_per_column=minimum, sorted_columns=ordered)
            generator = BingoBoardGenerator(rules, random.Random(11))
            for _ in range(1500):
                self.assertTrue(is_valid_board(generator.generate(), rules))
                self.assertTrue(is_valid_board(generator.generate_uniform(), rules))

    def test_same_seed_gives_same_boards(self):
        a = BingoBoardGenerator(rng=random.Random(5))
        b = BingoBoardGenerator(rng=random.Random(5))
        first = [a.generate() for _ in range(5)]
        self.assertEqual(first, [b.generate() for _ in range(5)])
        self.assertGreater(len({freeze(board) for board in first}), 1)

    def test_default_source_and_fresh_result(self):
        generator = BingoBoardGenerator()
        board = generator.generate()
        self.assertTrue(is_valid_board(board))
        for row in board:
            row[:] = [BLANK] * 9
        self.assertTrue(is_valid_board(generator.generate()))

    def test_every_row_layout_and_value_is_equally_likely(self):
        generator = BingoBoardGenerator(rng=random.Random(2026))
        layouts, values, trials = Counter(), Counter(), 20000
        for _ in range(trials):
            board = generator.generate()
            for row in board:
                layouts[tuple(v != 0 for v in row)] += 1
                values.update(v for v in row if v)
        # 126 layouts share 60000 rows, and 90 values share 300000 cells.
        self.assertEqual(len(layouts), 126)
        for count in layouts.values():
            self.assertLess(abs(count - 60000 / 126), 130)
        self.assertEqual(set(values), set(range(1, 91)))
        for count in values.values():
            self.assertLess(abs(count - 300000 / 90), 350)

    def test_layouts_are_equally_likely_with_min_per_column(self):
        rules = BoardRules(2, 3, 2, 2, min_per_column=1)
        generator = BingoBoardGenerator(rules, random.Random(8))
        layouts = Counter(
            tuple(v != 0 for row in generator.generate() for v in row)
            for _ in range(12000)
        )
        self.assertEqual(len(layouts), 6)
        for count in layouts.values():
            self.assertLess(abs(count - 2000), 250)


class UniformTests(unittest.TestCase):
    def test_count_examples(self):
        self.assertEqual(
            BingoBoardGenerator().count_boards(), 824_975_441_610_163_200_000)
        self.assertEqual(BingoBoardGenerator(BoardRules(2, 3, 2, 2)).count_boards(), 60)
        self.assertEqual(
            BingoBoardGenerator(BoardRules(2, 3, 2, 2, 0, True)).count_boards(), 27)
        self.assertEqual(
            BingoBoardGenerator(BoardRules(2, 3, 2, 2, 1)).count_boards(), 48)

    def test_random_small_rules_against_brute_force(self):
        rng = random.Random(99)
        tried = 0
        while tried < 40:
            rows, columns = rng.choice([(1, 1), (1, 4), (2, 2), (2, 3), (3, 2)])
            fields = (rows, columns, rng.randint(1, columns), rng.randint(rows, 3),
                      rng.randint(0, rows), rng.random() < 0.5)
            expected = brute_boards(*fields)
            if not expected:
                with self.assertRaises(ValueError):
                    BoardRules(*fields)
                continue
            tried += 1
            rules = BoardRules(*fields)
            generator = BingoBoardGenerator(rules, rng)
            self.assertEqual(generator.count_boards(), len(expected), fields)
            for _ in range(20):
                self.assertIn(freeze(generator.generate()), expected)
                self.assertIn(freeze(generator.generate_uniform()), expected)

    def test_every_board_is_equally_likely(self):
        for ordered in (False, True):
            boards = brute_boards(2, 3, 2, 2, 0, ordered)
            generator = BingoBoardGenerator(
                BoardRules(2, 3, 2, 2, 0, ordered), random.Random(17))
            seen = Counter(
                freeze(generator.generate_uniform()) for _ in range(400 * len(boards)))
            self.assertEqual(set(seen), boards)
            for count in seen.values():
                self.assertLess(abs(count - 400), 110)

    def test_generate_is_not_uniform_over_boards(self):
        # Equal layouts mean 1/9 each. A layout with two full columns has
        # 2 * 2 = 4 boards, and the others have 2 * 2 * 2 = 8.
        generator = BingoBoardGenerator(BoardRules(2, 3, 2, 2), random.Random(4))
        trials = 36000
        seen = Counter(freeze(generator.generate()) for _ in range(trials))
        self.assertEqual(len(seen), 60)
        for board, count in seen.items():
            ways = 1
            for column in zip(*board):
                ways *= perm(2, sum(v != 0 for v in column))
            self.assertLess(abs(count - trials / 9 / ways), 170)


class SheetTests(unittest.TestCase):
    def test_sheet_uses_each_number_once(self):
        for ordered in (False, True):
            rules = BoardRules(sorted_columns=ordered)
            generator = BingoBoardGenerator(rules, random.Random(21))
            for _ in range(300):
                sheet = generator.generate_sheet()
                self.assertEqual(len(sheet), 6)
                for board in sheet:
                    self.assertTrue(is_valid_board(board, rules))
                numbers = sorted(v for b in sheet for row in b for v in row if v)
                self.assertEqual(numbers, list(range(1, 91)))

    def test_sheet_other_sizes_and_errors(self):
        rules = BoardRules(1, 2, 2, 3)
        sheet = BingoBoardGenerator(rules, random.Random(1)).generate_sheet()
        self.assertEqual(sorted(v for b in sheet for r in b for v in r), [1, 2, 3, 4, 5, 6])
        with self.assertRaises(ValueError):
            BingoBoardGenerator(BoardRules(values_per_column=11)).generate_sheet()
        with self.assertRaises(ValueError):
            BingoBoardGenerator(BoardRules(min_per_column=1)).generate_sheet()


class AdversarialTests(unittest.TestCase):
    def test_uniform_boards_with_minimum_and_order(self):
        for ordered in (False, True):
            boards = brute_boards(2, 3, 2, 2, 1, ordered)
            generator = BingoBoardGenerator(
                BoardRules(2, 3, 2, 2, 1, ordered), random.Random(31))
            self.assertEqual(generator.count_boards(), len(boards))
            seen = Counter(
                freeze(generator.generate_uniform()) for _ in range(400 * len(boards)))
            self.assertEqual(set(seen), boards)
            for count in seen.values():
                self.assertLess(abs(count - 400), 120)

    def test_sheet_where_every_row_is_full(self):
        # Every row is forced in every column, so there is no free choice of rows.
        rules = BoardRules(rows=2, columns=3, numbers_per_row=3, values_per_column=4)
        for seed in range(50):
            sheet = BingoBoardGenerator(rules, random.Random(seed)).generate_sheet()
            self.assertEqual(len(sheet), 2)
            self.assertTrue(all(is_valid_board(board, rules) for board in sheet))
            numbers = sorted(v for b in sheet for row in b for v in row)
            self.assertEqual(numbers, list(range(1, 13)))

    def test_tightest_minimum_leaves_one_shape_of_column(self):
        # 3 rows of 3 numbers and 9 columns with at least 1 allow exactly 1 per column.
        rules = BoardRules(numbers_per_row=3, min_per_column=1)
        generator = BingoBoardGenerator(rules, random.Random(12))
        for _ in range(200):
            board = generator.generate()
            self.assertTrue(is_valid_board(board, rules))
            self.assertEqual([sum(v != 0 for v in c) for c in zip(*board)], [1] * 9)
        # 9! / (3! 3! 3!) = 1680 layouts, and each number has 10 choices.
        self.assertEqual(generator.count_boards(), 1680 * 10**9)


if __name__ == "__main__":
    unittest.main()
