import random
import unittest

from solution import GAME_OVER, IN_PROGRESS, TicTacToe

AXES = [(0, 1), (1, 0), (1, 1), (1, -1)]


def play(game, moves):
    return [game.move(row, col) for row, col in moves]


def has_line(marks, player, target, exact):
    """Scan the whole board for a full line of one player."""
    for (r, c), owner in marks.items():
        for dr, dc in AXES:
            if owner != player or marks.get((r - dr, c - dc)) == player:
                continue  # count each line only from its first cell
            length = 1
            while marks.get((r + length * dr, c + length * dc)) == player:
                length += 1
            if length == target or (length > target and not exact):
                return True
    return False


def some_order_wins(marks, size, players, target, exact, memo):
    """Try every order of the remaining moves. Nobody has won so far."""
    key = frozenset(marks.items())
    if key not in memo:
        memo[key] = False
        player = len(marks) % players + 1
        for cell in [(r, c) for r in range(size) for c in range(size) if (r, c) not in marks]:
            marks[cell] = player
            wins = has_line(marks, player, target, exact)
            wins = wins or some_order_wins(marks, size, players, target, exact, memo)
            del marks[cell]
            if wins:
                memo[key] = True
                break
    return memo[key]


class ExampleTests(unittest.TestCase):
    def test_three_players(self):
        game = TicTacToe(players=3, size=4)
        moves = [(0, 0), (1, 0), (3, 3), (0, 1), (1, 1), (2, 0), (0, 2)]
        self.assertEqual(play(game, moves), [IN_PROGRESS] * 6 + ["Player 1 won"])
        self.assertEqual(game.winner(), 1)
        self.assertTrue(game.is_over())
        self.assertIsNone(game.next_player())

    def test_full_board_without_a_winner(self):
        game = TicTacToe(2, 3)
        moves = [(0, 0), (0, 1), (0, 2), (1, 1), (1, 0), (1, 2), (2, 1), (2, 0), (2, 2)]
        self.assertEqual(play(game, moves), [IN_PROGRESS] * 8 + [GAME_OVER])
        self.assertIsNone(game.winner())
        self.assertTrue(game.is_over())

    def test_one_mark_joins_two_shorter_lines(self):
        moves = [(0, 0), (2, 0), (0, 1), (2, 2), (0, 3), (4, 1), (0, 4), (4, 3), (0, 2)]
        self.assertEqual(play(TicTacToe(2, 5), moves)[-1], "Player 1 won")
        game = TicTacToe(2, 5, exact=True)
        self.assertEqual(play(game, moves)[-1], IN_PROGRESS)
        self.assertEqual(game.next_player(), 2)

    def test_status_texts(self):
        self.assertEqual((IN_PROGRESS, GAME_OVER), ("In progress", "Game Over"))


