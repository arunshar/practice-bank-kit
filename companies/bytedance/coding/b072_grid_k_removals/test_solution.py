import copy
import itertools
import random
import unittest
from collections import deque

from solution import (
    fewest_removals,
    shortest_path,
    shortest_path_with_removals,
    shortest_route_with_removals,
)

DETOUR = [[0, 0, 0],
          [1, 1, 0],
          [0, 0, 0]]
CROSS = [[0, 1],
         [1, 0]]
WALLS = [[0, 1, 0, 0, 0, 1, 0],
         [0, 1, 0, 1, 0, 1, 0],
         [0, 0, 0, 1, 0, 1, 0]]


def simple_paths(rows, cols):
    """List every simple corner-to-corner path of a small grid."""
    found = []

    def extend(path, used):
        row, col = path[-1]
        if (row, col) == (rows - 1, cols - 1):
            found.append(list(path))
            return
        for cell in ((row + 1, col), (row - 1, col),
                     (row, col + 1), (row, col - 1)):
            if (0 <= cell[0] < rows and 0 <= cell[1] < cols
                    and cell not in used):
                path.append(cell)
                used.add(cell)
                extend(path, used)
                used.remove(cell)
                path.pop()

    extend([(0, 0)], {(0, 0)})
    return found


def brute_steps(grid, k, paths):
    """Try every simple path and keep the shortest affordable one."""
    lengths = [len(p) - 1 for p in paths
               if sum(grid[r][c] for r, c in p) <= k]
    return min(lengths) if lengths else -1


def full_state_bfs(grid, k):
    """Reference for larger grids: BFS over all states, with no pruning."""
    rows, cols = len(grid), len(grid[0])
    if grid[0][0] > k:
        return -1
    start = (0, 0, grid[0][0])
    dist = {start: 0}
    queue = deque([start])
    while queue:
        state = queue.popleft()
        row, col, used = state
        if row == rows - 1 and col == cols - 1:
            return dist[state]
        for r, c in ((row + 1, col), (row - 1, col),
                     (row, col + 1), (row, col - 1)):
            if 0 <= r < rows and 0 <= c < cols:
                nxt = (r, c, used + grid[r][c])
                if nxt[2] <= k and nxt not in dist:
                    dist[nxt] = dist[state] + 1
                    queue.append(nxt)
    return -1


def random_grid(rng, rows, cols, density):
    return [[int(rng.random() < density) for _ in range(cols)]
            for _ in range(rows)]


class RouteChecks(unittest.TestCase):
    def assert_route(self, grid, k, expected_steps):
        route = shortest_route_with_removals(grid, k)
        if expected_steps == -1:
            self.assertIsNone(route)
            return
        self.assertIsNotNone(route)
        self.assertEqual(route[0], (0, 0))
        self.assertEqual(route[-1], (len(grid) - 1, len(grid[0]) - 1))
        self.assertEqual(len(route) - 1, expected_steps)
        for (r1, c1), (r2, c2) in zip(route, route[1:]):
            self.assertEqual(abs(r1 - r2) + abs(c1 - c2), 1)
        for r, c in route:
            self.assertTrue(0 <= r < len(grid) and 0 <= c < len(grid[0]))
        self.assertLessEqual(sum(grid[r][c] for r, c in route), k)


class TestExamples(RouteChecks):
    def test_examples(self):
        cases = [
            (DETOUR, 0, 4),
            (CROSS, 0, -1), (CROSS, 1, 2),
            (WALLS, 0, -1), (WALLS, 1, 12), (WALLS, 2, 8),
            ([[0]], 0, 0),
        ]
        for grid, k, expected in cases:
            with self.subTest(grid=grid, k=k):
                self.assertEqual(shortest_path_with_removals(grid, k), expected)
                self.assert_route(grid, k, expected)

    def test_base_question(self):
        self.assertEqual(shortest_path(DETOUR), 4)
        self.assertEqual(shortest_path(CROSS), -1)
        self.assertEqual(shortest_path(WALLS), -1)
        self.assertEqual(shortest_path([[0]]), 0)

    def test_fewest_removals_examples(self):
        self.assertEqual(fewest_removals(DETOUR), 0)
        self.assertEqual(fewest_removals(CROSS), 1)
        self.assertEqual(fewest_removals(WALLS), 1)
        self.assertEqual(fewest_removals([[0]]), 0)


