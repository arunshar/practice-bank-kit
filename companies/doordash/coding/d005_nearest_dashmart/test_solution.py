import copy
import math
import random
import unittest

from solution import (
    OBSTACLE_AS_OPEN,
    OBSTACLE_AS_UNREACHABLE,
    nearest_dashmart_grid,
    nearest_dashmart_queries,
)

TOWN = ["d..x.", ".xx.x", "...d."]


def brute_force(grid, unreachable, as_open):
    """Relax every cell until nothing changes, and use Manhattan distance for obstacles."""
    rows, cols = len(grid), len(grid[0])
    marts = [(r, c) for r in range(rows) for c in range(cols) if grid[r][c] == "d"]
    best = {(r, c): math.inf for r in range(rows) for c in range(cols)}
    for mart in marts:
        best[mart] = 0
    changed = True
    while changed:
        changed = False
        for (r, c), old in list(best.items()):
            if grid[r][c] == "x":
                continue
            near = [best.get(p, math.inf) for p in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1))]
            if min(near) + 1 < old:
                best[r, c] = min(near) + 1
                changed = True
    if as_open:
        for r, c in best:
            if grid[r][c] == "x" and marts:
                best[r, c] = min(abs(r - a) + abs(c - b) for a, b in marts)
    return [[unreachable if best[r, c] == math.inf else best[r, c] for c in range(cols)]
            for r in range(rows)]


class GridExamples(unittest.TestCase):
    def test_example_1_obstacles_as_open(self):
        expected = [[0, 1, 2, 2, -1], [1, 2, 2, 1, 2], [2, 2, 1, 0, 1]]
        self.assertEqual(nearest_dashmart_grid(TOWN), expected)
        self.assertEqual(nearest_dashmart_grid(TOWN, obstacle_rule=OBSTACLE_AS_OPEN), expected)

    def test_example_1_obstacles_as_unreachable(self):
        self.assertEqual(
            nearest_dashmart_grid(TOWN, obstacle_rule=OBSTACLE_AS_UNREACHABLE),
            [[0, 1, 2, -1, -1], [1, -1, -1, 1, -1], [2, 2, 1, 0, 1]])

    def test_example_2_detour(self):
        self.assertEqual(nearest_dashmart_grid(["dx.", ".x.", "..."]),
                         [[0, 1, 6], [1, 2, 5], [2, 3, 4]])

    def test_example_3_no_dashmart(self):
        for rule in (OBSTACLE_AS_OPEN, OBSTACLE_AS_UNREACHABLE):
            self.assertEqual(nearest_dashmart_grid(["x."], obstacle_rule=rule), [[-1, -1]])


