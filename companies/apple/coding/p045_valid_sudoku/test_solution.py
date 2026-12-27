"""Tests for p045: validate a partly filled Sudoku board."""

import copy
import random
import unittest

from solution import (
    EMPTY,
    LiveBoard,
    find_conflicts,
    is_valid_board,
    is_valid_general_board,
)


def board_with(cells):
    """Build a 9 by 9 board from {(row, col): digit}."""
    board = [["."] * 9 for _ in range(9)]
    for (r, c), digit in cells.items():
        board[r][c] = digit
    return board


def full_grid(box_rows, box_cols):
    """Build a complete legal board of integers by shifting one row."""
    n = box_rows * box_cols
    return [
        [(box_cols * (r % box_rows) + r // box_rows + c) % n + 1 for c in range(n)]
        for r in range(n)
    ]


def brute_conflicts(board, box_rows, box_cols, empty):
    """Compare every pair of cells directly."""
    n = len(board)
    cells = [(r, c) for r in range(n) for c in range(n) if board[r][c] != empty]
    bad = set()
    for i, (r, c) in enumerate(cells):
        for s, d in cells[i + 1:]:
            same_box = r // box_rows == s // box_rows and c // box_cols == d // box_cols
            if board[r][c] == board[s][d] and (r == s or c == d or same_box):
                bad.update([(r, c), (s, d)])
    return sorted(bad)


def random_board(rng, box_rows, box_cols):
    """Erase part of a legal grid, then change zero to two cells."""
    board = full_grid(box_rows, box_cols)
    n = len(board)
    keep = rng.random()
    board = [[v if rng.random() < keep else 0 for v in row] for row in board]
    for _ in range(rng.randrange(3)):
        board[rng.randrange(n)][rng.randrange(n)] = rng.randint(1, n)
    return board


NINE_FIVES = {
    (0, 0): "5", (1, 3): "5", (2, 6): "5",
    (3, 1): "5", (4, 4): "5", (5, 7): "5",
    (6, 2): "5", (7, 5): "5", (8, 8): "5",
}
BAD_CELLS = ["0", "", "12", "123456789", " ", "a", "-1", "\uff15", "\u00b2", "\u0665", 5, 0, None, ["5"]]


class BaseTests(unittest.TestCase):
    def test_example_1_same_digit_in_every_box(self):
        self.assertIs(is_valid_board(board_with(NINE_FIVES)), True)

    def test_example_2_row(self):
        self.assertIs(is_valid_board(board_with({(4, 0): "7", (4, 8): "7"})), False)

    def test_example_3_column(self):
        self.assertIs(is_valid_board(board_with({(0, 2): "3", (8, 2): "3"})), False)

    def test_example_4_box(self):
        self.assertIs(is_valid_board(board_with({(3, 3): "4", (5, 5): "4"})), False)

    def test_example_5_legal_but_not_solvable(self):
        cells = {(0, c): str(c + 1) for c in range(8)}
        cells[4, 8] = "9"
        self.assertIs(is_valid_board(board_with(cells)), True)

    def test_example_6_empty(self):
        self.assertEqual(EMPTY, ".")
        self.assertIs(is_valid_board(board_with({})), True)

    def test_full_board(self):
        board = [[str(v) for v in row] for row in full_grid(3, 3)]
        self.assertIs(is_valid_board(board), True)
        for r in range(9):
            for c in range(9):
                changed = copy.deepcopy(board)
                changed[r][c] = "1" if board[r][c] != "1" else "2"
                self.assertIs(is_valid_board(changed), False)

    def test_every_pair_of_cells(self):
        """Two equal digits clash exactly when the cells share a unit."""
        spots = [(r, c) for r in range(9) for c in range(9)]
        for i, first in enumerate(spots):
            for second in spots[i + 1:]:
                board = board_with({first: "8", second: "8"})
                expected = not brute_conflicts(board, 3, 3, ".")
                self.assertIs(is_valid_board(board), expected, (first, second))

    def test_touching_cells_across_a_box_border(self):
        self.assertIs(is_valid_board(board_with({(2, 2): "1", (3, 3): "1"})), True)

    def test_input_is_unchanged(self):
        board = board_with(NINE_FIVES)
        before = copy.deepcopy(board)
        is_valid_board(board)
        find_conflicts(board)
        self.assertEqual(board, before)


class BadBoardTests(unittest.TestCase):
    def check(self, board):
        for function in (is_valid_board, find_conflicts):
            with self.assertRaises(ValueError):
                function(board)

    def test_shapes(self):
        good = board_with({})
        self.check([])
        self.check(good[:8])
        self.check(good + [["."] * 9])
        self.check(good[:8] + [["."] * 8])
        self.check(good[:8] + [["."] * 10])

    def test_board_or_row_that_is_not_a_sequence(self):
        self.check(None)
        self.check(9)
        for row in (None, 9, set("123456789")):
            with self.subTest(row=row):
                self.check(board_with({})[:8] + [row])
        for board in (None, [None], [0]):
            with self.subTest(board=board), self.assertRaises(ValueError):
                is_valid_general_board(board, 1, 1)

    def test_cells(self):
        for cell in BAD_CELLS:
            with self.subTest(cell=cell):
                self.check(board_with({(8, 8): cell}))

    def test_bad_cell_wins_over_a_repeat(self):
        self.check(board_with({(0, 0): "1", (0, 1): "1", (8, 8): "x"}))


class ConflictTests(unittest.TestCase):
    def test_example(self):
        board = board_with({(0, 0): "6", (0, 8): "6", (1, 1): "6", (8, 8): "2"})
        self.assertEqual(find_conflicts(board), [(0, 0), (0, 8), (1, 1)])

    def test_legal_boards(self):
        self.assertEqual(find_conflicts(board_with({})), [])
        self.assertEqual(find_conflicts(board_with(NINE_FIVES)), [])

    def test_one_digit_everywhere(self):
        spots = [(r, c) for r in range(9) for c in range(9)]
        self.assertEqual(find_conflicts(board_with(dict.fromkeys(spots, "9"))), spots)


class GeneralTests(unittest.TestCase):
    def test_example_box_shape_matters(self):
        board = [[0] * 6 for _ in range(6)]
        board[0][0] = board[1][2] = 3
        self.assertIs(is_valid_general_board(board, 2, 3), False)
        self.assertIs(is_valid_general_board(board, 3, 2), True)

    def test_full_grids(self):
        for shape in ((1, 1), (1, 4), (4, 1), (2, 3), (3, 2), (2, 5), (3, 3), (4, 4)):
            with self.subTest(shape=shape):
                self.assertIs(is_valid_general_board(full_grid(*shape), *shape), True)

    def test_corner_cells_of_every_uneven_box(self):
        """Opposite corners of one box clash, and a step outside does not."""
        for h, w in ((2, 3), (3, 2), (2, 5), (5, 2)):
            n = h * w
            for top in range(0, n, h):
                for left in range(0, n, w):
                    board = [[0] * n for _ in range(n)]
                    board[top][left] = board[top + h - 1][left + w - 1] = n
                    self.assertIs(is_valid_general_board(board, h, w), False)
                    if left + w < n:
                        board[top + h - 1][left + w - 1] = 0
                        board[top + h - 1][left + w] = n
                        self.assertIs(is_valid_general_board(board, h, w), True)

    def test_largest_value_is_allowed_and_checked(self):
        board = [[0] * 4 for _ in range(4)]
        board[3][0] = 4
        self.assertIs(is_valid_general_board(board, 2, 2), True)
        board[3][3] = 4
        self.assertIs(is_valid_general_board(board, 2, 2), False)

    def test_bad_input(self):
        good = [[0] * 4 for _ in range(4)]
        for sides in ((0, 4), (4, 0), (-2, -2), (2, 3), (2.0, 2), (True, 4)):
            with self.subTest(sides=sides), self.assertRaises(ValueError):
                is_valid_general_board(good, *sides)
        for cell in (-1, 5, "1", None, True, 1.0):
            board = copy.deepcopy(good)
            board[3][3] = cell
            with self.subTest(cell=cell), self.assertRaises(ValueError):
                is_valid_general_board(board, 2, 2)
        with self.assertRaises(ValueError):
            is_valid_general_board(good[:3] + [[0] * 3], 2, 2)
        with self.assertRaises(ValueError):
            is_valid_general_board([], 0, 0)


class LiveBoardTests(unittest.TestCase):
    def test_example(self):
        live = LiveBoard()
        self.assertIs(live.place(0, 0, "5"), True)
        self.assertIs(live.place(0, 8, "5"), False)
        live.clear(0, 0)
        self.assertIs(live.place(0, 8, "5"), True)
        self.assertEqual(live.rows(), board_with({(0, 8): "5"}))

    def test_replacing(self):
        live = LiveBoard()
        self.assertIs(live.place(4, 4, "1"), True)
        self.assertIs(live.place(4, 4, "1"), True)
        self.assertIs(live.place(4, 4, "2"), True)
        self.assertIs(live.place(4, 0, "1"), True)  # The old 1 is gone.
        self.assertIs(live.place(4, 4, "1"), False)
        self.assertEqual(live.rows(), board_with({(4, 4): "2", (4, 0): "1"}))
        self.assertIs(live.place(3, 3, "2"), False)  # The 2 still counts.

    def test_refused_replacement_keeps_the_old_digit_active(self):
        live = LiveBoard()
        self.assertIs(live.place(0, 0, "1"), True)
        self.assertIs(live.place(8, 8, "2"), True)
        self.assertIs(live.place(0, 8, "3"), True)
        self.assertIs(live.place(0, 8, "2"), False)  # column 8 has a 2
        self.assertIs(live.place(1, 7, "3"), False)  # the 3 still counts in its box
        live.clear(0, 8)
        self.assertIs(live.place(1, 7, "3"), True)

    def test_clear_empty_cell_and_copy(self):
        live = LiveBoard()
        live.clear(8, 8)
        live.rows()[0][0] = "9"
        self.assertEqual(live.rows(), board_with({}))

    def test_bad_moves(self):
        live = LiveBoard()
        for row, col in ((-1, 0), (0, -1), (9, 0), (0, 9), (1.0, 0), (True, 0), ("0", 0)):
            with self.subTest(row=row, col=col):
                with self.assertRaises(ValueError):
                    live.place(row, col, "1")
                with self.assertRaises(ValueError):
                    live.clear(row, col)
        for digit in BAD_CELLS + ["."]:
            with self.subTest(digit=digit), self.assertRaises(ValueError):
                live.place(0, 0, digit)
        self.assertEqual(live.rows(), board_with({}))


class RandomTests(unittest.TestCase):
    def test_boards_against_all_pairs(self):
        rng = random.Random(45)
        seen = {True: 0, False: 0}
        for _ in range(600):
            numbers = random_board(rng, 3, 3)
            board = [[str(v) if v else "." for v in row] for row in numbers]
            expected = brute_conflicts(board, 3, 3, ".")
            self.assertEqual(find_conflicts(board), expected)
            self.assertIs(is_valid_board(board), not expected)
            self.assertIs(is_valid_general_board(numbers, 3, 3), not expected)
            seen[not expected] += 1
        self.assertGreater(min(seen.values()), 100)

    def test_general_boards_against_all_pairs(self):
        rng = random.Random(46)
        for _ in range(600):
            shape = rng.choice([(1, 3), (2, 2), (2, 3), (3, 2), (2, 4), (4, 2)])
            board = random_board(rng, *shape)
            expected = not brute_conflicts(board, *shape, 0)
            self.assertIs(is_valid_general_board(board, *shape), expected)

    def test_live_moves_against_all_pairs(self):
        rng = random.Random(47)
        for _ in range(15):
            live, model = LiveBoard(), board_with({})
            for _ in range(200):
                r, c = rng.randrange(9), rng.randrange(9)
                if rng.random() < 0.2:
                    live.clear(r, c)
                    model[r][c] = "."
                    continue
                trial = copy.deepcopy(model)
                trial[r][c] = rng.choice("123456789")
                legal = not brute_conflicts(trial, 3, 3, ".")
                self.assertIs(live.place(r, c, trial[r][c]), legal)
                if legal:
                    model = trial
                self.assertEqual(live.rows(), model)


if __name__ == "__main__":
    unittest.main()
