"""Tests for q004. They import only from the module solution."""

import json
import random
import unittest

from solution import (
    crush_once,
    crush_until_stable,
    crush_until_stable_in_place,
    find_matches,
    match_report,
    match_summary,
    stabilize_text,
)


def source_grid():
    return [[1, 2, 3, 4], [7, 7, 7, 7], [5, 2, 7, 1], [6, 2, 7, 3]]


def positional_board():
    return [[1, 2, 2, 2], [1, 3, 4, 5], [1, 3, 3, 3], [6, 7, 8, 9]]


SOURCE_ONCE = [[0, 0, 0, 0], [1, 2, 0, 4], [5, 2, 0, 1], [6, 2, 3, 3]]
SOURCE_STABLE = [[0, 0, 0, 0], [1, 0, 0, 4], [5, 0, 0, 1], [6, 0, 3, 3]]


def copy_board(board):
    return [list(row) for row in board]


# ---------------------------------------------------------------- brute force


def brute_find(board):
    """Try every start, direction and end, and keep the maximal stretches."""
    rows = len(board)
    cols = len(board[0]) if board else 0
    groups = {"V": [], "H": []}
    for r in range(rows):
        for c in range(cols):
            for name, dr, dc in (("V", 1, 0), ("H", 0, 1)):
                def at(i):
                    rr, cc = r + i * dr, c + i * dc
                    if 0 <= rr < rows and 0 <= cc < cols:
                        return board[rr][cc]
                    return None

                for length in range(3, max(rows, cols) + 1):
                    cells = [at(i) for i in range(length)]
                    if (
                        cells[0] != 0
                        and all(v == cells[0] for v in cells)
                        and at(-1) != cells[0]
                        and at(length) != cells[0]
                    ):
                        groups[name].append((r, c, name, length))
    return groups["V"] + groups["H"]


def brute_summary(board):
    found = brute_find(board)
    across = sorted((r, c, n) for r, c, d, n in found if d == "H")
    down = sorted((c, r, n) for r, c, d, n in found if d == "V")
    return [(board[r][c], n) for r, c, n in across] + [
        (board[r][c], n) for c, r, n in down
    ]


def brute_once(board):
    """Clear the matched cells, then swap single cells until nothing falls."""
    result = copy_board(board)
    for r, c, direction, length in brute_find(board):
        for i in range(length):
            if direction == "V":
                result[r + i][c] = 0
            else:
                result[r][c + i] = 0
    moved = True
    while moved:
        moved = False
        for r in range(len(result) - 1):
            for c in range(len(result[0])):
                if result[r][c] != 0 and result[r + 1][c] == 0:
                    result[r][c], result[r + 1][c] = 0, result[r][c]
                    moved = True
    return result


def brute_stable(board):
    current = copy_board(board)
    while brute_find(current):
        current = brute_once(current)
    return current


# ---------------------------------------------------------------------- tests


class ExampleTests(unittest.TestCase):
    def test_source_summary(self):
        self.assertEqual(match_summary(source_grid()), [(7, 4), (7, 3)])

    def test_source_one_round(self):
        self.assertEqual(crush_once(source_grid()), SOURCE_ONCE)

    def test_source_positions(self):
        self.assertEqual(
            find_matches(positional_board()),
            [(0, 0, "V", 3), (0, 1, "H", 3), (2, 1, "H", 3)],
        )

    def test_source_positional_one_round(self):
        expected = [[0, 0, 0, 0], [0, 0, 0, 0], [0, 3, 4, 5], [6, 7, 8, 9]]
        self.assertEqual(crush_once(positional_board()), expected)

    def test_touching_stretches_in_one_row(self):
        board = [[5, 5, 5, 6, 6, 6]]
        self.assertEqual(match_summary(board), [(5, 3), (6, 3)])
        self.assertEqual(crush_once(board), [[0] * 6])

    def test_two_by_two_block_is_not_a_match(self):
        self.assertEqual(match_summary([[1, 1], [1, 1]]), [])

    def test_until_stable_continues_the_source_example(self):
        self.assertEqual(crush_until_stable(source_grid()), SOURCE_STABLE)


