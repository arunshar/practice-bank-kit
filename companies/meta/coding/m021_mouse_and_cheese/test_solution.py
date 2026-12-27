import copy
import random
import unittest
from itertools import combinations

from solution import (
    best_moves,
    collect_all_hidden,
    find_cheese,
    find_cheese_turning,
    max_reward,
    max_reward_any_direction,
    max_reward_hidden,
    min_cost_any_direction,
)

STEP = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}
OPEN = [[0, 2, 1], [4, 1, 6], [3, 0, 2]]
WALLED = [[0, 2, 1], [4, None, 6], [3, 0, 2]]


class FakeMouse:
    """A hidden grid that pays each cell once and rejects illegal steps."""

    def __init__(self, grid, thin_walls=()):
        self.grid = grid
        self.thin = {frozenset(pair) for pair in thin_walls}
        self.pos = (0, 0)
        self.paid = {(0, 0)}
        self.moves = 0
        self.checks = 0

    def _target(self, direction):
        dr, dc = STEP[direction]
        r, c = self.pos[0] + dr, self.pos[1] + dc
        if not (0 <= r < len(self.grid) and 0 <= c < len(self.grid[0])):
            return None
        if self.grid[r][c] is None or frozenset((self.pos, (r, c))) in self.thin:
            return None
        return (r, c)

    def can_move(self, direction):
        self.checks += 1
        return self._target(direction) is not None

    def move(self, direction):
        target = self._target(direction)
        if target is None:
            raise AssertionError("the mouse walked into a wall")
        self.moves += 1
        self.pos = target
        if target in self.paid:
            return 0
        self.paid.add(target)
        return self.grid[target[0]][target[1]]


def brute_paths(grid, thin_walls=()):
    """Return (total, moves) for every legal right/down path."""
    thin = {frozenset(pair) for pair in thin_walls}
    rows, cols = len(grid), len(grid[0])
    found = []
    steps = rows + cols - 2
    for downs in combinations(range(steps), rows - 1):
        moves = "".join("D" if i in downs else "R" for i in range(steps))
        cells = [(0, 0)]
        for m in moves:
            cells.append((cells[-1][0] + STEP[m][0], cells[-1][1] + STEP[m][1]))
        if any(grid[r][c] is None for r, c in cells):
            continue
        if any(frozenset(pair) in thin for pair in zip(cells, cells[1:])):
            continue
        found.append((sum(grid[r][c] for r, c in cells), moves))
    return found


def brute_best(grid, thin_walls=()):
    found = brute_paths(grid, thin_walls)
    return max(total for total, _ in found) if found else None


def brute_any_direction(grid):
    rows, cols = len(grid), len(grid[0])
    totals = []

    def grow(path):
        r, c = path[-1]
        if not (0 <= r < rows and 0 <= c < cols) or grid[r][c] is None:
            return
        if path[-1] in path[:-1]:
            return
        if path[-1] == (rows - 1, cols - 1):
            totals.append(sum(grid[a][b] for a, b in path))
            return
        for dr, dc in STEP.values():
            grow(path + [(r + dr, c + dc)])

    grow([(0, 0)])
    return max(totals) if totals else None


def reachable(grid, thin_walls=(), directions="UDLR"):
    probe = FakeMouse(grid, thin_walls)
    seen, todo = {(0, 0)}, [(0, 0)]
    while todo:
        cell = todo.pop()
        for d in directions:
            probe.pos = cell
            nxt = probe._target(d)
            if nxt is not None and nxt not in seen:
                seen.add(nxt)
                todo.append(nxt)
    return seen


def reachable_from(grid, start, thin_walls=()):
    probe = FakeMouse(grid, thin_walls)
    seen, todo = {start}, [start]
    while todo:
        cell = todo.pop()
        for d in STEP:
            probe.pos = cell
            nxt = probe._target(d)
            if nxt is not None and nxt not in seen:
                seen.add(nxt)
                todo.append(nxt)
    return seen


