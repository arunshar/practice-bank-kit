import random
import unittest

from solution import HistoryBoard, TicTacToeBoard, WinningBoard

LINES = ((0, 1), (1, 0), (1, 1), (1, -1))


def slow_board(size, clicks):
    """Rebuild the board from the whole click history."""
    order = []
    for cell in clicks:
        if cell not in order:
            order.append(cell)
    board = [["" for _ in range(size)] for _ in range(size)]
    for i, (r, c) in enumerate(order):
        board[r][c] = "XO"[i % 2]
    return board, "XO"[len(order) % 2]


def slow_winner(board, need):
    """Try every start cell and every direction."""
    n = len(board)
    for r in range(n):
        for c in range(n):
            for dr, dc in LINES:
                line = [(r + i * dr, c + i * dc) for i in range(need)]
                if all(0 <= a < n and 0 <= b < n for a, b in line):
                    marks = {board[a][b] for a, b in line}
                    if len(marks) == 1 and marks != {""}:
                        return marks.pop()
    return ""


def play(board, clicks):
    return [board.click(r, c) for r, c in clicks]


class BaseTests(unittest.TestCase):
    def test_source_example(self):
        b = TicTacToeBoard(3)
        self.assertEqual(b.rows(), [["", "", ""]] * 3)
        self.assertEqual(b.status_text(), "Current player: X")
        self.assertTrue(b.click(0, 0))
        self.assertEqual((b.cell(0, 0), b.status_text()), ("X", "Current player: O"))
        self.assertTrue(b.click(1, 1))
        self.assertEqual((b.cell(1, 1), b.status_text()), ("O", "Current player: X"))
        self.assertFalse(b.click(0, 0))
        self.assertEqual((b.cell(0, 0), b.status_text()), ("X", "Current player: X"))
        self.assertEqual(b.rows(), [["X", "", ""], ["", "O", ""], ["", "", ""]])

    def test_one_cell_example(self):
        b = TicTacToeBoard(1)
        self.assertEqual(play(b, [(0, 0), (0, 0)]), [True, False])
        self.assertEqual((b.rows(), b.current_player()), ([["X"]], "O"))

    def test_no_win_rule_example(self):
        b = TicTacToeBoard(3)
        play(b, [(0, 0), (1, 0), (0, 1), (1, 1), (0, 2)])
        self.assertEqual(b.status_text(), "Current player: O")
        self.assertTrue(b.click(2, 2))
        self.assertEqual(b.cell(2, 2), "O")

    def test_default_size(self):
        self.assertEqual(TicTacToeBoard().size(), 3)

    def test_rows_are_independent(self):
        b = TicTacToeBoard(4)
        b.click(3, 1)
        self.assertEqual(sum(cell != "" for row in b.rows() for cell in row), 1)
        self.assertEqual(b.cell(3, 1), "X")

    def test_view_is_a_copy(self):
        b = TicTacToeBoard(2)
        view = b.rows()
        view[0][0] = "O"
        view.pop()
        self.assertEqual(b.rows(), [["", ""], ["", ""]])

    def test_bad_sizes(self):
        for bad in (0, -1, 2.0, 1.5, "3", True, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                TicTacToeBoard(bad)

    def test_bad_cells_change_nothing(self):
        b = TicTacToeBoard(3)
        for r, c in ((-1, 0), (0, -1), (3, 0), (0, 3), (1.0, 0), (0, "1"), (True, 0)):
            with self.subTest(r=r, c=c):
                with self.assertRaises(ValueError):
                    b.click(r, c)
                with self.assertRaises(ValueError):
                    b.cell(r, c)
        self.assertEqual((b.rows(), b.current_player()), ([[""] * 3] * 3, "X"))

    def test_set_size(self):
        b = TicTacToeBoard(3)
        b.click(2, 2)
        b.set_size(3)  # the present size keeps the game
        self.assertEqual((b.cell(2, 2), b.current_player()), ("X", "O"))
        with self.assertRaises(ValueError):
            b.set_size(0)
        self.assertEqual((b.size(), b.cell(2, 2), b.current_player()), (3, "X", "O"))
        b.set_size(5)
        self.assertEqual((b.size(), b.rows(), b.current_player()), (5, [[""] * 5] * 5, "X"))
        self.assertTrue(b.click(4, 4))

    def test_large_board(self):
        b = TicTacToeBoard(300)
        self.assertTrue(b.click(299, 299))
        self.assertEqual((b.cell(299, 299), len(b.rows())), ("X", 300))

    def test_random_against_replay(self):
        rng = random.Random(14)
        for _ in range(200):
            size = rng.randint(1, 5)
            b, clicks = TicTacToeBoard(size), []
            for _ in range(rng.randint(0, 2 * size * size)):
                cell = (rng.randrange(size), rng.randrange(size))
                self.assertEqual(b.click(*cell), cell not in clicks)
                clicks.append(cell)
                self.assertEqual((b.rows(), b.current_player()), slow_board(size, clicks))


class WinningTests(unittest.TestCase):
    def test_top_row_example(self):
        b = WinningBoard(3)
        play(b, [(0, 0), (1, 0), (0, 1), (1, 1)])
        self.assertEqual((b.winner(), b.is_over(), b.status_text()), ("", False, "Current player: X"))
        self.assertTrue(b.click(0, 2))
        self.assertEqual((b.winner(), b.is_over(), b.status_text()), ("X", True, "Winner: X"))
        self.assertEqual(b.current_player(), "")
        before = b.rows()
        self.assertFalse(b.click(2, 2))
        self.assertEqual(b.rows(), before)
        with self.assertRaises(ValueError):
            b.click(3, 3)

    def test_draw_example(self):
        b = WinningBoard(3)
        play(b, [(0, 0), (0, 1), (0, 2), (1, 1), (1, 0), (1, 2), (2, 1), (2, 0)])
        self.assertFalse(b.is_over())
        b.click(2, 2)
        self.assertEqual((b.winner(), b.is_over(), b.status_text()), ("", True, "Draw"))

    def test_last_cell_can_win(self):
        b = WinningBoard(3)
        moves = [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (2, 1), (2, 0), (2, 2)]
        self.assertEqual(play(b, moves), [True] * 9)
        self.assertEqual(b.status_text(), "Winner: X")

    def test_o_wins_on_other_diagonal(self):
        b = WinningBoard(3)
        play(b, [(0, 0), (0, 2), (0, 1), (1, 1), (2, 2), (2, 0)])
        self.assertEqual(b.status_text(), "Winner: O")

    def test_one_cell(self):
        b = WinningBoard(1)
        b.click(0, 0)
        self.assertEqual(b.winner(), "X")

    def test_three_in_a_row_on_a_larger_board(self):
        moves = [(1, 1), (0, 0), (1, 3), (0, 1), (1, 2)]  # the last mark fills a gap
        short, full = WinningBoard(5, to_win=3), WinningBoard(5)
        play(short, moves)
        play(full, moves)
        self.assertEqual((short.winner(), full.winner()), ("X", ""))

    def test_a_mark_that_joins_two_runs_makes_a_long_line(self):
        b = WinningBoard(5, to_win=3)
        play(b, [(4, 0), (0, 0), (3, 1), (0, 1), (1, 3), (4, 4), (0, 4), (4, 3)])
        self.assertEqual(b.winner(), "")
        self.assertTrue(b.click(2, 2))  # five marks on the diagonal that ends in a corner
        self.assertEqual(b.winner(), "X")

    def test_a_line_does_not_wrap_around_the_edge(self):
        b = WinningBoard(4, to_win=3)
        play(b, [(0, 2), (3, 0), (0, 3), (3, 1), (1, 0)])
        self.assertEqual((b.winner(), b.is_over()), ("", False))

    def test_present_size_keeps_a_finished_game(self):
        b = WinningBoard(1)
        b.click(0, 0)
        b.set_size(1)
        self.assertEqual((b.winner(), b.click(0, 0)), ("X", False))

    def test_rule_must_fit(self):
        for size, need in ((3, 0), (3, 4), (3, -1), (3, True), (3, 2.0), (0, None)):
            with self.subTest(size=size, need=need), self.assertRaises(ValueError):
                WinningBoard(size, to_win=need)

    def test_set_size(self):
        b = WinningBoard(4, to_win=3)
        play(b, [(0, 0), (1, 0), (0, 1), (1, 1), (0, 2)])
        with self.assertRaises(ValueError):
            b.set_size(2)
        self.assertEqual((b.size(), b.winner()), (4, "X"))
        b.set_size(3)
        self.assertEqual((b.winner(), b.is_over(), b.status_text()), ("", False, "Current player: X"))
        full = WinningBoard(3)
        full.set_size(2)  # without to_win, the rule follows the size
        play(full, [(0, 0), (1, 0), (0, 1)])
        self.assertEqual(full.winner(), "X")

    def test_random_against_full_scan(self):
        rng = random.Random(2026)
        results = set()
        for _ in range(400):
            size = rng.randint(1, 5)
            need = rng.choice([None, rng.randint(1, size)])
            b, order = WinningBoard(size, need), []
            cells = [(r, c) for r in range(size) for c in range(size)] * 2
            rng.shuffle(cells)
            winner = ""
            for cell in cells:
                over = winner != "" or len(order) == size * size
                placed = not over and cell not in order
                self.assertEqual(b.click(*cell), placed)
                if placed:
                    order.append(cell)
                board, _ = slow_board(size, order)
                winner = slow_winner(board, need or size)
                self.assertEqual((b.rows(), b.winner()), (board, winner))
                self.assertEqual(b.is_over(), winner != "" or len(order) == size * size)
            results.add(b.status_text())
        self.assertEqual(results, {"Winner: X", "Winner: O", "Draw"})


class HistoryTests(unittest.TestCase):
    def test_example(self):
        b = HistoryBoard(3)
        play(b, [(0, 0), (1, 1)])
        self.assertTrue(b.undo())
        self.assertEqual((b.cell(1, 1), b.current_player()), ("", "O"))
        self.assertTrue(b.redo())
        self.assertEqual((b.cell(1, 1), b.current_player()), ("O", "X"))
        self.assertTrue(b.undo())
        self.assertTrue(b.click(2, 2))
        self.assertFalse(b.redo())
        self.assertEqual((b.cell(1, 1), b.cell(2, 2)), ("", "O"))

    def test_nothing_to_do(self):
        b = HistoryBoard(2)
        self.assertEqual((b.undo(), b.redo(), b.current_player()), (False, False, "X"))

    def test_filled_click_keeps_redo(self):
        b = HistoryBoard(3)
        play(b, [(0, 0), (0, 1)])
        b.undo()
        self.assertFalse(b.click(0, 0))
        self.assertTrue(b.redo())
        self.assertEqual(b.cell(0, 1), "O")

    def test_reset_and_new_size_clear_history(self):
        for action in (lambda b: b.reset(), lambda b: b.set_size(4)):
            b = HistoryBoard(3)
            play(b, [(0, 0), (0, 1)])
            b.undo()
            action(b)
            self.assertEqual((b.undo(), b.redo(), b.current_player()), (False, False, "X"))
            self.assertEqual(b.rows(), [[""] * b.size()] * b.size())

    def test_undo_a_full_board_and_replay_it(self):
        b = HistoryBoard(2)
        cells = [(1, 1), (0, 0), (0, 1), (1, 0)]
        play(b, cells)
        full = b.rows()
        self.assertEqual([b.undo() for _ in range(5)], [True] * 4 + [False])
        self.assertEqual((b.rows(), b.current_player()), ([["", ""], ["", ""]], "X"))
        self.assertEqual([b.redo() for _ in range(5)], [True] * 4 + [False])
        self.assertEqual((b.rows(), b.current_player()), (full, "X"))

    def test_random_against_replay(self):
        rng = random.Random(7)
        for _ in range(200):
            size = rng.randint(1, 4)
            b, moves, shown = HistoryBoard(size), [], 0  # moves[:shown] is on the board
            for _ in range(40):
                action = rng.choice(["click", "click", "undo", "redo"])
                if action == "click":
                    cell = (rng.randrange(size), rng.randrange(size))
                    placed = cell not in moves[:shown]
                    self.assertEqual(b.click(*cell), placed)
                    if placed:
                        moves = moves[:shown] + [cell]
                        shown += 1
                elif action == "undo":
                    self.assertEqual(b.undo(), shown > 0)
                    shown = max(0, shown - 1)
                else:
                    self.assertEqual(b.redo(), shown < len(moves))
                    shown = min(len(moves), shown + 1)
                self.assertEqual((b.rows(), b.current_player()), slow_board(size, moves[:shown]))


if __name__ == "__main__":
    unittest.main()
