"""Tests for u040. Any valid list of swaps passes, because the tests replay it."""

import itertools
import random
import unittest

from solution import (
    MAX_EXACT_SIZE,
    apply_swaps,
    min_swap_count,
    snake_line_swaps,
    snake_order_swaps,
    snake_order_swaps_bounded,
    snake_order_swaps_from_text,
    swaps_to_target,
)

SOURCE_GRID = [[1, 3, 2], [8, 6, 9], [4, 7, 5]]
SOURCE_TARGET = [[1, 2, 3], [6, 5, 4], [7, 8, 9]]

BAD_GRIDS = [
    [],
    [[]],
    None,
    "1",
    [1],
    [[1, 2]],
    [[1], [2]],
    [[1, 2], [3]],
    [[0]],
    [[2]],
    [[True]],
    [[1.0]],
    [["1"]],
    [[1, 2], [3, 5]],
    [[0, 1], [2, 3]],
    [[1, 2], [3, 3]],
    [[1, 2], [3, -1]],
]


def make_target(n):
    """Build the snake layout cell by cell, independently of the solution."""
    return [
        [r * n + c + 1 if r % 2 == 0 else r * n + n - c for c in range(n)]
        for r in range(n)
    ]


def replay(grid, swaps):
    """Search the board for each value and check that the pair is adjacent."""
    board = [list(row) for row in grid]
    for a, b in swaps:
        spots = {}
        for r, row in enumerate(board):
            for c, value in enumerate(row):
                spots[value] = (r, c)
        (ra, ca), (rb, cb) = spots[a], spots[b]
        if abs(ra - rb) + abs(ca - cb) != 1:
            raise AssertionError(f"{a} and {b} are not adjacent in {board}")
        board[ra][ca], board[rb][cb] = b, a
    return board


def random_grid(rng, n):
    values = list(range(1, n * n + 1))
    rng.shuffle(values)
    return [values[i * n:(i + 1) * n] for i in range(n)]


def total_distance(grid):
    """Sum the distances between each value and its final cell."""
    n = len(grid)
    goal = {v: (r, c) for r, row in enumerate(make_target(n)) for c, v in enumerate(row)}
    return sum(
        abs(r - goal[v][0]) + abs(c - goal[v][1])
        for r, row in enumerate(grid)
        for c, v in enumerate(row)
    )


def distances_from_target(n, limit):
    """Brute force: every grid within `limit` swaps of the target, by level."""
    def freeze(board):
        return tuple(tuple(row) for row in board)

    level = [freeze(make_target(n))]
    found = {level[0]: 0}
    for depth in range(1, limit + 1):
        following = []
        for state in level:
            for r in range(n):
                for c in range(n):
                    for r2, c2 in ((r + 1, c), (r, c + 1)):
                        if r2 < n and c2 < n:
                            board = [list(row) for row in state]
                            board[r][c], board[r2][c2] = board[r2][c2], board[r][c]
                            key = freeze(board)
                            if key not in found:
                                found[key] = depth
                                following.append(key)
        level = following
    return found


class ApplySwapsTest(unittest.TestCase):
    def test_visible_start_of_the_reported_output(self):
        self.assertEqual(
            apply_swaps(SOURCE_GRID, [(2, 3), (4, 8), (4, 6)]),
            [[1, 2, 3], [6, 4, 9], [8, 7, 5]],
        )

    def test_page_sample_is_illegal(self):
        self.assertEqual(
            apply_swaps(SOURCE_GRID, [(3, 2), (8, 6)]),
            [[1, 2, 3], [6, 8, 9], [4, 7, 5]],
        )
        with self.assertRaises(ValueError):
            apply_swaps(SOURCE_GRID, [(3, 2), (8, 6), (4, 5), (8, 7)])

    def test_illegal_pairs(self):
        grid = [[1, 2], [4, 3]]
        # Diagonal, same value, missing value, and row ends that do not touch.
        for pair in ((1, 3), (1, 1), (1, 5), (0, 1), (-1, 1)):
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                apply_swaps(grid, [pair])
        with self.assertRaises(ValueError):
            apply_swaps(SOURCE_TARGET, [(3, 6)])

    def test_input_is_unchanged(self):
        grid = [[1, 2], [4, 3]]
        self.assertEqual(apply_swaps(grid, [(1, 2)]), [[2, 1], [4, 3]])
        self.assertEqual(grid, [[1, 2], [4, 3]])


