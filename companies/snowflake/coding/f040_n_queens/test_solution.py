"""Tests for f040 (N-Queens). Run: practicebank test f040 --target solution"""
import random
import unittest
from itertools import combinations, permutations

from solution import count_queens, count_queens_blocked, first_board, solve_n_queens

# The standard counts for n = 1 to 9. The brute forces below confirm n = 1 to 7.
KNOWN = {1: 1, 2: 0, 3: 0, 4: 2, 5: 10, 6: 4, 7: 40, 8: 92, 9: 352}

BOARDS_OF_4 = [
    [".Q..", "...Q", "Q...", "..Q."],
    ["..Q.", "Q...", "...Q", ".Q.."],
]

BAD_SIZES = [0, -1, -8, 2.0, "4", None, True]


def attacks(first, second):
    """True when two different cells share a row, a column or a diagonal at any distance."""
    (row_a, column_a), (row_b, column_b) = first, second
    return (
        row_a == row_b
        or column_a == column_b
        or abs(row_a - row_b) == abs(column_a - column_b)
    )


def is_peaceful(cells):
    return not any(attacks(a, b) for a, b in combinations(cells, 2))


def draw(n, cells):
    """Build the text board that has a queen on each given cell."""
    grid = [["."] * n for _ in range(n)]
    for row, column in cells:
        grid[row][column] = "Q"
    return ["".join(line) for line in grid]


def queens_of(board):
    return [(r, c) for r, line in enumerate(board) for c, mark in enumerate(line) if mark == "Q"]


def brute_all_cells(n):
    """Try every set of n cells. This assumes nothing about rows."""
    cells = [(row, column) for row in range(n) for column in range(n)]
    return [draw(n, chosen) for chosen in combinations(cells, n) if is_peaceful(chosen)]


def brute_boards(n, blocked=()):
    """Try every order of columns, one queen per row, with smaller columns first."""
    banned = set(blocked)
    found = []
    for columns in permutations(range(n)):
        cells = list(enumerate(columns))
        if banned.isdisjoint(cells) and is_peaceful(cells):
            found.append(draw(n, cells))
    return found


class SolveTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(solve_n_queens(1), [["Q"]])
        self.assertEqual(solve_n_queens(2), [])
        self.assertEqual(solve_n_queens(3), [])
        self.assertEqual(solve_n_queens(4), BOARDS_OF_4)

    def test_number_of_boards(self):
        for n, expected in KNOWN.items():
            with self.subTest(n=n):
                self.assertEqual(len(solve_n_queens(n)), expected)

    def test_against_every_set_of_cells(self):
        for n in range(1, 6):
            with self.subTest(n=n):
                self.assertEqual(sorted(solve_n_queens(n)), sorted(brute_all_cells(n)))

    def test_same_boards_and_order_as_permutations(self):
        for n in range(1, 8):
            with self.subTest(n=n):
                self.assertEqual(solve_n_queens(n), brute_boards(n))

    def test_every_board_of_8_is_valid_and_different(self):
        boards = solve_n_queens(8)
        self.assertEqual(len({tuple(board) for board in boards}), 92)
        for board in boards:
            self.assertEqual([len(line) for line in board], [8] * 8)
            self.assertEqual(set("".join(board)), {"Q", "."})
            self.assertEqual(len(queens_of(board)), 8)
            self.assertTrue(is_peaceful(queens_of(board)))

    def test_mirror_images_are_all_present(self):
        for n in range(4, 9):
            boards = {tuple(board) for board in solve_n_queens(n)}
            with self.subTest(n=n):
                self.assertEqual(boards, {tuple(line[::-1] for line in b) for b in boards})
                self.assertEqual(boards, {b[::-1] for b in boards})

    def test_boards_are_separate_and_calls_keep_no_state(self):
        boards = solve_n_queens(4)
        boards[0][0] = "changed"
        self.assertEqual(boards[1], BOARDS_OF_4[1])
        self.assertEqual(solve_n_queens(4), BOARDS_OF_4)

    def test_bad_sizes(self):
        for n in BAD_SIZES:
            with self.subTest(n=n), self.assertRaises(ValueError):
                solve_n_queens(n)


