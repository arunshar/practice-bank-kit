"""Tests for a127. Run: practicebank test a127 --target solution"""

import copy
import random
import unittest

from solution import (
    min_steps_from_any_start,
    min_steps_to_treasure,
    min_steps_with_crossings,
    shortest_route,
)

EXAMPLE_1 = ["OOOD", "DDOO", "OOOD", "ODDD", "XOOO"]
EXAMPLE_2 = ["OD", "DX"]
TWO_STARTS = ["SDX", "ODO", "OOS"]


def brute_force(grid, starts, crossings=0):
    """Try every route that never repeats a cell. Return the fewest steps."""
    best = -1

    def walk(row, col, left, steps, used):
        nonlocal best
        if not (0 <= row < len(grid) and 0 <= col < len(grid[0])):
            return
        if (row, col) in used:
            return
        if grid[row][col] == "D":
            left -= 1
            if left < 0:
                return
        if grid[row][col] == "X":
            if best == -1 or steps < best:
                best = steps
            return
        used.add((row, col))
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            walk(row + dr, col + dc, left, steps + 1, used)
        used.remove((row, col))

    for row, col in starts:
        walk(row, col, crossings, 0, set())
    return best


def relaxed_steps(grid, crossings):
    """Relax every (cell, crossings used) distance until nothing changes."""
    rows, cols = len(grid), len(grid[0])
    far = float("inf")
    dist = {(r, c, k): far for r in range(rows) for c in range(cols)
            for k in range(crossings + 1)}
    dist[0, 0, 0] = 0
    changed = True
    while changed:
        changed = False
        for r, c, k in dist:
            before = k - (grid[r][c] == "D")
            for near in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
                steps = dist.get((*near, before), far) + 1
                if steps < dist[r, c, k]:
                    dist[r, c, k] = steps
                    changed = True
    best = min(steps for (r, c, _), steps in dist.items() if grid[r][c] == "X")
    return -1 if best == far else best


def random_grid(rng, max_rows=4, max_cols=4):
    """Return a random grid with a safe first cell and exactly one X."""
    rows, cols = rng.randint(1, max_rows), rng.randint(1, max_cols)
    danger = rng.choice([0.1, 0.3, 0.5, 0.7])
    grid = [
        ["D" if rng.random() < danger else "O" for _ in range(cols)]
        for _ in range(rows)
    ]
    grid[0][0] = "O"
    grid[rng.randrange(rows)][rng.randrange(cols)] = "X"
    return grid


def snake_grid(rows, cols):
    """Return a one-corridor maze and its route length. rows must be odd."""
    grid = [["O"] * cols for _ in range(rows)]
    for r in range(1, rows, 2):
        grid[r] = ["D"] * cols
        grid[r][cols - 1 if r % 4 == 1 else 0] = "O"
    grid[rows - 1][cols - 1 if rows % 4 == 1 else 0] = "X"
    open_cells = sum(row.count("O") for row in grid) + 1
    return grid, open_cells - 1


