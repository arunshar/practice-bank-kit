"""Tests for m025. The checkers and the brute forces live in this file."""
import copy
import random
import tracemalloc
import unittest

from solution import (
    any_route,
    format_route,
    shortest_path_length,
    shortest_route,
    shortest_route_low_memory,
)

ROUTE_FUNCTIONS = (shortest_route, shortest_route_low_memory, any_route)
SHORTEST_FUNCTIONS = (shortest_route, shortest_route_low_memory)

# (grid, length in cells with 8 directions, length in cells with 4 directions)
CASES = [
    ([[0]], 1, 1),
    ([[1]], -1, -1),
    ([], -1, -1),
    ([[]], -1, -1),
    ([[], []], -1, -1),
    ([[0, 1], [1, 0]], 2, -1),
    ([[0, 0], [0, 0]], 2, 3),
    ([[0, 0, 0], [1, 1, 0], [0, 0, 0]], 4, 5),
    ([[0, 0, 0, 0], [1, 1, 1, 0], [0, 0, 0, 0], [0, 1, 1, 1], [0, 0, 0, 0]], 10, 14),
    ([[0, 1, 0], [1, 1, 0], [0, 0, 0]], -1, -1),
    ([[0, 0], [0, 1]], -1, -1),
    ([[1, 0], [0, 0]], -1, -1),
    ([[0, 0, 0, 0]], 4, 4),
    ([[0], [0], [0]], 3, 3),
    ([[0, 0, 1, 0]], -1, -1),
    # Wrapping around an edge through index -1 would give a false route here.
    ([[0, 1, 0], [1, 1, 0], [1, 1, 0]], -1, -1),
    ([[0, 1, 1], [1, 1, 1], [0, 0, 0]], -1, -1),
    # The route has to move left and up.
    (
        [
            [0, 1, 0, 0, 0],
            [0, 1, 0, 1, 0],
            [0, 1, 0, 1, 0],
            [0, 0, 0, 1, 0],
        ],
        10,
        14,
    ),
]


def touches(a, b, directions):
    d_row, d_col = abs(a[0] - b[0]), abs(a[1] - b[1])
    if directions == 4:
        return d_row + d_col == 1
    return max(d_row, d_col) == 1


def brute_all_paths(grid, directions):
    """Try every simple path and keep the smallest number of cells."""
    rows, cols = len(grid), len(grid[0])
    if grid[0][0] or grid[-1][-1]:
        return -1
    cells = [(r, c) for r in range(rows) for c in range(cols) if not grid[r][c]]
    best = [-1]

    def extend(cell, used):
        if cell == (rows - 1, cols - 1):
            if best[0] == -1 or len(used) < best[0]:
                best[0] = len(used)
            return
        for other in cells:
            if other not in used and touches(cell, other, directions):
                extend(other, used | {other})

    extend((0, 0), frozenset({(0, 0)}))
    return best[0]


def brute_relax(grid, directions):
    """Repeat distance updates over all pairs of cells until nothing changes."""
    rows, cols = len(grid), len(grid[0])
    if grid[0][0] or grid[-1][-1]:
        return -1
    cells = [(r, c) for r in range(rows) for c in range(cols) if not grid[r][c]]
    pairs = [(a, b) for a in cells for b in cells if touches(a, b, directions)]
    far = rows * cols + 1
    distance = {cell: far for cell in cells}
    distance[(0, 0)] = 1
    changed = True
    while changed:
        changed = False
        for a, b in pairs:
            if distance[a] + 1 < distance[b]:
                distance[b] = distance[a] + 1
                changed = True
    answer = distance[(rows - 1, cols - 1)]
    return -1 if answer == far else answer


def snake(size):
    """One corridor that fills every second row. Needs size % 4 == 1."""
    grid = [[r % 2] * size for r in range(size)]
    for r in range(1, size, 2):
        grid[r][size - 1 if r % 4 == 1 else 0] = 0
    return grid