def random_grid(rng, max_side, low=-5, high=9, wall=0.2):
    rows, cols = rng.randint(1, max_side), rng.randint(1, max_side)
    return [
        [None if rng.random() < wall else rng.randint(low, high) for _ in range(cols)]
        for _ in range(rows)
    ]


def random_thin_walls(rng, grid, chance=0.15):
    walls = []
    for r in range(len(grid)):
        for c in range(len(grid[0])):
            for nxt in ((r + 1, c), (r, c + 1)):
                if rng.random() < chance:
                    walls.append(((r, c), nxt))
    return walls


class MazeMouse:
    """A hidden maze with a cheese. It rejects illegal steps and counts steps."""

    def __init__(self, grid, cheese, thin_walls=(), start=(0, 0)):
        self.world = FakeMouse(grid, thin_walls)
        self.world.pos = start
        self.cheese = cheese

    def can_move(self, direction):
        return self.world.can_move(direction)

    def move(self, direction):
        self.world.move(direction)

    def is_cheese(self):
        return self.world.pos == self.cheese


class TurnMouse:
    """The same maze for a mouse that faces one way and only walks ahead."""

    def __init__(self, grid, cheese, thin_walls=(), start=(0, 0), facing=0):
        self.world = FakeMouse(grid, thin_walls)
        self.world.pos = start
        self.cheese = cheese
        self.facing = facing

    def can_move(self):
        return self.world.can_move("URDL"[self.facing])

    def move(self):
        self.world.move("URDL"[self.facing])

    def turn_left(self):
        self.facing = (self.facing - 1) % 4

    def turn_right(self):
        self.facing = (self.facing + 1) % 4

    def is_cheese(self):
        return self.world.pos == self.cheese


class CheeseSearch(unittest.TestCase):
    def check(self, grid, cheese, expected, thin=(), start=(0, 0)):
        mouse = MazeMouse(grid, cheese, thin, start)
        self.assertIs(find_cheese(mouse), expected)
        self.assertEqual(mouse.world.pos, start)
        cells = len(reachable_from(grid, start, thin))
        self.assertLessEqual(mouse.world.moves, 2 * (cells - 1))
        for facing in range(4):
            turner = TurnMouse(grid, cheese, thin, start, facing)
            self.assertIs(find_cheese_turning(turner), expected)
            self.assertEqual((turner.world.pos, turner.facing), (start, facing))
            self.assertLessEqual(turner.world.moves, 2 * (cells - 1))

    def test_cheese_at_the_start_needs_no_step(self):
        mouse = MazeMouse([[0, 0]], (0, 0))
        self.assertIs(find_cheese(mouse), True)
        self.assertEqual(mouse.world.moves, 0)
        turner = TurnMouse([[0, 0]], (0, 0))
        self.assertIs(find_cheese_turning(turner), True)
        self.assertEqual((turner.world.moves, turner.facing), (0, 0))

    def test_one_cell_without_cheese(self):
        self.check([[0]], (5, 5), False)

    def test_start_in_the_middle(self):
        for cheese in ((0, 0), (0, 2), (2, 0), (2, 2)):
            self.check([[0] * 3 for _ in range(3)], cheese, True, start=(1, 1))

    def test_dead_ends_before_the_cheese(self):
        grid = [[0, 0, 0], [None, 0, None], [0, 0, 0]]
        for cheese in ((0, 2), (2, 0), (2, 2)):
            self.check(grid, cheese, True, start=(1, 1))

    def test_walled_off_cheese(self):
        self.check([[0, None, 0]], (0, 2), False)
        self.check([[0, 0], [0, 0]], (1, 1), False,
                   thin=[((0, 1), (1, 1)), ((1, 0), (1, 1))])

    def test_long_corridor(self):
        self.check([[0] * 5000], (0, 4999), True)
        self.check([[0] * 5000], (9, 9), False)

    def test_random_against_reachability(self):
        rng = random.Random(2121)
        results = {True: 0, False: 0}
        for _ in range(600):
            grid = random_grid(rng, 5, wall=0.2)
            open_cells = [(r, c) for r, row in enumerate(grid)
                          for c, value in enumerate(row) if value is not None]
            if not open_cells:
                continue
            start, cheese = rng.choice(open_cells), rng.choice(open_cells)
            thin = random_thin_walls(rng, grid)
            expected = cheese in reachable_from(grid, start, thin)
            results[expected] += 1
            self.check(grid, cheese, expected, thin, start)
        self.assertGreater(min(results.values()), 50)