class TestEdges(RouteChecks):
    def test_single_obstacle_cell_is_counted_once(self):
        self.assertEqual(shortest_path([[1]]), -1)
        self.assertEqual(shortest_path_with_removals([[1]], 0), -1)
        self.assertEqual(shortest_path_with_removals([[1]], 1), 0)
        self.assertEqual(fewest_removals([[1]]), 1)
        self.assert_route([[1]], 0, -1)
        self.assert_route([[1]], 1, 0)

    def test_blocked_start_and_target_use_the_budget(self):
        for grid in ([[1, 0, 0]], [[0, 0, 1]]):
            self.assertEqual(shortest_path(grid), -1)
            self.assertEqual(shortest_path_with_removals(grid, 0), -1)
            self.assertEqual(shortest_path_with_removals(grid, 1), 2)
            self.assertEqual(fewest_removals(grid), 1)
        self.assertEqual(shortest_path_with_removals([[1, 0, 1]], 1), -1)
        self.assertEqual(shortest_path_with_removals([[1, 0, 1]], 2), 2)

    def test_exact_budget_on_a_solid_grid(self):
        # Each route of a 3 by 4 grid enters at least 6 cells.
        solid = [[1] * 4 for _ in range(3)]
        self.assertEqual(shortest_path_with_removals(solid, 5), -1)
        self.assertEqual(shortest_path_with_removals(solid, 6), 5)
        self.assertEqual(fewest_removals(solid), 6)
        # Free corners lower the need to 4.
        solid[0][0] = solid[2][3] = 0
        self.assertEqual(shortest_path_with_removals(solid, 3), -1)
        self.assertEqual(shortest_path_with_removals(solid, 4), 5)
        self.assertEqual(fewest_removals(solid), 4)

    def test_huge_budget(self):
        solid = [[1] * 40 for _ in range(40)]
        self.assertEqual(shortest_path_with_removals(solid, 10 ** 9), 78)
        self.assert_route(solid, 10 ** 9, 78)

    def test_moves_left_and_up_are_needed(self):
        snake = [[0, 0, 0, 0, 0],
                 [1, 1, 1, 1, 0],
                 [0, 0, 0, 0, 0],
                 [0, 1, 1, 1, 1],
                 [0, 0, 0, 0, 0]]
        self.assertEqual(shortest_path(snake), 16)
        self.assertEqual(shortest_path_with_removals(snake, 1), 8)
        up = [[0, 1, 0, 0, 0],
              [0, 1, 0, 1, 0],
              [0, 0, 0, 1, 0]]
        self.assertEqual(shortest_path(up), 10)

    def test_no_wraparound_or_diagonal(self):
        # A negative index would let the walker jump over the wall.
        self.assertEqual(shortest_path([[0, 1, 0]]), -1)
        self.assertEqual(shortest_path([[0], [1], [0]]), -1)
        self.assertEqual(
            shortest_path([[0, 0, 1], [1, 1, 0], [0, 0, 0]]), -1)

    def test_long_corridor_is_not_recursive(self):
        corridor = [[0] * 5000]
        self.assertEqual(shortest_path(corridor), 4999)
        self.assert_route(corridor, 0, 4999)
        self.assertEqual(fewest_removals([[1] * 5000]), 5000)

    def test_input_is_not_changed(self):
        grid = copy.deepcopy(WALLS)
        shortest_path(grid)
        shortest_path_with_removals(grid, 1)
        shortest_route_with_removals(grid, 1)
        fewest_removals(grid)
        self.assertEqual(grid, WALLS)