class WinTests(unittest.TestCase):
    def lines(self, size):
        for r in range(size):
            for c in range(size):
                for dr, dc in AXES:
                    cells = [(r + i * dr, c + i * dc) for i in range(3)]
                    if all(0 <= a < size and 0 <= b < size for a, b in cells):
                        yield cells

    def test_every_line_and_every_last_cell(self):
        # This covers corners, edges, all four directions and a last mark in the middle.
        count = 0
        for cells in self.lines(4):
            for last in range(3):
                order = [cell for i, cell in enumerate(cells) if i != last] + [cells[last]]
                spare = [(r, c) for r in range(4) for c in range(4) if (r, c) not in cells]
                # Two marks of player 2 cannot make a line of three.
                moves = [order[0], spare[0], order[1], spare[-1], order[2]]
                self.assertEqual(play(TicTacToe(2, 4), moves), [IN_PROGRESS] * 4 + ["Player 1 won"])
                count += 1
        self.assertEqual(count, 24 * 3)

    def test_a_line_does_not_wrap_around_the_board(self):
        for cells in ([(0, 2), (0, 3), (0, 0)], [(2, 1), (3, 1), (0, 1)], [(0, 3), (1, 0), (1, 1)]):
            with self.subTest(cells=cells):
                moves = [cells[0], (3, 3), cells[1], (2, 3), cells[2]]
                self.assertEqual(play(TicTacToe(2, 4), moves)[-1], IN_PROGRESS)

    def test_a_gap_does_not_win(self):
        moves = [(0, 0), (4, 4), (0, 2), (3, 0), (0, 4)]
        self.assertEqual(play(TicTacToe(2, 5), moves)[-1], IN_PROGRESS)

    def test_marks_of_different_players_do_not_count_together(self):
        self.assertEqual(play(TicTacToe(3, 3), [(0, 0), (0, 1), (0, 2)]), [IN_PROGRESS] * 3)

    def test_win_on_the_last_free_cell(self):
        moves = [(0, 0), (0, 1), (0, 2), (1, 1), (1, 0), (1, 2), (2, 1), (2, 2), (2, 0)]
        self.assertEqual(play(TicTacToe(2, 3), moves)[-1], "Player 1 won")

    def test_last_player_can_win(self):
        moves = [(0, 0), (2, 2), (4, 0), (0, 1), (3, 4), (4, 1), (1, 3), (3, 0), (4, 2)]
        self.assertEqual(play(TicTacToe(3, 5), moves)[-1], "Player 3 won")

    def test_target_and_exact_rule(self):
        row = [(0, 0), (1, 0), (0, 1), (1, 1), (0, 2), (1, 2), (0, 3)]
        self.assertEqual(play(TicTacToe(2, 4, target=4), row)[-1], "Player 1 won")
        self.assertEqual(play(TicTacToe(2, 4, target=4), row[:-1])[-1], IN_PROGRESS)
        self.assertEqual(play(TicTacToe(2, 4, target=2), row[:3])[-1], "Player 1 won")
        self.assertEqual(play(TicTacToe(2, 4, exact=True), row[:5])[-1], "Player 1 won")

    def test_exact_rule_looks_at_each_direction_alone(self):
        # The last mark makes a row of four and a column of three.
        moves = [(0, 0), (4, 4), (0, 1), (4, 2), (0, 3), (4, 0), (1, 2), (3, 3), (2, 2), (3, 0), (0, 2)]
        self.assertEqual(play(TicTacToe(2, 5, exact=True), moves)[-1], "Player 1 won")


    def test_a_mark_of_another_player_cuts_the_line(self):
        # Player 1 owns three cells of the main diagonal, and player 2 sits between them.
        moves = [(0, 0), (1, 1), (4, 0), (2, 2), (0, 4), (4, 3), (3, 3), (4, 1), (0, 2)]
        self.assertEqual(play(TicTacToe(3, 5), moves), [IN_PROGRESS] * 9)

    def test_exact_rule_with_a_line_that_keeps_growing(self):
        # The row of player 1 goes from two short parts to four marks and then to five.
        game = TicTacToe(2, 6, exact=True)
        moves = [(0, 0), (5, 0), (0, 1), (5, 2), (0, 3), (5, 4), (0, 2), (3, 5), (0, 4), (3, 3)]
        self.assertEqual(play(game, moves), [IN_PROGRESS] * 10)
        # A separate column of exactly three still wins.
        self.assertEqual(play(game, [(1, 2), (1, 5), (2, 2)])[-1], "Player 1 won")


class RuleTests(unittest.TestCase):
    def test_turns_go_around(self):
        game = TicTacToe(4, 6)
        seen = []
        for col in range(6):
            seen.append(game.next_player())
            game.move(col % 2 * 3, col)
        self.assertEqual(seen, [1, 2, 3, 4, 1, 2])
        self.assertEqual([game.mark_at(col % 2 * 3, col) for col in range(6)], seen)
        self.assertIsNone(game.mark_at(5, 5))

    def test_refused_moves_change_nothing(self):
        game = TicTacToe(2, 3)
        game.move(1, 1)
        for row, col in [(1, 1), (-1, 0), (0, -1), (3, 0), (0, 3), (True, 0), (0.0, 0), (None, 0)]:
            with self.subTest(cell=(row, col)), self.assertRaises(ValueError):
                game.move(row, col)
        self.assertEqual(game.next_player(), 2)
        self.assertEqual(game.move(0, 0), IN_PROGRESS)
        self.assertEqual(game.mark_at(0, 0), 2)

    def test_no_move_after_the_end(self):
        won = TicTacToe(2, 3)
        play(won, [(0, 0), (1, 0), (0, 1), (1, 1), (0, 2)])
        full = TicTacToe(2, 1)
        self.assertEqual(full.move(0, 0), GAME_OVER)
        for game, cell in ((won, (2, 2)), (full, (0, 0))):
            with self.assertRaises(ValueError):
                game.move(*cell)
        self.assertIsNone(won.mark_at(2, 2))

    def test_board_too_small_for_a_line(self):
        game = TicTacToe(2, 2)
        self.assertEqual(play(game, [(0, 0), (0, 1), (1, 1), (1, 0)]), [IN_PROGRESS] * 3 + [GAME_OVER])

    def test_bad_settings(self):
        for settings in ((1, 3), (0, 3), (2, 0), (2, -1), (True, 3), (2, 3.0), (2, 3, 1), ("2", 3)):
            with self.subTest(settings=settings), self.assertRaises(ValueError):
                TicTacToe(*settings)
        with self.assertRaises(ValueError):
            TicTacToe(2, 3).mark_at(0, 3)

    def test_huge_board(self):
        # A list with one entry per cell would need far too much memory here.
        game = TicTacToe(2, 10**9)
        edge = 10**9 - 1
        moves = [(edge, edge), (0, 0), (edge, edge - 2), (0, 1), (edge, edge - 1)]
        self.assertEqual(play(game, moves)[-1], "Player 1 won")