class MinCost(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(min_cost_any_direction([[1, 3, 1], [1, 5, 1], [4, 2, 1]]), 7)
        self.assertEqual(min_cost_any_direction([[7]]), 7)
        self.assertEqual(min_cost_any_direction([[0]]), 0)

    def test_path_that_goes_left(self):
        grid = [[1, 1, 1], [9, 9, 1], [1, 1, 1], [1, 9, 9], [1, 1, 1]]
        self.assertEqual(min_cost_any_direction(grid), 11)

    def test_no_path(self):
        for grid in ([[None]], [[None, 1]], [[1, None]], [[1, None], [None, 1]]):
            self.assertIsNone(min_cost_any_direction(grid))

    def test_bad_input(self):
        for grid in ([], [[]], [[1], [1, 2]], [[-1]], [[0, 0], [0, -1]], [[1.5]], [[True]]):
            with self.subTest(grid=grid):
                with self.assertRaises(ValueError):
                    min_cost_any_direction(grid)

    def test_random_against_all_simple_paths(self):
        rng = random.Random(211)
        for _ in range(400):
            grid = random_grid(rng, 4, low=0, high=9, wall=0.2)
            negated = [[None if v is None else -v for v in row] for row in grid]
            top = brute_any_direction(negated)
            self.assertEqual(min_cost_any_direction(grid), None if top is None else -top)


class VisibleGrid(unittest.TestCase):
    def test_source_example(self):
        grid = [[1, 3, 1], [1, 5, 1], [4, 2, 1]]
        self.assertEqual(max_reward(grid), 12)
        self.assertEqual(best_moves(grid), "RDDR")

    def test_examples(self):
        self.assertEqual(max_reward(OPEN), 13)
        self.assertEqual(max_reward(WALLED), 11)
        self.assertEqual(max_reward([[-1, -2], [-3, -4]]), -7)
        self.assertEqual(max_reward([[7]]), 7)
        self.assertIsNone(max_reward([[1, None], [None, 1]]))

    def test_wall_on_a_corner(self):
        for grid in ([[None]], [[None, 1], [1, 1]], [[1, 1], [1, None]]):
            self.assertIsNone(max_reward(grid))
            self.assertIsNone(best_moves(grid))
            self.assertIsNone(max_reward_any_direction(grid))

    def test_one_row_and_one_column(self):
        self.assertEqual(max_reward([[1, -2, 3]]), 2)
        self.assertEqual(max_reward([[1], [-2], [3]]), 2)
        self.assertIsNone(max_reward([[1, None, 3]]))
        self.assertIsNone(max_reward([[1], [None], [3]]))

    def test_zero_total_is_not_no_path(self):
        self.assertEqual(max_reward([[1, -1]]), 0)

    def test_does_not_wrap_around_the_row(self):
        # The large reward in the last column cannot feed column 0.
        self.assertEqual(max_reward([[0, None, 100], [0, 0, 0]]), 0)
        self.assertIsNone(max_reward([[0, 0, 5], [None, None, None], [1, 1, 1]]))

    def test_moves_examples_and_ties(self):
        self.assertEqual(best_moves(OPEN), "DRRD")
        self.assertEqual(best_moves(WALLED), "RRDD")
        self.assertEqual(best_moves([[7]]), "")
        self.assertEqual(best_moves([[0, 1], [1, 0]]), "DR")
        self.assertEqual(best_moves([[0] * 3 for _ in range(3)]), "DDRR")
        self.assertIsNone(best_moves([[1, None], [None, 1]]))

    def test_bad_grids(self):
        bad = ([], [[]], [[1, 2], [3]], [[1], [2, 3]], [[1, "2"]], [[1.5]], [[True]])
        for function in (max_reward, best_moves, max_reward_any_direction):
            for grid in bad:
                with self.subTest(function=function.__name__, grid=grid):
                    with self.assertRaises(ValueError):
                        function(grid)

    def test_input_is_unchanged(self):
        for function in (max_reward, best_moves, max_reward_any_direction):
            grid = copy.deepcopy(WALLED)
            function(grid)
            self.assertEqual(grid, WALLED)

    def test_random_against_all_paths(self):
        rng = random.Random(21)
        blocked = 0
        for _ in range(1500):
            grid = random_grid(rng, 5, low=-3, high=3)
            found = brute_paths(grid)
            if not found:
                blocked += 1
                self.assertIsNone(max_reward(grid))
                self.assertIsNone(best_moves(grid))
                continue
            top = max(total for total, _ in found)
            self.assertEqual(max_reward(grid), top)
            # "D" sorts before "R", so the tie rule is the smallest string.
            self.assertEqual(best_moves(grid), min(m for t, m in found if t == top))
        self.assertGreater(blocked, 50)

    def test_long_grids(self):
        self.assertEqual(max_reward([[1] * 20000]), 20000)
        self.assertEqual(best_moves([[1]] * 20000), "D" * 19999)
        self.assertEqual(max_reward([[1] * 300 for _ in range(300)]), 599)


class HiddenGrid(unittest.TestCase):
    def test_examples(self):
        mouse = FakeMouse(OPEN)
        self.assertEqual(max_reward_hidden(mouse, 3, 3), 13)
        self.assertEqual(mouse.pos, (0, 0))
        self.assertEqual(max_reward_hidden(FakeMouse(WALLED), 3, 3), 11)
        mouse = FakeMouse(OPEN)
        self.assertEqual(collect_all_hidden(mouse), 19)
        self.assertEqual(mouse.pos, (0, 0))

    def test_start_cell_counts_as_zero(self):
        self.assertEqual(max_reward_hidden(FakeMouse([[50, 2]]), 1, 2), 2)
        self.assertEqual(collect_all_hidden(FakeMouse([[50, 2]])), 2)

    def test_one_cell(self):
        mouse = FakeMouse([[7]])
        self.assertEqual(max_reward_hidden(mouse, 1, 1), 0)
        self.assertEqual(collect_all_hidden(mouse), 0)
        self.assertEqual(mouse.moves, 0)

    def test_no_path_still_returns_to_start(self):
        mouse = FakeMouse([[0, 1, 1], [1, 1, None], [1, None, 1]])
        self.assertIsNone(max_reward_hidden(mouse, 3, 3))
        self.assertEqual(mouse.pos, (0, 0))

    def test_detour_needs_four_directions(self):
        grid = [[0, None, 5, 5], [1, None, 5, None], [1, 1, 1, None]]
        self.assertEqual(collect_all_hidden(FakeMouse(grid)), 19)

    def test_thin_wall_between_open_cells(self):
        grid = [[0, 0], [9, 1]]
        wall = [((1, 0), (1, 1))]
        self.assertEqual(max_reward_hidden(FakeMouse(grid, wall), 2, 2), 1)
        self.assertEqual(collect_all_hidden(FakeMouse(grid, wall)), 10)

    def test_bad_sizes(self):
        for rows, cols in ((0, 1), (1, 0), (-1, 2), (2, -1), (1.0, 1), (True, 1), (1, "1")):
            with self.subTest(rows=rows, cols=cols):
                with self.assertRaises(ValueError):
                    max_reward_hidden(FakeMouse([[1]]), rows, cols)

    def test_random_against_brute_force(self):
        rng = random.Random(210)
        for _ in range(1500):
            grid = random_grid(rng, 5)
            grid[0][0] = 0
            thin = random_thin_walls(rng, grid)
            mouse = FakeMouse(grid, thin)
            result = max_reward_hidden(mouse, len(grid), len(grid[0]))
            self.assertEqual(result, brute_best(grid, thin))
            self.assertEqual(mouse.pos, (0, 0))
            cells = len(reachable(grid, thin, "DR"))
            self.assertLessEqual(mouse.moves, 2 * (cells - 1))
            self.assertLessEqual(mouse.checks, 2 * cells)

            mouse = FakeMouse(grid, thin)
            seen = reachable(grid, thin)
            self.assertEqual(collect_all_hidden(mouse), sum(grid[r][c] for r, c in seen))
            self.assertEqual(mouse.pos, (0, 0))
            self.assertEqual(mouse.moves, 2 * (len(seen) - 1))
            self.assertLessEqual(mouse.checks, 4 * len(seen))

    def test_large_open_grid_and_long_corridor(self):
        side = 60
        mouse = FakeMouse([[1] * side for _ in range(side)])
        self.assertEqual(max_reward_hidden(mouse, side, side), 2 * side - 2)
        self.assertEqual(max_reward_hidden(FakeMouse([[1] * 5000]), 1, 5000), 4999)
        self.assertEqual(collect_all_hidden(FakeMouse([[1] * 5000])), 4999)


class GenerousMouse(FakeMouse):
    """A mouse whose cells pay again on every entry, which the contract allows."""

    def move(self, direction):
        super().move(direction)
        return self.grid[self.pos[0]][self.pos[1]]


class RepeatPay(unittest.TestCase):
    def test_reward_on_a_repeat_visit_is_not_counted_again(self):
        mouse = GenerousMouse(OPEN)
        self.assertEqual(max_reward_hidden(mouse, 3, 3), 13)
        self.assertEqual(mouse.pos, (0, 0))
        mouse = GenerousMouse(OPEN)
        self.assertEqual(collect_all_hidden(mouse), 19)
        self.assertEqual(mouse.pos, (0, 0))

    def test_all_totals_negative_in_the_hidden_grid(self):
        # A default of 0 for a dead end would look better than the real path.
        grid = [[0, -5, None], [-1, None, -9], [-2, -3, -4]]
        self.assertEqual(max_reward_hidden(FakeMouse(grid), 3, 3), -10)
        self.assertEqual(max_reward(grid), -10)


class AnyDirection(unittest.TestCase):
    def test_long_corridor_is_not_limited_by_recursion(self):
        self.assertEqual(max_reward_any_direction([[1] * 5000]), 5000)

    def test_examples(self):
        self.assertEqual(max_reward_any_direction(OPEN), 19)
        self.assertEqual(max_reward_any_direction([[7]]), 7)
        self.assertEqual(max_reward_any_direction([[-1, -2], [-3, -4]]), -7)
        self.assertIsNone(max_reward_any_direction([[1, None], [None, 1]]))

    def test_path_that_must_go_up(self):
        grid = [[1, None, 1, 1], [1, None, 1, 1], [1, 1, 1, None], [None, None, None, 1]]
        self.assertIsNone(max_reward_any_direction(grid))
        grid = [[1, None, 1, 1, 1], [1, 1, 1, None, 1]]
        self.assertIsNone(max_reward(grid))
        self.assertEqual(max_reward_any_direction(grid), 8)

    def test_random_against_brute_force(self):
        rng = random.Random(2100)
        for _ in range(300):
            grid = random_grid(rng, 4, wall=0.25)
            self.assertEqual(max_reward_any_direction(grid), brute_any_direction(grid))


if __name__ == "__main__":
    unittest.main()
