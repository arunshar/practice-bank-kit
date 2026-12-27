import random
import time
import unittest

from solution import GrowingIslands, IslandSizes

GRID_A = [
    [1, 1, 0, 0, 1],
    [1, 0, 0, 1, 0],
    [0, 0, 1, 0, 0],
    [0, 0, 0, 0, 1],
]


def brute_sizes(grid, directions):
    """Merge plain sets of cells until no two of them touch."""
    groups = []
    for r, row in enumerate(grid):
        for c, cell in enumerate(row):
            if cell != 1:
                continue
            merged = {(r, c)}
            rest = []
            for group in groups:
                touches = False
                for gr, gc in group:
                    dr, dc = abs(gr - r), abs(gc - c)
                    if dr + dc == 1 or (directions == 8 and max(dr, dc) == 1):
                        touches = True
                        break
                if touches:
                    merged |= group
                else:
                    rest.append(group)
            groups = rest + [merged]
    return [len(group) for group in groups]


class FixedGridTest(unittest.TestCase):
    def test_examples(self):
        islands = IslandSizes(GRID_A)
        for size, expected in [(3, True), (1, True), (2, False), (4, False), (0, False)]:
            with self.subTest(size=size):
                self.assertIs(islands.isSizeExist(size), expected)
        self.assertIs(IslandSizes([[1]]).isSizeExist(1), True)
        self.assertIs(IslandSizes([[0, 0], [0, 0]]).isSizeExist(1), False)
        self.assertIs(IslandSizes([]).isSizeExist(1), False)

    def test_diagonal_example(self):
        islands = IslandSizes(GRID_A, directions=8)
        self.assertTrue(islands.isSizeExist(3))
        self.assertFalse(islands.isSizeExist(2))
        self.assertEqual(islands.count_of_size(3), 2)
        self.assertEqual(islands.count_of_size(1), 1)

    def test_corner_touch_in_both_diagonals(self):
        for grid in ([[1, 0], [0, 1]], [[0, 1], [1, 0]]):
            with self.subTest(grid=grid):
                self.assertFalse(IslandSizes(grid).isSizeExist(2))
                self.assertEqual(IslandSizes(grid).count_of_size(1), 2)
                self.assertTrue(IslandSizes(grid, 8).isSizeExist(2))
                self.assertFalse(IslandSizes(grid, 8).isSizeExist(1))

    def test_partial_sizes_are_not_reported(self):
        islands = IslandSizes([[1, 1, 1], [1, 1, 1]])
        self.assertEqual([s for s in range(-2, 9) if islands.isSizeExist(s)], [6])

    def test_edges_do_not_wrap(self):
        self.assertFalse(IslandSizes([[1, 0, 1]]).isSizeExist(2))
        self.assertFalse(IslandSizes([[1], [0], [1]]).isSizeExist(2))
        # The end of one row is not next to the start of the following row.
        self.assertFalse(IslandSizes([[0, 0, 1], [1, 0, 0]], 8).isSizeExist(2))

    def test_empty_grids(self):
        for grid in ([], [[]], [[], []]):
            with self.subTest(grid=grid):
                islands = IslandSizes(grid)
                self.assertFalse(islands.isSizeExist(0))
                self.assertFalse(islands.isSizeExist(1))
                self.assertFalse(islands.exists_between(0, 100))

    def test_zero_and_negative_sizes(self):
        islands = IslandSizes(GRID_A)
        for size in (0, -1, -3):
            self.assertIs(islands.isSizeExist(size), False)
            self.assertEqual(islands.count_of_size(size), 0)

    def test_queries_do_not_change_answers(self):
        islands = IslandSizes(GRID_A)
        self.assertEqual(islands.count_of_size(2), 0)
        self.assertFalse(islands.isSizeExist(2))
        self.assertFalse(islands.exists_between(2, 2))
        self.assertEqual(islands.count_of_size(1), 4)
        self.assertEqual(islands.count_of_size(1), 4)

    def test_range_ends(self):
        islands = IslandSizes([[1, 1, 1, 0, 1, 1, 1, 1, 1, 1]])  # sizes 3 and 6
        cases = [
            (3, 3, True), (6, 6, True), (4, 5, False), (1, 2, False),
            (1, 3, True), (4, 6, True), (6, 9, True), (7, 9, False),
            (-5, 0, False), (-5, 100, True), (6, 3, False), (5, 4, False),
        ]
        for low, high, expected in cases:
            with self.subTest(low=low, high=high):
                self.assertIs(islands.exists_between(low, high), expected)

    def test_size_type(self):
        islands = IslandSizes([[1]])
        for bad in (1.0, True, "1", None):
            with self.subTest(bad=bad):
                with self.assertRaises(TypeError):
                    islands.isSizeExist(bad)
                with self.assertRaises(TypeError):
                    islands.count_of_size(bad)
                with self.assertRaises(TypeError):
                    islands.exists_between(bad, 2)
                with self.assertRaises(TypeError):
                    islands.exists_between(0, bad)

    def test_bad_grids(self):
        for grid in ([[1, 0], [1]], [[1], [1, 0]], [[], [1]], [[2]], [[-1]], [["1"]], [[None]]):
            with self.subTest(grid=grid):
                with self.assertRaises(ValueError):
                    IslandSizes(grid)

    def test_bad_directions(self):
        for directions in (0, 5, -4):
            with self.assertRaises(ValueError):
                IslandSizes([[1]], directions)
            with self.assertRaises(ValueError):
                GrowingIslands(1, 1, directions)

    def test_input_unchanged_and_snapshot(self):
        grid = [row[:] for row in GRID_A]
        islands = IslandSizes(grid)
        islands.isSizeExist(3)
        self.assertEqual(grid, GRID_A)
        grid[0][0] = 0  # This would split the island of size 3.
        self.assertTrue(islands.isSizeExist(3))

    def test_one_huge_island(self):
        islands = IslandSizes([[1] * 200 for _ in range(200)])
        self.assertTrue(islands.isSizeExist(40000))
        self.assertFalse(islands.isSizeExist(39999))

    def test_long_winding_island(self):
        n = 101
        grid = [[1] * n if r % 2 == 0 else [0] * n for r in range(n)]
        for r in range(1, n, 2):
            grid[r][n - 1 if r % 4 == 1 else 0] = 1
        total = sum(map(sum, grid))
        self.assertTrue(IslandSizes(grid).isSizeExist(total))
        self.assertEqual(IslandSizes(grid).count_of_size(total), 1)

    def test_many_queries(self):
        islands = IslandSizes([[1] * 200 for _ in range(200)])
        deadline = time.monotonic() + 4
        for size in range(20000):
            self.assertFalse(islands.isSizeExist(size))
            if time.monotonic() > deadline:
                self.fail("20,000 queries took more than 4 seconds")

    def test_random_against_brute_force(self):
        rng = random.Random(37)
        for _ in range(1200):
            rows, cols = rng.randint(1, 7), rng.randint(1, 7)
            density = rng.choice([0.2, 0.45, 0.6, 0.85])
            grid = [[int(rng.random() < density) for _ in range(cols)] for _ in range(rows)]
            for directions in (4, 8):
                sizes = brute_sizes(grid, directions)
                islands = IslandSizes(grid, directions)
                for size in range(-1, rows * cols + 2):
                    message = f"{grid} directions={directions} size={size}"
                    self.assertEqual(islands.isSizeExist(size), size in sizes, message)
                    self.assertEqual(islands.count_of_size(size), sizes.count(size), message)
                low, high = rng.randint(-1, 20), rng.randint(-1, 20)
                self.assertEqual(
                    islands.exists_between(low, high),
                    any(low <= s <= high for s in sizes),
                    f"{grid} directions={directions} range={low}..{high}",
                )


