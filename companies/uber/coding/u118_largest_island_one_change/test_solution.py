"""Tests for u118. They import only public names from the module `solution`."""
import copy
import random
import unittest

from solution import best_cell_to_change, largest_island, largest_island_with_corners

ALL = (largest_island, best_cell_to_change, largest_island_with_corners)


def brute_area(grid, corners=False):
    """Merge sets of cells until no two sets touch. Slow and simple."""
    groups = [{(r, c)} for r, row in enumerate(grid) for c, v in enumerate(row) if v == 1]

    def touch(a, b):
        for r1, c1 in a:
            for r2, c2 in b:
                dr, dc = abs(r1 - r2), abs(c1 - c2)
                if dr + dc == 1 or (corners and max(dr, dc) == 1):
                    return True
        return False

    merged = True
    while merged:
        merged = False
        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                if touch(groups[i], groups[j]):
                    groups[i] |= groups.pop(j)
                    merged = True
                    break
            if merged:
                break
    return max(map(len, groups), default=0)


def brute_change(grid, corners=False):
    """Try every 0. Return (largest area, first cell that reaches it or None)."""
    best, where = brute_area(grid, corners), None
    for r, row in enumerate(grid):
        for c, value in enumerate(row):
            if value == 0:
                changed = copy.deepcopy(grid)
                changed[r][c] = 1
                area = brute_area(changed, corners)
                if area > best:
                    best, where = area, (r, c)
    return best, where


def snake(side):
    """One winding island: full even rows joined at alternating ends."""
    grid = [[1] * side if r % 2 == 0 else [0] * side for r in range(side)]
    for r in range(1, side, 2):
        grid[r][side - 1 if r % 4 == 1 else 0] = 1
    return grid


class TestExamples(unittest.TestCase):
    def test_source_examples(self):
        for grid, want in (([[1, 0], [0, 1]], 3), ([[1, 1], [1, 0]], 4), ([[1, 1], [1, 1]], 4)):
            with self.subTest(grid=grid):
                self.assertEqual(largest_island(grid), want)

    def test_my_examples(self):
        cases = [
            ([[0, 0], [0, 0]], 1),
            ([[1, 1, 1], [1, 0, 1], [0, 0, 0]], 6),
            ([[1, 1, 0], [0, 0, 0], [0, 1, 1]], 5),
        ]
        for grid, want in cases:
            with self.subTest(grid=grid):
                self.assertEqual(largest_island(grid), want)

    def test_cell_examples(self):
        cases = [
            ([[1, 0], [0, 1]], (0, 1)),
            ([[1, 1], [1, 0]], (1, 1)),
            ([[1, 1], [1, 1]], None),
            ([[0, 0], [0, 0]], (0, 0)),
            ([[1, 1, 1], [1, 0, 1], [0, 0, 0]], (1, 1)),
            ([[1, 1, 0], [0, 0, 0], [0, 1, 1]], (1, 1)),
        ]
        for grid, want in cases:
            with self.subTest(grid=grid):
                self.assertEqual(best_cell_to_change(grid), want)

    def test_corner_examples(self):
        self.assertEqual(largest_island_with_corners([[1, 0], [0, 1]]), 3)
        self.assertEqual(largest_island_with_corners([[1, 0, 0], [0, 0, 0], [0, 0, 1]]), 3)
        self.assertEqual(largest_island([[1, 0, 0], [0, 0, 0], [0, 0, 1]]), 2)


