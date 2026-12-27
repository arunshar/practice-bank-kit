"""Tests for b030. The brute force builds each line as a set of cells."""
import itertools
import random
import unittest

from solution import (
    TicTacToe,
    game_over,
    game_over_after_move,
    no_line_can_be_won,
    wins_k_in_row,
)

# The nine examples of question.md. A space is an empty cell.
EXAMPLES = [
    (["   ", "   ", "   "], False),
    (["XXX", "OO ", "   "], True),
    (["OX ", "OX ", "O X"], True),
    (["XO ", "OX ", "  X"], True),
    (["XXO", " O ", "O X"], True),
    (["XOX", "XOO", "OXX"], True),
    (["XOX", "XOO", "OX "], False),
    ([" "], False),
    (["X"], True),
]


def cell_sets(n):
    """The 2n + 2 lines, each as a set of (row, col) cells."""
    lines = [{(r, c) for c in range(n)} for r in range(n)]
    lines += [{(r, c) for r in range(n)} for c in range(n)]
    lines.append({(r, c) for r in range(n) for c in range(n) if r == c})
    lines.append({(r, c) for r in range(n) for c in range(n) if r + c == n - 1})
    return lines


def owned(board, mark):
    n = len(board)
    return {(r, c) for r in range(n) for c in range(n) if board[r][c] == mark}


def brute_winners(board):
    lines = cell_sets(len(board))
    return {m for m in "XO" if any(line <= owned(board, m) for line in lines)}


def brute_over(board):
    n = len(board)
    filled = len(owned(board, "X")) + len(owned(board, "O"))
    return bool(brute_winners(board)) or filled == n * n


def brute_k(board, row, col, k):
    """Look for a full window of k equal marks that contains (row, col)."""
    n = len(board)
    mine = owned(board, board[row][col])
    for r, c in itertools.product(range(n), repeat=2):
        for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
            window = {(r + i * dr, c + i * dc) for i in range(k)}
            if (row, col) in window and window <= mine:
                return True
    return False


def draw_board(n):
    """A full board with no winner, for n >= 3."""
    if n == 3:
        return [list("XOX"), list("XOO"), list("OXX")]
    board = [["XO"[(r + c) % 2] for c in range(n)] for r in range(n)]
    for r, c in ((0, 0), (0, n - 1)):  # break the two uniform diagonals
        board[r][c] = "O" if board[r][c] == "X" else "X"
    return board


class TestGameOver(unittest.TestCase):
    def test_examples(self):
        for board, expected in EXAMPLES:
            with self.subTest(board=board):
                self.assertIs(game_over(board), expected)

    def test_every_single_line_wins(self):
        for n in (1, 2, 3, 4, 5):
            for line in cell_sets(n):
                for mark in "XO":
                    board = [
                        [mark if (r, c) in line else "" for c in range(n)]
                        for r in range(n)
                    ]
                    with self.subTest(board=board):
                        self.assertTrue(game_over(board))

    def test_line_with_one_gap_or_one_other_mark_does_not_win(self):
        for n in (2, 3, 4):
            for line in cell_sets(n):
                for hole in line:
                    for other in ("", "O"):
                        board = [["" for _ in range(n)] for _ in range(n)]
                        for r, c in line:
                            board[r][c] = "X"
                        board[hole[0]][hole[1]] = other
                        with self.subTest(board=board):
                            self.assertFalse(game_over(board))

    def test_broken_diagonal_does_not_win(self):
        self.assertFalse(game_over([" X ", "  X", "X  "]))

    def test_all_boards_up_to_three(self):
        for n in (1, 2, 3):
            for cells in itertools.product("XO ", repeat=n * n):
                board = [cells[i * n:(i + 1) * n] for i in range(n)]
                if game_over(board) is not brute_over(board):
                    self.fail(f"wrong answer for {board}")

    def test_random_larger_boards(self):
        rng = random.Random(30)
        seen = {True: 0, False: 0}
        for _ in range(3000):
            n = rng.randint(4, 7)
            empty_share = rng.choice([0, 0.05, 0.5])
            board = [
                ["" if rng.random() < empty_share else rng.choice("XO")
                 for _ in range(n)] for _ in range(n)
            ]
            if rng.random() < 0.5:
                mark = rng.choice("XO")
                for r, c in rng.choice(cell_sets(n)):
                    board[r][c] = mark
            expected = brute_over(board)
            seen[expected] += 1
            self.assertIs(game_over(board), expected, board)
        self.assertGreater(min(seen.values()), 300)

    def test_draw_board_needs_every_cell(self):
        # This supports the lower bound in solution.md.
        for n in range(3, 9):
            board = draw_board(n)
            self.assertEqual(brute_winners(board), set())
            self.assertTrue(game_over(board))
            for r, c in itertools.product(range(n), repeat=2):
                saved, board[r][c] = board[r][c], ""
                self.assertFalse(game_over(board))
                board[r][c] = saved

    def test_empty_values_and_row_types(self):
        self.assertFalse(game_over([[None, ""], [" ", None]]))
        self.assertFalse(game_over(((None, "X"), ("O", ""))))
        self.assertTrue(game_over([("X", "X"), [None, "O"]]))

    def test_input_is_not_changed(self):
        board = [["X", "O"], ["", None]]
        game_over(board)
        self.assertEqual(board, [["X", "O"], ["", None]])

    def test_bad_boards(self):
        bad = [
            [], [[]], ["XO"], ["XO", "X"], ["X", "OX"], ["X", "O"],
            [["x"]], [["."]], [[0]], [[1]], [["XX"]], [["XO"]],
            ["XXX", "OO?", "   "],
        ]
        for board in bad:
            with self.subTest(board=board), self.assertRaises(ValueError):
                game_over(board)


