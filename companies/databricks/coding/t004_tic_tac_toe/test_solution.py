import contextlib
import io
import random
import unittest

from solution import (DRAW, MAX_PERFECT_CELLS, LargeTicTacToe, TicTacToe, best_move,
                      choose_basic_cell, choose_random_cell, find_winning_cell,
                      win_still_possible)


# Helpers written for the tests only -------------------------------------------

def quiet(func, *args):
    """Run func and return (result, printed lines without blank lines)."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        result = func(*args)
    return result, [line for line in out.getvalue().split("\n") if line.strip()]


def grid(*rows):
    return [[" XO".index(ch) for ch in row] for row in rows]


def windows(rows, cols, k):
    """Every group of k cells in a straight line."""
    found = []
    for r in range(rows):
        for c in range(cols):
            for dr, dc in ((0, 1), (1, 0), (1, 1), (-1, 1)):
                cells = [(r + s * dr, c + s * dc) for s in range(k)]
                if all(0 <= x < rows and 0 <= y < cols for x, y in cells):
                    found.append(cells)
    return found


def brute_winner(board, k):
    for cells in windows(len(board), len(board[0]), k):
        marks = {board[r][c] for r, c in cells}
        if len(marks) == 1 and marks != {0}:
            return marks.pop()
    return 0


def empties(board):
    return [(r, c) for r, row in enumerate(board) for c, v in enumerate(row) if v == 0]


def placed(board, cell, player):
    copy = [list(row) for row in board]
    copy[cell[0]][cell[1]] = player
    return copy


def brute_score(board, k, player):
    """Best score for player to move: a win with e empty cells before the move scores e."""
    free = empties(board)
    if not free:
        return 0
    return max(brute_move_score(board, k, player, cell) for cell in free)


def brute_move_score(board, k, player, cell):
    after = placed(board, cell, player)
    if brute_winner(after, k) == player:
        return len(empties(board))
    return -brute_score(after, k, 3 - player)


def random_position(rng, rows, cols, k, moves):
    """Marks from alternating random play that stops before anybody wins."""
    board = [[0] * cols for _ in range(rows)]
    player = 1
    for _ in range(moves):
        free = empties(board)
        if len(free) <= 1:
            break
        after = placed(board, rng.choice(free), player)
        if brute_winner(after, k):
            break
        board, player = after, 3 - player
    return board, player


def play_all(game, cells):
    return [quiet(game.move, r, c)[0] for r, c in cells]


DRAW_3X3 = [(0, 0), (0, 1), (0, 2), (1, 1), (1, 0), (1, 2), (2, 1), (2, 0), (2, 2)]


class BaseGame(unittest.TestCase):
    def test_source_example(self):
        game = TicTacToe(3, 4, 3)
        steps = [
            ((0, 0), 0, ["Board:", "| X |   |   |   |", "|   |   |   |   |", "|   |   |   |   |"]),
            ((0, 1), 0, ["Board:", "| X | O |   |   |", "|   |   |   |   |", "|   |   |   |   |"]),
            ((1, 0), 0, ["Board:", "| X | O |   |   |", "| X |   |   |   |", "|   |   |   |   |"]),
            ((1, 1), 0, ["Board:", "| X | O |   |   |", "| X | O |   |   |", "|   |   |   |   |"]),
            ((2, 0), 1, ["Board:", "| X | O |   |   |", "| X | O |   |   |", "| X |   |   |   |",
                         "Player 1 won"]),
        ]
        for cell, result, lines in steps:
            self.assertEqual(quiet(game.move, *cell), (result, lines))
        self.assertTrue(game.game_over)

    def test_player_two_wins_on_the_anti_diagonal(self):
        game = TicTacToe(3, 4, 3)
        cells = [(0, 0), (2, 1), (0, 1), (1, 2), (2, 3), (0, 3)]
        self.assertEqual(play_all(game, cells), [0, 0, 0, 0, 0, 2])

    def test_new_mark_joins_two_runs_in_each_direction(self):
        for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
            line = [(3 + s * dr, 3 + s * dc) for s in (-2, -1, 1, 2, 0)]
            spare = [(0, 1), (0, 4), (6, 2), (5, 0)]
            cells = []
            for n, cell in enumerate(line):
                cells.append(cell)
                if n < 4:
                    cells.append(spare[n])
            self.assertEqual(len(set(cells)), 9)
            self.assertEqual(play_all(TicTacToe(7, 7, 4), cells), [0] * 8 + [1])

    def test_no_wrap_around_the_edge(self):
        # (0, 2), (0, 3) and (1, 0) are neighbors only if the board wrapped around.
        self.assertEqual(play_all(TicTacToe(3, 4, 3), [(0, 2), (2, 0), (0, 3), (2, 1), (0, 0)]), [0] * 5)
        self.assertEqual(play_all(TicTacToe(3, 4, 3), [(0, 2), (2, 0), (0, 3), (2, 1), (1, 0)]), [0] * 5)

    def test_smallest_board_ends_on_move_three(self):
        for second in ((0, 1), (1, 0), (1, 1)):
            for third in ((0, 1), (1, 0), (1, 1)):
                if third != second:
                    self.assertEqual(play_all(TicTacToe(2, 2, 2), [(0, 0), second, third]), [0, 0, 1])

    def test_full_board_is_a_draw(self):
        game = TicTacToe(3, 3, 3)
        self.assertEqual(play_all(game, DRAW_3X3[:-1]), [0] * 8)
        result, lines = quiet(game.move, *DRAW_3X3[-1])
        self.assertEqual((result, lines[-1]), (DRAW, "Draw"))
        self.assertEqual(DRAW, -1)
        self.assertTrue(game.game_over)

    def test_last_cell_can_win(self):
        game = TicTacToe(3, 3, 3)
        cells = [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (2, 1), (2, 0)]
        self.assertEqual(play_all(game, cells), [0] * 8)
        result, lines = quiet(game.move, 2, 2)
        self.assertEqual((result, lines[-1]), (1, "Player 1 won"))
        self.assertNotIn("Draw", lines)

    def test_k_that_fits_only_one_side(self):
        cells = [(0, 0), (1, 0), (0, 1), (1, 1), (0, 2), (1, 2), (0, 3)]
        self.assertEqual(play_all(TicTacToe(2, 4, 4), cells), [0] * 6 + [1])

    def test_k_longer_than_both_sides_ends_in_a_draw(self):
        cells = [(r, c) for r in range(2) for c in range(3)]
        self.assertEqual(play_all(TicTacToe(2, 3, 4), cells), [0] * 5 + [DRAW])

    def test_bad_moves_raise_and_change_nothing(self):
        for game in (TicTacToe(3, 4, 3), LargeTicTacToe(3, 4, 3)):
            quiet(game.move, 0, 0)
            for bad in ((0, 0), (-1, 0), (0, -1), (3, 0), (0, 4), (1.0, 0), (True, 0), ("1", 0)):
                with self.assertRaises(ValueError):
                    quiet(game.move, *bad)
            self.assertEqual(game.current_player, 2)
            self.assertEqual(play_all(game, [(0, 1), (1, 0), (1, 1), (2, 0)]), [0, 0, 0, 1])
            with self.assertRaises(ValueError):
                quiet(game.move, 2, 3)

    def test_bad_sizes_raise(self):
        for cls in (TicTacToe, LargeTicTacToe):
            for bad in ((1, 3, 2), (3, 1, 2), (3, 3, 1), (3, 3, 0), (-3, 3, 3), (3.0, 3, 3), (3, 3, True)):
                with self.assertRaises(ValueError):
                    cls(*bad)

    def test_line_longer_than_k_and_runs_that_fall_one_short(self):
        # X X _ X X in a row with K = 4: the middle mark makes a line of five.
        cells = [(0, 0), (2, 0), (0, 1), (2, 2), (0, 3), (2, 4), (0, 4), (1, 0), (0, 2)]
        self.assertEqual(play_all(TicTacToe(3, 5, 4), cells), [0] * 8 + [1])
        self.assertEqual(play_all(TicTacToe(3, 6, 6), cells), [0] * 9)

    def test_marks_on_two_axes_are_not_added_together(self):
        # The corner has one X to its right, one below and one on the diagonal. No line has three.
        cells = [(0, 1), (0, 3), (1, 0), (3, 0), (1, 1), (3, 3), (0, 0)]
        for cls in (TicTacToe, LargeTicTacToe):
            self.assertEqual(play_all(cls(4, 4, 3), cells), [0] * 7)

    def test_play_is_the_same_method(self):
        game = TicTacToe(2, 2, 2)
        self.assertEqual([quiet(game.play, r, c)[0] for r, c in ((0, 0), (0, 1), (1, 1))], [0, 0, 1])

    def test_random_games_match_a_full_scan(self):
        rng = random.Random(4)
        ends = set()
        for _ in range(250):
            rows, cols = rng.randint(2, 6), rng.randint(2, 6)
            k = rng.randint(2, max(rows, cols) + 1)
            game, large = TicTacToe(rows, cols, k), LargeTicTacToe(rows, cols, k)
            board = [[0] * cols for _ in range(rows)]
            cells = empties(board)
            rng.shuffle(cells)
            for n, (r, c) in enumerate(cells):
                board[r][c] = 1 + n % 2
                expected = brute_winner(board, k) or (DRAW if n == len(cells) - 1 else 0)
                self.assertEqual(quiet(game.move, r, c)[0], expected)
                self.assertEqual(quiet(large.move, r, c)[0], expected)
                self.assertEqual(game.board, board)
                self.assertEqual(game.game_over, expected != 0)
                if expected:
                    ends.add(expected)
                    break
        self.assertEqual(ends, {1, 2, DRAW})


class ComputerPlayer(unittest.TestCase):
    def test_source_example(self):
        # The computer's first move is random. Try seeds until it takes (1, 1), as in the source.
        for seed in range(500):
            game = TicTacToe(3, 3, 3, True, rng=random.Random(seed))
            result, lines = quiet(game.move, 0, 0)
            if game.board[1][1] == 2:
                break
        else:
            self.fail("no seed made the computer play (1, 1)")
        self.assertEqual(result, 0)
        self.assertEqual(lines, ["Board:", "| X |   |   |", "|   |   |   |", "|   |   |   |",
                                 "AI (Player 2) is thinking...", "AI plays at (1, 1)",
                                 "Board:", "| X |   |   |", "|   | O |   |", "|   |   |   |"])
        result, lines = quiet(game.move, 0, 1)
        self.assertEqual(result, 0)
        self.assertEqual(lines, ["Board:", "| X | X |   |", "|   | O |   |", "|   |   |   |",
                                 "AI (Player 2) is thinking...", "AI blocks at (0, 2)",
                                 "Board:", "| X | X | O |", "|   | O |   |", "|   |   |   |"])
        # The source then plays (0, 2) for the human, but the computer already owns that cell.
        with self.assertRaises(ValueError):
            quiet(game.move, 0, 2)
        # The computer wins at (2, 0) when the human ignores the threat.
        result, lines = quiet(game.move, 1, 0)
        self.assertEqual((result, lines[5], lines[-1]), (2, "AI plays at (2, 0)", "Player 2 won"))

    def test_find_winning_cell(self):
        self.assertEqual(find_winning_cell(grid("XX  ", "OO  ", "    "), 3, 1), (0, 2))
        self.assertEqual(find_winning_cell(grid("XX  ", "OO  ", "    "), 3, 2), (1, 2))
        self.assertEqual(find_winning_cell(grid("X X", "O O", "   "), 3, 2), (1, 1))
        self.assertIsNone(find_winning_cell(grid("XO ", "   ", "   "), 3, 1))
        self.assertIsNone(find_winning_cell(grid("XX", "O "), 3, 1))

    def test_win_comes_before_block(self):
        board = grid("XX ", "OO ", "X  ")
        self.assertEqual(choose_basic_cell(board, 3, 2, random.Random(1)), (1, 2))
        self.assertEqual(choose_basic_cell(board, 3, 1, random.Random(1)), (0, 2))
        self.assertEqual(board, grid("XX ", "OO ", "X  "))

    def test_random_choice_reaches_every_empty_cell(self):
        board = grid("X O", " X ", "O  ")
        rng = random.Random(7)
        seen = {choose_random_cell(board, rng) for _ in range(300)}
        self.assertEqual(seen, set(empties(board)))
        quiet_board = grid("X  ", "   ", "   ")
        seen = {choose_basic_cell(quiet_board, 3, 2, rng) for _ in range(400)}
        self.assertEqual(seen, set(empties(quiet_board)))

    def test_full_board_and_bad_input_raise(self):
        full = grid("XO", "OX")
        rng = random.Random(0)
        for call in (lambda: choose_random_cell(full, rng), lambda: choose_basic_cell(full, 3, 2, rng),
                     lambda: best_move(full, 3, 1), lambda: find_winning_cell(grid("  "), 2, 0),
                     lambda: find_winning_cell(grid("  "), 2, 3), lambda: find_winning_cell([], 2, 1),
                     lambda: find_winning_cell([[0, 0], [0]], 2, 1), lambda: find_winning_cell([[0, 5]], 2, 1),
                     lambda: find_winning_cell(grid("  "), 1, 1), lambda: win_still_possible([[]], 2),
                     lambda: best_move([[0] * (MAX_PERFECT_CELLS + 1)], 2, 1),
                     lambda: TicTacToe(3, 3, 3, True, "genius"),
                     lambda: TicTacToe(2, MAX_PERFECT_CELLS, 2, True, "perfect")):
            with self.assertRaises(ValueError):
                call()

    def test_no_reply_after_the_human_ends_the_game(self):
        for level in ("random", "basic"):
            draws = wins = 0
            for seed in range(150):
                rng = random.Random(seed)
                game = TicTacToe(3, 3, 3, True, level, random.Random(seed + 1000))
                while not game.game_over:
                    before = len(empties(game.board))
                    result, lines = quiet(game.move, *rng.choice(empties(game.board)))
                    used = before - len(empties(game.board))
                    winner = brute_winner(game.board, 3)
                    self.assertEqual(result, winner or (0 if empties(game.board) else DRAW))
                    self.assertEqual(game.game_over, result != 0)
                    # Nine cells: the human takes the last one, so a draw also ends with one mark.
                    self.assertEqual(used, 1 if result in (1, DRAW) else 2)
                    self.assertEqual(lines.count("Board:"), used)
                    draws += result == DRAW
                    wins += result == 1
            self.assertGreater(draws, 0)
            self.assertGreater(wins, 0)

    def test_computer_can_fill_the_last_cell(self):
        for seed in range(20):
            rng = random.Random(seed)
            game = TicTacToe(2, 3, 4, True, "basic", rng)  # nobody can win
            results = []
            while not game.game_over:
                results.append(quiet(game.move, *rng.choice(empties(game.board)))[0])
            self.assertEqual(results, [0, 0, DRAW])
            self.assertEqual(empties(game.board), [])

    def test_basic_choice_matches_brute_force(self):
        rng = random.Random(11)
        kinds = set()
        for _ in range(500):
            rows, cols, k = rng.randint(1, 5), rng.randint(2, 5), rng.randint(2, 4)
            board, player = random_position(rng, rows, cols, k, rng.randint(0, rows * cols))
            free = empties(board)
            wins = [x for x in free if brute_winner(placed(board, x, player), k)]
            blocks = [x for x in free if brute_winner(placed(board, x, 3 - player), k)]
            self.assertEqual(find_winning_cell(board, k, player), wins[0] if wins else None)
            got = choose_basic_cell(board, k, player, rng)
            kinds.add("win" if wins else "block" if blocks else "random")
            self.assertIn(got, wins[:1] or blocks[:1] or free)
        self.assertEqual(kinds, {"win", "block", "random"})

    def test_largest_source_board(self):
        rng = random.Random(3)
        game = TicTacToe(100, 100, 5, True, "basic", rng)
        for _ in range(3):
            self.assertEqual(quiet(game.move, *rng.choice(empties(game.board)))[0], 0)
        self.assertEqual(len(empties(game.board)), 10000 - 6)


class PerfectPlayer(unittest.TestCase):
    def test_known_positions(self):
        self.assertEqual(best_move(grid("XX ", "OO ", "   "), 3, 1), (0, 2))
        self.assertEqual(best_move(grid("XX ", "O  ", "   "), 3, 2), (0, 2))
        # Against two opposite corners, a corner reply loses and an edge reply draws.
        self.assertIn(best_move(grid("X  ", " O ", "  X"), 3, 2), [(0, 1), (1, 0), (1, 2), (2, 1)])

    def test_prefers_the_faster_win(self):
        # (0, 1) also wins for X, but two marks later than the best cells do.
        board = grid("O  ", "O X", "X  ")
        self.assertEqual(brute_move_score(board, 3, 1, (0, 1)), 1)
        self.assertEqual(brute_move_score(board, 3, 1, best_move(board, 3, 1)), 3)

    def test_largest_allowed_search(self):
        self.assertEqual(MAX_PERFECT_CELLS, 12)
        # A separate search without shortcuts gave this answer for an empty 3 x 4 board with
        # K = 3: X wins fastest, with the fourth mark, by starting in one of the middle columns.
        self.assertIn(best_move(grid("    ", "    ", "    "), 3, 1),
                      [(r, c) for r in range(3) for c in (1, 2)])
        TicTacToe(3, 4, 3, True, "perfect")

    def test_matches_brute_force(self):
        rng = random.Random(5)
        for _ in range(150):
            rows, cols = rng.choice([(2, 2), (2, 3), (3, 2), (3, 3), (2, 4), (1, 6)])
            k = rng.randint(2, 4)
            board, player = random_position(rng, rows, cols, k, rng.randint(rows * cols - 6, rows * cols))
            if len(empties(board)) > 6:
                continue
            before = [list(row) for row in board]
            cell = best_move(board, k, player)
            self.assertEqual(board, before)
            self.assertEqual(brute_move_score(board, k, player, cell), brute_score(board, k, player))

    def test_never_loses_on_the_classic_board(self):
        seen = {}

        def human_turn(board):
            """Try every human move and answer with the perfect move."""
            for cell in empties(board):
                after = placed(board, cell, 1)
                self.assertNotEqual(brute_winner(after, 3), 1)
                key = str(after)
                if key in seen or not empties(after):
                    continue
                seen[key] = best_move(after, 3, 2)
                reply = placed(after, seen[key], 2)
                if not brute_winner(reply, 3):
                    human_turn(reply)

        human_turn(grid("   ", "   ", "   "))
        self.assertGreater(len(seen), 50)

    def test_through_the_class(self):
        for seed in range(10):
            rng = random.Random(seed)
            game = TicTacToe(3, 3, 3, True, "perfect")
            while not game.game_over:
                self.assertNotEqual(quiet(game.move, *rng.choice(empties(game.board)))[0], 1)


class EarlyDraw(unittest.TestCase):
    def test_small_boards(self):
        self.assertTrue(win_still_possible(grid("   ", "   ", "   "), 3))
        self.assertTrue(win_still_possible(grid("XO ", "OX ", "   "), 3))
        # Every line holds both marks, and one cell is still empty.
        self.assertFalse(win_still_possible(grid("XOX", "XOO", "OX "), 3))
        self.assertFalse(win_still_possible(grid("   ", "   "), 4))
        self.assertTrue(win_still_possible(grid("    ", "OXOX"), 4))
        self.assertFalse(win_still_possible(grid("   X", "OXOX"), 5))

    def test_turn_count_is_ignored(self):
        # Only O could use the last cell for the left column, but X moves next.
        board = grid("OXO", "OXX", " OX")
        self.assertEqual(brute_winner(board, 3), 0)
        self.assertTrue(win_still_possible(board, 3))
        self.assertIsNone(find_winning_cell(board, 3, 1))

    def test_matches_brute_force(self):
        rng = random.Random(8)
        answers = []
        for _ in range(1500):
            rows, cols, k = rng.randint(1, 5), rng.randint(1, 5), rng.randint(2, 5)
            fill = rng.random()
            board = [[rng.randint(1, 2) if rng.random() < fill else 0 for _ in range(cols)]
                     for _ in range(rows)]
            expected = any({board[r][c] for r, c in cells} != {0, 1, 2}
                           and {board[r][c] for r, c in cells} != {1, 2}
                           for cells in windows(rows, cols, k))
            self.assertEqual(win_still_possible(board, k), expected)
            answers.append(expected)
        self.assertGreater(min(answers.count(True), answers.count(False)), 200)


class LargeBoard(unittest.TestCase):
    def test_same_example_without_a_board(self):
        game = LargeTicTacToe(3, 4, 3)
        self.assertEqual(play_all(game, [(0, 0), (0, 1), (1, 0), (1, 1)]), [0] * 4)
        self.assertEqual(quiet(game.move, 2, 0), (1, ["Player 1 won"]))
        self.assertEqual([game.cell(0, 0), game.cell(0, 1), game.cell(0, 2)], [1, 2, 0])
        with self.assertRaises(ValueError):
            game.cell(-1, 0)

    def test_huge_board(self):
        size = 10 ** 9
        game = LargeTicTacToe(size, size, 5)
        cells = []
        for s in range(5):
            cells += [(size - 1 - s, size - 5 + s), (s, 0)]
        self.assertEqual(play_all(game, cells[:-1]), [0] * 8 + [1])


if __name__ == "__main__":
    unittest.main()
