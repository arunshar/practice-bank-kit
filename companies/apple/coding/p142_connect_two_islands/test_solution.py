"""Tests for p142. The reference answers come from brute force in this file."""

import itertools
import random
import unittest

from solution import cheapest_bridge, closest_islands, fewest_flips

SIDES = ((-1, 0), (0, -1), (0, 1), (1, 0))
CORNERS = ((-1, -1), (-1, 1), (1, -1), (1, 1))


def islands(grid, moves=SIDES):
    left = {(r, c) for r, line in enumerate(grid) for c, v in enumerate(line) if v}
    found = []
    while left:
        stack = [left.pop()]
        group = set(stack)
        while stack:
            r, c = stack.pop()
            for dr, dc in moves:
                other = (r + dr, c + dc)
                if other in left:
                    left.remove(other)
                    group.add(other)
                    stack.append(other)
        found.append(group)
    return found


def flipped(grid, cells):
    copy = [list(line) for line in grid]
    for r, c in cells:
        assert copy[r][c] == 0
        copy[r][c] = 1
    return copy


def brute_flips(grid, moves=SIDES):
    """Try every set of water cells, from the smallest size up."""
    water = [(r, c) for r, line in enumerate(grid) for c, v in enumerate(line) if not v]
    for size in range(len(water) + 1):
        for cells in itertools.combinations(water, size):
            if len(islands(flipped(grid, cells), moves)) == 1:
                return size
    return None


def brute_cost(grid, costs):
    water = [(r, c) for r, line in enumerate(grid) for c, v in enumerate(line)
             if not v and costs[r][c] is not None]
    best = None
    for size in range(len(water) + 1):
        for cells in itertools.combinations(water, size):
            total = sum(costs[r][c] for r, c in cells)
            if (best is None or total < best) and len(islands(flipped(grid, cells))) == 1:
                best = total
    return best


def closest_by_distance(groups):
    """The fewest flips between two islands is the smallest |dr| + |dc| minus 1."""
    return min(abs(a - c) + abs(b - d) - 1
               for one, two in itertools.combinations(groups, 2)
               for a, b in one for c, d in two)


def random_grid(rng, rows, cols, share):
    return [[int(rng.random() < share) for _ in range(cols)] for _ in range(rows)]


def random_two_islands(rng, rows, cols, moves=SIDES):
    while True:
        grid = random_grid(rng, rows, cols, rng.choice((0.2, 0.4, 0.6)))
        if len(islands(grid, moves)) == 2:
            return grid


EXAMPLES = [
    ([[0, 1], [1, 0]], 1),
    ([[0, 1, 0], [0, 0, 0], [0, 0, 1]], 2),
    ([[1, 1, 1, 1, 1], [1, 0, 0, 0, 1], [1, 0, 1, 0, 1], [1, 0, 0, 0, 1], [1, 1, 1, 1, 1]], 1),
    ([[1, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 1]], 5),
]