class RouteChecks(unittest.TestCase):
    def assert_route(self, grid, route, directions):
        self.assertIsNotNone(route)
        cells = [tuple(cell) for cell in route]
        self.assertEqual(cells[0], (0, 0))
        self.assertEqual(cells[-1], (len(grid) - 1, len(grid[0]) - 1))
        self.assertEqual(len(set(cells)), len(cells), "a cell repeats")
        for r, c in cells:
            self.assertTrue(0 <= r < len(grid) and 0 <= c < len(grid[0]))
            self.assertEqual(grid[r][c], 0)
        for a, b in zip(cells, cells[1:]):
            self.assertTrue(touches(a, b, directions), (a, b))

    def check_grid(self, grid, expected, directions):
        self.assertEqual(shortest_path_length(grid, directions), expected)
        moves = expected if expected == -1 else expected - 1
        self.assertEqual(shortest_path_length(grid, directions, count="moves"), moves)
        for function in ROUTE_FUNCTIONS:
            route = function(grid, directions)
            if expected == -1:
                self.assertIsNone(route, function.__name__)
                continue
            self.assert_route(grid, route, directions)
            if function in SHORTEST_FUNCTIONS:
                self.assertEqual(len(route), expected, function.__name__)


class ExampleTests(RouteChecks):
    def test_cases_in_both_direction_modes(self):
        for grid, eight, four in CASES:
            with self.subTest(grid=grid):
                self.check_grid(grid, eight, 8)
                self.check_grid(grid, four, 4)

    def test_defaults_are_eight_directions_and_cells(self):
        grid = [[0, 1], [1, 0]]
        self.assertEqual(shortest_path_length(grid), 2)
        for function in ROUTE_FUNCTIONS:
            self.assertEqual([tuple(c) for c in function(grid)], [(0, 0), (1, 1)])

    def test_single_cell_has_zero_moves(self):
        self.assertEqual(shortest_path_length([[0]], count="moves"), 0)

    def test_unique_route_with_four_directions(self):
        grid = [[0, 0, 0], [1, 1, 0], [0, 0, 0]]
        expected = [(0, 0), (0, 1), (0, 2), (1, 2), (2, 2)]
        for function in ROUTE_FUNCTIONS:
            self.assertEqual([tuple(c) for c in function(grid, 4)], expected)

    def test_input_is_unchanged(self):
        for grid, _, _ in CASES:
            before = copy.deepcopy(grid)
            shortest_path_length(grid)
            for function in ROUTE_FUNCTIONS:
                function(grid)
            self.assertEqual(grid, before)

    def test_tuple_rows_and_booleans_are_accepted(self):
        self.assertEqual(shortest_path_length(((0, 1), (1, 0))), 2)
        self.assertEqual(shortest_path_length([[False, True], [True, False]]), 2)


class FormatTests(unittest.TestCase):
    def test_text(self):
        self.assertEqual(format_route([(0, 0)]), "(0,0)")
        self.assertEqual(format_route([(0, 0), (1, 1)]), "(0,0) -> (1,1)")
        self.assertEqual(format_route([(0, 9), (0, 10)]), "(0,9) -> (0,10)")
        self.assertEqual(format_route(None), "no route")

    def test_works_on_a_computed_route(self):
        self.assertEqual(format_route(shortest_route([[0, 1], [1, 0]])), "(0,0) -> (1,1)")

    def test_bad_routes(self):
        for route in ([], [(-1, 0)], [(0, 0), (0, -1)]):
            with self.subTest(route=route), self.assertRaises(ValueError):
                format_route(route)


class ValidationTests(unittest.TestCase):
    def test_malformed_grids(self):
        bad = [
            [[0, 0], [0]],
            [[0], [0, 0]],
            [[], [0]],
            [[0, 2], [0, 0]],
            [[0, -1], [0, 0]],
            [["0", "0"], ["0", "0"]],
            [[0, None], [0, 0]],
            [["\u0660"]],  # A zero digit from another script is still text.
            [[float("nan")]],
            [[1, 5], [0, 0]],  # The start is blocked, and the entry is still bad.
        ]
        for grid in bad:
            for function in (shortest_path_length,) + ROUTE_FUNCTIONS:
                with self.subTest(grid=grid, f=function.__name__):
                    with self.assertRaises(ValueError):
                        function(grid)

    def test_bad_directions(self):
        for directions in (0, -1, -4, 5, 6, None, True, "8", [8]):
            for function in (shortest_path_length,) + ROUTE_FUNCTIONS:
                with self.subTest(directions=directions, f=function.__name__):
                    with self.assertRaises(ValueError):
                        function([[0]], directions)

    def test_bad_count_mode(self):
        for mode in ("edges", "", None):
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                shortest_path_length([[0]], count=mode)