class StillWinnableTests(unittest.TestCase):
    def test_start_of_a_game(self):
        self.assertTrue(TicTacToe(2, 3).can_still_be_won())
        # Player 1 gets moves 1, 5 and 9 of the nine moves. With five players, nobody moves three times.
        self.assertTrue(TicTacToe(4, 3).can_still_be_won())
        self.assertFalse(TicTacToe(5, 3).can_still_be_won())
        self.assertFalse(TicTacToe(2, 2).can_still_be_won())

    def test_after_the_end(self):
        game = TicTacToe(2, 3)
        play(game, [(0, 0), (1, 0), (0, 1), (1, 1), (0, 2)])
        self.assertFalse(game.can_still_be_won())

    def test_turn_order_matters(self):
        game = TicTacToe(2, 3)
        play(game, [(0, 1), (0, 0), (0, 2), (1, 2), (1, 0), (2, 0), (1, 1)])
        self.assertTrue(game.can_still_be_won())  # player 1 may still complete column 1
        game.move(2, 1)
        # Only (2, 2) is empty now. It would complete row 2 for player 2, but
        # the last move belongs to player 1.
        self.assertFalse(game.can_still_be_won())

    def test_exact_rule_needs_a_line_that_ends(self):
        game = TicTacToe(3, 3, target=2, exact=True)
        moves = [(1, 0), (2, 0), (0, 2), (1, 2), (2, 2), (0, 0), (1, 1)]
        self.assertEqual(play(game, moves)[-1], IN_PROGRESS)
        # Only (0, 1) and (2, 1) are empty, and players 2 and 3 move next. Player 2 can
        # fill row 2 and player 3 can fill row 0, but both lines would hold three marks.
        self.assertFalse(game.can_still_be_won())

    def test_random_positions_against_all_orders(self):
        rng = random.Random(129)
        for _ in range(250):
            size, players = rng.choice([(3, 2), (3, 3), (3, 4), (4, 2), (4, 3)])
            target, exact = rng.choice([2, 3]), rng.random() < 0.5
            cells = [(r, c) for r in range(size) for c in range(size)]
            rng.shuffle(cells)
            game = TicTacToe(players, size, target, exact)
            leave = rng.randint(1, 5)
            marks = {}
            while len(cells) > leave and not game.is_over():
                cell = cells.pop()
                marks[cell] = game.next_player()
                game.move(*cell)
            want = not game.is_over() and some_order_wins(marks, size, players, target, exact, {})
            self.assertEqual(game.can_still_be_won(), want, (marks, size, players, target, exact))


class RandomTests(unittest.TestCase):
    def test_against_a_full_scan(self):
        rng = random.Random(29)
        for _ in range(400):
            players, size = rng.randint(2, 4), rng.randint(1, 6)
            target, exact = rng.choice([2, 3, 3, 4]), rng.random() < 0.5
            game = TicTacToe(players, size, target, exact)
            cells = [(r, c) for r in range(size) for c in range(size)]
            rng.shuffle(cells)
            marks = {}
            for turn, cell in enumerate(cells):
                player = turn % players + 1
                self.assertEqual(game.next_player(), player)
                marks[cell] = player
                if has_line(marks, player, target, exact):
                    want = f"Player {player} won"
                else:
                    want = GAME_OVER if len(marks) == size * size else IN_PROGRESS
                self.assertEqual(game.move(*cell), want, (marks, target, exact))
                if want != IN_PROGRESS:
                    break


if __name__ == "__main__":
    unittest.main()
