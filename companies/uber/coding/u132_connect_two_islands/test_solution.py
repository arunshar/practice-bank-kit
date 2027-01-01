import random
import unittest
from itertools import combinations

from solution import connecting_cells, fewest_flips, fewest_flips_any_pair

RING = [
    [1, 1, 1, 1, 1],
    [1, 0, 0, 0, 1],
    [1, 0, 1, 0, 1],
    [1, 0, 0, 0, 1],
    [1, 1, 1, 1, 1],
]
# (grid, answer). The first two come from the source.
EXAMPLES = [
    ([[0, 1], [1, 0]], 1),
    ([[0, 1, 0], [0, 0, 0], [0, 0, 1]], 2),
    (RING, 1),
]
THREE = [[1, 0, 0, 1], [1, 0, 0, 0], [1, 1, 0, 1], [0, 0, 0, 1]]
ALL = (fewest_flips, connecting_cells, fewest_flips_any_pair)


def count_islands(land):
    """Count the groups of side-joined cells in a set of cells."""
    left, groups = set(land), 0
    while left:
        groups += 1
        stack = [left.pop()]
        while stack:
            r, c = stack.pop()
            for other in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
                if other in left:
                    left.remove(other)
                    stack.append(other)
    return groups


def cells(grid, value):
    return [(r, c) for r, row in enumerate(grid) for c, v in enumerate(row) if v == value]


def islands_of(grid):
    """Return the islands as sets, built by merging touching cells again and again."""
    groups = [{cell} for cell in cells(grid, 1)]
    merged = True
    while merged:
        merged = False
        for a, b in combinations(groups, 2):
            if any(abs(r - s) + abs(c - d) == 1 for r, c in a for s, d in b):
                groups.remove(b)
                a |= b
                merged = True
                break
    return groups


def brute_flips(grid):
    """Turn every set of water cells, from small to large, until one island is left."""
    land, water = cells(grid, 1), cells(grid, 0)
    for size in range(len(water) + 1):
        for chosen in combinations(water, size):
            if count_islands(land + list(chosen)) == 1:
                return size
    raise AssertionError("turning all water always works")


def brute_any_pair(grid):
    """Smallest step distance between two cells of different islands, minus one.

    Any walk between the closest pair crosses only water, so its length settles it.
    """
    return min(
        abs(r - s) + abs(c - d) - 1
        for a, b in combinations(islands_of(grid), 2)
        for r, c in a
        for s, d in b
    )


class ExampleTests(unittest.TestCase):
    def test_examples(self):
        for grid, expected in EXAMPLES:
            with self.subTest(grid=grid):
                self.assertEqual(fewest_flips(grid), expected)
                self.assertEqual(len(connecting_cells(grid)), expected)
                self.assertEqual(fewest_flips_any_pair(grid), expected)

    def test_more_than_two_islands(self):
        for function in (fewest_flips, connecting_cells):
            with self.assertRaises(ValueError):
                function(THREE)
        self.assertEqual(fewest_flips_any_pair(THREE), 1)


