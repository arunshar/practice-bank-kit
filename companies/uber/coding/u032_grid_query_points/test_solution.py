"""Tests for u032: Maximum number of points from grid queries."""

import copy
import random
import unittest

from solution import GridPointCounter, max_points, points_from_starts, smallest_queries

SOURCE_GRID = [[1, 2, 3], [2, 5, 7], [3, 5, 1]]


def brute(grid, q, start=(0, 0)):
    """Search again from the start cell for a single query."""
    if grid[start[0]][start[1]] >= q:
        return 0
    seen = {start}
    todo = [start]
    while todo:
        r, c = todo.pop()
        for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= nr < len(grid) and 0 <= nc < len(grid[0]):
                if (nr, nc) not in seen and grid[nr][nc] < q:
                    seen.add((nr, nc))
                    todo.append((nr, nc))
    return len(seen)


def random_grid(rng, low=1, high=9):
    rows, cols = rng.randint(1, 6), rng.randint(1, 6)
    top = rng.randint(low, high)
    return [[rng.randint(low, top) for _ in range(cols)] for _ in range(rows)]


def snake(size):
    """A size by size grid (odd size) with a single winding corridor of 1s."""
    grid = [[1] * size for _ in range(size)]
    for r in range(1, size, 2):
        grid[r] = [9] * size
        grid[r][size - 1 if r % 4 == 1 else 0] = 1
    return grid


BAD_GRIDS = [[], [[]], [[1, 2], [3]], [[], [1]], [[1, "2"]], [[1.0]], [[True]], ["12"], None]


