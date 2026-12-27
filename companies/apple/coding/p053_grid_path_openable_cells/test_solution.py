"""Tests for p053: shortest grid path when blocked cells can open."""

import random
import unittest
from itertools import combinations

from solution import (
    UNREACHABLE,
    OpeningGrid,
    fewest_clears,
    shortest_steps,
    shortest_steps_from_text,
    shortest_steps_with_clearing,
)

WALL = [[0, 0, 0],
        [1, 1, 0],
        [0, 0, 0]]
CORNERS = [[0, 1],
           [1, 0]]
TWO_WALLS = [[0, 1, 1, 0, 0],
             [0, 1, 0, 1, 0],
             [0, 0, 0, 1, 0]]


def slow_steps(grid, start, target, diagonal=False):
    """Relax all cells again and again until no distance changes."""
    rows, columns = len(grid), len(grid[0])
    if grid[start[0]][start[1]] or grid[target[0]][target[1]]:
        return -1
    best = {start: 0}
    changed = True
    while changed:
        changed = False
        for r in range(rows):
            for c in range(columns):
                if grid[r][c]:
                    continue
                for dr in (-1, 0, 1):
                    for dc in (-1, 0, 1):
                        if not diagonal and abs(dr) + abs(dc) != 1:
                            continue
                        near = best.get((r + dr, c + dc))
                        if near is None:
                            continue
                        if near + 1 < best.get((r, c), 10 ** 9):
                            best[(r, c)] = near + 1
                            changed = True
    return best.get(target, -1)


def slow_clearing(grid, start, target, limit, diagonal=False):
    """Try every set of at most limit blocked cells."""
    walls = [(r, c) for r, row in enumerate(grid)
             for c, value in enumerate(row) if value]
    answers = []
    for size in range(min(limit, len(walls)) + 1):
        for chosen in combinations(walls, size):
            opened = [list(row) for row in grid]
            for r, c in chosen:
                opened[r][c] = 0
            steps = slow_steps(opened, start, target, diagonal)
            if steps >= 0:
                answers.append(steps)
    return min(answers, default=-1)


def random_case(rng, largest, share=None):
    rows, columns = rng.randint(1, largest), rng.randint(1, largest)
    share = rng.choice([0.2, 0.4, 0.6]) if share is None else share
    grid = [[int(rng.random() < share) for _ in range(columns)]
            for _ in range(rows)]
    start = (rng.randrange(rows), rng.randrange(columns))
    target = (rng.randrange(rows), rng.randrange(columns))
    return grid, start, target


def serpentine(rows, columns):
    """One corridor that visits every even row and turns at alternating ends."""
    grid = []
    for r in range(rows):
        row = [0] * columns
        if r % 2:
            row = [1] * columns
            row[-1 if r % 4 == 1 else 0] = 0
        grid.append(row)
    return grid