class TestGameOverAfterMove(unittest.TestCase):
    def test_simple_cases(self):
        board = ["XXX", "OO ", "   "]
        self.assertTrue(game_over_after_move(board, 0, 2, 5))
        self.assertFalse(game_over_after_move(["XX ", "OO ", "   "], 1, 1, 4))
        self.assertTrue(game_over_after_move(["XOX", "XOO", "OXX"], 2, 2, 9))
        self.assertTrue(game_over_after_move(["X"], 0, 0, 1))

    def test_bad_arguments(self):
        board = ["XO ", "   ", "   "]
        bad = [
            (-1, 0, 2), (0, -1, 2), (3, 0, 2), (0, 3, 2), (0, 2, 2),
            (0, 0, 0), (0, 0, 10), (0, 0, -1), (True, 0, 2), (0, 0.0, 2),
        ]
        for args in bad:
            with self.subTest(args=args), self.assertRaises(ValueError):
                game_over_after_move(board, *args)
        with self.assertRaises(ValueError):
            game_over_after_move(["X ", "O"], 0, 0, 2)


class TestTicTacToe(unittest.TestCase):
    def play(self, n, moves):
        game = TicTacToe(n)
        return game, [game.move(*m) for m in moves]

    def test_example_sequence(self):
        game, results = self.play(3, [
            (0, 0, 1), (0, 2, 2), (2, 2, 1), (1, 1, 2),
            (2, 0, 1), (1, 0, 2), (2, 1, 1),
        ])
        self.assertEqual(results, [0, 0, 0, 0, 0, 0, 1])
        self.assertEqual(game.winner, 1)
        self.assertTrue(game.is_over())

    def test_every_line_for_both_players(self):
        for n in (1, 2, 3, 4):
            for line in cell_sets(n):
                for player in (1, 2):
                    cells = sorted(line)
                    game, results = self.play(n, [(r, c, player) for r, c in cells])
                    self.assertEqual(results, [0] * (n - 1) + [player])
                    self.assertTrue(game.is_over())

    def test_centre_cell_updates_both_diagonals(self):
        for last in ((2, 2), (2, 0)):
            first = (0, 2 - last[1])
            game, results = self.play(3, [(*first, 2), (1, 1, 2), (*last, 2)])
            self.assertEqual(results, [0, 0, 2])

    def test_last_cell_draw(self):
        marks = ["XOX", "XOO", "OXX"]
        moves = [
            (r, c, 1 if marks[r][c] == "X" else 2)
            for r in range(3) for c in range(3)
        ]
        game, results = self.play(3, moves[:-1])
        self.assertFalse(game.is_over())
        self.assertEqual(game.move(*moves[-1]), 0)
        self.assertTrue(game.is_over())
        self.assertEqual(game.winner, 0)
        with self.assertRaises(ValueError):
            game.move(0, 0, 1)

    def test_win_on_the_last_cell_is_a_win(self):
        # O takes (0,1), (1,0), (1,2), (2,1). X fills the rest and ends at the centre.
        game, results = self.play(3, [
            (0, 0, 1), (0, 1, 2), (0, 2, 1), (1, 0, 2), (2, 0, 1),
            (1, 2, 2), (2, 2, 1), (2, 1, 2), (1, 1, 1),
        ])
        self.assertEqual(results, [0] * 8 + [1])
        self.assertTrue(game.is_over())

    def test_illegal_move_leaves_state_unchanged(self):
        game, _ = self.play(2, [(0, 0, 1)])
        bad = [
            (0, 0, 1), (0, 0, 2), (-1, 0, 1), (0, -1, 1), (2, 0, 1), (0, 2, 1),
            (1, 1, 0), (1, 1, 3), (1, 1, -1), (1, 1, True), (1.0, 1, 1),
        ]
        for args in bad:
            with self.subTest(args=args), self.assertRaises(ValueError):
                game.move(*args)
        # If a refused move had changed a counter, this would not be the first win.
        self.assertEqual(game.move(1, 0, 2), 0)
        self.assertEqual(game.move(1, 1, 1), 1)

    def test_no_move_after_a_win(self):
        game, _ = self.play(2, [(0, 0, 1), (0, 1, 1)])
        with self.assertRaises(ValueError):
            game.move(1, 1, 2)
        self.assertEqual(game.winner, 1)

    def test_bad_size(self):
        for n in (0, -1, 2.0, True, "3"):
            with self.subTest(n=n), self.assertRaises(ValueError):
                TicTacToe(n)

    def test_undo(self):
        game = TicTacToe(2)
        with self.assertRaises(ValueError):
            game.undo()
        game.move(0, 0, 1)
        self.assertEqual(game.move(1, 1, 1), 1)
        self.assertEqual(game.undo(), (1, 1, 1))
        self.assertEqual((game.winner, game.is_over()), (0, False))
        self.assertEqual(game.move(1, 1, 2), 0)
        self.assertEqual(game.move(0, 1, 2), 2)

    def test_random_games_match_full_scan(self):
        rng = random.Random(348)
        wins = draws = 0
        for _ in range(500):
            n = rng.randint(1, 5)
            game = TicTacToe(n)
            board = [["" for _ in range(n)] for _ in range(n)]
            cells = list(itertools.product(range(n), repeat=2))
            rng.shuffle(cells)
            filled, player = 0, 1
            while not game.is_over():
                r, c = cells[filled]
                board[r][c] = "XO"[player - 1]
                filled += 1
                winner = game.move(r, c, player)
                expected = brute_winners(board)
                self.assertEqual({"XO"[winner - 1]} if winner else set(), expected)
                self.assertIs(game.is_over(), brute_over(board))
                self.assertIs(
                    game_over_after_move(board, r, c, filled), brute_over(board)
                )
                if rng.random() < 0.2:  # take the move back and replay it
                    self.assertEqual(game.undo(), (r, c, player))
                    self.assertFalse(game.is_over())
                    self.assertEqual(game.move(r, c, player), winner)
                player = 3 - player
            wins += game.winner != 0
            draws += game.winner == 0
        self.assertGreater(wins, 50)
        self.assertGreater(draws, 50)


