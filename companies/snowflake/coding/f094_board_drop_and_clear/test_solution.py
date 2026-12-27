import random
import unittest

from solution import GridGame


def rows(*lines):
    """Turn "RY0" style lines into a board."""
    return [list(line) for line in lines]


SOURCE_BEFORE = ("RY0", "BYY", "BR0")


# Slow and simple model of the rules, used as the brute force.
def model_drop(board, color, col):
    for r in range(len(board) - 1, -1, -1):
        if board[r][col] == "0":
            board[r][col] = color
            return True
    return False


def model_remove(board):
    height, width = len(board), len(board[0])
    label = {(r, c): r * width + c for r in range(height) for c in range(width)}
    changed = True
    while changed:
        changed = False
        for r, c in label:
            for other in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if other in label and board[other[0]][other[1]] == board[r][c]:
                    if label[other] < label[(r, c)]:
                        label[(r, c)] = label[other]
                        changed = True
    sizes = {}
    for value in label.values():
        sizes[value] = sizes.get(value, 0) + 1
    removed = 0
    for (r, c), value in label.items():
        if board[r][c] != "0" and sizes[value] >= 2:
            board[r][c] = "0"
            removed += 1
    return removed


def model_fall(board):
    for c in range(len(board[0])):
        pieces = [row[c] for row in board if row[c] != "0"]
        column = ["0"] * (len(board) - len(pieces)) + pieces
        for r, cell in enumerate(column):
            board[r][c] = cell


class DropTests(unittest.TestCase):
    def test_source_example(self):
        game = GridGame(3, 3)
        self.assertEqual(game.drop("Y", 1), rows("000", "000", "0Y0"))
        self.assertEqual(game.drop("Y", 1), rows("000", "0Y0", "0Y0"))
        self.assertEqual(game.drop("Y", 1), rows("0Y0", "0Y0", "0Y0"))
        with self.assertRaises(ValueError):
            game.drop("Y", 1)
        self.assertEqual(game.grid(), rows("0Y0", "0Y0", "0Y0"))

    def test_first_and_last_column(self):
        game = GridGame(2, 3)
        game.drop("R", 0)
        self.assertEqual(game.drop("B", 2), rows("000", "R0B"))

    def test_bad_column(self):
        game = GridGame(2, 3)
        for col in (-1, -3, 3, 1.0, True, "1", None):
            with self.subTest(col=col), self.assertRaises(ValueError):
                game.drop("R", col)
        self.assertEqual(game.grid(), rows("000", "000"))

    def test_bad_color(self):
        game = GridGame(2, 2)
        for color in ("0", "", "RR", "1", ".", " ", None, 7):
            with self.subTest(color=color), self.assertRaises(ValueError):
                game.drop(color, 0)
        self.assertEqual(game.grid(), rows("00", "00"))

    def test_bad_size(self):
        for size in ((0, 1), (1, 0), (-1, 2), (2, -1), (1.5, 2), (True, 2)):
            with self.subTest(size=size), self.assertRaises(ValueError):
                GridGame(*size)

    def test_returned_grid_is_a_copy(self):
        game = GridGame(2, 2)
        calls = (lambda: game.drop("R", 0), game.grid, game.remove_duplicate,
                 game.apply_gravity, game.remove_duplicate_and_fall,
                 game.remove_until_stable)
        for call in calls:
            board = call()
            board[1][0] = "Z"
            board[0][1] = "Z"
            self.assertEqual(game.grid(), rows("00", "R0"))


class FromRowsTests(unittest.TestCase):
    def test_copies_input(self):
        board = rows("R0", "0B")
        game = GridGame.from_rows(board)
        board[0][0] = "0"
        self.assertEqual(game.grid(), rows("R0", "0B"))

    def test_bad_boards(self):
        bad = ([], [[]], [["R"], ["R", "B"]], [["R", "B"], ["R"]],
               [["RR"]], [[""]], [[0]], [["1"]])
        for board in bad:
            with self.subTest(board=board), self.assertRaises(ValueError):
                GridGame.from_rows(board)

    def test_drop_takes_the_lowest_empty_row_under_a_floating_piece(self):
        game = GridGame.from_rows(rows("0", "R", "0"))
        self.assertEqual(game.drop("B", 0), rows("0", "R", "B"))
        # The next empty row is the top one, because row 1 is taken.
        self.assertEqual(game.drop("Y", 0), rows("Y", "R", "B"))
        with self.assertRaises(ValueError):
            game.drop("Y", 0)


