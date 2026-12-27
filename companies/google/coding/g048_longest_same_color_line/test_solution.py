"""Tests for g048: longest same-color straight line in a grid."""

import random
import unittest
from collections import deque

from solution import (
    largest_connected_region,
    longest_line,
    longest_line_of_color,
    longest_line_per_color,
    longest_line_streaming,
    longest_line_with_endpoints,
    parse_rows,
)

EXAMPLE = parse_rows(["R R R G", "R R B B", "G R R R", "B G B R"])


def brute_force(grid):
    """Walk every cell in every direction and count matching cells."""
    best = 0
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    for r in range(rows):
        for c in range(cols):
            for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
                length, x, y = 0, r, c
                while 0 <= x < rows and 0 <= y < cols and grid[x][y] == grid[r][c]:
                    length += 1
                    x += dr
                    y += dc
                best = max(best, length)
    return best


def brute_per_color(grid):
    out = {}
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    for r in range(rows):
        for c in range(cols):
            for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
                length, x, y = 0, r, c
                while 0 <= x < rows and 0 <= y < cols and grid[x][y] == grid[r][c]:
                    length += 1
                    x += dr
                    y += dc
                out[grid[r][c]] = max(out.get(grid[r][c], 0), length)
    return out


def brute_region(grid, diagonal):
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    steps = [(0, 1), (1, 0), (0, -1), (-1, 0)]
    if diagonal:
        steps += [(1, 1), (1, -1), (-1, 1), (-1, -1)]
    best = 0
    for r in range(rows):
        for c in range(cols):
            seen = {(r, c)}
            stack = [(r, c)]
            while stack:
                x, y = stack.pop()
                for dx, dy in steps:
                    p = (x + dx, y + dy)
                    if 0 <= p[0] < rows and 0 <= p[1] < cols and p not in seen and grid[p[0]][p[1]] == grid[r][c]:
                        seen.add(p)
                        stack.append(p)
            best = max(best, len(seen))
    return best


class TestBase(unittest.TestCase):
    def test_reported_example(self):
        self.assertEqual(longest_line(EXAMPLE), 4)

    def test_reported_example_endpoints(self):
        length, start, end = longest_line_with_endpoints(EXAMPLE)
        self.assertEqual(length, 4)
        self.assertEqual((start, end), ((0, 0), (3, 3)))

    def test_empty(self):
        self.assertEqual(longest_line([]), 0)
        self.assertEqual(longest_line([[]]), 0)
        self.assertEqual(longest_line_with_endpoints([]), (0, None, None))
        self.assertEqual(longest_line_per_color([]), {})

    def test_single_cell(self):
        self.assertEqual(longest_line([["R"]]), 1)
        self.assertEqual(longest_line_with_endpoints([["R"]]), (1, (0, 0), (0, 0)))

    def test_one_row_and_one_column(self):
        self.assertEqual(longest_line([list("RRGGG")]), 3)
        self.assertEqual(longest_line([[x] for x in "RGGGGR"]), 4)

    def test_alternating_colors(self):
        grid = [["R" if (r + c) % 2 == 0 else "G" for c in range(5)] for r in range(1)]
        self.assertEqual(longest_line(grid), 1)
        # A checkerboard has long same-color diagonals.
        board = [["R" if (r + c) % 2 == 0 else "G" for c in range(5)] for r in range(5)]
        self.assertEqual(longest_line(board), 5)

    def test_anti_diagonal(self):
        grid = parse_rows(["G G B", "G B G", "B G R"])
        self.assertEqual(longest_line(grid), 3)
        length, start, end = longest_line_with_endpoints(grid)
        self.assertEqual((length, start, end), (3, (0, 2), (2, 0)))

    def test_uniform_grid(self):
        self.assertEqual(longest_line([[7] * 6 for _ in range(4)]), 6)

    def test_large_uniform(self):
        n = 300
        grid = [[0] * n for _ in range(n)]
        self.assertEqual(longest_line(grid), n)

    def test_integer_colors_and_ties(self):
        grid = [[1, 1, 2], [2, 2, 1], [3, 3, 3]]
        self.assertEqual(longest_line(grid), 3)

    def test_ragged_rows_rejected(self):
        with self.assertRaises(ValueError):
            longest_line([[1, 2], [1]])

    def test_streaming_generator(self):
        rows = (row for row in EXAMPLE)
        self.assertEqual(longest_line_streaming(rows), 4)


class TestVariants(unittest.TestCase):
    def test_per_color_example(self):
        self.assertEqual(longest_line_per_color(EXAMPLE), {"R": 4, "G": 2, "B": 2})
        self.assertEqual(longest_line_of_color(EXAMPLE, "B"), 2)
        self.assertEqual(longest_line_of_color(EXAMPLE, "Y"), 0)

    def test_region_contrast(self):
        # The R cells form one region of 9 cells under 4-connectivity.
        self.assertEqual(largest_connected_region(EXAMPLE), 9)
        self.assertEqual(largest_connected_region([]), 0)


class TestRandomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(48)
        for _ in range(400):
            rows, cols = rng.randint(1, 7), rng.randint(1, 7)
            k = rng.randint(1, 3)
            grid = [[rng.randrange(k) for _ in range(cols)] for _ in range(rows)]
            expected = brute_force(grid)
            self.assertEqual(longest_line(grid), expected)
            length, start, end = longest_line_with_endpoints(grid)
            self.assertEqual(length, expected)
            # The reported endpoints must span a real same-color straight line.
            dr = (end[0] - start[0]) // max(1, length - 1) if length > 1 else 0
            dc = (end[1] - start[1]) // max(1, length - 1) if length > 1 else 0
            cells = [(start[0] + i * dr, start[1] + i * dc) for i in range(length)]
            self.assertEqual(cells[-1], end)
            self.assertEqual(len({grid[x][y] for x, y in cells}), 1)
            self.assertEqual(longest_line_per_color(grid), brute_per_color(grid))
            for diag in (False, True):
                self.assertEqual(largest_connected_region(grid, diag), brute_region(grid, diag))


class TestAdversarialReview(unittest.TestCase):
    def test_anti_diagonal_only(self):
        g = [[(r * 7 + c * 3) % 5 for c in range(6)] for r in range(6)]
        for i in range(6):
            g[i][5 - i] = "X"
        self.assertEqual(longest_line(g), brute_force(g))
        self.assertEqual(longest_line(g), 6)
        length, start, end = longest_line_with_endpoints(g)
        self.assertEqual((length, start, end), (6, (0, 5), (5, 0)))

    def test_large_uniform_and_checkerboard(self):
        big = [["R"] * 300 for _ in range(200)]
        self.assertEqual(longest_line(big), 300)
        chk = [["R" if (r + c) % 2 else "G" for c in range(300)] for r in range(200)]
        self.assertEqual(longest_line(chk), 200)  # diagonals of a checkerboard

    def test_ragged_and_empty_rows(self):
        with self.assertRaises(ValueError):
            longest_line([["R", "G"], ["R"]])
        self.assertEqual(longest_line([[], []]), 0)

    def test_tie_keeps_first_end_cell(self):
        g = [["R", "R", "G", "G"]]
        self.assertEqual(longest_line_with_endpoints(g), (2, (0, 0), (0, 1)))


if __name__ == "__main__":
    unittest.main()
