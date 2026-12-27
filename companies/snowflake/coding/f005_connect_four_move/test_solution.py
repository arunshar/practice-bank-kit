"""Tests for f005. They import only public names from solution."""

import copy
import random
import unittest

from solution import (
    can_play_win,
    can_play_win_k,
    did_player_connect_four,
    drop_wins,
    would_player_connect_four,
)


def grid(*rows):
    """Build a character board from strings."""
    return [list(row) for row in rows]


def to_numbers(board):
    return [[{".": 0, "a": 1, "b": 2}[cell] for cell in row] for row in board]


def brute_force(board, x, y, player, k=4):
    """Place the piece on a copy and test each k-cell line with the target."""
    if board[x][y] != ".":
        return False
    after = copy.deepcopy(board)
    after[x][y] = player
    owned = {(r, c) for r, row in enumerate(after)
             for c, cell in enumerate(row) if cell == player}
    for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
        for offset in range(k):
            line = [(x + (i - offset) * dr, y + (i - offset) * dc)
                    for i in range(k)]
            if all(cell in owned for cell in line):
                return True
    return False


class SourceExamples(unittest.TestCase):
    def test_example_1_horizontal(self):
        self.assertIs(can_play_win(grid("aaa.", "...."), 0, 3, "a"), True)

    def test_example_2_three_on_diagonal(self):
        board = grid("ab..", "ba..", "....", "....")
        self.assertIs(can_play_win(board, 2, 2, "a"), False)

    def test_numeric_example(self):
        self.assertIs(
            did_player_connect_four([[0, 2, 2, 2, 2]], 0, 4, 2), True)


class BaseMove(unittest.TestCase):
    def test_example_3_joins_both_sides(self):
        self.assertTrue(can_play_win(grid("bb.b"), 0, 2, "b"))

    def test_example_4_occupied_by_same_player(self):
        self.assertIs(can_play_win(grid("aaaa"), 0, 0, "a"), False)

    def test_occupied_by_opponent(self):
        self.assertIs(can_play_win(grid("aaab"), 0, 3, "a"), False)

    def test_example_5_unrelated_win(self):
        self.assertFalse(can_play_win(grid("aaaa", "...."), 1, 0, "a"))

    def test_each_position_on_each_axis(self):
        for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
            start = (0, 3 if dc < 0 else 0)
            line = [(start[0] + i * dr, start[1] + i * dc) for i in range(4)]
            for target in line:
                board = grid("....", "....", "....", "....")
                for r, c in line:
                    if (r, c) != target:
                        board[r][c] = "b"
                with self.subTest(axis=(dr, dc), target=target):
                    self.assertTrue(can_play_win(board, *target, "b"))
                    self.assertFalse(can_play_win(board, *target, "a"))

    def test_three_is_not_enough(self):
        self.assertFalse(can_play_win(grid("aa..."), 0, 2, "a"))

    def test_longer_run_wins(self):
        self.assertTrue(can_play_win(grid("aaa.aaa"), 0, 3, "a"))

    def test_gap_and_opponent_break_the_run(self):
        self.assertFalse(can_play_win(grid("aa.a."), 0, 4, "a"))
        self.assertFalse(can_play_win(grid("aaba."), 0, 4, "a"))

    def test_counts_on_two_axes_do_not_add_up(self):
        self.assertFalse(can_play_win(grid(".aa", "a..", "a.."), 0, 0, "a"))

    def test_line_does_not_turn(self):
        self.assertFalse(can_play_win(grid(".aa", "..a"), 0, 0, "a"))

    def test_no_wrap_around_edges(self):
        self.assertFalse(can_play_win(grid(".baaa"), 0, 0, "a"))
        self.assertFalse(can_play_win(grid("aaab."), 0, 4, "a"))
        self.assertFalse(
            can_play_win(grid(".", "b", "a", "a", "a"), 0, 0, "a"))
        self.assertFalse(
            can_play_win(grid("a", "a", "a", "b", "."), 4, 0, "a"))

    def test_full_board_around_the_target(self):
        for x, y in ((0, 0), (0, 4), (2, 2), (4, 0), (4, 4)):
            board = [["a"] * 5 for _ in range(5)]
            board[x][y] = "."
            self.assertTrue(can_play_win(board, x, y, "a"))
            self.assertFalse(can_play_win(board, x, y, "b"))

    def test_diagonals_that_stop_at_the_edge(self):
        # Three on the diagonal, and a fourth only if row or column -1 wrapped.
        self.assertFalse(
            can_play_win(grid(".....", ".a...", "..a..", "....a"), 0, 0, "a"))
        self.assertFalse(
            can_play_win(grid("..a.", ".a..", "....", "...a"), 2, 0, "a"))

    def test_small_boards(self):
        self.assertFalse(can_play_win(grid("."), 0, 0, "a"))
        self.assertFalse(can_play_win(grid("aa.", "aaa", "aaa"), 0, 2, "a"))
        self.assertTrue(can_play_win(grid("a", "a", "a", "."), 3, 0, "a"))

    def test_largest_board_corners(self):
        board = [["."] * 200 for _ in range(200)]
        for i in (196, 197, 198):
            board[i][i] = "a"
        self.assertTrue(can_play_win(board, 199, 199, "a"))
        self.assertFalse(can_play_win(board, 199, 0, "a"))

    def test_no_gravity(self):
        self.assertTrue(can_play_win(grid("aaa.", "...."), 0, 3, "a"))

    def test_board_is_unchanged(self):
        for board, x, y in ((grid("aaa.", "...."), 0, 3),
                            (grid("aaa.", "...."), 1, 1)):
            before = copy.deepcopy(board)
            can_play_win(board, x, y, "a")
            self.assertEqual(board, before)

    def test_read_only_rows(self):
        self.assertTrue(can_play_win(("aaa.", "...."), 0, 3, "a"))