class MatchTests(unittest.TestCase):
    def test_length_two_is_not_a_match(self):
        self.assertEqual(match_summary([[4, 4, 5, 5]]), [])
        self.assertEqual(match_summary([[4], [4], [5], [5]]), [])

    def test_same_value_twice_in_one_line(self):
        row = [2, 2, 2, 9, 2, 2, 2, 2]
        self.assertEqual(match_summary([row]), [(2, 3), (2, 4)])
        self.assertEqual(find_matches([row]), [(0, 0, "H", 3), (0, 4, "H", 4)])
        self.assertEqual(match_summary([[v] for v in row]), [(2, 3), (2, 4)])

    def test_zero_never_matches_and_splits_a_line(self):
        self.assertEqual(match_summary([[0, 0, 0, 0]]), [])
        self.assertEqual(find_matches([[0], [0], [0]]), [])
        self.assertEqual(match_summary([[3, 3, 0, 3, 3]]), [])

    def test_diagonal_is_not_a_match(self):
        self.assertEqual(match_summary([[8, 1, 2], [3, 8, 4], [5, 6, 8]]), [])

    def test_summary_orders_columns_left_to_right(self):
        # The match in column 1 starts higher, but column 0 is listed first.
        board = [[1, 6], [5, 6], [5, 6], [5, 2]]
        self.assertEqual(match_summary(board), [(5, 3), (6, 3)])

    def test_positions_order_vertical_starts_by_row(self):
        board = [[1, 6], [5, 6], [5, 6], [5, 2]]
        self.assertEqual(find_matches(board), [(0, 1, "V", 3), (1, 0, "V", 3)])

    def test_full_board_of_one_value(self):
        board = [[1] * 3 for _ in range(3)]
        self.assertEqual(match_summary(board), [(1, 3)] * 6)
        self.assertEqual(crush_once(board), [[0] * 3 for _ in range(3)])


class RoundTests(unittest.TestCase):
    def test_cross_clears_both_arms(self):
        board = [[1, 7, 2], [7, 7, 7], [3, 7, 4]]
        self.assertEqual(match_summary(board), [(7, 3), (7, 3)])
        self.assertEqual(crush_once(board), [[0, 0, 0], [1, 0, 2], [3, 0, 4]])

    def test_new_match_where_no_value_changed(self):
        # Three new 7s replace the three cleared 7s in the bottom row.
        board = [[2, 7, 3], [4, 1, 5], [5, 1, 4], [7, 1, 7], [7, 7, 7]]
        once = [[0, 0, 0], [2, 0, 3], [4, 0, 5], [5, 0, 4], [7, 7, 7]]
        stable = [[0, 0, 0], [0, 0, 0], [2, 0, 3], [4, 0, 5], [5, 0, 4]]
        self.assertEqual(crush_once(board), once)
        self.assertEqual(crush_until_stable(board), stable)
        crush_until_stable_in_place(board)
        self.assertEqual(board, stable)

    def test_shape_with_a_shared_corner_and_a_loose_pair(self):
        board = [[8, 8, 8], [8, 2, 2], [8, 3, 8]]
        self.assertEqual(find_matches(board), [(0, 0, "V", 3), (0, 0, "H", 3)])
        self.assertEqual(crush_once(board), [[0, 0, 0], [0, 2, 2], [0, 3, 8]])

    def test_order_is_kept_across_a_gap(self):
        board = [[1, 5, 6], [2, 6, 5], [9, 9, 9], [3, 5, 6]]
        self.assertEqual(
            crush_once(board), [[0, 0, 0], [1, 5, 6], [2, 6, 5], [3, 5, 6]]
        )

    def test_one_round_leaves_a_new_match(self):
        self.assertEqual(match_summary(crush_once(source_grid())), [(2, 3)])

    def test_one_round_drops_values_without_a_match(self):
        self.assertEqual(crush_once([[4], [0], [5], [0]]), [[0], [0], [4], [5]])

    def test_stable_keeps_a_board_without_a_match(self):
        # The fall would line up three 1s, but the given board has no match.
        board = [[1], [0], [1], [1]]
        self.assertEqual(crush_until_stable(board), board)
        crush_until_stable_in_place(board)
        self.assertEqual(board, [[1], [0], [1], [1]])

    def test_three_rounds(self):
        # Clearing the 3s joins the 2s, and clearing the 2s joins the 1s.
        board = [[v] for v in [1, 2, 2, 3, 3, 3, 2, 1, 1]]
        self.assertEqual(crush_until_stable(board), [[0]] * 9)

    def test_tall_board_with_many_rounds(self):
        half = list(range(1, 201))
        column = half + [v for v in reversed(half) for _ in range(2)]
        board = [[v] for v in column]
        self.assertEqual(crush_until_stable(board), [[0]] * 600)
        crush_until_stable_in_place(board)
        self.assertEqual(board, [[0]] * 600)

    def test_input_is_not_changed(self):
        for function in (match_summary, find_matches, crush_once, crush_until_stable):
            board = source_grid()
            function(board)
            self.assertEqual(board, source_grid())

    def test_stable_result_is_a_new_board(self):
        board = [[1, 2], [3, 4]]
        result = crush_until_stable(board)
        result[0][0] = 99
        self.assertEqual(board, [[1, 2], [3, 4]])

    def test_in_place_changes_the_board_and_returns_none(self):
        board = source_grid()
        rows = list(board)
        self.assertIsNone(crush_until_stable_in_place(board))
        self.assertEqual(board, SOURCE_STABLE)
        self.assertTrue(all(a is b for a, b in zip(board, rows)))


