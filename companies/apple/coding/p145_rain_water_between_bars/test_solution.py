import itertools
import random
import unittest

from solution import (
    totals_after_each_bar,
    trapped_water,
    trapped_water_grid,
    trapped_water_with_widths,
    water_by_column,
)

SOURCE_1 = [0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1]
SOURCE_2 = [4, 2, 0, 3, 2, 5]


def brute_columns(heights):
    """Take the level of each bar straight from the definition."""
    return [min(max(heights[:i + 1]), max(heights[i:])) - h for i, h in enumerate(heights)]


def brute_grid(grid):
    """Lower every level until no cell can lose more water."""
    rows, cols = len(grid), len(grid[0]) if grid else 0
    top = max((max(row) for row in grid if row), default=0)
    level = [[grid[r][c] if r in (0, rows - 1) or c in (0, cols - 1) else top
              for c in range(cols)] for r in range(rows)]
    changed = True
    while changed:
        changed = False
        for r in range(1, rows - 1):
            for c in range(1, cols - 1):
                around = min(level[r - 1][c], level[r + 1][c], level[r][c - 1], level[r][c + 1])
                new = max(grid[r][c], around)
                if new < level[r][c]:
                    level[r][c] = new
                    changed = True
    return sum(level[r][c] - grid[r][c] for r in range(rows) for c in range(cols))