class TestValidation(unittest.TestCase):
    def test_bad_grids(self):
        bad = [[], [[]], [[0, 0], [0]], [[0], [0, 0]], [[0, 2]], [[0, -1]],
               [["0", "0"]], [[0, None]], [[False, 0]], [[0.0, 0]]]
        for grid in bad:
            with self.subTest(grid=grid):
                with self.assertRaises(ValueError):
                    shortest_path(grid)
                with self.assertRaises(ValueError):
                    shortest_path_with_removals(grid, 1)
                with self.assertRaises(ValueError):
                    shortest_route_with_removals(grid, 1)
                with self.assertRaises(ValueError):
                    fewest_removals(grid)

    def test_bad_budgets(self):
        for k in (-1, 1.5, "1", None, True):
            with self.subTest(k=k):
                with self.assertRaises(ValueError):
                    shortest_path_with_removals([[0]], k)
                with self.assertRaises(ValueError):
                    shortest_route_with_removals([[0]], k)


class TestAdversarial(RouteChecks):
    def test_every_grid_up_to_three_by_three(self):
        for rows, cols in ((1, 1), (1, 4), (4, 1), (2, 3), (3, 3)):
            paths = simple_paths(rows, cols)
            for cells in itertools.product((0, 1), repeat=rows * cols):
                grid = [list(cells[r * cols:(r + 1) * cols])
                        for r in range(rows)]
                self.assertEqual(shortest_path(grid),
                                 brute_steps(grid, 0, paths))
                # The range passes the shortcut limit of rows + cols - 1.
                for k in range(rows + cols + 1):
                    expected = brute_steps(grid, k, paths)
                    self.assertEqual(shortest_path_with_removals(grid, k),
                                     expected, (grid, k))
                    self.assert_route(grid, k, expected)

    def test_trap_in_every_orientation(self):
        # The early visit has no budget left, whatever the move order is.
        turned = [row[::-1] for row in WALLS[::-1]]
        for base in (WALLS, turned):
            for grid in (base, [list(row) for row in zip(*base)]):
                for k, expected in ((0, -1), (1, 12), (2, 8)):
                    self.assertEqual(
                        shortest_path_with_removals(grid, k), expected)
                    self.assert_route(grid, k, expected)

    def test_huge_budget_on_a_large_mixed_grid(self):
        grid = random_grid(random.Random(720), 60, 60, 0.5)
        self.assertEqual(shortest_path_with_removals(grid, 10 ** 9), 118)
        self.assert_route(grid, 10 ** 9, 118)


class TestRandom(RouteChecks):
    def test_small_grids_against_all_simple_paths(self):
        rng = random.Random(72)
        shapes = [(r, c) for r in range(1, 5) for c in range(1, 5)]
        paths = {shape: simple_paths(*shape) for shape in shapes}
        for _ in range(1500):
            shape = rng.choice(shapes)
            grid = random_grid(rng, *shape, rng.choice((0.2, 0.5, 0.8)))
            k = rng.randint(0, 8)
            expected = brute_steps(grid, k, paths[shape])
            with self.subTest(grid=grid, k=k):
                self.assertEqual(shortest_path_with_removals(grid, k), expected)
                self.assert_route(grid, k, expected)
                self.assertEqual(shortest_path(grid),
                                 brute_steps(grid, 0, paths[shape]))
                self.assertEqual(
                    fewest_removals(grid),
                    min(sum(grid[r][c] for r, c in p) for p in paths[shape]))

    def test_larger_grids_against_full_state_bfs(self):
        rng = random.Random(1072)
        for _ in range(200):
            rows, cols = rng.randint(5, 12), rng.randint(5, 12)
            grid = random_grid(rng, rows, cols, rng.uniform(0.3, 0.7))
            k = rng.randint(0, 6)
            expected = full_state_bfs(grid, k)
            with self.subTest(grid=grid, k=k):
                self.assertEqual(shortest_path_with_removals(grid, k), expected)
                self.assert_route(grid, k, expected)
                self.assertEqual(fewest_removals(grid) <= k, expected != -1)


if __name__ == "__main__":
    unittest.main()