class EdgeTests(unittest.TestCase):
    def test_one_gap_in_a_row_and_in_a_column(self):
        for grid in ([[1, 0, 1]], [[1], [0], [1]]):
            self.assertEqual(fewest_flips(grid), 1)
            self.assertEqual(fewest_flips_any_pair(grid), 1)
        self.assertEqual(connecting_cells([[1, 0, 0, 1]]) , [(0, 1), (0, 2)])

    def test_opposite_corners(self):
        for n in (2, 3, 7):
            grid = [[0] * n for _ in range(n)]
            grid[0][0] = grid[n - 1][n - 1] = 1
            self.assertEqual(fewest_flips(grid), 2 * n - 3)
            grid = [row[::-1] for row in grid]
            self.assertEqual(fewest_flips(grid), 2 * n - 3)

    def test_closest_cell_is_not_the_first_one_found(self):
        # The first island starts far from the second one and ends next to it.
        grid = [
            [1, 1, 1, 1, 0, 0],
            [0, 0, 0, 1, 0, 0],
            [0, 0, 0, 1, 0, 1],
            [0, 0, 0, 0, 0, 1],
        ]
        self.assertEqual(connecting_cells(grid), [(2, 4)])

    def test_one_extra_land_cell_changes_the_answer_of_a_comb_grid(self):
        # The teeth of the two islands alternate, two water cells apart everywhere.
        width = 9
        rows = ["1" * 6 + "001", "1" + "0" * 7 + "1", "1" + "0" * 7 + "1",
                "1" + "00" + "1" * 6, "1" + "0" * 7 + "1", "1" + "0" * 7 + "1",
                "1" * 6 + "001"]
        grid = [[int(ch) for ch in row] for row in rows]
        for solve in (fewest_flips, fewest_flips_any_pair):
            self.assertEqual(solve(grid), 2)
        for r in (1, 2, 4, 5):
            for c in range(3, width - 3):
                changed = [row[:] for row in grid]
                changed[r][c] = 1
                with self.subTest(row=r, col=c):
                    self.assertEqual(fewest_flips(changed), 1)
                    self.assertEqual(fewest_flips_any_pair(changed), 1)

    def test_bay_that_looks_close_from_outside(self):
        # The small island sits in a bay, so only the inner coast is near.
        grid = [
            [1, 1, 1, 1, 1, 1, 1],
            [1, 0, 0, 0, 0, 0, 1],
            [1, 0, 0, 0, 0, 0, 1],
            [1, 0, 0, 1, 0, 0, 1],
            [1, 0, 0, 0, 0, 0, 1],
            [0, 0, 0, 0, 0, 0, 0],
        ]
        self.assertEqual(fewest_flips(grid), 2)
        self.assertEqual(fewest_flips(grid[::-1]), 2)
        self.assertEqual(fewest_flips_any_pair(grid), 2)

    def test_wrong_number_of_islands(self):
        none, one = [[0, 0], [0, 0]], [[1, 1], [0, 1]]
        for function in ALL:
            for grid in (none, one):
                with self.subTest(function=function.__name__, grid=grid):
                    with self.assertRaises(ValueError):
                        function(grid)

    def test_bad_grids(self):
        bad = (
            [],
            [[]],
            [[1, 0], [1]],
            [[1, 0, 2]],
            [[1, 0, -1]],
            [["1", "0", "1"]],
            [[True, 0, 1]],
            [[1.0, 0, 1]],
        )
        for function in ALL:
            for grid in bad:
                with self.subTest(function=function.__name__, grid=grid):
                    with self.assertRaises(ValueError):
                        function(grid)

    def test_input_is_not_changed(self):
        for function in ALL:
            grid = [row[:] for row in RING]
            function(grid)
            self.assertEqual(grid, RING)

    def test_largest_grids(self):
        n = 100
        grid = [[0] * n for _ in range(n)]
        grid[0][0] = grid[n - 1][n - 1] = 1
        self.assertEqual(fewest_flips(grid), 197)
        # Two thick islands with one empty column between them.
        grid = [[0 if c == 50 else 1 for c in range(n)] for _ in range(n)]
        self.assertEqual(fewest_flips(grid), 1)
        self.assertEqual(fewest_flips_any_pair(grid), 1)


class AnyPairTests(unittest.TestCase):
    def test_closest_pair_is_not_the_first_pair(self):
        grid = [[1, 0, 0, 0, 1, 0, 0, 1]]
        self.assertEqual(fewest_flips_any_pair(grid), 2)

    def test_even_and_odd_gaps(self):
        for gap in range(1, 8):
            grid = [[1] + [0] * gap + [1] + [0] * (gap + 1) + [1]]
            self.assertEqual(fewest_flips_any_pair(grid), gap)


class RandomTests(unittest.TestCase):
    def check_path(self, grid, path):
        """The cells must be water, follow a path and join the islands."""
        for r, c in path:
            self.assertEqual(grid[r][c], 0)
        for (r, c), (s, d) in zip(path, path[1:]):
            self.assertEqual(abs(r - s) + abs(c - d), 1)
        self.assertEqual(count_islands(cells(grid, 1) + path), 1)

    def test_small_grids_against_every_set_of_flips(self):
        rng = random.Random(934)
        two = 0
        for _ in range(3000):
            rows, cols = rng.randint(1, 4), rng.randint(1, 4)
            grid = [[int(rng.random() < 0.4) for _ in range(cols)] for _ in range(rows)]
            if count_islands(cells(grid, 1)) != 2:
                continue
            two += 1
            with self.subTest(grid=grid):
                expected = brute_flips(grid)
                self.assertEqual(fewest_flips(grid), expected)
                self.assertEqual(fewest_flips_any_pair(grid), expected)
                path = connecting_cells(grid)
                self.assertEqual(len(path), expected)
                self.check_path(grid, path)
        self.assertGreater(two, 500)

    def test_any_pair_on_larger_grids(self):
        rng = random.Random(935)
        for _ in range(400):
            rows, cols = rng.randint(2, 8), rng.randint(2, 8)
            grid = [[0] * cols for _ in range(rows)]
            for _ in range(rng.randint(2, 7)):
                grid[rng.randrange(rows)][rng.randrange(cols)] = 1
            if count_islands(cells(grid, 1)) < 2:
                continue
            with self.subTest(grid=grid):
                self.assertEqual(fewest_flips_any_pair(grid), brute_any_pair(grid))


if __name__ == "__main__":
    unittest.main()