class MaxPointsTest(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(max_points(SOURCE_GRID, [5, 6, 2]), [5, 8, 1])

    def test_closed_start_gives_zero(self):
        self.assertEqual(max_points([[5, 2, 1], [1, 1, 2]], [3, 5, 6]), [0, 0, 6])

    def test_value_equal_to_query_blocks(self):
        self.assertEqual(max_points([[1, 4, 1]], [4, 5]), [1, 3])

    def test_low_cells_behind_a_wall_wait(self):
        grid = [[1, 6, 2], [6, 6, 3], [2, 3, 4]]
        self.assertEqual(max_points(grid, [5, 6, 7]), [1, 1, 9])

    def test_low_cells_open_with_the_wall(self):
        self.assertEqual(max_points([[1, 7, 2, 3, 9]], [2, 7, 8, 9, 10]), [1, 1, 4, 4, 5])

    def test_long_cheap_route_beats_short_expensive_one(self):
        # The last cell of row 0 is two steps away over the 8, or six steps over 3s.
        grid = [[1, 8, 2], [3, 8, 3], [3, 3, 3]]
        self.assertEqual(max_points(grid, [2, 3, 4, 8, 9]), [1, 1, 7, 7, 9])
        self.assertEqual(smallest_queries(grid), [[2, 9, 4], [4, 9, 4], [4, 4, 4]])

    def test_all_values_equal(self):
        grid = ((0, 0), (0, 0), (0, 0))
        self.assertEqual(max_points(grid, [0, 1, 0, -1]), [0, 6, 0, 0])

    def test_diagonal_does_not_connect(self):
        self.assertEqual(max_points([[1, 9], [9, 1]], [5]), [1])

    def test_rows_do_not_wrap(self):
        self.assertEqual(max_points([[1, 1], [9, 1], [1, 9]], [5]), [3])

    def test_repeated_and_unsorted_queries(self):
        self.assertEqual(max_points(SOURCE_GRID, [8, 2, 8, 1, 2, 4]), [9, 1, 9, 0, 1, 5])

    def test_limits_of_the_source_range(self):
        grid = [[1, 10**6], [1, 1]]
        self.assertEqual(max_points(grid, [1, 2, 10**6]), [0, 3, 3])

    def test_single_cell_and_no_queries(self):
        self.assertEqual(max_points([[3]], [2, 3, 4]), [0, 0, 1])
        self.assertEqual(max_points(SOURCE_GRID, []), [])

    def test_negative_values(self):
        self.assertEqual(max_points([[-5, -3, 0]], [-5, -4, -2, 0, 1]), [0, 1, 2, 2, 3])

    def test_inputs_are_not_changed(self):
        grid, queries = copy.deepcopy(SOURCE_GRID), [5, 6, 2]
        max_points(grid, queries)
        self.assertEqual(grid, SOURCE_GRID)
        self.assertEqual(queries, [5, 6, 2])

    def test_bad_input(self):
        for grid in BAD_GRIDS:
            with self.subTest(grid=grid), self.assertRaises(ValueError):
                max_points(grid, [1])
        for queries in (["5"], [2.5], [None], [True]):
            with self.subTest(queries=queries), self.assertRaises(ValueError):
                max_points([[1]], queries)

    def test_long_corridor(self):
        grid = snake(151)
        corridor = sum(row.count(1) for row in grid)
        self.assertEqual(max_points(grid, [2, 9, 10]), [corridor, corridor, 151 * 151])

    def test_many_queries(self):
        rng = random.Random(7)
        grid = [[rng.randint(1, 10**6) for _ in range(120)] for _ in range(120)]
        grid[0][0] = 1
        queries = [rng.randint(1, 10**6) for _ in range(10**4)]
        got = max_points(grid, queries)
        for i in range(0, 10**4, 500):
            self.assertEqual(got[i], brute(grid, queries[i]))

    def test_random_against_brute_force(self):
        rng = random.Random(32)
        for _ in range(600):
            grid = random_grid(rng, low=rng.choice([1, -4]))
            queries = [rng.randint(-5, 11) for _ in range(rng.randint(1, 8))]
            self.assertEqual(max_points(grid, queries), [brute(grid, q) for q in queries])


class GridPointCounterTest(unittest.TestCase):
    def test_source_example(self):
        counter = GridPointCounter(SOURCE_GRID)
        self.assertEqual([counter.count(q) for q in (5, 6, 2, 1, 100)], [5, 8, 1, 0, 9])

    def test_later_grid_changes_have_no_effect(self):
        grid = copy.deepcopy(SOURCE_GRID)
        counter = GridPointCounter(grid)
        grid[0][0] = 50
        self.assertEqual(counter.count(5), 5)

    def test_bad_input(self):
        for grid in BAD_GRIDS:
            with self.subTest(grid=grid), self.assertRaises(ValueError):
                GridPointCounter(grid)
        for q in ("5", 2.5, None, True):
            with self.subTest(q=q), self.assertRaises(ValueError):
                GridPointCounter([[1]]).count(q)

    def test_random_against_brute_force(self):
        rng = random.Random(33)
        for _ in range(300):
            grid = random_grid(rng)
            counter = GridPointCounter(grid)
            for q in range(0, 12):
                self.assertEqual(counter.count(q), brute(grid, q))


class SmallestQueriesTest(unittest.TestCase):
    def test_source_grid(self):
        self.assertEqual(smallest_queries(SOURCE_GRID), [[2, 3, 4], [3, 6, 8], [4, 6, 6]])

    def test_low_cell_behind_a_wall(self):
        self.assertEqual(smallest_queries([[4, 1, 7, 2]]), [[5, 5, 8, 8]])

    def test_bad_input(self):
        for grid in BAD_GRIDS:
            with self.subTest(grid=grid), self.assertRaises(ValueError):
                smallest_queries(grid)

    def test_random_against_brute_force(self):
        rng = random.Random(34)
        for _ in range(300):
            grid = random_grid(rng)
            cells = [q for row in smallest_queries(grid) for q in row]
            self.assertEqual(len(cells), len(grid) * len(grid[0]))
            for q in range(0, 12):
                self.assertEqual(sum(need <= q for need in cells), brute(grid, q))


class PointsFromStartsTest(unittest.TestCase):
    def test_source_grid(self):
        requests = [(0, 0, 5), (2, 2, 5), (2, 2, 6), (1, 2, 7), (1, 2, 8), (0, 0, 2)]
        self.assertEqual(points_from_starts(SOURCE_GRID, requests), [5, 1, 8, 0, 9, 1])

    def test_negative_values_and_ties(self):
        grid = [[-2, 0, -2], [-2, 0, -3]]
        requests = [(0, 0, 0), (0, 2, 0), (0, 0, 1), (0, 1, 0), (1, 2, -2), (0, 2, -2)]
        self.assertEqual(points_from_starts(grid, requests), [2, 2, 6, 0, 1, 0])

    def test_no_requests(self):
        self.assertEqual(points_from_starts(SOURCE_GRID, []), [])

    def test_bad_input(self):
        for grid in BAD_GRIDS:
            with self.subTest(grid=grid), self.assertRaises(ValueError):
                points_from_starts(grid, [])
        bad = [(-1, 0, 5), (0, -1, 5), (3, 0, 5), (0, 3, 5), (0, 0), (0, 0, "5"), (0, 0.0, 5), 7]
        for request in bad:
            with self.subTest(request=request), self.assertRaises(ValueError):
                points_from_starts(SOURCE_GRID, [request])

    def test_random_against_brute_force(self):
        rng = random.Random(35)
        for _ in range(500):
            grid = random_grid(rng)
            requests = [
                (rng.randrange(len(grid)), rng.randrange(len(grid[0])), rng.randint(0, 11))
                for _ in range(rng.randint(1, 8))
            ]
            expected = [brute(grid, q, (r, c)) for r, c, q in requests]
            self.assertEqual(points_from_starts(grid, requests), expected)


if __name__ == "__main__":
    unittest.main()
