"""Tests for u003. Run with: practicebank test u003 --target solution"""

import random
import unittest

from solution import RobotLocator, matching_robots, matching_robots_sparse

BOARD_1 = [list("OEEEX"), list("EOXXX"), list("EEEEE"), list("XEOEE"), list("XEXEX")]
BOARD_2 = [list("OXO"), list("EOX"), list("OXO")]


def walk(board, r, c, dr, dc, stops):
    """Count the steps from (r, c) onto the first stop or off the board."""
    steps = 0
    while True:
        r, c, steps = r + dr, c + dc, steps + 1
        if not (0 <= r < len(board) and 0 <= c < len(board[0])) or board[r][c] in stops:
            return steps


def distances(board, r, c, stops="X"):
    """Left, top, bottom, right by walking."""
    return [walk(board, r, c, dr, dc, stops) for dr, dc in ((0, -1), (-1, 0), (1, 0), (0, 1))]


def brute(board, query, stops="X"):
    return [
        [r, c]
        for r in range(len(board))
        for c in range(len(board[0]))
        if board[r][c] == "O" and distances(board, r, c, stops) == list(query)
    ]


def positions(board, value):
    return [(r, c) for r, row in enumerate(board) for c, cell in enumerate(row) if cell == value]


def random_board(rng):
    rows, cols = rng.randint(1, 7), rng.randint(1, 7)
    weights = [rng.randint(1, 5) for _ in range(3)]
    return [rng.choices("OEX", weights, k=cols) for _ in range(rows)]


class BaseTests(unittest.TestCase):
    def check(self, board, query, expected):
        """All three interfaces must agree on the base rule."""
        self.assertEqual(sorted(matching_robots(board, query)), expected)
        self.assertEqual(sorted(RobotLocator(board).find(query)), expected)
        sparse = matching_robots_sparse(
            len(board), len(board[0]), positions(board, "O"), positions(board, "X"), query
        )
        self.assertEqual(sorted(sparse), expected)

    def test_example_1(self):
        self.check(BOARD_1, [2, 2, 4, 1], [[1, 1]])

    def test_example_2_several_matches(self):
        self.check(BOARD_2, [1, 1, 1, 1], [[0, 2], [2, 2]])

    def test_example_3_corner_and_inner_robot(self):
        self.check(BOARD_1, [1, 1, 3, 4], [[0, 0]])
        self.check(BOARD_1, [2, 2, 1, 3], [[3, 2]])

    def test_example_4_robot_does_not_block(self):
        self.check([list("OOX")], [1, 1, 1, 2], [[0, 0]])
        self.check([list("OOX")], [2, 1, 1, 1], [[0, 1]])

    def test_example_5_one_cell(self):
        self.check([["O"]], [1, 1, 1, 1], [[0, 0]])
        self.check([["X"]], [1, 1, 1, 1], [])
        self.check([["E"]], [1, 1, 1, 1], [])

    def test_order_is_left_top_bottom_right(self):
        board = [list("EEEEEEE") for _ in range(6)]
        board[1][2] = "O"  # left 3, top 2, bottom 5, right 5
        self.check(board, [3, 2, 5, 5], [[1, 2]])
        self.check(board, [2, 3, 5, 5], [])
        board[1][5] = "X"  # right becomes 3
        self.check(board, [3, 2, 5, 3], [[1, 2]])
        self.check(board, [3, 2, 3, 5], [])

    def test_all_empty_and_all_blockers(self):
        self.check([list("EEE"), list("EEE")], [1, 1, 1, 1], [])
        self.check([list("XX"), list("XX")], [1, 1, 1, 1], [])

    def test_no_match(self):
        self.check(BOARD_1, [2, 2, 4, 2], [])
        self.check(BOARD_1, [100, 100, 100, 100], [])

    def test_zero_matches_nothing(self):
        self.check([["O"]], [0, 0, 0, 0], [])
        self.check(BOARD_1, [1, 1, 3, 0], [])

    def test_nearest_blocker_wins(self):
        self.check([list("XEXEOEXEX")], [2, 1, 1, 2], [[0, 4]])
        self.check([[cell] for cell in "XEXEEOEXEX"], [1, 3, 2, 1], [[5, 0]])

    def test_wide_board_does_not_mix_rows_and_columns(self):
        board = [list("EEEEEEEEE"), list("EEEEEEEOE")]  # left 8, top 2, bottom 1, right 2
        self.check(board, [8, 2, 1, 2], [[1, 7]])
        self.check(board, [2, 8, 2, 1], [])
        self.check([list(column) for column in zip(*board)], [2, 8, 2, 1], [[7, 1]])

    def test_board_full_of_robots(self):
        rows, cols = 120, 90
        board = [["O"] * cols for _ in range(rows)]
        self.check(board, [31, 21, 100, 60], [[20, 30]])
        self.check(board, [31, 21, 100, 59], [])

    def test_strings_as_rows(self):
        self.assertEqual(matching_robots(["OX"], (1, 1, 1, 1)), [[0, 0]])

    def test_board_is_not_changed(self):
        board = [row[:] for row in BOARD_1]
        matching_robots(board, [2, 2, 4, 1])
        self.assertEqual(board, BOARD_1)

    def test_long_line(self):
        n = 3000
        row = ["O"] + ["E"] * (n - 2) + ["O"]
        self.check([row], [n, 1, 1, 1], [[0, n - 1]])
        self.check([[cell] for cell in row], [1, 1, n, 1], [[0, 0]])