class GridEdges(unittest.TestCase):
    def test_empty_shapes(self):
        self.assertEqual(nearest_dashmart_grid([]), [])
        self.assertEqual(nearest_dashmart_grid(["", ""]), [[], []])

    def test_single_cells(self):
        self.assertEqual(nearest_dashmart_grid(["d"]), [[0]])
        self.assertEqual(nearest_dashmart_grid(["."]), [[-1]])
        self.assertEqual(nearest_dashmart_grid(["x"]), [[-1]])

    def test_single_row_and_column(self):
        self.assertEqual(nearest_dashmart_grid(["..d...d"]), [[2, 1, 0, 1, 2, 1, 0]])
        self.assertEqual(nearest_dashmart_grid([".", "d", ".", "."]), [[1], [0], [1], [2]])

    def test_opposite_edges_do_not_touch(self):
        self.assertEqual(nearest_dashmart_grid(["d...", "....", "...."]),
                         [[0, 1, 2, 3], [1, 2, 3, 4], [2, 3, 4, 5]])

    def test_diagonal_gap_does_not_connect(self):
        self.assertEqual(nearest_dashmart_grid(["dx", "x."]), [[0, 1], [1, -1]])

    def test_obstacle_value_ignores_every_obstacle(self):
        # Walking to the neighbor of the last obstacle is not possible, yet it gets a value.
        self.assertEqual(nearest_dashmart_grid(["dxxx."]), [[0, 1, 2, 3, -1]])

    def test_sealed_dashmart_serves_only_obstacles(self):
        # The store in the middle is walled in, so floor cells must use the far store.
        self.assertEqual(nearest_dashmart_grid([".x.", "xdx", ".x.", "..d"]),
                         [[-1, 1, -1], [1, 0, 1], [3, 1, 1], [2, 1, 0]])

    def test_infinity_as_unreachable(self):
        self.assertEqual(
            nearest_dashmart_grid(["dx."], math.inf, OBSTACLE_AS_UNREACHABLE),
            [[0, math.inf, math.inf]])
        self.assertEqual(nearest_dashmart_grid(["dx."], math.inf), [[0, 1, math.inf]])

    def test_list_rows_and_input_not_changed(self):
        grid = [list(row) for row in TOWN]
        before = copy.deepcopy(grid)
        self.assertEqual(nearest_dashmart_grid(grid), nearest_dashmart_grid(TOWN))
        self.assertEqual(grid, before)

    def test_result_rows_are_independent(self):
        result = nearest_dashmart_grid(["..", ".."])
        result[0][0] = 99
        self.assertEqual(result[1][0], -1)

    def test_bad_grids(self):
        for bad in (["d.", "."], [".", "d."], ["D."], ["d "], ["d#"], "d.x", [["d."]], [[""]]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                nearest_dashmart_grid(bad)

    def test_bad_contract(self):
        for value in (0, 1, 7.5, math.nan):
            with self.subTest(value=value), self.assertRaises(ValueError):
                nearest_dashmart_grid(["d"], value)
        with self.assertRaises(ValueError):
            nearest_dashmart_grid(["d"], obstacle_rule="other")

    def test_long_corridor(self):
        # Open rows joined at alternating ends make one route of several thousand steps.
        width, height = 101, 101
        grid = []
        for r in range(height):
            if r % 2 == 0:
                grid.append("." * width)
            elif r % 4 == 1:
                grid.append("x" * (width - 1) + ".")
            else:
                grid.append("." + "x" * (width - 1))
        grid[0] = "d" + grid[0][1:]
        # 51 open rows need 100 steps each, and 50 gaps need 2 steps each.
        expected_last = 51 * 100 + 50 * 2
        result = nearest_dashmart_grid(grid, obstacle_rule=OBSTACLE_AS_UNREACHABLE)
        self.assertEqual(result[100][100], expected_last)

    def test_large_grid_with_many_dashmarts(self):
        size = 300
        grid = ["d" * 150 + "." * 150 for _ in range(size)]
        expected = [0] * 150 + list(range(1, 151))
        self.assertTrue(all(row == expected for row in nearest_dashmart_grid(grid)))


class Queries(unittest.TestCase):
    def test_example(self):
        spots = [(0, 0), (2, 1), (0, 4), (0, 3)]
        self.assertEqual(nearest_dashmart_queries(TOWN, spots), [0, 2, -1, 2])
        self.assertEqual(
            nearest_dashmart_queries(TOWN, spots, obstacle_rule=OBSTACLE_AS_UNREACHABLE),
            [0, 2, -1, -1])

    def test_custom_unreachable(self):
        self.assertEqual(nearest_dashmart_queries(TOWN, [(0, 4)], math.inf), [math.inf])

    def test_empty_and_repeated(self):
        self.assertEqual(nearest_dashmart_queries(TOWN, []), [])
        self.assertEqual(nearest_dashmart_queries([], []), [])
        self.assertEqual(nearest_dashmart_queries(TOWN, [(2, 4), (0, 1), (2, 4)]), [1, 1, 1])

    def test_last_cell_is_valid(self):
        self.assertEqual(nearest_dashmart_queries(["d..", "..."], [(1, 2)]), [3])

    def test_bad_locations(self):
        for spot in ((-1, 0), (0, -1), (3, 0), (0, 5), (1.0, 0), (0, "1"), (True, 0), (0, False)):
            with self.subTest(spot=spot), self.assertRaises(ValueError):
                nearest_dashmart_queries(TOWN, [spot])
        with self.assertRaises(ValueError):
            nearest_dashmart_queries([], [(0, 0)])

    def test_bad_grid(self):
        with self.assertRaises(ValueError):
            nearest_dashmart_queries(["d?"], [])


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(5)
        for _ in range(1500):
            rows, cols = rng.randint(1, 7), rng.randint(1, 7)
            weights = rng.choice([(1, 3, 6), (0, 1, 2), (1, 8, 6), (2, 0, 8)])
            grid = ["".join(rng.choices("dx.", weights, k=cols)) for _ in range(rows)]
            unreachable = rng.choice([-1, -5, math.inf])
            for rule in (OBSTACLE_AS_OPEN, OBSTACLE_AS_UNREACHABLE):
                expected = brute_force(grid, unreachable, rule == OBSTACLE_AS_OPEN)
                self.assertEqual(nearest_dashmart_grid(grid, unreachable, rule), expected, grid)
                spots = [(rng.randrange(rows), rng.randrange(cols)) for _ in range(5)]
                self.assertEqual(nearest_dashmart_queries(grid, spots, unreachable, rule),
                                 [expected[r][c] for r, c in spots], grid)


if __name__ == "__main__":
    unittest.main()