class SnakeOrderTest(unittest.TestCase):
    """Checks that hold for every function that returns a list of swaps."""

    SOLVERS = (snake_order_swaps, snake_line_swaps, snake_order_swaps_bounded)

    def check(self, grid):
        before = [list(row) for row in grid]
        for solver in self.SOLVERS:
            with self.subTest(solver=solver.__name__, grid=grid):
                swaps = solver(grid)
                self.assertEqual(replay(grid, swaps), make_target(len(grid)))
                self.assertEqual([list(row) for row in grid], before)

    def test_source_example(self):
        self.check(SOURCE_GRID)

    def test_finished_grids_need_no_swaps(self):
        for n in range(1, 6):
            for solver in self.SOLVERS:
                with self.subTest(n=n, solver=solver.__name__):
                    self.assertEqual(solver(make_target(n)), [])

    def test_every_two_by_two_grid(self):
        for p in itertools.permutations(range(1, 5)):
            self.check([list(p[:2]), list(p[2:])])

    def test_value_starts_left_of_its_column_in_a_lower_row(self):
        self.check([[1, 4], [2, 3]])
        self.check([[1, 2, 5], [6, 4, 7], [3, 8, 9]])

    def test_tuple_rows(self):
        self.check(((3, 1), (2, 4)))

    def test_random_grids(self):
        rng = random.Random(40)
        for _ in range(150):
            self.check(random_grid(rng, rng.randint(3, 6)))

    def test_reversed_grids(self):
        for n in range(2, 8):
            self.check([row[::-1] for row in make_target(n)[::-1]])

    def test_bad_grids(self):
        for solver in self.SOLVERS + (min_swap_count,):
            for grid in BAD_GRIDS:
                with self.subTest(solver=solver.__name__, grid=grid):
                    with self.assertRaises(ValueError):
                        solver(grid)
        for grid in BAD_GRIDS:
            with self.subTest(grid=grid), self.assertRaises(ValueError):
                apply_swaps(grid, [])

    def test_larger_grid(self):
        n = 60
        grid = random_grid(random.Random(7), n)
        for solver in (snake_order_swaps, snake_order_swaps_bounded):
            swaps = solver(grid)
            self.assertEqual(apply_swaps(grid, swaps), make_target(n))
            self.assertLessEqual(len(swaps), 2 * n ** 3)