class FirstBoardTests(unittest.TestCase):
    def test_small_sizes(self):
        self.assertEqual(first_board(1), ["Q"])
        self.assertIsNone(first_board(2))
        self.assertIsNone(first_board(3))
        self.assertEqual(first_board(4), BOARDS_OF_4[0])

    def test_equals_first_of_all_boards(self):
        for n in range(4, 8):
            with self.subTest(n=n):
                self.assertEqual(first_board(n), brute_boards(n)[0])

    def test_far_apart_queens_still_attack(self):
        # A check of neighboring rows only passes at n = 4 but fails on a larger board.
        for n in (10, 12, 14):
            with self.subTest(n=n):
                queens = queens_of(first_board(n))
                self.assertEqual(len(queens), n)
                self.assertTrue(is_peaceful(queens))

    def test_size_where_listing_everything_is_slow(self):
        # n = 15 has more than two million boards, so this must stop at the first one.
        board = first_board(15)
        self.assertEqual([len(line) for line in board], [15] * 15)
        self.assertEqual(len(queens_of(board)), 15)
        self.assertTrue(is_peaceful(queens_of(board)))

    def test_bad_sizes(self):
        for n in BAD_SIZES:
            with self.subTest(n=n), self.assertRaises(ValueError):
                first_board(n)


class CountTests(unittest.TestCase):
    def test_standard_range(self):
        for n, expected in KNOWN.items():
            with self.subTest(n=n):
                self.assertEqual(count_queens(n), expected)

    def test_past_the_standard_range(self):
        self.assertEqual(count_queens(10), 724)
        self.assertEqual(count_queens(11), 2680)

    def test_bad_sizes(self):
        for n in BAD_SIZES:
            with self.subTest(n=n), self.assertRaises(ValueError):
                count_queens(n)


class BlockedTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(count_queens_blocked(4, []), 2)
        self.assertEqual(count_queens_blocked(4, [(0, 0)]), 2)
        self.assertEqual(count_queens_blocked(4, [(0, 1)]), 1)
        self.assertEqual(count_queens_blocked(4, [(0, 1), (0, 2)]), 0)
        self.assertEqual(count_queens_blocked(1, [(0, 0)]), 0)

    def test_blocked_cell_does_not_stop_an_attack(self):
        self.assertEqual(count_queens_blocked(6, [(1, 1)]), 4)

    def test_corners_and_a_whole_row(self):
        corners = [(0, 0), (0, 4), (4, 0), (4, 4)]
        self.assertEqual(count_queens_blocked(5, corners), len(brute_boards(5, corners)))
        for row in range(5):
            line = [(row, column) for column in range(5)]
            self.assertEqual(count_queens_blocked(5, line), 0)

    def test_no_blocked_cell_equals_count(self):
        for n, expected in KNOWN.items():
            with self.subTest(n=n):
                self.assertEqual(count_queens_blocked(n, []), expected)

    def test_duplicates_and_generators(self):
        self.assertEqual(count_queens_blocked(4, [(0, 1), (0, 1)]), 1)
        self.assertEqual(count_queens_blocked(4, (cell for cell in [(3, 3), (0, 1)])), 1)

    def test_each_single_cell(self):
        for n in (4, 5, 6):
            for row in range(n):
                for column in range(n):
                    with self.subTest(n=n, row=row, column=column):
                        self.assertEqual(
                            count_queens_blocked(n, [(row, column)]),
                            len(brute_boards(n, [(row, column)])),
                        )

    def test_random_against_brute_force(self):
        rng = random.Random(40)
        for _ in range(250):
            n = rng.randint(1, 6)
            cells = [(row, column) for row in range(n) for column in range(n)]
            blocked = rng.sample(cells, rng.randint(0, min(len(cells), 2 * n)))
            with self.subTest(n=n, blocked=blocked):
                self.assertEqual(count_queens_blocked(n, blocked), len(brute_boards(n, blocked)))

    def test_only_one_board_left_open(self):
        n = 6
        for board in brute_boards(n):
            queens = queens_of(board)
            blocked = [(r, c) for r in range(n) for c in range(n) if (r, c) not in queens]
            with self.subTest(board=board):
                self.assertEqual(count_queens_blocked(n, blocked), 1)
                for cell in queens:
                    self.assertEqual(count_queens_blocked(n, blocked + [cell]), 0)

    def test_bad_cells(self):
        bad = [(-1, 0), (0, -1), (4, 0), (0, 4), (1.0, 0), (0, "1"), (True, 0), (0, False)]
        for cell in bad:
            with self.subTest(cell=cell), self.assertRaises(ValueError):
                count_queens_blocked(4, [(3, 3), cell])

    def test_bad_sizes(self):
        for n in BAD_SIZES:
            with self.subTest(n=n), self.assertRaises(ValueError):
                count_queens_blocked(n, [])


if __name__ == "__main__":
    unittest.main()