class ShortestSteps(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(shortest_steps(WALL, (0, 0), (2, 0)), 6)
        self.assertEqual(shortest_steps(CORNERS, (0, 0), (1, 1)), UNREACHABLE)
        self.assertEqual(shortest_steps(WALL, (1, 2), (1, 2)), 0)

    def test_unreachable_is_minus_one(self):
        self.assertEqual(UNREACHABLE, -1)

    def test_single_cell(self):
        self.assertEqual(shortest_steps([[0]], (0, 0), (0, 0)), 0)
        self.assertEqual(shortest_steps([[1]], (0, 0), (0, 0)), UNREACHABLE)

    def test_blocked_ends(self):
        self.assertEqual(shortest_steps([[1, 0]], (0, 0), (0, 1)), UNREACHABLE)
        self.assertEqual(shortest_steps([[0, 1]], (0, 0), (0, 1)), UNREACHABLE)

    def test_no_wrap_between_rows(self):
        grid = [[0, 0, 0], [1, 1, 1], [0, 0, 0]]
        self.assertEqual(shortest_steps(grid, (0, 2), (2, 0)), UNREACHABLE)
        self.assertEqual(shortest_steps([[0, 0], [0, 0]], (0, 1), (1, 0)), 2)

    def test_line_grids(self):
        self.assertEqual(shortest_steps([[0] * 7], (0, 6), (0, 0)), 6)
        self.assertEqual(shortest_steps([[0]] * 7, (0, 0), (6, 0)), 6)

    def test_diagonal_moves(self):
        self.assertEqual(shortest_steps(CORNERS, (0, 0), (1, 1), True), 1)
        self.assertEqual(shortest_steps([[0] * 5] * 3, (0, 0), (2, 4), True), 4)

    def test_long_corridor(self):
        # The route covers 51 full rows and the 50 gaps between them.
        grid = serpentine(101, 100)
        self.assertEqual(
            shortest_steps(grid, (0, 0), (100, 99)), 51 * 100 + 50 - 1)

    def test_input_is_unchanged(self):
        grid = [row[:] for row in WALL]
        shortest_steps(grid, (0, 0), (2, 0))
        shortest_steps_with_clearing(grid, (0, 0), (2, 0), 1)
        fewest_clears(grid, (0, 0), (2, 0))
        OpeningGrid(grid, (0, 0)).open_cell((1, 0))
        self.assertEqual(grid, WALL)

    def test_bad_grids(self):
        for grid in ([], [[]], [[0, 0], [0]], [[0, 2]], [[0, -1]],
                     None, 5, [None], [[0], None], ["0"],
                     [["0", "1"]], [[False, 0]], [[0.0, 0]]):
            with self.subTest(grid=grid), self.assertRaises(ValueError):
                shortest_steps(grid, (0, 0), (0, 0))

    def test_bad_cells(self):
        for cell in ((-1, 0), (0, -1), (3, 0), (0, 3), (0,), (0, 0, 0),
                     (0.0, 0), (True, 0), None, 5, "00", {0, 1}):
            with self.subTest(cell=cell):
                with self.assertRaises(ValueError):
                    shortest_steps(WALL, cell, (0, 0))
                with self.assertRaises(ValueError):
                    shortest_steps(WALL, (0, 0), cell)
                with self.assertRaises(ValueError):
                    shortest_steps_with_clearing(WALL, (0, 0), cell, 9)
                with self.assertRaises(ValueError):
                    fewest_clears(WALL, cell, (0, 0))

    def test_random_against_slow(self):
        rng = random.Random(53)
        for _ in range(400):
            grid, start, target = random_case(rng, 6)
            for diagonal in (False, True):
                with self.subTest(grid=grid, start=start, target=target,
                                  diagonal=diagonal):
                    self.assertEqual(
                        shortest_steps(grid, start, target, diagonal),
                        slow_steps(grid, start, target, diagonal))


class TextInput(unittest.TestCase):
    def test_spaced_and_packed_rows(self):
        self.assertEqual(shortest_steps_from_text(
            "3 3\n0 0 0\n1 1 0\n0 0 0\n0 0 2 0\n"), 6)
        self.assertEqual(shortest_steps_from_text(
            "3 3\n000\n110\n000\n\n0 0 2 0"), 6)
        self.assertEqual(shortest_steps_from_text("2 2\n01\n10\n0 0 1 1"), -1)

    def test_bad_text(self):
        for text in ("", "1 1\n0", "1 2\n0\n0 0 0 0", "1 1\n2\n0 0 0 0",
                     "1 1\n0\n0 0 0", "1 1\n0\n0 0 0 1", "1 1\n0\n0 0 -1 0",
                     "0 0\n0 0 0 0", "1 x\n0\n0 0 0 0",
                     "2 1\n0\n0 0 0 0", "1 \u0661\n0\n0 0 0 0"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                shortest_steps_from_text(text)


class Clearing(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(shortest_steps_with_clearing(WALL, (0, 0), (2, 0), 1), 2)
        got = [shortest_steps_with_clearing(TWO_WALLS, (0, 0), (0, 4), limit)
               for limit in range(4)]
        self.assertEqual(got, [UNREACHABLE, 8, 4, 4])

    def test_blocked_ends_cost_a_clear(self):
        grid = [[1, 0, 1]]
        got = [shortest_steps_with_clearing(grid, (0, 0), (0, 2), limit)
               for limit in range(3)]
        self.assertEqual(got, [UNREACHABLE, UNREACHABLE, 2])

    def test_same_blocked_cell_costs_one(self):
        self.assertEqual(
            shortest_steps_with_clearing([[1]], (0, 0), (0, 0), 0), UNREACHABLE)
        self.assertEqual(
            shortest_steps_with_clearing([[1]], (0, 0), (0, 0), 1), 0)

    def test_later_arrival_with_more_left_can_win(self):
        # The quick way to the junction spends the only clear, and the second
        # wall then needs the slower arrival that spent nothing.
        grid = [[0, 1, 0, 1, 0],
                [0, 1, 0, 1, 1],
                [0, 0, 0, 1, 1]]
        self.assertEqual(shortest_steps_with_clearing(grid, (0, 0), (0, 4), 1), 8)

    def test_limit_one_below_the_direct_cost(self):
        # The direct route costs 3 clears, both blocked ends included. A limit of
        # 2 must use the detour, and it must not take the direct answer.
        grid = [[1, 1, 1],
                [0, 0, 0]]
        got = [shortest_steps_with_clearing(grid, (0, 0), (0, 2), limit)
               for limit in range(4)]
        self.assertEqual(got, [UNREACHABLE, UNREACHABLE, 4, 2])

    def test_huge_limit(self):
        grid = [[1] * 60 for _ in range(60)]
        self.assertEqual(
            shortest_steps_with_clearing(grid, (0, 0), (59, 59), 10 ** 9), 118)
        self.assertEqual(
            shortest_steps_with_clearing(grid, (0, 0), (59, 59), 119), 118)
        self.assertEqual(
            shortest_steps_with_clearing(grid, (0, 0), (59, 59), 118),
            UNREACHABLE)
        self.assertEqual(shortest_steps_with_clearing(
            grid, (0, 0), (59, 59), 10 ** 9, True), 59)

    def test_bad_limit(self):
        for limit in (-1, 1.0, True, None):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                shortest_steps_with_clearing(WALL, (0, 0), (2, 0), limit)

    def test_random_against_slow(self):
        rng = random.Random(530)
        for _ in range(250):
            grid, start, target = random_case(rng, 4)
            if sum(map(sum, grid)) > 8:
                continue
            limit = rng.randint(0, 3)
            diagonal = rng.random() < 0.3
            with self.subTest(grid=grid, start=start, target=target,
                              limit=limit, diagonal=diagonal):
                self.assertEqual(
                    shortest_steps_with_clearing(
                        grid, start, target, limit, diagonal),
                    slow_clearing(grid, start, target, limit, diagonal))


class FewestClears(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(fewest_clears(WALL, (0, 0), (2, 0)), 0)
        self.assertEqual(fewest_clears(TWO_WALLS, (0, 0), (0, 4)), 1)
        self.assertEqual(fewest_clears([[1]], (0, 0), (0, 0)), 1)
        self.assertEqual(fewest_clears([[1, 1, 1]], (0, 0), (0, 2)), 3)
        self.assertEqual(fewest_clears(CORNERS, (0, 0), (1, 1), True), 0)

    def test_is_the_smallest_workable_limit(self):
        rng = random.Random(5300)
        for _ in range(300):
            grid, start, target = random_case(rng, 7)
            diagonal = rng.random() < 0.3
            limit = 0
            while shortest_steps_with_clearing(
                    grid, start, target, limit, diagonal) == UNREACHABLE:
                limit += 1
            with self.subTest(grid=grid, start=start, target=target):
                self.assertEqual(
                    fewest_clears(grid, start, target, diagonal), limit)


class CellsOpenOverTime(unittest.TestCase):
    def test_example(self):
        routes = OpeningGrid(TWO_WALLS, (0, 0))
        self.assertEqual(routes.steps_to((0, 4)), UNREACHABLE)
        self.assertTrue(routes.open_cell((1, 3)))
        self.assertEqual(routes.steps_to((0, 4)), 8)
        self.assertTrue(routes.open_cell((0, 1)))
        self.assertEqual(routes.steps_to((0, 4)), 8)
        self.assertTrue(routes.open_cell((0, 2)))
        self.assertEqual(routes.steps_to((0, 4)), 4)
        self.assertFalse(routes.open_cell((0, 2)))
        self.assertEqual(routes.steps_to((0, 4)), 4)

    def test_blocked_start_opens(self):
        routes = OpeningGrid([[1, 0, 0]], (0, 0))
        self.assertEqual(routes.steps_to((0, 0)), UNREACHABLE)
        self.assertEqual(routes.steps_to((0, 2)), UNREACHABLE)
        self.assertTrue(routes.open_cell((0, 0)))
        self.assertEqual(routes.steps_to((0, 0)), 0)
        self.assertEqual(routes.steps_to((0, 2)), 2)

    def test_opened_island_joins_later(self):
        routes = OpeningGrid([[0, 1, 1, 0]], (0, 0))
        self.assertTrue(routes.open_cell((0, 2)))
        self.assertEqual(routes.steps_to((0, 2)), UNREACHABLE)
        self.assertTrue(routes.open_cell((0, 1)))
        self.assertEqual(routes.steps_to((0, 3)), 3)

    def test_one_opening_improves_cells_far_away(self):
        # The gap turns a long way round into a short cut for the whole last row.
        grid = [[0, 0, 0, 0, 0], [1, 1, 1, 1, 0], [0, 0, 0, 0, 0]]
        routes = OpeningGrid(grid, (0, 0))
        self.assertEqual([routes.steps_to((2, c)) for c in range(5)],
                         [10, 9, 8, 7, 6])
        routes.open_cell((1, 0))
        self.assertEqual([routes.steps_to((2, c)) for c in range(5)],
                         [2, 3, 4, 5, 6])

    def test_bad_cells(self):
        routes = OpeningGrid(WALL, (0, 0))
        for cell in ((-1, 0), (0, -1), (3, 0), (0, 3)):
            with self.subTest(cell=cell):
                with self.assertRaises(ValueError):
                    routes.open_cell(cell)
                with self.assertRaises(ValueError):
                    routes.steps_to(cell)
                with self.assertRaises(ValueError):
                    OpeningGrid(WALL, cell)

    def test_random_against_slow(self):
        rng = random.Random(53000)
        for _ in range(40):
            grid, start, _ = random_case(rng, 5, 0.7)
            diagonal = rng.random() < 0.3
            routes = OpeningGrid(grid, start, diagonal)
            cells = [(r, c) for r in range(len(grid))
                     for c in range(len(grid[0]))]
            rng.shuffle(cells)
            for r, c in cells:
                self.assertEqual(routes.open_cell((r, c)), grid[r][c] == 1)
                grid[r][c] = 0
                for target in cells:
                    self.assertEqual(
                        routes.steps_to(target),
                        slow_steps(grid, start, target, diagonal))


if __name__ == "__main__":
    unittest.main()
