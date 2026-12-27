import random
import unittest

from solution import (
    DRAW,
    EMPTY,
    IN_PROGRESS,
    PLAYER_O,
    PLAYER_O_WINS,
    PLAYER_X,
    PLAYER_X_WINS,
    Board,
    Game,
    InvalidMoveError,
    Player,
    best_move,
)


def play_all(game, columns):
    """Play the columns in order and return every state."""
    return [game.play(c) for c in columns]


def board_from(lines):
    board = Board(len(lines), len(lines[0]))
    for r, line in enumerate(lines):
        for c, mark in enumerate(line):
            if mark != EMPTY:
                board.place(r, c, mark)
    return board


def has_line(grid, mark, k):
    """Brute force: try every start cell and every direction on the whole grid."""
    rows, cols = len(grid), len(grid[0])
    for r in range(rows):
        for c in range(cols):
            for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
                cells = [(r + i * dr, c + i * dc) for i in range(k)]
                if all(0 <= a < rows and 0 <= b < cols and grid[a][b] == mark for a, b in cells):
                    return True
    return False


def brute_flip(grid, r, c):
    """Brute force: a cell flips when a same-color cell closes a run through it."""
    rows, cols, mark = len(grid), len(grid[0]), grid[r][c]
    out = set()
    for a in range(rows):
        for b in range(cols):
            dr, dc = a - r, b - c
            dist = max(abs(dr), abs(dc))
            if dist < 2 or grid[a][b] != mark or not (dr == 0 or dc == 0 or abs(dr) == abs(dc)):
                continue
            between = [(r + dr // dist * i, c + dc // dist * i) for i in range(1, dist)]
            if all(grid[x][y] not in (EMPTY, mark) for x, y in between):
                out.update(between)
    return sorted(out)


def brute_scores(grid, k, me, other, left):
    """Plain minimax without cuts. Map each open column to its score for `me`."""
    scores = {}
    for c in range(len(grid[0])):
        free = [r for r in range(len(grid)) if grid[r][c] == EMPTY]
        if not free:
            continue
        r = max(free)
        grid[r][c] = me
        if has_line(grid, me, k):
            scores[c] = left
        elif left == 1 or all(EMPTY not in line for line in grid):
            scores[c] = 0
        else:
            scores[c] = -max(brute_scores(grid, k, other, me, left - 1).values())
        grid[r][c] = EMPTY
    return scores


class ExampleTests(unittest.TestCase):
    def test_example_1_vertical_win(self):
        game = Game()
        states = play_all(game, [3, 4, 3, 4, 3, 4, 3])
        self.assertEqual(states, [IN_PROGRESS] * 6 + [PLAYER_X_WINS])
        self.assertEqual(
            game.board.render(),
            [".......", ".......", "...X...", "...XO..", "...XO..", "...XO.."],
        )

    def test_example_2_horizontal_win_filled_from_the_middle(self):
        game = Game()
        self.assertEqual(play_all(game, [0, 0, 1, 1, 3, 3, 2])[-1], PLAYER_X_WINS)

    def test_example_3_rising_diagonal_win_for_o(self):
        game = Game(4, 5, 3)
        states = play_all(game, [1, 0, 2, 1, 4, 2, 4, 2])
        self.assertEqual(states, [IN_PROGRESS] * 7 + [PLAYER_O_WINS])
        self.assertEqual(game.board.render(), [".....", "..O..", ".OO.X", "OXX.X"])

    def test_example_4_draw(self):
        game = Game(2, 2, 3)
        self.assertEqual(play_all(game, [0, 1, 0, 1]), [IN_PROGRESS] * 3 + [DRAW])

    def test_example_5_full_column(self):
        game = Game(2, 3, 3)
        play_all(game, [0, 0])
        with self.assertRaises(InvalidMoveError):
            game.make_move(PLAYER_X, 0)
        self.assertEqual(game.board.render(), ["O..", "X.."])
        self.assertEqual(game.current_player, PLAYER_X)
        self.assertEqual(game.make_move(PLAYER_X, 1), IN_PROGRESS)


class RuleTests(unittest.TestCase):
    def test_falling_diagonal_win(self):
        game = Game(4, 5, 3)
        self.assertEqual(play_all(game, [3, 4, 2, 3, 0, 2, 0, 2])[-1], PLAYER_O_WINS)

    def test_k_minus_one_is_not_a_win_and_longer_is(self):
        game = Game()
        self.assertEqual(play_all(game, [0, 0, 1, 1, 2])[-1], IN_PROGRESS)
        game = Game(6, 7, 4)
        # X owns 0, 1, 2 and 4, 5, 6 on the bottom row, and then fills 3.
        states = play_all(game, [0, 0, 1, 1, 2, 2, 4, 4, 5, 5, 6, 6, 3])
        self.assertEqual(states, [IN_PROGRESS] * 12 + [PLAYER_X_WINS])

    def test_line_does_not_wrap_or_jump_a_gap(self):
        board = board_from(["....", "X...", ".XXX"])
        self.assertFalse(board.winning_run_through(2, 3, 4))
        self.assertTrue(board.winning_run_through(2, 1, 3))
        self.assertFalse(board_from(["XX.X"]).winning_run_through(0, 0, 3))
        self.assertFalse(board_from(["XXOX"]).winning_run_through(0, 0, 3))

    def test_empty_cell_has_no_run(self):
        self.assertFalse(Board(3, 3).winning_run_through(0, 0, 1))

    def test_win_on_the_last_empty_cell_is_not_a_draw(self):
        game = Game(1, 5, 2)
        self.assertEqual(play_all(game, [0, 1, 3, 4, 2])[-1], PLAYER_X_WINS)
        self.assertTrue(game.board.is_full())

    def test_k_one_wins_at_once(self):
        self.assertEqual(Game(3, 3, 1).play(1), PLAYER_X_WINS)

    def test_k_between_the_two_dimensions_can_be_won(self):
        # K = 3 is larger than the 2 rows, but it fits along a row.
        self.assertEqual(play_all(Game(2, 3, 3), [0, 0, 1, 1, 2])[-1], PLAYER_X_WINS)

    def test_k_larger_than_both_dimensions_ends_in_a_draw(self):
        game = Game(2, 3, 4)
        self.assertEqual(play_all(game, [0, 0, 1, 1, 2, 2])[-1], DRAW)
        self.assertIsNone(game.winner)

    def test_no_move_after_the_end(self):
        for game, moves in ((Game(3, 3, 1), [0]), (Game(1, 2, 3), [0, 1])):
            play_all(game, moves)
            before = game.board.render()
            self.assertIsNone(game.current_player)
            for player in (PLAYER_X, PLAYER_O):
                with self.assertRaises(InvalidMoveError):
                    game.make_move(player, 1)
            with self.assertRaises(InvalidMoveError):
                game.play(1)
            self.assertEqual(game.board.render(), before)

    def test_out_of_turn_and_unknown_player(self):
        game = Game()
        for player in (PLAYER_O, Player("Z"), "X", None):
            with self.assertRaises(InvalidMoveError):
                game.make_move(player, 0)
        self.assertEqual(game.make_move(PLAYER_X, 0), IN_PROGRESS)
        with self.assertRaises(InvalidMoveError):
            game.make_move(PLAYER_X, 0)

    def test_bad_columns(self):
        game = Game()
        for column in (-1, 7, True, 1.0, "1", None):
            with self.subTest(column=column), self.assertRaises(InvalidMoveError):
                game.play(column)
        self.assertEqual(game.board.render(), ["......."] * 6)
        self.assertEqual(game.current_player, PLAYER_X)

    def test_bad_setup(self):
        for args in ((0, 7, 4), (6, 0, 4), (6, 7, 0), (-1, 7, 4), (6, 7, True), (6.0, 7, 4)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                Game(*args)
        for players in ((), (PLAYER_X,), (PLAYER_X, PLAYER_X), ("X", "O"), ([], [])):
            with self.subTest(players=players), self.assertRaises(ValueError):
                Game(players=players)
        for mark in ("", EMPTY, "XX", " ", None):
            with self.subTest(mark=mark), self.assertRaises(ValueError):
                Player(mark)

    def test_board_methods_validate(self):
        board = Board(2, 2)
        self.assertEqual(board.drop(0, "X"), 1)
        self.assertEqual(board.cell(1, 0), "X")
        for call in (
            lambda: board.cell(-1, 0),
            lambda: board.cell(0, -1),
            lambda: board.place(1, 0, "O"),
            lambda: board.place(2, 0, "O"),
            lambda: board.winning_run_through(-1, 0, 2),
            lambda: board.winning_run_through(1, 0, 0),
            lambda: board.drop(0, EMPTY),
        ):
            with self.assertRaises(ValueError):
                call()
        self.assertEqual(board.render(), ["..", "X."])

    def test_drop_uses_the_lowest_empty_cell_after_place(self):
        board = Board(4, 1)
        board.place(2, 0, "X")
        self.assertEqual(board.drop(0, "O"), 3)
        self.assertEqual(board.drop(0, "O"), 1)
        self.assertFalse(board.is_full())
        self.assertEqual(board.drop(0, "X"), 0)
        self.assertTrue(board.is_full())
        with self.assertRaises(InvalidMoveError):
            board.drop(0, "X")

    def test_every_position_in_a_line_completes_it(self):
        # The last disc may be any of the K cells, on each of the four axes.
        k = 4
        for d_row, d_col, top, left in ((0, 1, 2, 1), (1, 0, 1, 2), (1, 1, 1, 1), (1, -1, 1, 4)):
            cells = [(top + i * d_row, left + i * d_col) for i in range(k)]
            for last in cells:
                with self.subTest(axis=(d_row, d_col), last=last):
                    board = Board(6, 6)
                    for cell in cells:
                        if cell != last:
                            board.place(*cell, "X")
                    self.assertFalse(any(
                        board.winning_run_through(*cell, k) for cell in cells if cell != last
                    ))
                    board.place(*last, "X")
                    self.assertTrue(board.winning_run_through(*last, k))
                    self.assertFalse(board.winning_run_through(*last, k + 1))


class VariantTests(unittest.TestCase):
    def test_gravity_off(self):
        game = Game(3, 3, 3, gravity=False)
        self.assertEqual(game.play(0, row=0), IN_PROGRESS)
        self.assertEqual(game.board.render(), ["X..", "...", "..."])
        with self.assertRaises(InvalidMoveError):
            game.play(0, row=0)
        for row in (-1, 3, None):
            with self.assertRaises(InvalidMoveError):
                game.play(1, row=row)
        self.assertEqual(game.make_move(PLAYER_O, 1, row=0), IN_PROGRESS)
        game.play(1, row=1)
        game.play(2, row=0)
        self.assertEqual(game.play(2, row=2), PLAYER_X_WINS)

    def test_gravity_on_rejects_a_row(self):
        with self.assertRaises(InvalidMoveError):
            Game().play(0, row=5)

    def test_three_players(self):
        trio = (PLAYER_X, PLAYER_O, Player("Z"))
        game = Game(4, 4, 2, players=trio)
        self.assertEqual(play_all(game, [0, 1, 3, 2, 3]), [IN_PROGRESS] * 5)
        self.assertEqual(game.current_player, Player("Z"))
        self.assertEqual(game.play(2), "PLAYER_Z_WINS")
        self.assertEqual(game.winner, Player("Z"))

    def test_flip_captures_a_closed_run(self):
        game = Game(2, 5, 4, flip=True)
        play_all(game, [0, 1, 4, 2])
        self.assertEqual(game.play(3), PLAYER_X_WINS)
        self.assertEqual(game.board.render(), [".....", "XXXXX"])

    def test_flip_needs_a_closing_disc(self):
        # The last X faces an empty cell, the board edge, or a gap before the closing X.
        cases = (
            (3, 4, ((3, 2), (1, 0), (0, 2), (2, 0), (0, 0)), ["XOO.", "....", "X..X"]),
            (2, 3, ((0, 1), (1, 0), (1, 1), (2, 0), (0, 0)), ["XOO", "XX."]),
            (1, 4, ((3, 0), (1, 0), (0, 0)), ["XO.X"]),
        )
        for rows, cols, moves, expected in cases:
            with self.subTest(expected=expected):
                game = Game(rows, cols, 4, gravity=False, flip=True)
                for column, row in moves:
                    self.assertEqual(game.play(column, row=row), IN_PROGRESS)
                self.assertEqual(game.board.render(), expected)

    def test_flip_win_only_through_a_flipped_cell(self):
        # The last X flips (3, 1). The winning column does not contain the new disc.
        game = Game(4, 4, 4, gravity=False, flip=True)
        for column, row in ((1, 0), (3, 0), (1, 1), (3, 1), (1, 2), (1, 3), (0, 3), (3, 2)):
            self.assertEqual(game.play(column, row=row), IN_PROGRESS)
        self.assertEqual(game.play(2, row=3), PLAYER_X_WINS)
        self.assertEqual(game.board.render(), [".X.O", ".X.O", ".X.O", "XXX."])


class BestMoveTests(unittest.TestCase):
    def test_takes_a_win_and_blocks_a_loss(self):
        game = Game()
        play_all(game, [0, 6, 0, 6, 0, 6])
        self.assertEqual(best_move(game, 1), 0)
        self.assertEqual(best_move(game, 4), 0)
        game = Game()
        play_all(game, [0, 6, 0, 6, 0])
        self.assertEqual(best_move(game, 2), 0)

    def test_prefers_the_faster_win(self):
        # Column 2 also wins, but only two moves later.
        game = Game(4, 5, 3)
        play_all(game, [3, 1, 2, 0])
        self.assertEqual(best_move(game, 4), 4)
        self.assertEqual(game.play(4), PLAYER_X_WINS)

    def test_prefers_the_slower_loss(self):
        # Every column loses, and column 0 delays the loss the longest.
        game = Game(4, 5, 3)
        play_all(game, [4, 4, 3, 1, 1, 2])
        self.assertEqual(best_move(game, 4), 0)

    def test_neutral_position_prefers_the_center_then_the_lower_index(self):
        self.assertEqual(best_move(Game(), 1), 3)
        self.assertEqual(best_move(Game(4, 4, 4), 1), 1)

    def test_game_is_not_changed(self):
        game = Game(4, 4, 3)
        play_all(game, [0, 1])
        before = game.board.render()
        best_move(game, 5)
        self.assertEqual(game.board.render(), before)
        self.assertEqual(game.current_player, PLAYER_X)

    def test_depth_beyond_the_end_of_the_game(self):
        # The search stops on a full board, so a huge depth is harmless.
        self.assertEqual(best_move(Game(2, 2, 3), 10**9), 0)
        self.assertEqual(best_move(Game(3, 1, 10**9), 10**9), 0)

    def test_rejects_bad_calls(self):
        over = Game(2, 2, 1)
        over.play(0)
        trio = (PLAYER_X, PLAYER_O, Player("Z"))
        for game, depth in (
            (over, 1),
            (Game(), 0),
            (Game(gravity=False), 1),
            (Game(flip=True), 1),
            (Game(players=trio), 1),
        ):
            with self.assertRaises(ValueError):
                best_move(game, depth)

    def test_matches_plain_minimax(self):
        rng = random.Random(16)
        checked = 0
        while checked < 120:
            rows, cols, k = rng.randint(1, 4), rng.randint(1, 5), rng.randint(2, 4)
            game = Game(rows, cols, k)
            for _ in range(rng.randint(0, rows * cols - 1)):
                if game.state == IN_PROGRESS:
                    game.play(rng.choice([c for c in range(cols) if game.board.cell(0, c) == EMPTY]))
            if game.state != IN_PROGRESS:
                continue
            checked += 1
            depth = rng.randint(1, 5)
            me = game.current_player.mark
            grid = [list(line) for line in game.board.render()]
            scores = brute_scores(grid, k, me, "O" if me == "X" else "X", depth)
            top = max(scores.values())
            expected = min(
                (c for c in scores if scores[c] == top),
                key=lambda c: (abs(c - (cols - 1) / 2), c),
            )
            self.assertEqual(best_move(game, depth), expected, (grid, k, depth))


class RandomTests(unittest.TestCase):
    def test_random_games_match_a_full_scan(self):
        rng = random.Random(4)
        marks = "XOZ"
        seen = set()
        for _ in range(1500):
            rows, cols, k = rng.randint(1, 6), rng.randint(1, 6), rng.randint(1, 5)
            count = rng.randint(2, 3)
            gravity, flip = rng.random() < 0.6, rng.random() < 0.4
            players = [Player(m) for m in marks[:count]]
            game = Game(rows, cols, k, players, gravity=gravity, flip=flip)
            grid = [[EMPTY] * cols for _ in range(rows)]
            turn, expected = 0, IN_PROGRESS
            while expected == IN_PROGRESS:
                mark = marks[turn % count]
                self.assertEqual(game.current_player, Player(mark))
                r, c = rng.choice(
                    [(r, c) for r in range(rows) for c in range(cols) if grid[r][c] == EMPTY]
                )
                if gravity:
                    r = max(i for i in range(rows) if grid[i][c] == EMPTY)
                grid[r][c] = mark
                if flip:
                    for a, b in brute_flip(grid, r, c):
                        grid[a][b] = mark
                if has_line(grid, mark, k):
                    expected = f"PLAYER_{mark}_WINS"
                elif all(EMPTY not in line for line in grid):
                    expected = DRAW
                got = game.play(c) if gravity else game.play(c, row=r)
                self.assertEqual(got, expected, (grid, k))
                self.assertEqual(game.board.render(), ["".join(line) for line in grid])
                turn += 1
            seen.add(expected)
        self.assertEqual(seen, {DRAW, PLAYER_X_WINS, PLAYER_O_WINS, "PLAYER_Z_WINS"})


if __name__ == "__main__":
    unittest.main()
