"""Tests for f062. Run: practicebank test f062 --target solution"""
import itertools
import random
import unittest
from functools import lru_cache

from solution import (
    is_reachable,
    is_reachable_constant_space,
    is_reachable_k,
    is_reachable_stream,
    legal_move_order,
)

FULL_LINE_VERSIONS = {
    "base": is_reachable,
    "constant space": is_reachable_constant_space,
    "stream": lambda board: is_reachable_stream(iter(board)),
    "k = n": lambda board: is_reachable_k(board, len(board)),
}

# (board, expected, reason). The first group restates the standard rules.
EXAMPLES = [
    (["   ", "   ", "   "], True, "empty board"),
    (["O  ", "   ", "   "], False, "O cannot start"),
    (["XOX", " X ", "   "], False, "X moved twice in a row"),
    (["XXX", "   ", "OOO"], False, "both players own a line"),
    (["XOX", "O O", "XOX"], True, "nobody has won"),
    (["XXX", "OO ", "   "], True, "X wins with the last move"),
    (["XXX", "OO ", "O  "], False, "O moved after X won"),
    (["OOO", "XX ", "X  "], True, "O wins with the last move"),
    (["OOO", "XX ", "XX "], False, "X moved after O won"),
    (["XXX", "XOO", "XOO"], True, "X owns a row and a column"),
    (["XOOX", "OXXO", "OXXO", "XO X"], False, "X owns both diagonals"),
    (["XOOX", "OXXO", "OXXO", "X   "], True, "one diagonal"),
    (["OXXO", "XOOX", "XOOX", "OXXO"], False, "full board, O owns both diagonals"),
    (["XXXXX", "XXXXX", "OOOO ", "OOOO ", "O    "], False, "X owns two rows"),
    (["XXXXX", "XOOO ", "XOOO ", "XOO  ", "X    "], True, "X owns a row and a column"),
    (["X"], True, "the first move wins"),
    (["O"], False, "O cannot start"),
    ([" "], True, "empty 1 by 1 board"),
]


def has_k(board, mark, k):
    """Check every window of length k in the four directions."""
    n = len(board)
    for r in range(n):
        for c in range(n):
            for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
                er, ec = r + dr * (k - 1), c + dc * (k - 1)
                if er < n and 0 <= ec < n and all(
                    board[r + dr * i][c + dc * i] == mark for i in range(k)
                ):
                    return True
    return False


def as_rows(flat, n):
    return ["".join(flat[i * n:(i + 1) * n]) for i in range(n)]


def play_all(n, k):
    """Every board that real play can reach, found by playing every game."""
    start = " " * (n * n)
    seen, frontier, mark = {start}, {start}, "X"
    while frontier:
        following = set()
        for flat in frontier:
            rows = as_rows(flat, n)
            if has_k(rows, "X", k) or has_k(rows, "O", k):
                continue  # play has stopped
            for i, cell in enumerate(flat):
                if cell == " ":
                    following.add(flat[:i] + mark + flat[i + 1:])
        seen |= following
        frontier, mark = following, "O" if mark == "X" else "X"
    return seen


def brute_backwards(board, k):
    """Take back marks one at a time in every order, down to the empty board."""
    n = len(board)

    @lru_cache(maxsize=None)
    def search(flat):
        x, o = flat.count("X"), flat.count("O")
        if x + o == 0:
            return True
        if x - o not in (0, 1):
            return False
        mover = "X" if x > o else "O"
        for i, cell in enumerate(flat):
            if cell == mover:
                before = flat[:i] + " " + flat[i + 1:]
                rows = as_rows(before, n)
                if has_k(rows, "X", k) or has_k(rows, "O", k):
                    continue
                if search(before):
                    return True
        return False

    return search("".join("".join(row) for row in board))