class ShapeTests(RouteChecks):
    def test_tall_and_wide_grids_with_a_detour(self):
        # Mixing up rows and columns in a flat index breaks on these shapes.
        wide = [
            [0, 0, 0, 1, 0, 0, 0],
            [1, 1, 0, 1, 0, 1, 0],
            [1, 1, 0, 0, 0, 1, 0],
        ]
        tall = [list(column) for column in zip(*wide)]
        for grid in (wide, tall):
            with self.subTest(grid=grid):
                self.check_grid(grid, brute_all_paths(grid, 8), 8)
                self.check_grid(grid, 13, 4)

    def test_goal_beside_the_start_in_one_line(self):
        for grid in ([[0, 0]], [[0], [0]]):
            for directions in (4, 8):
                with self.subTest(grid=grid, directions=directions):
                    self.check_grid(grid, 2, directions)


class LargeTests(RouteChecks):
    def test_long_corridor_is_not_limited_by_recursion(self):
        self.check_grid([[0] * 5000], 5000, 8)
        self.check_grid([[0] for _ in range(5000)], 5000, 4)

    def test_snake(self):
        size = 41
        grid = snake(size)
        four = 21 * size + 20  # 21 open rows and 20 connecting cells
        # With diagonals each of the 20 turns skips the last cell of one row
        # and the first cell of the next one.
        self.check_grid(grid, four, 4)
        self.check_grid(grid, four - 40, 8)

    def test_open_square(self):
        grid = [[0] * 150 for _ in range(150)]
        self.check_grid(grid, 150, 8)
        self.check_grid(grid, 299, 4)

    def test_low_memory_limit(self):
        grid = [[0] * 300 for _ in range(300)]
        tracemalloc.start()
        try:
            base = tracemalloc.get_traced_memory()[0]
            route = shortest_route_low_memory(grid)
            peak = tracemalloc.get_traced_memory()[1] - base
        finally:
            tracemalloc.stop()
        self.assert_route(grid, route, 8)
        self.assertEqual(len(route), 300)
        self.assertLess(peak, 2_000_000)


class RandomTests(RouteChecks):
    def test_small_grids_against_every_simple_path(self):
        rng = random.Random(1091)
        for _ in range(300):
            rows, cols = rng.randint(1, 3), rng.randint(1, 4)
            blocked = rng.choice((0.2, 0.35, 0.5))
            grid = [[int(rng.random() < blocked) for _ in range(cols)] for _ in range(rows)]
            if rng.random() < 0.8:
                grid[0][0] = grid[-1][-1] = 0
            for directions in (4, 8):
                with self.subTest(grid=grid, directions=directions):
                    self.check_grid(grid, brute_all_paths(grid, directions), directions)

    def test_medium_grids_against_repeated_updates(self):
        rng = random.Random(25)
        found = {-1: 0, 1: 0}
        for _ in range(250):
            rows, cols = rng.randint(1, 8), rng.randint(1, 8)
            blocked = rng.choice((0.15, 0.3, 0.45))
            grid = [[int(rng.random() < blocked) for _ in range(cols)] for _ in range(rows)]
            grid[0][0] = grid[-1][-1] = 0
            for directions in (4, 8):
                expected = brute_relax(grid, directions)
                found[-1 if expected == -1 else 1] += 1
                with self.subTest(grid=grid, directions=directions):
                    self.check_grid(grid, expected, directions)
        # Both outcomes must be common, or the test would prove little.
        self.assertGreater(min(found.values()), 50)


if __name__ == "__main__":
    unittest.main()
