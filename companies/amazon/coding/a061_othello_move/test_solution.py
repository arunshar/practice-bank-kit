"""Tests for a061. They import only from the module `solution`."""

import copy
import random
import unittest

from solution import apply_move, captured_squares, legal_moves, next_player


def grid(text):
    """Turn 'B.W/...' into a list of lists."""
    return [list(row) for row in text.split("/")]


OPENING = "......../......../......../...WB.../...BW.../......../......../........"

ALL_EIGHT = "B.B.B/.WWW./BW.WB/.WWW./B.B.B"


def brute_captures(board, position, player):
    """Definition-first check: pair the new piece with every own piece on the board."""
    rows, cols = len(board), len(board[0])
    row, col = position
    if row not in range(rows) or col not in range(cols) or board[row][col] != ".":
        return set()
    other = {"B": "W", "W": "B"}[player]
    flips = set()
    for r in range(rows):
        for c in range(cols):
            dr, dc = r - row, c - col
            if board[r][c] != player or not (dr == 0 or dc == 0 or abs(dr) == abs(dc)):
                continue
            distance = max(abs(dr), abs(dc))
            between = [
                (row + dr * k // distance, col + dc * k // distance)
                for k in range(1, distance)
            ]
            if all(board[a][b] == other for a, b in between):
                flips.update(between)
    return flips


def brute_apply(board, position, player):
    flips = brute_captures(board, position, player)
    changed = flips | {tuple(position)} if flips else set()
    return [
        [player if (r, c) in changed else cell for c, cell in enumerate(row)]
        for r, row in enumerate(board)
    ]


class ExampleTests(unittest.TestCase):
    def test_table_examples(self):
        cases = [
            (".WWB", (0, 0), "BBBB"),
            (ALL_EIGHT, (2, 2), "B.B.B/.BBB./BBBBB/.BBB./B.B.B"),
            (".WWW", (0, 0), ".WWW"),
            (".W.B", (0, 0), ".W.B"),
            ("BW.WW", (0, 2), "BBBWW"),
            (".WB/.W./.B.", (0, 0), "BBB/.W./.B."),
            ("BWWB", (0, 1), "BWWB"),
            (".WB", (0, -3), ".WB"),
        ]
        for before, position, after in cases:
            with self.subTest(before=before):
                self.assertEqual(apply_move(grid(before), position, "B"), grid(after))

    def test_standard_opening(self):
        expected = grid(OPENING)
        expected[2][3] = "B"
        expected[3][3] = "B"
        self.assertEqual(apply_move(grid(OPENING), (2, 3), "B"), expected)


class ApplyMoveTests(unittest.TestCase):
    def test_white_can_move_too(self):
        self.assertEqual(apply_move(grid(".BBW"), (0, 0), "W"), grid("WWWW"))

    def test_each_direction_alone(self):
        ends = [(0, 0), (0, 2), (0, 4), (2, 0), (2, 4), (4, 0), (4, 2), (4, 4)]
        for r, c in ends:
            with self.subTest(end=(r, c)):
                board = [["."] * 5 for _ in range(5)]
                middle = ((r + 2) // 2, (c + 2) // 2)
                board[r][c] = "B"
                board[middle[0]][middle[1]] = "W"
                expected = copy.deepcopy(board)
                expected[2][2] = "B"
                expected[middle[0]][middle[1]] = "B"
                self.assertEqual(apply_move(board, (2, 2), "B"), expected)

    def test_adjacent_own_piece_captures_nothing(self):
        self.assertEqual(apply_move(grid(".B"), (0, 0), "B"), grid(".B"))
        self.assertEqual(apply_move(grid(".BWB"), (0, 0), "B"), grid(".BWB"))

    def test_run_stops_at_first_own_piece(self):
        self.assertEqual(apply_move(grid(".WBWB"), (0, 0), "B"), grid("BBBWB"))

    def test_run_does_not_wrap_around_an_edge(self):
        self.assertEqual(apply_move(grid("..W/B.."), (0, 1), "B"), grid("..W/B.."))
        self.assertEqual(apply_move(grid("W.B"), (0, 1), "B"), grid("W.B"))

    def test_occupied_square_that_would_capture(self):
        for text in ("BWB", "WWB"):
            with self.subTest(text=text):
                self.assertEqual(apply_move(grid(text), (0, 0), "B"), grid(text))

    def test_positions_off_the_board(self):
        # The square (0, 0) is a legal move, and (-3, -3) would reach it by counting from the end.
        board = grid(".WB/WW./B.B")
        self.assertNotEqual(apply_move(board, (0, 0), "B"), board)
        for position in [(-3, -3), (-3, 0), (0, -3), (3, 0), (0, 3), (-1, 0), (0, -1), (99, 99)]:
            with self.subTest(position=position):
                self.assertEqual(apply_move(board, position, "B"), board)

    def test_flips_do_not_start_new_captures(self):
        # (0, 1) turns black, and black (0, 1), white (1, 1), black (2, 1) is then a closed line.
        self.assertEqual(apply_move(grid(".WB/.W./.B."), (0, 0), "B"), grid("BBB/.W./.B."))
        # The same holds for a diagonal line through a flipped piece.
        self.assertEqual(apply_move(grid(".WB/W../B.."), (0, 0), "B"), grid("BBB/B../B.."))

    def test_open_and_closed_runs_that_meet_every_edge(self):
        # Every run reaches an edge. Only the left run and the up run are closed.
        board = grid("W.B.W/.WWW./BW.WW/.WWW./W.W.W")
        self.assertEqual(
            apply_move(board, (2, 2), "B"), grid("W.B.W/.WBW./BBBWW/.WWW./W.W.W"))

    def test_one_square_board(self):
        self.assertEqual(apply_move(grid("."), (0, 0), "B"), grid("."))

    def test_input_is_not_changed_and_result_is_new(self):
        for text, position in [(".WB", (0, 0)), (".W.", (0, 0)), (".WB", (5, 5))]:
            with self.subTest(text=text, position=position):
                board = grid(text)
                result = apply_move(board, position, "B")
                self.assertEqual(board, grid(text))
                result[0][0] = "changed"
                self.assertEqual(board, grid(text))

    def test_long_run(self):
        size = 5000
        board = [["."] + ["W"] * (size - 2) + ["B"]]
        self.assertEqual(apply_move(board, (0, 0), "B"), [["B"] * size])


class VariantTests(unittest.TestCase):
    def test_captured_squares_order(self):
        self.assertEqual(
            captured_squares(grid(ALL_EIGHT), (2, 2), "B"),
            [(1, 1), (1, 2), (1, 3), (2, 1), (2, 3), (3, 1), (3, 2), (3, 3)],
        )

    def test_captured_squares_illegal(self):
        for text, position in [("BWB", (0, 0)), (".WW", (0, 0)), (".WB", (0, -3))]:
            with self.subTest(text=text):
                self.assertEqual(captured_squares(grid(text), position, "B"), [])

    def test_legal_moves_opening(self):
        self.assertEqual(legal_moves(grid(OPENING), "B"), [(2, 3), (3, 2), (4, 5), (5, 4)])
        self.assertEqual(legal_moves(grid(OPENING), "W"), [(2, 4), (3, 5), (4, 2), (5, 3)])

    def test_legal_moves_none(self):
        self.assertEqual(legal_moves(grid("..."), "B"), [])
        self.assertEqual(legal_moves(grid("BWB"), "B"), [])

    def test_next_player(self):
        self.assertEqual(next_player(grid(OPENING), "W"), "B")
        self.assertEqual(next_player(grid(OPENING), "B"), "W")
        # Only Black can move on this board, so White passes.
        self.assertEqual(next_player(grid(".WB"), "B"), "B")
        self.assertEqual(next_player(grid(".WB"), "W"), "B")
        self.assertIsNone(next_player(grid("BBW"), "B"))
        self.assertIsNone(next_player(grid(".B."), "W"))


class ValidationTests(unittest.TestCase):
    def test_bad_boards(self):
        for board in ([], [[]], [["."], []], [[".", "."], ["."]], [["."], [".", "."]],
                      [["x"]], [["b"]], [[""]], [[0]], [[None]]):
            with self.subTest(board=board):
                with self.assertRaises(ValueError):
                    apply_move(board, (0, 0), "B")
                with self.assertRaises(ValueError):
                    captured_squares(board, (0, 0), "B")
                with self.assertRaises(ValueError):
                    legal_moves(board, "B")
                with self.assertRaises(ValueError):
                    next_player(board, "B")

    def test_bad_players(self):
        for player in (".", "", "BW", "b", None, 1):
            with self.subTest(player=player):
                with self.assertRaises(ValueError):
                    apply_move(grid(".WB"), (0, 0), player)
                with self.assertRaises(ValueError):
                    captured_squares(grid(".WB"), (0, 0), player)
                with self.assertRaises(ValueError):
                    legal_moves(grid(".WB"), player)
                with self.assertRaises(ValueError):
                    next_player(grid(".WB"), player)

    def test_bad_positions(self):
        for position in ((0,), (0, 0, 0), (0.0, 0), ("0", 0), (False, 0), (0, False), None, 0):
            with self.subTest(position=position):
                with self.assertRaises(ValueError):
                    apply_move(grid(".WB"), position, "B")
                with self.assertRaises(ValueError):
                    captured_squares(grid(".WB"), position, "B")


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(61)
        legal = 0
        for _ in range(4000):
            rows, cols = rng.randint(1, 7), rng.randint(1, 7)
            cells = rng.choice(["BW.", "BWWW.", "BBBW.", "BW", "BWWWWW."])
            board = [[rng.choice(cells) for _ in range(cols)] for _ in range(rows)]
            position = (rng.randint(-1, rows), rng.randint(-1, cols))
            if rng.random() < 0.7:
                position = (rng.randrange(rows), rng.randrange(cols))
                board[position[0]][position[1]] = "."
            player = rng.choice("BW")
            expected = brute_captures(board, position, player)
            legal += bool(expected)
            self.assertEqual(captured_squares(board, position, player), sorted(expected))
            self.assertEqual(
                apply_move(board, position, player), brute_apply(board, position, player)
            )
        self.assertGreater(legal, 500)  # The sample must hold many legal moves.

    def test_legal_moves_and_next_player_against_brute_force(self):
        rng = random.Random(161)
        for _ in range(400):
            rows, cols = rng.randint(1, 6), rng.randint(1, 6)
            board = [[rng.choice("BWW.") for _ in range(cols)] for _ in range(rows)]
            expected = {
                player: [
                    (r, c)
                    for r in range(rows)
                    for c in range(cols)
                    if brute_captures(board, (r, c), player)
                ]
                for player in "BW"
            }
            for player, other in ("BW", "WB"):
                self.assertEqual(legal_moves(board, player), expected[player])
                want = other if expected[other] else player if expected[player] else None
                self.assertEqual(next_player(board, player), want)


if __name__ == "__main__":
    unittest.main()