class VariantTests(unittest.TestCase):
    def test_blocker_not_counted(self):
        self.assertEqual(matching_robots(BOARD_1, [1, 1, 3, 0], count_blocker=False), [[1, 1]])
        self.assertEqual(matching_robots(BOARD_1, [2, 2, 4, 1], count_blocker=False), [])
        self.assertEqual(matching_robots([["O"]], [0, 0, 0, 0], count_blocker=False), [[0, 0]])

    def test_robots_block(self):
        board = [list("OOX")]
        found = matching_robots(board, [1, 1, 1, 1], robots_block=True)
        self.assertEqual(sorted(found), [[0, 0], [0, 1]])
        self.assertEqual(matching_robots(board, [1, 1, 1, 2], robots_block=True), [])
        column = [["O"], ["E"], ["O"]]
        self.assertEqual(matching_robots(column, [1, 1, 2, 1], robots_block=True), [[0, 0]])
        self.assertEqual(matching_robots(column, [1, 2, 1, 1], robots_block=True), [[2, 0]])

    def test_locator_keeps_a_snapshot(self):
        board = [list("OE")]
        locator = RobotLocator(board)
        board[0][1] = "X"
        self.assertEqual(locator.find([1, 1, 1, 2]), [[0, 0]])
        answer = locator.find([1, 1, 1, 2])
        answer[0][0] = 99
        answer.append([5, 5])
        self.assertEqual(locator.find([1, 1, 1, 2]), [[0, 0]])
        self.assertEqual(locator.find([1, 1, 1, 1]), [])

    def test_sparse_huge_board(self):
        n = 10**9
        robots = [(5, 7), (0, 0), (n - 1, n - 1)]
        blockers = [(5, n - 1), (5, 3), (2, 7), (9, 7), (5, 1)]
        self.assertEqual(
            matching_robots_sparse(n, n, robots, blockers, [4, 3, 4, n - 8]), [[5, 7]]
        )
        self.assertEqual(matching_robots_sparse(n, n, robots, blockers, [1, 1, n, n]), [[0, 0]])
        self.assertEqual(matching_robots_sparse(n, n, [], blockers, [1, 1, 1, 1]), [])


class ValidationTests(unittest.TestCase):
    def test_bad_boards(self):
        for board in ([], [[]], [["O", "E"], ["O"]], [["o"]], [["Z"]], [[""]]):
            with self.subTest(board=board):
                with self.assertRaises(ValueError):
                    matching_robots(board, [1, 1, 1, 1])
                with self.assertRaises(ValueError):
                    RobotLocator(board)

    def test_bad_queries(self):
        for query in ([], [1, 1, 1], [1] * 5, [1, 1, 1, -1], [1.0, 1, 1, 1], [True, 1, 1, 1]):
            with self.subTest(query=query):
                with self.assertRaises(ValueError):
                    matching_robots([["O"]], query)
                with self.assertRaises(ValueError):
                    matching_robots([["O"]], query, count_blocker=False)
                with self.assertRaises(ValueError):
                    RobotLocator([["O"]]).find(query)
                with self.assertRaises(ValueError):
                    matching_robots_sparse(1, 1, [(0, 0)], [], query)

    def test_bad_sparse_input(self):
        ok = [1, 1, 1, 1]
        cases = [
            (0, 3, [], []),
            (3, 0, [], []),
            (3, 3, [(-1, 0)], []),
            (3, 3, [], [(0, -1)]),
            (3, 3, [(3, 0)], []),
            (3, 3, [], [(0, 3)]),
            (3, 3, [(1, 1), (1, 1)], []),
            (3, 3, [], [(1, 1), (1, 1)]),
            (3, 3, [(1, 1)], [(1, 1)]),
        ]
        for rows, cols, robots, blockers in cases:
            with self.subTest(case=(rows, cols, robots, blockers)):
                with self.assertRaises(ValueError):
                    matching_robots_sparse(rows, cols, robots, blockers, ok)


class RandomTests(unittest.TestCase):
    def test_against_walking(self):
        rng = random.Random(3)
        for _ in range(600):
            board = random_board(rng)
            rows, cols = len(board), len(board[0])
            robots, blockers = positions(board, "O"), positions(board, "X")
            rng.shuffle(robots)
            rng.shuffle(blockers)
            locator = RobotLocator(board)
            # Use the true distances of some robots, so that most queries have an answer.
            queries = [[rng.randint(0, 4) for _ in range(4)]]
            queries += [distances(board, r, c) for r, c in robots[:3]]
            for query in queries:
                expected = brute(board, query)
                self.assertEqual(sorted(matching_robots(board, query)), expected)
                self.assertEqual(sorted(locator.find(query)), expected)
                sparse = matching_robots_sparse(rows, cols, robots, blockers, query)
                self.assertEqual(sorted(sparse), expected)
                lower = [value - 1 for value in query]
                if min(lower) >= 0:
                    found = matching_robots(board, lower, count_blocker=False)
                    self.assertEqual(sorted(found), expected)
            for r, c in robots[:3]:
                query = distances(board, r, c, "XO")
                found = matching_robots(board, query, robots_block=True)
                self.assertEqual(sorted(found), brute(board, query, "XO"))


if __name__ == "__main__":
    unittest.main()