class AdversarialGridTest(unittest.TestCase):
    def test_ring_around_a_center_cell(self):
        ring = [[1, 1, 1, 1, 1], [1, 0, 0, 0, 1], [1, 0, 1, 0, 1], [1, 0, 0, 0, 1], [1, 1, 1, 1, 1]]
        for directions in (4, 8):
            islands = IslandSizes(ring, directions)
            self.assertEqual([s for s in range(27) if islands.isSizeExist(s)], [1, 16])

    def test_checkerboard(self):
        board = [[(r + c + 1) % 2 for c in range(5)] for r in range(5)]
        self.assertEqual(IslandSizes(board, 4).count_of_size(1), 13)
        self.assertEqual(IslandSizes(board, 8).count_of_size(13), 1)
        self.assertFalse(IslandSizes(board, 8).isSizeExist(1))

    def test_non_ascii_digit_cell_is_rejected(self):
        with self.assertRaises(ValueError):
            IslandSizes([["\u0661"]])


class GrowingGridTest(unittest.TestCase):
    def test_one_cell_joins_four_islands_of_different_sizes(self):
        islands = GrowingIslands(5, 5)
        # The arms have sizes 1, 2, 2 and 1 around the water cell (2, 2).
        for cell in ((1, 2), (2, 0), (2, 1), (2, 3), (2, 4), (3, 2)):
            islands.add_land(*cell)
        self.assertEqual([s for s in range(9) if islands.isSizeExist(s)], [1, 2])
        islands.add_land(2, 2)
        self.assertEqual([s for s in range(9) if islands.isSizeExist(s)], [7])

    def test_merge_removes_old_sizes(self):
        islands = GrowingIslands(1, 5)
        self.assertFalse(islands.isSizeExist(1))
        self.assertIs(islands.add_land(0, 0), True)
        self.assertIs(islands.add_land(0, 2), True)
        self.assertTrue(islands.isSizeExist(1))
        islands.add_land(0, 1)
        self.assertEqual([s for s in range(6) if islands.isSizeExist(s)], [3])
        islands.add_land(0, 4)
        self.assertEqual([s for s in range(6) if islands.isSizeExist(s)], [1, 3])

    def test_repeated_add(self):
        islands = GrowingIslands(2, 2)
        self.assertIs(islands.add_land(1, 1), True)
        self.assertIs(islands.add_land(1, 1), False)
        self.assertTrue(islands.isSizeExist(1))
        self.assertFalse(islands.isSizeExist(2))

    def test_two_neighbors_in_the_same_island(self):
        islands = GrowingIslands(2, 2)
        for cell in ((0, 0), (0, 1), (1, 0), (1, 1)):
            islands.add_land(*cell)
        self.assertEqual([s for s in range(6) if islands.isSizeExist(s)], [4])

    def test_bad_arguments(self):
        islands = GrowingIslands(2, 3)
        for cell in ((-1, 0), (0, -1), (2, 0), (0, 3)):
            with self.subTest(cell=cell):
                with self.assertRaises(ValueError):
                    islands.add_land(*cell)
        self.assertFalse(islands.isSizeExist(1))
        for shape in ((-1, 2), (2, -1)):
            with self.assertRaises(ValueError):
                GrowingIslands(*shape)
        with self.assertRaises(ValueError):
            GrowingIslands(0, 0).add_land(0, 0)
        for bad in (1.0, True, "1"):
            with self.assertRaises(TypeError):
                islands.isSizeExist(bad)

    def test_random_against_brute_force(self):
        rng = random.Random(370)
        for _ in range(150):
            rows, cols = rng.randint(1, 5), rng.randint(1, 5)
            directions = rng.choice([4, 8])
            grid = [[0] * cols for _ in range(rows)]
            islands = GrowingIslands(rows, cols, directions)
            for _ in range(rows * cols + 3):
                r, c = rng.randrange(rows), rng.randrange(cols)
                self.assertEqual(islands.add_land(r, c), grid[r][c] == 0)
                grid[r][c] = 1
                sizes = brute_sizes(grid, directions)
                for size in range(rows * cols + 2):
                    self.assertEqual(
                        islands.isSizeExist(size), size in sizes,
                        f"{grid} directions={directions} size={size}",
                    )


if __name__ == "__main__":
    unittest.main()