class RemoveTests(unittest.TestCase):
    def test_source_example(self):
        game = GridGame.from_rows(rows(*SOURCE_BEFORE))
        self.assertEqual(game.remove_duplicate(), rows("R00", "000", "0R0"))

    def test_diagonal_does_not_connect(self):
        game = GridGame.from_rows(rows("RB", "BR"))
        self.assertEqual(game.remove_duplicate(), rows("RB", "BR"))

    def test_group_of_two_in_each_direction(self):
        for board in (("RR",), ("R", "R")):
            with self.subTest(board=board):
                after = GridGame.from_rows(rows(*board)).remove_duplicate()
                self.assertEqual({cell for row in after for cell in row}, {"0"})

    def test_case_matters(self):
        self.assertEqual(GridGame.from_rows(rows("Rr")).remove_duplicate(), rows("Rr"))

    def test_edges_do_not_wrap(self):
        game = GridGame.from_rows(rows("R0R", "000", "R0R"))
        self.assertEqual(game.remove_duplicate(), rows("R0R", "000", "R0R"))

    def test_no_piece_moves(self):
        game = GridGame.from_rows(rows("R", "B", "B"))
        self.assertEqual(game.remove_duplicate(), rows("R", "0", "0"))

    def test_drop_after_removal_uses_the_new_empty_row(self):
        game = GridGame(3, 1)
        game.drop("R", 0)
        game.drop("R", 0)
        game.remove_duplicate()
        self.assertEqual(game.drop("B", 0), rows("0", "0", "B"))

    def test_full_column_opens_again(self):
        game = GridGame.from_rows(rows("B", "R", "R"))
        game.remove_duplicate()
        self.assertEqual(game.drop("Y", 0), rows("B", "0", "Y"))

    def test_large_single_group_does_not_recurse(self):
        game = GridGame.from_rows([["R"] * 60 for _ in range(60)])
        self.assertEqual(game.remove_duplicate(), [["0"] * 60 for _ in range(60)])


class FallTests(unittest.TestCase):
    def test_our_example(self):
        game = GridGame.from_rows(rows("R00", "000", "0R0"))
        self.assertEqual(game.apply_gravity(), rows("000", "000", "RR0"))

    def test_order_in_a_column_is_kept(self):
        game = GridGame.from_rows(rows("R", "0", "B", "0"))
        self.assertEqual(game.apply_gravity(), rows("0", "0", "R", "B"))

    def test_drop_after_fall(self):
        game = GridGame.from_rows(rows("R", "0", "0"))
        game.apply_gravity()
        self.assertEqual(game.drop("B", 0), rows("0", "B", "R"))

    def test_full_column_stays_full(self):
        game = GridGame.from_rows(rows("R", "B"))
        game.apply_gravity()
        with self.assertRaises(ValueError):
            game.drop("Y", 0)

    def test_combined_step_runs_once(self):
        game = GridGame.from_rows(rows(*SOURCE_BEFORE))
        self.assertEqual(game.remove_duplicate_and_fall(), rows("000", "000", "RR0"))

    def test_until_stable(self):
        game = GridGame.from_rows(rows(*SOURCE_BEFORE))
        self.assertEqual(game.remove_until_stable(), rows("000", "000", "000"))
        self.assertEqual(game.drop("Y", 0), rows("000", "000", "Y00"))

    def test_until_stable_lets_floating_pieces_fall(self):
        game = GridGame.from_rows(rows("R", "0", "R"))
        self.assertEqual(game.remove_until_stable(), rows("0", "0", "0"))
        game = GridGame.from_rows(rows("R", "0"))
        self.assertEqual(game.remove_until_stable(), rows("0", "R"))


class AdversarialTests(unittest.TestCase):
    def test_a_string_is_not_a_board_or_a_row(self):
        for board in ("RY", ["RY", "00"], [["R"], 5], [5], 7, None):
            with self.subTest(board=board), self.assertRaises(ValueError):
                GridGame.from_rows(board)

    def test_size_two_group_next_to_another_color_group(self):
        game = GridGame.from_rows(rows("RRBB"))
        self.assertEqual(game.remove_duplicate(), rows("0000"))

    def test_non_ascii_letter_is_a_color(self):
        self.assertEqual(GridGame(1, 1).drop("\u00e9", 0), [["\u00e9"]])


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(94)
        for trial in range(400):
            height, width = rng.randint(1, 5), rng.randint(1, 5)
            start = [[rng.choice("000RYB") for _ in range(width)] for _ in range(height)]
            game = GridGame.from_rows(start)
            board = [row[:] for row in start]
            for step in range(30):
                op = rng.choice(["drop"] * 6 + ["remove", "fall", "both", "stable"])
                with self.subTest(trial=trial, step=step, op=op):
                    if op == "drop":
                        color, col = rng.choice("RYB"), rng.randrange(width)
                        if model_drop(board, color, col):
                            self.assertEqual(game.drop(color, col), board)
                        else:
                            with self.assertRaises(ValueError):
                                game.drop(color, col)
                    elif op == "remove":
                        model_remove(board)
                        self.assertEqual(game.remove_duplicate(), board)
                    elif op == "fall":
                        model_fall(board)
                        self.assertEqual(game.apply_gravity(), board)
                    elif op == "both":
                        model_remove(board)
                        model_fall(board)
                        self.assertEqual(game.remove_duplicate_and_fall(), board)
                    else:
                        while True:
                            before = [row[:] for row in board]
                            model_remove(board)
                            model_fall(board)
                            if board == before:
                                break
                        self.assertEqual(game.remove_until_stable(), board)
                    self.assertEqual(game.grid(), board)


if __name__ == "__main__":
    unittest.main()
