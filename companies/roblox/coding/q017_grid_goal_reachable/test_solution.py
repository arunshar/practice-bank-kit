"""Tests for q017: can the goal cell be reached on a grid with obstacles."""

import random
import unittest

from solution import GridQueries, can_reach, find_route

GAP = [[0, 0, 0],
       [1, 1, 0],
       [0, 0, 0]]
SEALED = [[0, 0, 0],
          [1, 1, 1],
          [0, 0, 0]]
CORNERS = [[0, 1],
           [1, 0]]
BAD_GRIDS = ([], [[]], [[0, 0], [0]], [[0], [0, 0]], [[0, 2]], [[0, -1]], None,
             5, [None], [[0], None], ["0"], [["0", "1"]], [[False, 0]], [[0.0]])
BAD_CELLS = ((-1, 0), (0, -1), (3, 0), (0, 3), (0,), (0, 0, 0), (0.0, 0),
             (True, 0), None, 5, "00", {0, 1})


def touching(a, b, diagonal):
    dr, dc = abs(a[0] - b[0]), abs(a[1] - b[1])
    return max(dr, dc) == 1 if diagonal else dr + dc == 1


def slow_steps(grid, start, goal, diagonal=False):
    """Fewest moves or -1, found by relaxing all pairs until nothing changes."""
    free = [(r, c) for r, row in enumerate(grid)
            for c, value in enumerate(row) if value == 0]
    if start not in free or goal not in free:
        return -1
    pairs = [(a, b) for a in free for b in free if touching(a, b, diagonal)]
    best = {start: 0}
    changed = True
    while changed:
        changed = False
        for a, b in pairs:
            if a in best and best[a] + 1 < best.get(b, 10 ** 9):
                best[b] = best[a] + 1
                changed = True
    return best.get(goal, -1)


def random_case(rng, largest, share=None):
    rows, columns = rng.randint(1, largest), rng.randint(1, largest)
    share = rng.choice([0.2, 0.4, 0.6]) if share is None else share
    grid = [[int(rng.random() < share) for _ in range(columns)]
            for _ in range(rows)]
    start = (rng.randrange(rows), rng.randrange(columns))
    goal = (rng.randrange(rows), rng.randrange(columns))
    return grid, start, goal


def serpentine(rows, columns):
    """One corridor that fills every even row and turns at alternating ends."""
    grid = []
    for r in range(rows):
        row = [0] * columns
        if r % 2:
            row = [1] * columns
            row[-1 if r % 4 == 1 else 0] = 0
        grid.append(row)
    return grid