class TestBase(unittest.TestCase):
    def test_examples(self):
        for heights, expected in [(SOURCE_1, 6), (SOURCE_2, 9), ([3, 0, 2], 2),
                                  ([1, 2, 3], 0), ([2, 0, 2, 0, 2], 4)]:
            with self.subTest(heights=heights):
                self.assertEqual(trapped_water(heights), expected)

    def test_edges(self):
        for heights, expected in [([], 0), ([7], 0), ([0], 0), ([5, 5], 0), ([0, 0, 0], 0),
                                  ([4, 4, 4, 4], 0), ([3, 2, 1], 0), ([1, 3, 1], 0),
                                  ([1, 0, 1], 1), ([5, 0, 5], 5), ([2, 1, 0, 1, 2], 4)]:
            with self.subTest(heights=heights):
                self.assertEqual(trapped_water(heights), expected)

    def test_every_short_row(self):
        for n in range(7):
            for heights in itertools.product(range(4), repeat=n):
                if trapped_water(heights) != sum(brute_columns(heights)):
                    self.fail(f"wrong total for {heights}")

    def test_random_against_brute_force(self):
        rng = random.Random(145)
        for _ in range(1500):
            heights = [rng.randint(0, rng.choice([2, 9, 100])) for _ in range(rng.randint(0, 25))]
            expected = sum(brute_columns(heights))
            self.assertEqual(trapped_water(heights), expected, heights)
            self.assertEqual(trapped_water(heights[::-1]), expected, heights)

    def test_largest_total(self):
        n = 20_000
        self.assertEqual(trapped_water([100_000] + [0] * (n - 2) + [100_000]), 1_999_800_000)
        self.assertEqual(trapped_water(list(range(n))), 0)

    def test_negative_height(self):
        for heights in ([-1], [3, -1, 3], [0, 0, -2]):
            for function in (trapped_water, water_by_column, totals_after_each_bar):
                with self.subTest(heights=heights, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(heights)

    def test_input_is_not_changed(self):
        heights = list(SOURCE_1)
        trapped_water(heights)
        water_by_column(heights)
        totals_after_each_bar(heights)
        trapped_water_with_widths(heights, [1] * len(heights))
        self.assertEqual(heights, SOURCE_1)


class TestColumns(unittest.TestCase):
    def test_source_list(self):
        self.assertEqual(water_by_column(SOURCE_1), [0, 0, 1, 0, 1, 2, 1, 0, 0, 1, 0, 0])
        self.assertEqual(water_by_column([]), [])
        self.assertEqual(water_by_column([9]), [0])

    def test_random(self):
        rng = random.Random(1)
        for _ in range(800):
            heights = [rng.randint(0, 8) for _ in range(rng.randint(0, 20))]
            self.assertEqual(water_by_column(heights), brute_columns(heights))


class TestTotalsWhileGrowing(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(totals_after_each_bar([3, 0, 2, 5]), [0, 0, 2, 4])
        self.assertEqual(totals_after_each_bar([]), [])
        self.assertEqual(totals_after_each_bar([2, 1, 1, 2]), [0, 0, 0, 2])
        self.assertEqual(totals_after_each_bar(SOURCE_1)[-1], 6)

    def test_random(self):
        rng = random.Random(2)
        for _ in range(800):
            heights = [rng.randint(0, rng.choice([3, 30])) for _ in range(rng.randint(0, 20))]
            expected = [sum(brute_columns(heights[:k])) for k in range(1, len(heights) + 1)]
            self.assertEqual(totals_after_each_bar(heights), expected, heights)

    def test_long_rows(self):
        n = 20_000
        down = list(range(n, 0, -1))
        self.assertEqual(totals_after_each_bar(down), [0] * n)
        # A last bar as high as the first fills every gap: 1 + 2 + ... + (n - 1).
        self.assertEqual(totals_after_each_bar(down + [n])[-1], n * (n - 1) // 2)


class TestWidths(unittest.TestCase):
    def test_example_and_errors(self):
        self.assertEqual(trapped_water_with_widths([2, 0, 1], [1, 3, 1]), 3)
        self.assertEqual(trapped_water_with_widths([], []), 0)
        for heights, widths in [([1, 0, 1], [1, 1]), ([1], []), ([1, 0, 1], [1, 0, 1]),
                                ([1, 0, 1], [1, -2, 1]), ([1, -1, 1], [1, 1, 1])]:
            with self.subTest(heights=heights, widths=widths):
                with self.assertRaises(ValueError):
                    trapped_water_with_widths(heights, widths)

    def test_same_as_repeated_bars(self):
        rng = random.Random(3)
        for _ in range(500):
            heights = [rng.randint(0, 9) for _ in range(rng.randint(0, 10))]
            widths = [rng.randint(1, 4) for _ in heights]
            repeated = [h for h, w in zip(heights, widths) for _ in range(w)]
            self.assertEqual(trapped_water_with_widths(heights, widths),
                             sum(brute_columns(repeated)))


class TestGrid(unittest.TestCase):
    def test_examples_and_edges(self):
        for grid, expected in [
            ([[5, 5, 5], [5, 1, 5], [5, 5, 3]], 4),
            ([[5, 3, 5], [5, 1, 5], [5, 5, 5]], 2),
            ([], 0), ([[]], 0), ([[], []], 0), ([[4]], 0), ([SOURCE_1], 0),
            ([[3, 3], [3, 3]], 0),
            ([[9, 9, 9, 9], [9, 0, 8, 9], [9, 9, 9, 9]], 10),
            # The low cell on the edge drains the whole inner path.
            ([[9, 9, 9, 9], [9, 0, 0, 1], [9, 9, 9, 9]], 2),
            # Water leaves the upper inner cell only after a turn.
            ([[9, 9, 9, 9], [9, 0, 9, 9], [9, 0, 0, 1], [9, 9, 9, 9]], 3),
        ]:
            with self.subTest(grid=grid):
                self.assertEqual(trapped_water_grid(grid), expected)

    def test_pool_inside_a_pool(self):
        # The outer wall leaks at 2. The inner wall of 9 keeps its own pool at level 9.
        grid = [[5, 5, 5, 5, 5, 5, 5],
                [5, 0, 0, 0, 0, 0, 5],
                [5, 0, 9, 9, 9, 0, 5],
                [2, 0, 9, 1, 9, 0, 5],
                [5, 0, 9, 9, 9, 0, 5],
                [5, 0, 0, 0, 0, 0, 5],
                [5, 5, 5, 5, 5, 5, 5]]
        self.assertEqual(trapped_water_grid(grid), 16 * 2 + 8)

    def test_long_winding_path_drains_everything(self):
        # Every second row is a wall with one gap, so the only way out is a path of about 1,800 cells.
        size = 61
        grid = [[0] * size for _ in range(size)]
        for r in range(size):
            grid[r][0] = grid[r][-1] = 9
        for r in range(0, size, 2):
            grid[r] = [9] * size
            if 0 < r < size - 1:
                grid[r][1 if r % 4 == 0 else size - 2] = 0
        open_cells = sum(row.count(0) for row in grid)
        self.assertEqual(trapped_water_grid(grid), 9 * open_cells)
        grid[-1][1] = 4  # a low cell in the last wall sets one level for the whole path
        self.assertEqual(trapped_water_grid(grid), 4 * open_cells)

    def test_bad_grids(self):
        for grid in ([[1, 2], [3]], [[], [1]], [[1, 1, 1], [1, -1, 1], [1, 1, 1]]):
            with self.subTest(grid=grid):
                with self.assertRaises(ValueError):
                    trapped_water_grid(grid)

    def test_random_against_brute_force(self):
        rng = random.Random(4)
        for _ in range(400):
            rows, cols = rng.randint(1, 7), rng.randint(1, 7)
            grid = [[rng.randint(0, 9) for _ in range(cols)] for _ in range(rows)]
            self.assertEqual(trapped_water_grid(grid), brute_grid(grid), grid)


if __name__ == "__main__":
    unittest.main()