class Validation(unittest.TestCase):
    def test_positions_outside_the_board(self):
        board = grid("aaa.", "....")
        for x, y in ((-1, 0), (0, -1), (2, 0), (0, 4)):
            with self.subTest(x=x, y=y):
                with self.assertRaises(ValueError):
                    can_play_win(board, x, y, "a")

    def test_unknown_players(self):
        for player in (".", "", "ab", "A", "c", "\u0430", None):
            with self.subTest(player=player):
                with self.assertRaises(ValueError):
                    can_play_win(grid("...."), 0, 0, player)

    def test_empty_boards(self):
        for board in ([], [[]]):
            with self.assertRaises(ValueError):
                can_play_win(board, 0, 0, "a")
            with self.assertRaises(ValueError):
                drop_wins(board, 0, "a")

    def test_numeric_input(self):
        for check in (did_player_connect_four, would_player_connect_four):
            for row, col, player in ((0, 0, 0), (0, 0, 3), (0, -1, 1),
                                     (-1, 0, 1), (1, 0, 1), (0, 4, 1)):
                with self.subTest(check=check.__name__, row=row, col=col,
                                  player=player):
                    with self.assertRaises(ValueError):
                        check([[0, 0, 0, 0]], row, col, player)


class NumericBoard(unittest.TestCase):
    def test_after_the_move(self):
        self.assertTrue(did_player_connect_four([[1, 1, 1, 1]], 0, 1, 1))
        self.assertFalse(did_player_connect_four([[1, 1, 1, 2]], 0, 1, 1))

    def test_after_the_move_ignores_other_wins(self):
        board = [[2, 2, 2, 2], [0, 0, 0, 0], [2, 0, 0, 0]]
        self.assertFalse(did_player_connect_four(board, 2, 0, 2))

    def test_after_the_move_needs_the_piece(self):
        for cell in (0, 2):
            with self.assertRaises(ValueError):
                did_player_connect_four([[1, 1, 1, cell]], 0, 3, 1)

    def test_before_the_move(self):
        self.assertTrue(would_player_connect_four([[2, 2, 0, 2]], 0, 2, 2))
        self.assertFalse(would_player_connect_four([[2, 2, 0, 1]], 0, 2, 2))

    def test_before_the_move_needs_an_empty_cell(self):
        for cell in (1, 2):
            with self.assertRaises(ValueError):
                would_player_connect_four([[1, 1, 1, cell]], 0, 3, 1)