class CanReach(unittest.TestCase):
    def test_examples(self):
        self.assertIs(can_reach(GAP, (0, 0), (2, 0)), True)
        self.assertIs(can_reach(SEALED, (0, 0), (2, 0)), False)
        self.assertIs(can_reach(CORNERS, (0, 0), (1, 1)), False)
        self.assertIs(can_reach([[0]], (0, 0), (0, 0)), True)
        self.assertIs(can_reach([[1]], (0, 0), (0, 0)), False)

    def test_same_cell_with_no_free_neighbor(self):
        self.assertIs(can_reach(CORNERS, (0, 0), (0, 0)), True)

    def test_blocked_ends(self):
        self.assertIs(can_reach([[1, 0]], (0, 0), (0, 1)), False)
        self.assertIs(can_reach([[0, 1]], (0, 0), (0, 1)), False)

    def test_no_wrap_between_rows_or_edges(self):
        self.assertIs(can_reach(SEALED, (0, 2), (2, 0)), False)
        self.assertIs(can_reach([[0, 1, 0]], (0, 0), (0, 2)), False)
        self.assertIs(can_reach([[0], [1], [0]], (0, 0), (2, 0)), False)
        grid = [[1, 1, 0], [0, 1, 1]]
        self.assertIs(can_reach(grid, (0, 2), (1, 0)), False)

    def test_every_direction(self):
        grid = [[0] * 3 for _ in range(3)]
        for goal in ((0, 1), (2, 1), (1, 0), (1, 2)):
            walls = [[int((r, c) not in ((1, 1), goal)) for c in range(3)]
                     for r in range(3)]
            with self.subTest(goal=goal):
                self.assertIs(can_reach(walls, (1, 1), goal), True)
                self.assertIs(can_reach(grid, (1, 1), goal), True)

    def test_diagonal_moves(self):
        self.assertIs(can_reach(CORNERS, (0, 0), (1, 1), True), True)
        self.assertIs(can_reach([[1, 0], [0, 1]], (0, 1), (1, 0), True), True)
        self.assertIs(can_reach(SEALED, (0, 0), (2, 0), True), False)

    def test_long_corridor(self):
        # The corridor is far longer than the default recursion limit.
        grid = serpentine(201, 200)
        self.assertIs(can_reach(grid, (0, 0), (200, 199)), True)
        grid[100][100] = 1
        self.assertIs(can_reach(grid, (0, 0), (200, 199)), False)

    def test_large_open_grid(self):
        # Exponential work would never finish here.
        grid = [[0] * 300 for _ in range(300)]
        self.assertIs(can_reach(grid, (0, 0), (299, 299)), True)
        grid[299][298] = grid[298][299] = 1
        self.assertIs(can_reach(grid, (0, 0), (299, 299)), False)

    def test_input_is_unchanged(self):
        grid = [row[:] for row in SEALED]
        can_reach(grid, (0, 0), (2, 0))
        find_route(grid, (0, 0), (2, 0))
        GridQueries(grid).open_cell((1, 1))
        self.assertEqual(grid, SEALED)

    def test_tuples_are_accepted(self):
        self.assertIs(can_reach(((0, 0),), [0, 0], [0, 1]), True)

    def test_bad_grids(self):
        for grid in BAD_GRIDS:
            with self.subTest(grid=grid):
                with self.assertRaises(ValueError):
                    can_reach(grid, (0, 0), (0, 0))
                with self.assertRaises(ValueError):
                    find_route(grid, (0, 0), (0, 0))
                with self.assertRaises(ValueError):
                    GridQueries(grid)

    def test_bad_cells(self):
        for cell in BAD_CELLS:
            with self.subTest(cell=cell):
                for function in (can_reach, find_route):
                    with self.assertRaises(ValueError):
                        function(GAP, cell, (0, 0))
                    with self.assertRaises(ValueError):
                        function(GAP, (0, 0), cell)
                # A bad goal is reported even when the start is blocked.
                with self.assertRaises(ValueError):
                    can_reach(GAP, (1, 0), cell)

    def test_random_against_slow(self):
        rng = random.Random(17)
        for _ in range(400):
            grid, start, goal = random_case(rng, 6)
            for diagonal in (False, True):
                with self.subTest(grid=grid, start=start, goal=goal,
                                  diagonal=diagonal):
                    self.assertIs(can_reach(grid, start, goal, diagonal),
                                  slow_steps(grid, start, goal, diagonal) >= 0)


class FindRoute(unittest.TestCase):
    def check_route(self, grid, start, goal, diagonal, moves):
        route = find_route(grid, start, goal, diagonal)
        if moves < 0:
            self.assertEqual(route, [])
            return
        self.assertEqual(len(route), moves + 1)
        self.assertEqual(route[0], start)
        self.assertEqual(route[-1], goal)
        for r, c in route:
            self.assertEqual(grid[r][c], 0)
        for a, b in zip(route, route[1:]):
            self.assertTrue(touching(a, b, diagonal))

    def test_examples(self):
        self.assertEqual(
            find_route(GAP, (0, 0), (2, 0)),
            [(0, 0), (0, 1), (0, 2), (1, 2), (2, 2), (2, 1), (2, 0)])
        self.assertEqual(find_route(SEALED, (0, 0), (2, 0)), [])
        self.assertEqual(find_route([[0]], (0, 0), (0, 0)), [(0, 0)])
        self.assertEqual(find_route([[1]], (0, 0), (0, 0)), [])
        self.assertEqual(find_route(CORNERS, (0, 0), (1, 1), True),
                         [(0, 0), (1, 1)])

    def test_blocked_ends(self):
        self.assertEqual(find_route([[1, 0]], (0, 0), (0, 1)), [])
        self.assertEqual(find_route([[0, 1]], (0, 0), (0, 1)), [])

    def test_long_corridor(self):
        # The route covers 51 full rows and the 50 gaps between them.
        grid = serpentine(101, 100)
        self.check_route(grid, (0, 0), (100, 99), False, 51 * 100 + 50 - 1)

    def test_random_against_slow(self):
        rng = random.Random(170)
        for _ in range(300):
            grid, start, goal = random_case(rng, 6)
            diagonal = rng.random() < 0.4
            with self.subTest(grid=grid, start=start, goal=goal,
                              diagonal=diagonal):
                self.check_route(grid, start, goal, diagonal,
                                 slow_steps(grid, start, goal, diagonal))