class TestMinSteps(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(min_steps_to_treasure(EXAMPLE_1), 8)
        self.assertEqual(min_steps_to_treasure(EXAMPLE_2), -1)
        self.assertEqual(min_steps_to_treasure(["X"]), 0)

    def test_treasure_on_first_cell_of_larger_grid(self):
        self.assertEqual(min_steps_to_treasure(["XO", "OO"]), 0)

    def test_single_row_and_single_column(self):
        self.assertEqual(min_steps_to_treasure(["OOOX"]), 3)
        self.assertEqual(min_steps_to_treasure(["O", "O", "X"]), 2)
        self.assertEqual(min_steps_to_treasure(["ODX"]), -1)

    def test_route_must_go_up_and_left(self):
        up = ["ODXO", "ODDO", "OOOO"]
        self.assertEqual(min_steps_to_treasure(up), 8)
        left = ["OOO", "DDO", "XOO"]
        self.assertEqual(min_steps_to_treasure(left), 6)

    def test_edges_do_not_wrap(self):
        # A negative index would jump to the last row or column.
        self.assertEqual(min_steps_to_treasure(["ODX"]), -1)
        self.assertEqual(min_steps_to_treasure(["O", "D", "X"]), -1)
        self.assertEqual(min_steps_to_treasure(["OOOX"]), 3)

    def test_corner_contact_blocks(self):
        self.assertEqual(min_steps_to_treasure(["OOD", "ODO", "DOX"]), -1)

    def test_rows_as_lists_and_grid_unchanged(self):
        grid = [list(row) for row in EXAMPLE_1]
        before = copy.deepcopy(grid)
        self.assertEqual(min_steps_to_treasure(grid), 8)
        shortest_route(grid)
        min_steps_with_crossings(grid, 1)
        self.assertEqual(grid, before)

    def test_long_corridor(self):
        grid, expected = snake_grid(101, 100)
        self.assertGreater(expected, 5000)
        self.assertEqual(min_steps_to_treasure(grid), expected)
        self.assertEqual(len(shortest_route(grid)), expected + 1)
        self.assertEqual(min_steps_with_crossings(grid, 0), expected)

    def test_large_open_grid(self):
        grid = ["O" * 200 for _ in range(199)] + ["O" * 199 + "X"]
        self.assertEqual(min_steps_to_treasure(grid), 398)

    def test_random_against_brute_force(self):
        rng = random.Random(127)
        answers = set()
        for _ in range(500):
            grid = random_grid(rng)
            expected = brute_force(grid, [(0, 0)])
            answers.add(expected)
            self.assertEqual(min_steps_to_treasure(grid), expected, grid)
        self.assertIn(-1, answers)
        self.assertIn(0, answers)


class TestBadInput(unittest.TestCase):
    def test_bad_grids(self):
        bad = {
            "empty": [],
            "empty row": [""],
            "ragged": ["OO", "X"],
            "ragged longer": ["O", "OX"],
            "danger first": ["DX"],
            "no treasure": ["OO"],
            "two treasures": ["OXX"],
            "lowercase": ["ox"],
            "start letter": ["SX"],
            "digit": ["0X"],
            "two letters in a cell": [["OD", "X"]],
            "empty cell": [["O", "", "X"]],
            "not a string": [["O", 1, "X"]],
            "row is a number": [5],
            "grid is a string": "OX",
            "grid is None": None,
        }
        for name, grid in bad.items():
            with self.subTest(name):
                with self.assertRaises(ValueError):
                    min_steps_to_treasure(grid)
                with self.assertRaises(ValueError):
                    shortest_route(grid)
                with self.assertRaises(ValueError):
                    min_steps_with_crossings(grid, 1)

    def test_bad_grids_for_many_starts(self):
        for grid in ([], ["SO"], ["OX"], ["SX", "O"], ["SxX"]):
            with self.subTest(grid=grid):
                with self.assertRaises(ValueError):
                    min_steps_from_any_start(grid)

    def test_bad_crossings(self):
        for value in (-1, True, 1.0, "1", None):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    min_steps_with_crossings(["OX"], value)


class TestRoute(unittest.TestCase):
    def assert_valid(self, grid, route):
        self.assertEqual(route[0], (0, 0))
        self.assertEqual(grid[route[-1][0]][route[-1][1]], "X")
        for row, col in route:
            self.assertTrue(0 <= row < len(grid) and 0 <= col < len(grid[0]))
            self.assertNotEqual(grid[row][col], "D")
        for (r1, c1), (r2, c2) in zip(route, route[1:]):
            self.assertEqual(abs(r1 - r2) + abs(c1 - c2), 1)

    def test_examples(self):
        self.assertEqual(
            shortest_route(EXAMPLE_1),
            [(0, 0), (0, 1), (0, 2), (1, 2), (2, 2),
             (2, 1), (2, 0), (3, 0), (4, 0)],
        )
        self.assertEqual(shortest_route(EXAMPLE_2), [])
        self.assertEqual(shortest_route(["X"]), [(0, 0)])

    def test_random(self):
        rng = random.Random(128)
        for _ in range(300):
            grid = random_grid(rng)
            expected = brute_force(grid, [(0, 0)])
            route = shortest_route(grid)
            self.assertEqual(len(route) - 1, expected, grid)
            if route:
                self.assert_valid(grid, route)


class TestManyStarts(unittest.TestCase):
    def test_example(self):
        self.assertEqual(min_steps_from_any_start(TWO_STARTS), 2)

    def test_small_cases(self):
        self.assertEqual(min_steps_from_any_start(["SX"]), 1)
        self.assertEqual(min_steps_from_any_start(["SDX"]), -1)
        self.assertEqual(min_steps_from_any_start(["XOOSOX"]), 2)

    def test_top_left_is_not_special(self):
        self.assertEqual(min_steps_from_any_start(["DSOX"]), 2)
        self.assertEqual(min_steps_from_any_start(["OXOOS"]), 3)

    def test_start_inside_a_wall_and_a_walk_over_another_start(self):
        self.assertEqual(min_steps_from_any_start(["DDD", "DSD", "DDX"]), -1)
        self.assertEqual(min_steps_from_any_start(["SSSX"]), 1)

    def test_random(self):
        rng = random.Random(129)
        for _ in range(300):
            rows, cols = rng.randint(1, 3), rng.randint(2, 4)
            grid = [[rng.choice("OODDSX") for _ in range(cols)]
                    for _ in range(rows)]
            grid[0][0], grid[-1][-1] = "S", "X"
            starts = [(r, c) for r in range(rows) for c in range(cols)
                      if grid[r][c] == "S"]
            self.assertEqual(
                min_steps_from_any_start(grid), brute_force(grid, starts), grid
            )


class TestCrossings(unittest.TestCase):
    def test_example(self):
        self.assertEqual(min_steps_with_crossings(EXAMPLE_1, 0), 8)
        self.assertEqual(min_steps_with_crossings(EXAMPLE_1, 1), 4)

    def test_exact_budget(self):
        grid = ["ODDX"]
        self.assertEqual(min_steps_with_crossings(grid, 1), -1)
        self.assertEqual(min_steps_with_crossings(grid, 2), 3)

    def test_zero_steps_and_huge_budget(self):
        self.assertEqual(min_steps_with_crossings(["X"], 0), 0)
        self.assertEqual(min_steps_with_crossings(["OX"], 0), 1)
        self.assertEqual(min_steps_with_crossings(EXAMPLE_1, 10**18), 4)

    def test_later_visit_with_more_crossings_left(self):
        # The quick way to (0, 2) spends the crossing that (0, 4) needs.
        grid = ["ODOODOX", "OOODDDD"]
        self.assertEqual(min_steps_with_crossings(grid, 1), 8)
        self.assertEqual(min_steps_with_crossings(grid, 2), 6)

    def test_random(self):
        rng = random.Random(130)
        for _ in range(500):
            grid = random_grid(rng)
            for crossings in range(4):
                self.assertEqual(
                    min_steps_with_crossings(grid, crossings),
                    brute_force(grid, [(0, 0)], crossings),
                    (grid, crossings),
                )

    def test_budget_one_below_a_direct_route(self):
        # Every cell between the start and the treasure is dangerous.
        grid = ["ODD", "DDD", "DDX"]
        self.assertEqual(min_steps_with_crossings(grid, 3), 4)
        self.assertEqual(min_steps_with_crossings(grid, 2), -1)

    def test_larger_grids_against_repeated_relaxation(self):
        rng = random.Random(1270)
        for _ in range(120):
            grid = random_grid(rng, 7, 7)
            for crossings in (0, 1, 2, 5):
                self.assertEqual(
                    min_steps_with_crossings(grid, crossings),
                    relaxed_steps(grid, crossings),
                    (grid, crossings),
                )


if __name__ == "__main__":
    unittest.main()