class TestAdversarial(unittest.TestCase):
    def test_letters_that_only_look_like_marks(self):
        # Cyrillic Ha, full-width X, Greek Omicron, the digit zero, a full-width space.
        for fake in ("\u0425", "\uff38", "\u039f", "0", "\u3000", "X ", "\t"):
            with self.subTest(fake=fake), self.assertRaises(ValueError):
                game_over([[fake]])
            with self.subTest(fake=fake), self.assertRaises(ValueError):
                game_over_after_move([[fake]], 0, 0, 1)

    def test_bad_mark_is_reported_even_on_a_won_board(self):
        with self.assertRaises(ValueError):
            game_over(["XXX", "   ", "  ?"])

    def test_both_players_own_a_line(self):
        self.assertTrue(game_over(["XXX", "OOO", "   "]))

    def test_large_board_with_only_a_diagonal(self):
        n = 200
        for column in (lambda i: i, lambda i: n - 1 - i):
            board = [[""] * n for _ in range(n)]
            game = TicTacToe(n)
            for i in range(n):
                self.assertFalse(game.is_over())
                board[i][column(i)] = "O"
                winner = game.move(i, column(i), 2)
            self.assertEqual(winner, 2)
            self.assertTrue(game_over(board))
            self.assertTrue(game_over_after_move(board, n - 1, column(n - 1), n))
            board[n // 2][column(n // 2)] = ""
            self.assertFalse(game_over(board))

    def test_undo_after_a_draw_and_back_to_the_start(self):
        marks = ["XOX", "XOO", "OXX"]
        game = TicTacToe(3)
        for r, c in itertools.product(range(3), repeat=2):
            game.move(r, c, 1 if marks[r][c] == "X" else 2)
        self.assertTrue(game.is_over())
        for r, c in reversed(list(itertools.product(range(3), repeat=2))):
            self.assertEqual(game.undo()[:2], (r, c))
            self.assertFalse(game.is_over())
        # Every counter must be back at zero, or one of these lines ends too early.
        self.assertEqual([game.move(i, 2 - i, 2) for i in range(3)], [0, 0, 2])

    def test_last_mark_joins_two_short_runs(self):
        board = ["     ", "XXXXX", "     ", "     ", "     "]
        self.assertTrue(wins_k_in_row(board, 1, 2, 5))
        self.assertFalse(wins_k_in_row(["XX XX"] + ["     "] * 4, 0, 1, 3))


class TestPracticeFollowUps(unittest.TestCase):
    def test_no_line_can_be_won(self):
        self.assertTrue(no_line_can_be_won(["XOX", "XOO", "OX "]))
        self.assertFalse(no_line_can_be_won(["XOX", "XO ", "OX "]))
        self.assertFalse(no_line_can_be_won(["   ", "   ", "   "]))
        self.assertFalse(no_line_can_be_won(["X"]))
        with self.assertRaises(ValueError):
            no_line_can_be_won(["X?", "  "])

    def test_no_line_can_be_won_matches_filling_the_empty_cells(self):
        # A line is still open exactly when one player could fill every empty cell and win.
        for cells in itertools.product("XO ", repeat=9):
            board = [cells[i * 3:(i + 1) * 3] for i in range(3)]
            open_line = any(
                m in brute_winners([[m if x == " " else x for x in row] for row in board])
                for m in "XO"
            )
            if no_line_can_be_won(board) is open_line:
                self.fail(f"wrong answer for {board}")

    def test_k_in_row_cases(self):
        board = ["X    ", " X   ", "  X  ", "OOO O", "     "]
        self.assertTrue(wins_k_in_row(board, 1, 1, 3))
        self.assertFalse(wins_k_in_row(board, 1, 1, 4))
        self.assertTrue(wins_k_in_row(board, 3, 1, 3))
        self.assertFalse(wins_k_in_row(board, 3, 4, 2))
        self.assertTrue(wins_k_in_row(board, 3, 4, 1))

    def test_k_in_row_random(self):
        rng = random.Random(7)
        seen = {True: 0, False: 0}
        for _ in range(3000):
            n = rng.randint(1, 6)
            board = [[rng.choice("XXO ") for _ in range(n)] for _ in range(n)]
            r, c, k = rng.randrange(n), rng.randrange(n), rng.randint(1, n)
            if board[r][c] == " ":
                board[r][c] = "O"
            expected = brute_k(board, r, c, k)
            seen[expected] += 1
            self.assertIs(wins_k_in_row(board, r, c, k), expected, (board, r, c, k))
        self.assertGreater(min(seen.values()), 300)

    def test_k_in_row_bad_arguments(self):
        board = ["XO ", "   ", "   "]
        for args in ((-1, 0, 2), (0, 3, 2), (0, 2, 2), (0, 0, 0), (0, 0, 4)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                wins_k_in_row(board, *args)


if __name__ == "__main__":
    unittest.main()