def random_board(rng, n):
    """A board with plausible counts, often with one or two planted lines."""
    lines = [[(i, c) for c in range(n)] for i in range(n)]
    lines += [[(r, i) for r in range(n)] for i in range(n)]
    lines += [[(i, i) for i in range(n)], [(i, n - 1 - i) for i in range(n)]]
    owner = rng.choice("XO")
    planted = set()
    for line in rng.sample(lines, rng.choice([0, 1, 2, 2, 3])):
        planted |= set(line)
    grid = [[" "] * n for _ in range(n)]
    for r, c in planted:
        grid[r][c] = owner
    free = [(r, c) for r in range(n) for c in range(n) if (r, c) not in planted]
    rng.shuffle(free)
    if owner == "X":
        need = {"X": 0, "O": max(0, len(planted) - 1)}
    else:
        need = {"X": len(planted), "O": 0}
    extra = rng.randint(0, n)
    need["X"] += extra
    need["O"] += extra + rng.choice([0, 0, 0, 0, -1, 1])
    for mark in "XO":
        for _ in range(max(0, need[mark])):
            if free:
                r, c = free.pop()
                grid[r][c] = mark
    return ["".join(row) for row in grid]


class ReachableBoardTest(unittest.TestCase):
    def check_order(self, board, k, order):
        """Replay the moves under the rules and compare the final board."""
        n = len(board)
        grid = [[" "] * n for _ in range(n)]
        for i, (r, c) in enumerate(order):
            self.assertFalse(has_k(grid, "X", k) or has_k(grid, "O", k))
            self.assertTrue(0 <= r < n and 0 <= c < n)
            self.assertEqual(grid[r][c], " ")
            grid[r][c] = "XO"[i % 2]
        self.assertEqual(["".join(row) for row in grid], ["".join(row) for row in board])

    def test_examples(self):
        for board, expected, reason in EXAMPLES:
            for name, check in FULL_LINE_VERSIONS.items():
                with self.subTest(version=name, board=board, reason=reason):
                    self.assertIs(check(board), expected)

    def test_every_small_board(self):
        for n in (1, 2, 3):
            truth = play_all(n, n)
            if n == 3:
                self.assertEqual(len(truth), 5478)
            for cells in itertools.product("XO ", repeat=n * n):
                flat = "".join(cells)
                rows = as_rows(flat, n)
                for name, check in FULL_LINE_VERSIONS.items():
                    if check(rows) != (flat in truth):
                        self.fail(f"{name} is wrong on {rows}")

    def test_every_small_board_with_smaller_k(self):
        for n, k in ((2, 1), (3, 1), (3, 2)):
            truth = play_all(n, k)
            for cells in itertools.product("XO ", repeat=n * n):
                flat = "".join(cells)
                if is_reachable_k(as_rows(flat, n), k) != (flat in truth):
                    self.fail(f"k={k} is wrong on {as_rows(flat, n)}")

    def test_random_4x4_against_brute_force(self):
        rng = random.Random(62)
        answers = {True: 0, False: 0}
        for _ in range(400):
            board = random_board(rng, 4)
            expected = brute_backwards(board, 4)
            answers[expected] += 1
            for name, check in FULL_LINE_VERSIONS.items():
                self.assertIs(check(board), expected, (name, board))
            for k in (2, 3):
                self.assertIs(is_reachable_k(board, k), brute_backwards(board, k), (k, board))
        self.assertGreater(min(answers.values()), 50)

    def test_random_larger_boards_agree(self):
        rng = random.Random(794)
        for n in (5, 6, 7):
            for _ in range(300):
                board = random_board(rng, n)
                results = {name: check(board) for name, check in FULL_LINE_VERSIONS.items()}
                self.assertEqual(len(set(results.values())), 1, (board, results))

    def test_k_in_a_row(self):
        five = ["XXXXX", "OO OO", "     ", "     ", "     "]
        self.assertTrue(is_reachable_k(five, 3))  # the middle mark came last
        self.assertFalse(is_reachable_k(five, 2))
        six = ["XXXXXX", "OO OO ", "O     ", "      ", "      ", "      "]
        self.assertFalse(is_reachable_k(six, 3))  # a run of 2k is too long
        self.assertTrue(is_reachable_k(six, 4))
        short_diagonal = ["OX  ", "O X ", "   X", "    "]
        self.assertTrue(is_reachable_k(short_diagonal, 3))
        self.assertFalse(is_reachable_k(["OX  ", "O X ", "O  X", "    "], 3))

    def test_move_order(self):
        for board, expected, reason in EXAMPLES:
            with self.subTest(board=board, reason=reason):
                order = legal_move_order(board)
                if expected:
                    self.check_order(board, len(board), order)
                else:
                    self.assertIsNone(order)
        rng = random.Random(5)
        for _ in range(300):
            board = random_board(rng, 5)
            for k in (3, 4, 5):
                order = legal_move_order(board, k)
                self.assertEqual(order is not None, is_reachable_k(board, k))
                if order is not None:
                    self.check_order(board, k, order)
        self.assertEqual(legal_move_order(["   "] * 3), [])

    def test_rows_can_be_lists_and_input_is_unchanged(self):
        board = [["X", "O", "X"], ["O", " ", "O"], ["X", "O", "X"]]
        copy = [row[:] for row in board]
        for check in FULL_LINE_VERSIONS.values():
            self.assertTrue(check(board))
        self.assertIsNotNone(legal_move_order(board))
        self.assertEqual(board, copy)

    def test_four_lines_through_the_center(self):
        # X owns the middle row, the middle column and both diagonals of a 7 by 7
        # board. That is 25 marks, and O holds the other 24 cells.
        n = 7
        board = ["".join("X" if 3 in (r, c) or r == c or r + c == 6 else "O"
                         for c in range(n)) for r in range(n)]
        self.assertEqual(sum(row.count("X") for row in board), 25)
        for name, check in FULL_LINE_VERSIONS.items():
            with self.subTest(version=name):
                self.assertTrue(check(board))
        order = legal_move_order(board)
        self.assertEqual(order[-1], (3, 3))
        self.check_order(board, n, order)

    def test_lines_that_meet_only_in_pairs(self):
        # The top row and the left column meet in a corner. The other diagonal
        # crosses each of them in a different corner, so no cell is on all three.
        n = 6
        x_cells = {(0, i) for i in range(n)} | {(i, 0) for i in range(n)}
        x_cells |= {(i, n - 1 - i) for i in range(n)}
        free = [(r, c) for r in range(1, n) for c in range(1, n) if (r, c) not in x_cells]
        o_cells = set(free[:len(x_cells) - 1])
        board = ["".join("X" if (r, c) in x_cells else "O" if (r, c) in o_cells else " "
                         for c in range(n)) for r in range(n)]
        self.assertEqual(len(o_cells), len(x_cells) - 1)
        for name, check in FULL_LINE_VERSIONS.items():
            with self.subTest(version=name):
                self.assertFalse(check(board))

    def test_bad_boards(self):
        bad = [
            [],
            [""],
            ["XO"],
            ["X  ", "   "],
            ["   ", "  ", "   "],
            ["   ", "   ", "   ", "   "],
            ["x  ", "   ", "   "],
            ["   ", "   ", "  ."],
            [["X", None], [" ", " "]],
        ]
        for board in bad:
            for name, check in FULL_LINE_VERSIONS.items():
                with self.subTest(version=name, board=board):
                    with self.assertRaises(ValueError):
                        check(board)
            with self.assertRaises(ValueError):
                legal_move_order(board)

    def test_bad_k(self):
        for k in (0, -1, 4, True, 2.0, "3", None):
            with self.subTest(k=k):
                with self.assertRaises(ValueError):
                    is_reachable_k(["   "] * 3, k)

    def test_stream_stops_on_an_endless_input(self):
        with self.assertRaises(ValueError):
            is_reachable_stream(itertools.repeat("   "))

    def test_large_board(self):
        n = 200
        # X owns the top row and the left column. O sits inside and owns no line.
        grid = [["X" if r == 0 or c == 0 else " " for c in range(n)] for r in range(n)]
        placed = 0
        for r in range(1, n):
            for c in range(1, n - 1):
                if placed < 2 * n - 2:
                    grid[r][c] = "O"
                    placed += 1
        board = ["".join(row) for row in grid]
        for name, check in FULL_LINE_VERSIONS.items():
            with self.subTest(version=name):
                self.assertTrue(check(board))


if __name__ == "__main__":
    unittest.main()