class BaseProblem(unittest.TestCase):
    def test_question_examples(self):
        for grid, expected in EXAMPLES:
            with self.subTest(grid=grid):
                self.assertEqual(fewest_flips(grid), expected)

    def test_rectangles_and_single_rows(self):
        self.assertEqual(fewest_flips([[1, 0, 1]]), 1)
        self.assertEqual(fewest_flips([[1], [0], [0], [1], [1]]), 2)

    def test_largest_source_grid(self):
        n = 100
        grid = [[0] * n for _ in range(n)]
        grid[0][0] = grid[n - 1][n - 1] = 1
        self.assertEqual(fewest_flips(grid), 2 * n - 3)

    def test_long_winding_island(self):
        # One island is a path of about 2,500 cells, too deep for plain recursion.
        n = 100
        grid = [[1] * n if r % 4 == 0 else [0] * n for r in range(n)]
        for r in range(2, n, 4):
            side = n - 1 if r % 8 == 2 else 0
            for near in (r - 1, r, r + 1):
                if near < n and r + 2 < n:
                    grid[near][side] = 1
        grid[n - 1][n // 2] = 1
        self.assertEqual(len(islands(grid)), 2)
        self.assertEqual(fewest_flips(grid), 2)

    def test_input_is_unchanged(self):
        grid = [[0, 1], [1, 0]]
        fewest_flips(grid)
        cheapest_bridge(grid)
        closest_islands(grid)
        self.assertEqual(grid, [[0, 1], [1, 0]])

    def test_bad_input(self):
        for bad in ([], [[]], [[0, 0], [0, 0]], [[1, 1], [0, 1]], [[1, 0, 1, 0, 1]],
                    [[1, 0], [1]], [[1, 0, 2]], [[1, 0, "1"]], [[True, 0, 1]], [[1, 0, 1.0]]):
            for call in (fewest_flips, cheapest_bridge):
                with self.subTest(call=call.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        call(bad)

    def test_random_against_every_set_of_flips(self):
        rng = random.Random(142)
        for _ in range(150):
            grid = random_two_islands(rng, rng.randint(2, 3), rng.randint(2, 4))
            self.assertEqual(fewest_flips(grid), brute_flips(grid), grid)

    def test_random_against_distance(self):
        rng = random.Random(1421)
        for _ in range(500):
            grid = random_two_islands(rng, rng.randint(2, 7), rng.randint(2, 7))
            expected = closest_by_distance(islands(grid))
            self.assertEqual(fewest_flips(grid), expected, grid)
            self.assertEqual(closest_islands(grid), expected, grid)


class Diagonal(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(fewest_flips([[0, 1, 0], [0, 0, 0], [0, 0, 1]], diagonal=True), 1)
        self.assertEqual(fewest_flips(EXAMPLES[3][0], diagonal=True), 2)
        with self.assertRaises(ValueError):
            fewest_flips([[0, 1], [1, 0]], diagonal=True)  # this is one island now

    def test_random_against_every_set_of_flips(self):
        rng = random.Random(1422)
        moves = SIDES + CORNERS
        for _ in range(120):
            grid = random_two_islands(rng, rng.randint(3, 4), rng.randint(3, 3), moves)
            self.assertEqual(fewest_flips(grid, diagonal=True), brute_flips(grid, moves), grid)


class Bridge(unittest.TestCase):
    def check(self, grid, costs, expected):
        answer = cheapest_bridge(grid, costs)
        if expected is None:
            self.assertIsNone(answer, (grid, costs))
            return
        total, cells = answer
        self.assertEqual(total, expected, (grid, costs))
        self.assertEqual(len(set(cells)), len(cells))
        prices = [1 if costs is None else costs[r][c] for r, c in cells]
        self.assertNotIn(None, prices)
        self.assertEqual(sum(prices), total)
        self.assertEqual(len(islands(flipped(grid, cells))), 1, (grid, costs, cells))
        groups = islands(grid)
        ends = [{k for k, group in enumerate(groups)
                 if any((r + dr, c + dc) in group for dr, dc in SIDES)}
                for r, c in (cells[0], cells[-1])]
        self.assertTrue(any(a != b for a in ends[0] for b in ends[1]) or len(cells) == 1)

    def test_examples(self):
        self.assertEqual(cheapest_bridge([[1, 0, 0, 1]]), (2, [(0, 1), (0, 2)]))
        grid = [[1, 0, 1], [0, 0, 0]]
        self.assertEqual(cheapest_bridge(grid, [[0, 9, 0], [2, 2, 2]]),
                         (6, [(1, 0), (1, 1), (1, 2)]))
        self.assertEqual(cheapest_bridge(grid, [[0, None, 0], [2, None, 2]]), None)
        self.assertEqual(cheapest_bridge(grid, [[0, 6, 0], [2, 2, 2]])[0], 6)

    def test_free_cells(self):
        self.assertEqual(cheapest_bridge([[1, 0, 1]], [[5, 0, 5]]), (0, [(0, 1)]))

    def test_bad_costs(self):
        grid = [[1, 0, 1]]
        for costs in ([[1, 1]], [], [[1, -1, 1]], [[1, True, 1]], [[1, 1.5, 1]], [[1, "1", 1]]):
            with self.subTest(costs=costs), self.assertRaises(ValueError):
                cheapest_bridge(grid, costs)
        # A price on a land cell is never read.
        self.assertEqual(cheapest_bridge(grid, [["x", 3, None]]), (3, [(0, 1)]))

    def test_random_without_costs(self):
        rng = random.Random(1423)
        for _ in range(300):
            grid = random_two_islands(rng, rng.randint(2, 6), rng.randint(2, 6))
            self.check(grid, None, closest_by_distance(islands(grid)))

    def test_random_with_costs(self):
        rng = random.Random(1424)
        for _ in range(200):
            grid = random_two_islands(rng, rng.randint(2, 3), rng.randint(2, 4))
            costs = [[rng.choice((None, 0, 1, 2, 5)) for _ in line] for line in grid]
            self.check(grid, costs, brute_cost(grid, costs))


class ManyIslands(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(closest_islands([[1, 0, 0, 1, 0, 1]]), 1)
        self.assertEqual(closest_islands([[1, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 1], [1, 0, 0, 0]]), 2)

    def test_too_few_islands(self):
        for bad in ([], [[0, 0]], [[1, 1]]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                closest_islands(bad)

    def test_random_against_distance(self):
        rng = random.Random(1425)
        checked = 0
        while checked < 700:
            grid = random_grid(rng, rng.randint(1, 8), rng.randint(2, 8), rng.choice((0.1, 0.25, 0.5)))
            groups = islands(grid)
            if len(groups) >= 2:
                checked += 1
                self.assertEqual(closest_islands(grid), closest_by_distance(groups), grid)

class Adversarial(unittest.TestCase):
    def test_every_corner_direction_is_needed(self):
        # Island one is a bent path that only corner moves can follow to its end.
        # Each of the four corner moves is necessary in at least one of the eight turned copies.
        grid = [[0, 0, 1, 0, 0, 0],
                [1, 0, 0, 1, 0, 0],
                [0, 1, 1, 0, 0, 0],
                [0, 0, 0, 0, 0, 1]]
        for _ in range(4):
            grid = [list(line) for line in zip(*grid[::-1])]  # a quarter turn
            for shape in (grid, grid[::-1]):
                with self.subTest(shape=shape):
                    self.assertEqual(len(islands(shape, SIDES + CORNERS)), 2)
                    self.assertEqual(fewest_flips(shape, diagonal=True), 1)

    def test_long_free_detour_beats_one_paid_flip(self):
        # A flip in the middle costs 1. The way around uses 2 * n + 1 free cells.
        n = 40
        grid = [[0] * 3 for _ in range(n + 1)]
        grid[0][0] = grid[0][2] = 1
        costs = [[0, None, 0] for _ in range(n)] + [[0, 0, 0]]
        costs[0][1] = 1
        total, cells = cheapest_bridge(grid, costs)
        self.assertEqual(total, 0)
        self.assertEqual(len(cells), 2 * n + 1)
        self.assertEqual(len(islands(flipped(grid, cells))), 1)
        costs[n][1] = 2
        self.assertEqual(cheapest_bridge(grid, costs), (1, [(0, 1)]))


if __name__ == "__main__":
    unittest.main()