class AnyLength(unittest.TestCase):
    def test_lengths(self):
        board = grid("aa.aa")
        self.assertTrue(can_play_win_k(board, 0, 2, "a", 5))
        self.assertFalse(can_play_win_k(board, 0, 2, "a", 6))

    def test_length_one(self):
        self.assertTrue(can_play_win_k(grid("."), 0, 0, "a", 1))
        self.assertFalse(can_play_win_k(grid("b"), 0, 0, "a", 1))

    def test_length_longer_than_the_board(self):
        self.assertFalse(can_play_win_k(grid("aaa.aa"), 0, 3, "a", 7))
        self.assertTrue(can_play_win_k(grid("aaa.aa"), 0, 3, "a", 6))

    def test_bad_length(self):
        for k in (0, -1):
            with self.assertRaises(ValueError):
                can_play_win_k(grid("."), 0, 0, "a", k)


class FallingPieces(unittest.TestCase):
    def test_lands_on_the_bottom_row(self):
        self.assertTrue(drop_wins(grid("....", "aaa."), 3, "a"))
        self.assertFalse(drop_wins(grid("aaa.", "bbb."), 3, "a"))

    def test_lands_on_the_stack(self):
        self.assertTrue(drop_wins(grid(".", "a", "a", "a"), 0, "a"))
        self.assertTrue(drop_wins(grid("aaa.", "bbab"), 3, "a"))

    def test_does_not_pass_through_a_piece(self):
        self.assertFalse(drop_wins(grid("....", "...b", "aaa."), 3, "a"))

    def test_full_column(self):
        self.assertIs(drop_wins(grid("aaab"), 3, "a"), False)

    def test_bad_column(self):
        for y in (-1, 4):
            with self.assertRaises(ValueError):
                drop_wins(grid("...."), y, "a")

    def test_board_is_unchanged(self):
        board = grid("....", "aaa.")
        drop_wins(board, 3, "a")
        self.assertEqual(board, grid("....", "aaa."))


class RandomizedAgainstBruteForce(unittest.TestCase):
    def test_random_boards(self):
        rng = random.Random(5)
        wins = 0
        for _ in range(6000):
            rows, cols = rng.randint(1, 8), rng.randint(1, 8)
            cells = rng.choice((".ab", ".aaab", ".aaaaaa"))
            board = [[rng.choice(cells) for _ in range(cols)]
                     for _ in range(rows)]
            x, y = rng.randrange(rows), rng.randrange(cols)
            if rng.random() < 0.9:
                board[x][y] = "."
            player = rng.choice("aaab")
            before = copy.deepcopy(board)
            expected = brute_force(board, x, y, player)
            self.assertEqual(can_play_win(board, x, y, player), expected,
                             (board, x, y, player))
            wins += expected

            k = rng.randint(1, 6)
            self.assertEqual(can_play_win_k(board, x, y, player, k),
                             brute_force(board, x, y, player, k),
                             (board, x, y, player, k))

            if board[x][y] == ".":
                number = 1 if player == "a" else 2
                numeric = to_numbers(board)
                self.assertEqual(
                    would_player_connect_four(numeric, x, y, number), expected)
                numeric[x][y] = number
                self.assertEqual(
                    did_player_connect_four(numeric, x, y, number), expected)

            filled = [r for r in range(rows) if board[r][y] != "."]
            landing = (filled[0] if filled else rows) - 1
            dropped = landing >= 0 and brute_force(board, landing, y, player)
            self.assertEqual(drop_wins(board, y, player), dropped)
            self.assertEqual(board, before)
        # Both outcomes must be common, or the comparison proves little.
        self.assertGreater(wins, 500)
        self.assertLess(wins, 5500)


if __name__ == "__main__":
    unittest.main()
