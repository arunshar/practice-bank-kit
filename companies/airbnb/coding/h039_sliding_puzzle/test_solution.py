"""Tests for the sliding puzzle. They import only from solution."""

import random
import unittest
from itertools import permutations

from solution import (
    all_min_moves,
    is_solvable,
    min_moves,
    min_moves_any_size,
    parse_board,
    shortest_tile_moves,
)


def to_rows(cells, cols):
    return [list(cells[i:i + cols]) for i in range(0, len(cells), cols)]


def swaps(cells, rows, cols):
    """Every arrangement one move away, found by scanning all pairs of cells."""
    result = []
    for a in range(rows * cols):
        for b in range(a + 1, rows * cols):
            touching = abs(a // cols - b // cols) + abs(a % cols - b % cols) == 1
            if touching and 0 in (cells[a], cells[b]):
                changed = list(cells)
                changed[a], changed[b] = changed[b], changed[a]
                result.append(tuple(changed))
    return result


def reference_distances(rows, cols):
    """Grow whole layers outward from the solved board."""
    goal = tuple(range(1, rows * cols)) + (0,)
    distances = {goal: 0}
    layer, depth = {goal}, 0
    while layer:
        depth += 1
        layer = {n for state in layer for n in swaps(state, rows, cols)} - distances.keys()
        distances.update((state, depth) for state in layer)
    return distances


def brute_force(cells, limit):
    """Try every sequence of at most `limit` moves on a 2 by 3 board."""
    if cells == (1, 2, 3, 4, 5, 0):
        return 0
    if limit == 0:
        return None
    found = [brute_force(n, limit - 1) for n in swaps(cells, 2, 3)]
    found = [value for value in found if value is not None]
    return 1 + min(found) if found else None


BAD_2_BY_3 = [
    None,
    [1, 2, 3, 4, 5, 0],
    ["123", "450"],
    [],
    [[]],
    [[1, 2, 3]],
    [[1, 2], [3, 4], [5, 0]],
    [[1, 2, 3], [4, 5]],
    [[1, 2, 3, 4], [5, 0]],
    [[1, 2, 3], [4, 5, 5]],
    [[1, 2, 3], [4, 5, 6]],
    [[1, 2, 3], [4, 5, -1]],
    [[0, 2, 3], [4, 5, 0]],
    [[True, 2, 3], [4, 5, 0]],
    [[1.0, 2, 3], [4, 5, 0]],
    [["1", 2, 3], [4, 5, 0]],
]


class MinMovesTest(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(min_moves([[1, 2, 3], [4, 0, 5]]), 1)
        self.assertEqual(min_moves([[1, 2, 3], [5, 4, 0]]), -1)

    def test_own_examples(self):
        self.assertEqual(min_moves([[1, 2, 3], [4, 5, 0]]), 0)
        self.assertEqual(min_moves([[1, 2, 0], [4, 5, 3]]), 1)
        self.assertEqual(min_moves([[4, 1, 2], [5, 0, 3]]), 5)
        self.assertEqual(min_moves([[4, 5, 0], [1, 2, 3]]), 21)

    def test_moves_do_not_wrap_around_row_ends(self):
        # The 4 ends row one and the empty cell starts row two. They do not touch.
        # Sliding across that gap would wrongly give 2.
        self.assertEqual(min_moves([[1, 2, 4], [0, 5, 3]]), 10)

    def test_every_board(self):
        expected = reference_distances(2, 3)
        for cells in permutations(range(6)):
            self.assertEqual(min_moves(to_rows(cells, 3)), expected.get(cells, -1), cells)

    def test_random_short_walks_against_brute_force(self):
        rng = random.Random(39)
        for _ in range(40):
            cells = (1, 2, 3, 4, 5, 0)
            steps = rng.randint(0, 7)
            for _ in range(steps):
                cells = rng.choice(swaps(cells, 2, 3))
            self.assertEqual(min_moves(to_rows(cells, 3)), brute_force(cells, steps))

    def test_input_is_unchanged_and_tuples_work(self):
        board = [[4, 1, 2], [5, 0, 3]]
        min_moves(board)
        self.assertEqual(board, [[4, 1, 2], [5, 0, 3]])
        self.assertEqual(min_moves(((4, 1, 2), (5, 0, 3))), 5)

    def test_bad_boards(self):
        for board in BAD_2_BY_3:
            with self.subTest(board=board):
                with self.assertRaises(ValueError):
                    min_moves(board)
                with self.assertRaises(ValueError):
                    shortest_tile_moves(board)


class ParseTest(unittest.TestCase):
    def test_good_text(self):
        self.assertEqual(parse_board("1 2 3\n4 0 5"), [[1, 2, 3], [4, 0, 5]])
        self.assertEqual(parse_board("\n 1  2 3 \r\n4 0 5\n\n"), [[1, 2, 3], [4, 0, 5]])

    def test_bad_text(self):
        for text in ["", "1 2 3 4 0 5", "1 2 3\n4 0", "1 2\n3 4\n5 0", "1 2 3\n4 0 6",
                     "1 2 3\n4 0 0", "1 2 3\n4 0 x", "1 2 3\n4 0 +5", "1 2 3\n4 0 05",
                     "1 2 3\n4 0 -5", "1 2 3\n4 0 \u0665", "1 2 3\n4 0 \uff15", "123\n405"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_board(text)


class TileMovesTest(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(shortest_tile_moves([[1, 2, 3], [4, 5, 0]]), [])
        self.assertEqual(shortest_tile_moves([[1, 2, 3], [4, 0, 5]]), [5])
        self.assertEqual(shortest_tile_moves([[1, 2, 3], [0, 4, 5]]), [4, 5])
        self.assertIsNone(shortest_tile_moves([[1, 2, 3], [5, 4, 0]]))

    def test_a_board_one_swap_from_the_hardest_one_is_impossible(self):
        self.assertEqual(len(shortest_tile_moves([[4, 5, 0], [1, 2, 3]])), 21)
        self.assertIsNone(shortest_tile_moves([[5, 4, 0], [1, 2, 3]]))

    def test_replaying_the_tiles_solves_every_board(self):
        expected = reference_distances(2, 3)
        for cells in permutations(range(6)):
            tiles = shortest_tile_moves(to_rows(cells, 3))
            if cells not in expected:
                self.assertIsNone(tiles)
                continue
            self.assertEqual(len(tiles), expected[cells])
            state = cells
            for tile in tiles:
                changed = list(state)
                a, b = state.index(0), state.index(tile)
                changed[a], changed[b] = changed[b], changed[a]
                self.assertIn(tuple(changed), swaps(state, 2, 3))
                state = tuple(changed)
            self.assertEqual(state, (1, 2, 3, 4, 5, 0))


class AllMovesTest(unittest.TestCase):
    def test_full_table(self):
        table = all_min_moves()
        self.assertEqual(table, reference_distances(2, 3))
        self.assertEqual(len(table), 360)
        self.assertEqual(max(table.values()), 21)
        self.assertEqual([k for k, v in table.items() if v == 21], [(4, 5, 0, 1, 2, 3)])


class AnySizeTest(unittest.TestCase):
    def test_every_small_board(self):
        for rows, cols in [(1, 1), (1, 2), (2, 1), (1, 4), (4, 1), (2, 2), (2, 3), (3, 2)]:
            expected = reference_distances(rows, cols)
            for cells in permutations(range(rows * cols)):
                board = to_rows(cells, cols)
                with self.subTest(board=board):
                    self.assertEqual(is_solvable(board), cells in expected)
                    self.assertEqual(min_moves_any_size(board), expected.get(cells, -1))

    def test_random_3_by_3_boards(self):
        expected = reference_distances(3, 3)
        self.assertEqual(len(expected), 181440)
        rng = random.Random(773)
        for _ in range(40):
            cells = tuple(rng.sample(range(9), 9))
            board = to_rows(cells, 3)
            self.assertEqual(is_solvable(board), cells in expected)
            self.assertEqual(min_moves_any_size(board), expected.get(cells, -1), board)
        self.assertEqual(min_moves_any_size([[8, 6, 7], [2, 5, 4], [3, 0, 1]]), 31)

    def test_4_by_4(self):
        solved = [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12], [13, 14, 15, 0]]
        swapped = [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12], [13, 15, 14, 0]]
        self.assertTrue(is_solvable(solved))
        self.assertFalse(is_solvable(swapped))
        self.assertEqual(min_moves_any_size(solved), 0)
        self.assertEqual(min_moves_any_size(swapped), -1)
        self.assertEqual(
            min_moves_any_size([[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 0], [13, 14, 15, 12]]), 1)

    def test_4_by_4_random_walks_stay_solvable(self):
        rng = random.Random(15)
        cells = tuple(range(1, 16)) + (0,)
        for _ in range(300):
            cells = rng.choice(swaps(cells, 4, 4))
            self.assertTrue(is_solvable(to_rows(cells, 4)))
            # Exchanging two tiles must always break it.
            broken = [{1: 2, 2: 1}.get(v, v) for v in cells]
            self.assertFalse(is_solvable(to_rows(broken, 4)))

    def test_bad_boards(self):
        for board in [[], [[]], [[1, 2], [0]], [[1, 2], [3, 3]], [[1, 2], [3, 4]],
                      [[1, 2], [-1, 0]], [[True, 2], [3, 0]]]:
            with self.subTest(board=board):
                with self.assertRaises(ValueError):
                    is_solvable(board)
                with self.assertRaises(ValueError):
                    min_moves_any_size(board)


if __name__ == "__main__":
    unittest.main()