class InputTests(unittest.TestCase):
    def test_empty_boards(self):
        for board in ([], [[]], [[], []]):
            self.assertEqual(match_summary(board), [])
            self.assertEqual(find_matches(board), [])
            self.assertEqual(crush_once(board), board)
            self.assertEqual(crush_until_stable(board), board)
            self.assertIsNone(crush_until_stable_in_place(copy_board(board)))

    def test_bad_boards_raise(self):
        bad = ([[1, 2], [3]], [[1], []], [[1, -1]], [[-2, -2, -2]], [[1.0]],
               [["1"]], [[True]], [[None]], [1, 2], None)
        functions = (match_summary, find_matches, crush_once, crush_until_stable,
                     crush_until_stable_in_place)
        for board in bad:
            for function in functions:
                with self.subTest(board=board, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(board)

    def test_in_place_keeps_a_bad_board(self):
        board = [[1, 1, 1], [2, 3, -4]]
        with self.assertRaises(ValueError):
            crush_until_stable_in_place(board)
        self.assertEqual(board, [[1, 1, 1], [2, 3, -4]])


class TextTests(unittest.TestCase):
    def test_json_example(self):
        answer = json.loads(match_report(json.dumps({"grid": source_grid()})))
        self.assertEqual(answer, {"matches": [[7, 4], [7, 3]], "grid": SOURCE_ONCE})

    def test_bad_json_raises(self):
        for text in ("", "{", "[]", "{}", '{"grid": 3}', '{"grid": [[1], [1, 2]]}',
                     '{"grid": [[-1]]}', "[" * 200_000, '{"grid": [[NaN]]}',
                     '{"grid": [[\u0663]]}'):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    match_report(text)

    def test_plain_text(self):
        text = "4 4\n1 2 3 4\n7 7 7 7\n5 2 7 1\n6 2 7 3\n"
        self.assertEqual(stabilize_text(text), "0 0 0 0\n1 0 0 4\n5 0 0 1\n6 0 3 3")

    def test_bad_plain_text_raises(self):
        for text in ("", "2\n1\n1", "2 2\n1 2", "1 2\n1 2\n3 4", "1 2\n1 2 3",
                     "0 0", "1 1\n-1", "1 1\n1_0", "1 1\n\u0663", "1 1\nx"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    stabilize_text(text)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(4)
        several_rounds = 0
        for _ in range(1500):
            rows, cols = rng.randint(1, 7), rng.randint(1, 7)
            low, high = rng.randint(0, 1), rng.randint(2, 4)
            board = [[rng.randint(low, high) for _ in range(cols)] for _ in range(rows)]
            once, stable = brute_once(board), brute_stable(board)
            several_rounds += once != stable and bool(brute_find(board))
            self.assertEqual(match_summary(board), brute_summary(board), board)
            self.assertEqual(find_matches(board), brute_find(board), board)
            self.assertEqual(crush_once(board), once, board)
            self.assertEqual(crush_until_stable(board), stable, board)
            crush_until_stable_in_place(board)
            self.assertEqual(board, stable)
        self.assertGreater(several_rounds, 100)  # the sample covers cascades


if __name__ == "__main__":
    unittest.main()
