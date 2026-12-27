"""Tests for a009. Expected values come from the definition, by brute force."""

import copy
import itertools
import random
import unittest

from solution import best_placement, min_inconvenience, min_inconvenience_manhattan


def chebyshev(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def score(grid, distance, extra=None):
    """Inconvenience of grid with an optional extra center. None is unbounded."""
    cells = [(r, c) for r in range(len(grid)) for c in range(len(grid[0]))]
    centers = [p for p in cells if grid[p[0]][p[1]] == 1 or p == extra]
    empty = [p for p in cells if p not in centers]
    if not empty:
        return 0
    if not centers:
        return None
    return max(min(distance(p, q) for q in centers) for p in empty)


def brute(grid, distance):
    """Return (best value, expected cell) by trying every legal change."""
    unchanged = score(grid, distance)
    best, cell = unchanged, None
    for r in range(len(grid)):
        for c in range(len(grid[0])):
            if grid[r][c] == 0:
                value = score(grid, distance, (r, c))
                if best is None or value < best:
                    best, cell = value, (r, c)
    return best, cell


def zeros(rows, cols):
    return [[0] * cols for _ in range(rows)]


class ExampleTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(min_inconvenience([[0, 0, 0, 1], [0, 0, 0, 1]]), 1)

    def test_source_example_placement(self):
        self.assertEqual(best_placement([[0, 0, 0, 1], [0, 0, 0, 1]]), (1, (0, 0)))

    def test_source_grid_manhattan(self):
        self.assertEqual(min_inconvenience_manhattan([[0, 0, 0, 1], [0, 0, 0, 1]]), 2)

    def test_row_without_center(self):
        self.assertEqual(best_placement([[0, 0, 0, 0, 0]]), (2, (0, 2)))

    def test_full_grid(self):
        self.assertEqual(best_placement([[1, 1], [1, 1]]), (0, None))
        self.assertEqual(min_inconvenience_manhattan([[1, 1], [1, 1]]), 0)

    def test_center_at_one_end(self):
        self.assertEqual(best_placement([[1, 0, 0, 0, 0, 0, 0]]), (2, (0, 4)))

    def test_change_cannot_help(self):
        grid = zeros(5, 5)
        grid[2][2] = 1
        self.assertEqual(best_placement(grid), (2, None))


class EdgeTests(unittest.TestCase):
    def test_single_cell(self):
        self.assertEqual(best_placement([[0]]), (0, (0, 0)))
        self.assertEqual(best_placement([[1]]), (0, None))
        self.assertEqual(min_inconvenience_manhattan([[0]]), 0)
        self.assertEqual(min_inconvenience_manhattan([[1]]), 0)

    def test_last_empty_cell_is_filled(self):
        self.assertEqual(best_placement([[1, 1], [1, 0]]), (0, (1, 1)))

    def test_two_empty_cells_leave_distance_one(self):
        self.assertEqual(best_placement([[0, 1, 0]]), (1, None))

    def test_no_center_even_and_odd_sizes(self):
        for rows, cols, expected in [(1, 2, 1), (2, 2, 1), (3, 3, 1), (4, 1, 2), (4, 7, 3), (8, 3, 4)]:
            with self.subTest(rows=rows, cols=cols):
                self.assertEqual(min_inconvenience(zeros(rows, cols)), expected)

    def test_far_cells_in_opposite_corners(self):
        # The corners (0, 0) and (6, 6) are both 3 away from the middle.
        grid = zeros(7, 7)
        grid[3][3] = 1
        self.assertEqual(best_placement(grid), (3, None))

    def test_one_span_is_one_too_wide(self):
        # At limit 1 the far cells are columns 2 to 4, then columns 2 to 5.
        self.assertEqual(best_placement([[1, 0, 0, 0, 0]]), (1, (0, 3)))
        self.assertEqual(best_placement([[1, 0, 0, 0, 0, 0]]), (2, (0, 3)))

    def test_manhattan_parity_blocks_an_exact_fit(self):
        # A plain span test accepts limit 1, but no single cell is within 1 step
        # of all four cells of the empty 2 x 2 grid.
        self.assertEqual(min_inconvenience_manhattan(zeros(2, 2)), 2)
        self.assertEqual(min_inconvenience(zeros(2, 2)), 1)

    def test_diagonal_counts_as_one(self):
        grid = zeros(3, 3)
        grid[1][1] = 1
        self.assertEqual(min_inconvenience(grid), 1)
        self.assertEqual(min_inconvenience_manhattan(grid), 2)

    def test_columns_and_rows_both_limit(self):
        wide = [[1, 0, 0, 0, 0, 0, 0, 0, 1], [1, 0, 0, 0, 0, 0, 0, 0, 1]]
        tall = [list(column) for column in zip(*wide)]
        self.assertEqual(min_inconvenience(wide), brute(wide, chebyshev)[0])
        self.assertEqual(min_inconvenience(tall), min_inconvenience(wide))

    def test_input_is_not_changed_and_tuples_work(self):
        grid = [[0, 0, 1], [0, 0, 0]]
        before = copy.deepcopy(grid)
        best_placement(grid)
        min_inconvenience(grid)
        min_inconvenience_manhattan(grid)
        self.assertEqual(grid, before)
        self.assertEqual(min_inconvenience(((0, 0, 1), (0, 0, 0))), min_inconvenience(grid))


class ValidationTests(unittest.TestCase):
    def test_bad_grids(self):
        bad = [[], [[]], [[], []], [[0, 1], [0]], [[0], [0, 1]], [[0, 2]], [[0, -1]],
               [["0", "1"]], [[0, None]], [[0, 1.0]], [[True, False]]]
        for grid in bad:
            for function in (min_inconvenience, best_placement, min_inconvenience_manhattan):
                with self.subTest(grid=grid, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(grid)


class BruteForceTests(unittest.TestCase):
    def check(self, grid):
        self.assertEqual(best_placement(grid), brute(grid, chebyshev), grid)
        self.assertEqual(min_inconvenience(grid), brute(grid, chebyshev)[0], grid)
        self.assertEqual(min_inconvenience_manhattan(grid), brute(grid, manhattan)[0], grid)

    def test_every_small_grid(self):
        for rows, cols in [(1, 1), (1, 7), (7, 1), (2, 4), (4, 2), (3, 3)]:
            for bits in itertools.product((0, 1), repeat=rows * cols):
                self.check([list(bits[r * cols:(r + 1) * cols]) for r in range(rows)])

    def test_random_sparse_grids(self):
        rng = random.Random(9)
        for _ in range(250):
            rows, cols = rng.randint(1, 9), rng.randint(1, 9)
            grid = zeros(rows, cols)
            for _ in range(rng.randint(0, 4)):
                grid[rng.randrange(rows)][rng.randrange(cols)] = 1
            self.check(grid)


class SizeTests(unittest.TestCase):
    def test_largest_size_without_center(self):
        self.assertEqual(best_placement(zeros(500, 500)), (250, (249, 249)))
        self.assertEqual(min_inconvenience_manhattan(zeros(500, 500)), 500)

    def test_largest_size_with_corner_center(self):
        grid = zeros(500, 500)
        grid[0][0] = 1
        # The far cells still span 499 rows at every limit below 499, so the
        # first limit that works is the first L with 2 * L >= 499.
        self.assertEqual(best_placement(grid), (250, (249, 249)))


if __name__ == "__main__":
    unittest.main()