class TestEdges(unittest.TestCase):
    def test_one_cell(self):
        for value in (0, 1):
            self.assertEqual(largest_island([[value]]), 1)
            self.assertEqual(largest_island_with_corners([[value]]), 1)
        self.assertEqual(best_cell_to_change([[0]]), (0, 0))
        self.assertIsNone(best_cell_to_change([[1]]))

    def test_opposite_edges_do_not_touch(self):
        self.assertEqual(largest_island([[0, 0, 1, 1]]), 3)
        self.assertEqual(largest_island([[0], [0], [1], [1]]), 3)
        self.assertEqual(largest_island([[1, 0, 0, 1]]), 2)

    def test_four_islands_join(self):
        grid = [[0, 0, 1, 0, 0], [0, 0, 1, 0, 0], [1, 1, 0, 1, 1],
                [0, 0, 1, 0, 0], [0, 0, 0, 0, 0]]
        self.assertEqual(largest_island(grid), 8)
        self.assertEqual(best_cell_to_change(grid), (2, 2))

    def test_same_island_on_four_sides_counts_once(self):
        ring = [[1, 1, 1], [1, 0, 1], [1, 1, 1]]
        self.assertEqual(largest_island(ring), 9)
        self.assertEqual(largest_island_with_corners(ring), 9)

    def test_two_islands_that_each_touch_twice(self):
        # Each island of 3 cells touches the middle 0 on two sides. Two corner cells also
        # join both islands, so three cells give 7 and the first one in reading order wins.
        grid = [[1, 1, 0], [1, 0, 1], [0, 1, 1]]
        self.assertEqual(largest_island(grid), 7)
        self.assertEqual(best_cell_to_change(grid), (0, 2))
        self.assertEqual(largest_island_with_corners(grid), 7)

    def test_best_change_is_far_from_the_largest_island(self):
        # Growing the island of 5 gives 6, and joining the two islands of 4 gives 9.
        grid = [[0] * 16 for _ in range(16)]
        grid[0] = [1] * 5 + [0] * 2 + [1] * 4 + [0] + [1] * 4
        self.assertEqual(largest_island(grid), 9)
        self.assertEqual(best_cell_to_change(grid), (0, 11))

    def test_empty_shapes(self):
        for grid in ([], [[]], [[], []]):
            self.assertEqual(largest_island(grid), 0)
            self.assertEqual(largest_island_with_corners(grid), 0)
            self.assertIsNone(best_cell_to_change(grid))

    def test_bad_input(self):
        bad = ([[1, 0], [1]], [[1], [1, 0]], [[], [1]], [[2]], [[0, -1]],
               [["1"]], [["0"]], [[None]])
        for solve in ALL:
            for grid in bad:
                with self.subTest(solve=solve.__name__, grid=grid):
                    with self.assertRaises(ValueError):
                        solve(grid)

    def test_input_is_unchanged(self):
        grid = [[1, 1, 0], [0, 1, 0], [1, 0, 1]]
        before = copy.deepcopy(grid)
        for solve in ALL:
            solve(grid)
            self.assertEqual(grid, before)


class TestLarge(unittest.TestCase):
    def test_largest_source_size(self):
        n = 500
        self.assertEqual(largest_island([[1] * n for _ in range(n)]), n * n)
        one_gap = [[1] * n for _ in range(n)]
        one_gap[n - 1][n - 1] = 0
        self.assertEqual(largest_island(one_gap), n * n)
        self.assertEqual(largest_island([[0] * n for _ in range(n)]), 1)

    def test_checkerboard(self):
        n = 200
        grid = [[(r + c) % 2 for c in range(n)] for r in range(n)]
        self.assertEqual(largest_island(grid), 5)

    def test_long_winding_island(self):
        grid = snake(201)
        land = sum(map(sum, grid))
        self.assertEqual(largest_island(grid), land + 1)


class TestRandom(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(118)
        for _ in range(250):
            rows, cols = rng.randint(1, 4), rng.randint(1, 4)
            density = rng.choice((0.2, 0.5, 0.7, 0.9))
            grid = [[int(rng.random() < density) for _ in range(cols)] for _ in range(rows)]
            with self.subTest(grid=grid):
                area, where = brute_change(grid)
                self.assertEqual(largest_island(grid), area)
                self.assertEqual(best_cell_to_change(grid), where)
                self.assertEqual(largest_island_with_corners(grid), brute_change(grid, True)[0])


if __name__ == "__main__":
    unittest.main()