class TextFormTest(unittest.TestCase):
    def test_source_input(self):
        lines = snake_order_swaps_from_text("3\n1 3 2\n8 6 9\n4 7 5\n").split("\n")
        swaps = [tuple(map(int, line.split(" "))) for line in lines[1:]]
        self.assertEqual(int(lines[0]), len(swaps))
        self.assertEqual(replay(SOURCE_GRID, swaps), SOURCE_TARGET)

    def test_no_swaps(self):
        self.assertEqual(snake_order_swaps_from_text("1\n1"), "0")
        self.assertEqual(snake_order_swaps_from_text(" 2  1 2\n\n4 3 "), "0")

    def test_malformed(self):
        for text in ("", "0", "1", "1 1 1", "2 1 2 3", "1 x", "-1 1", "1 +1",
                     "2 1 2 3 3", "1 \u0661", "\u00b2 1 2 3 4", "1 1.0"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                snake_order_swaps_from_text(text)


class AnyTargetTest(unittest.TestCase):
    def test_words_on_a_rectangle(self):
        grid = [["b", "a", "f"], ["e", "d", "c"]]
        target = [["a", "b", "c"], ["d", "e", "f"]]
        self.assertEqual(replay(grid, swaps_to_target(grid, target)), target)

    def test_single_row_and_single_column(self):
        self.assertEqual(
            replay([[3, 1, 2]], swaps_to_target([[3, 1, 2]], [[2, 3, 1]])), [[2, 3, 1]]
        )
        self.assertEqual(
            replay([[3], [1], [2]], swaps_to_target([[3], [1], [2]], [[2], [3], [1]])),
            [[2], [3], [1]],
        )

    def test_random_rectangles(self):
        rng = random.Random(41)
        for _ in range(150):
            rows, columns = rng.randint(1, 5), rng.randint(1, 5)
            values = rng.sample(range(-50, 50), rows * columns)
            boards = []
            for _ in range(2):
                rng.shuffle(values)
                boards.append([values[i * columns:(i + 1) * columns] for i in range(rows)])
            self.assertEqual(replay(boards[0], swaps_to_target(*boards)), boards[1])

    def test_mismatch(self):
        cases = (
            ([[1, 2]], [[1], [2]]),
            ([[1, 2]], [[1, 3]]),
            ([[1, 1]], [[1, 1]]),
            ([[1, 2]], [[1, 1]]),
            ([], []),
            ([[1, 2], [3]], [[1, 2], [3]]),
        )
        for grid, target in cases:
            with self.subTest(grid=grid, target=target), self.assertRaises(ValueError):
                swaps_to_target(grid, target)


class SnakeLineTest(unittest.TestCase):
    def test_source_grid_count(self):
        self.assertEqual(len(snake_line_swaps(SOURCE_GRID)), 12)

    def test_count_and_moves(self):
        rng = random.Random(42)
        for _ in range(100):
            n = rng.randint(1, 5)
            grid = random_grid(rng, n)
            line = [v for r, row in enumerate(grid) for v in (row[::-1] if r % 2 else row)]
            out_of_order = sum(a > b for a, b in itertools.combinations(line, 2))
            swaps = snake_line_swaps(grid)
            self.assertEqual(len(swaps), out_of_order)
            for a, b in swaps:
                i, j = line.index(a), line.index(b)
                self.assertEqual(abs(i - j), 1)
                line[i], line[j] = b, a
            self.assertEqual(line, sorted(line))


class BoundTest(unittest.TestCase):
    def test_every_two_by_two_grid(self):
        exact = distances_from_target(2, 10)
        self.assertEqual(len(exact), 24)
        for grid, fewest in exact.items():
            with self.subTest(grid=grid):
                self.assertEqual(min_swap_count(grid), fewest)
                self.assertLessEqual(len(snake_order_swaps_bounded(grid)), 4 * fewest)

    def test_three_by_three_near_the_target(self):
        for grid, fewest in distances_from_target(3, 3).items():
            self.assertEqual(min_swap_count(grid), fewest)
            self.assertLessEqual(len(snake_order_swaps_bounded(grid)), 4 * fewest)

    def test_source_grid_minimum(self):
        # The distances add up to 12, so 6 swaps is also a lower bound.
        self.assertEqual(total_distance(SOURCE_GRID), 12)
        self.assertEqual(min_swap_count(SOURCE_GRID), 6)

    def test_length_bounds_on_random_grids(self):
        rng = random.Random(43)
        for _ in range(60):
            grid = random_grid(rng, 3)
            fewest = min_swap_count(grid)
            self.assertGreaterEqual(2 * fewest, total_distance(grid))
            self.assertLessEqual(fewest, len(snake_order_swaps(grid)))
            self.assertLessEqual(fewest, len(snake_order_swaps_bounded(grid)))
        for _ in range(60):
            grid = random_grid(rng, rng.randint(4, 12))
            self.assertLessEqual(
                len(snake_order_swaps_bounded(grid)), 2 * total_distance(grid)
            )

    def test_exact_size_limit(self):
        self.assertEqual(min_swap_count([[1]]), 0)
        with self.assertRaises(ValueError):
            min_swap_count(make_target(MAX_EXACT_SIZE + 1))


class AdversarialTest(unittest.TestCase):
    def test_every_two_by_three_layout(self):
        target = [[1, 2, 3], [4, 5, 6]]
        for p in itertools.permutations(range(1, 7)):
            grid = [list(p[:3]), list(p[3:])]
            self.assertEqual(replay(grid, swaps_to_target(grid, target)), target)

    def test_proven_upper_bound_of_the_base_method(self):
        rng = random.Random(44)
        for _ in range(100):
            n = rng.randint(1, 9)
            grid = random_grid(rng, n)
            self.assertLessEqual(2 * len(snake_order_swaps(grid)), 3 * n * n * (n - 1))

    def test_reversed_rows_need_cubic_output(self):
        for n in range(1, 9):
            grid = make_target(n)[::-1]
            distance = total_distance(grid)
            self.assertEqual(distance, n * (n * n // 2))
            for solver in (snake_order_swaps, snake_order_swaps_bounded):
                self.assertGreaterEqual(2 * len(solver(grid)), distance)

    def test_two_far_corners_trade_places(self):
        for n in range(2, 7):
            grid = make_target(n)
            last = 0 if n % 2 == 0 else n - 1
            grid[0][0], grid[n - 1][last] = grid[n - 1][last], grid[0][0]
            for solver in (snake_order_swaps, snake_order_swaps_bounded):
                self.assertEqual(replay(grid, solver(grid)), make_target(n))


if __name__ == "__main__":
    unittest.main()