class Queries(unittest.TestCase):
    def test_example(self):
        queries = GridQueries(SEALED)
        self.assertIs(queries.can_reach((0, 0), (2, 0)), False)
        self.assertIs(queries.can_reach((0, 0), (0, 2)), True)
        self.assertIs(queries.open_cell((1, 1)), True)
        self.assertIs(queries.can_reach((0, 0), (2, 0)), True)
        self.assertIs(queries.open_cell((1, 1)), False)

    def test_blocked_cell_does_not_reach_itself(self):
        queries = GridQueries([[1, 0]])
        self.assertIs(queries.can_reach((0, 0), (0, 0)), False)
        self.assertIs(queries.can_reach((0, 1), (0, 1)), True)
        queries.open_cell((0, 0))
        self.assertIs(queries.can_reach((0, 0), (0, 0)), True)
        self.assertIs(queries.can_reach((0, 0), (0, 1)), True)

    def test_later_change_to_the_caller_grid_is_ignored(self):
        grid = [[0, 1, 0]]
        queries = GridQueries(grid)
        grid[0][1] = 0
        self.assertIs(queries.can_reach((0, 0), (0, 2)), False)

    def test_bad_cells(self):
        queries = GridQueries(GAP)
        for cell in BAD_CELLS:
            with self.subTest(cell=cell):
                with self.assertRaises(ValueError):
                    queries.open_cell(cell)
                with self.assertRaises(ValueError):
                    queries.can_reach(cell, (0, 0))
                with self.assertRaises(ValueError):
                    queries.can_reach((0, 0), cell)

    def test_random_against_slow(self):
        rng = random.Random(1700)
        for _ in range(60):
            grid, _, _ = random_case(rng, 5, 0.8)
            diagonal = rng.random() < 0.4
            queries = GridQueries(grid, diagonal)
            cells = [(r, c) for r in range(len(grid))
                     for c in range(len(grid[0]))]
            order = cells[:]
            rng.shuffle(order)
            for r, c in order:
                for _ in range(4):
                    a, b = rng.choice(cells), rng.choice(cells)
                    self.assertIs(queries.can_reach(a, b),
                                  slow_steps(grid, a, b, diagonal) >= 0)
                self.assertIs(queries.open_cell((r, c)), grid[r][c] == 1)
                grid[r][c] = 0


class Adversarial(unittest.TestCase):
    def test_single_row_and_single_column(self):
        for size in (2, 3, 50):
            row = [[0] * size]
            column = [[0] for _ in range(size)]
            for grid, far in ((row, (0, size - 1)), (column, (size - 1, 0))):
                with self.subTest(size=size, far=far):
                    self.assertIs(can_reach(grid, far, (0, 0)), True)
                    self.assertEqual(len(find_route(grid, (0, 0), far)), size)
                    self.assertIs(GridQueries(grid).can_reach((0, 0), far), True)

    def test_diagonal_does_not_wrap_around_an_edge(self):
        # In a flat layout without a border, these cells would look adjacent.
        grid = [[1, 1, 0], [1, 1, 1], [0, 1, 1]]
        self.assertIs(can_reach(grid, (0, 2), (2, 0), True), False)
        self.assertEqual(find_route(grid, (0, 2), (2, 0), True), [])
        self.assertIs(GridQueries(grid, True).can_reach((0, 2), (2, 0)), False)

    def test_opening_cells_of_a_long_corridor(self):
        grid = serpentine(101, 60)
        grid[50][30] = 1
        queries = GridQueries(grid)
        self.assertIs(queries.can_reach((0, 0), (100, 59)), False)
        self.assertIs(queries.open_cell((50, 30)), True)
        self.assertIs(queries.can_reach((0, 0), (100, 59)), True)

    def test_unhashable_and_odd_values_are_rejected(self):
        for grid in ([[[], 0]], [["\u0660", 0]], [[None]], [[10 ** 30]]):
            with self.subTest(grid=grid), self.assertRaises(ValueError):
                can_reach(grid, (0, 0), (0, 0))


if __name__ == "__main__":
    unittest.main()
