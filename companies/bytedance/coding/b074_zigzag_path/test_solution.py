"""Tests for b074: longest zigzag path in a grid."""
import itertools
import random
import unittest

from solution import (
    longest_zigzag,
    longest_zigzag_from,
    longest_zigzag_path,
    longest_zigzag_right_down,
    longest_zigzag_with_revisits,
)

FOUR_WAYS = ((0, 1), (1, 0), (0, -1), (-1, 0))
RIGHT_DOWN = ((0, 1), (1, 0))

# (grid, longest path, longest path with right and down moves only)
EXAMPLES = [
    ([[1, 3, 2], [4, 2, 5], [3, 6, 1]], 9, 5),
    ([[1, 2, 3], [6, 5, 4], [7, 8, 9]], 6, 4),
    ([[1, 2], [4, 3]], 4, 3),
    ([[0, 2], [1, 1]], 4, 3),  # A plain memo on (cell, direction) answers 3 here.
    ([[1, 5, 2], [1, 1, 6], [1, 1, 3]], 5, 5),
    ([[1, 2, 3]], 2, 2),
    ([[2, 2], [2, 2]], 1, 1),
    ([[7]], 1, 1),
    ([], 0, 0),
]


def all_starts(grid):
    return [(r, c) for r in range(len(grid)) for c in range(len(grid[0]))]


def brute_from(grid, start, moves=FOUR_WAYS):
    """Try every simple zigzag path from start, straight from the definition."""
    rows, cols = len(grid), len(grid[0])

    def extend(r, c, last_sign, used):
        longest = 1
        for dr, dc in moves:
            nr, nc = r + dr, c + dc
            if not (0 <= nr < rows and 0 <= nc < cols) or (nr, nc) in used:
                continue
            sign = (grid[nr][nc] > grid[r][c]) - (grid[nr][nc] < grid[r][c])
            if sign == 0 or sign == last_sign:
                continue
            longest = max(longest, 1 + extend(nr, nc, sign, used | {(nr, nc)}))
        return longest

    return extend(start[0], start[1], 0, {start})


def brute(grid, moves=FOUR_WAYS):
    return max((brute_from(grid, s, moves) for s in all_starts(grid)), default=0)


def walk_of_length_exists(grid, cells):
    """Say whether a zigzag walk with this many cells exists when revisits are allowed."""
    rows, cols = len(grid), len(grid[0])
    states = {(r, c, 0) for r, c in all_starts(grid)}
    for _ in range(cells - 1):
        following = set()
        for r, c, last in states:
            for dr, dc in FOUR_WAYS:
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols:
                    sign = (grid[nr][nc] > grid[r][c]) - (grid[nr][nc] < grid[r][c])
                    if sign != 0 and sign != last:
                        following.add((nr, nc, sign))
        states = following
    return bool(states)


def random_grids(seed, count, max_rows, max_cols):
    rng = random.Random(seed)
    for _ in range(count):
        rows, cols = rng.randint(1, max_rows), rng.randint(1, max_cols)
        top = rng.choice([1, 2, 4, 30])
        yield [[rng.randint(-top, top) for _ in range(cols)] for _ in range(rows)]


class ExampleTests(unittest.TestCase):
    def test_examples(self):
        for grid, four_way, right_down in EXAMPLES:
            with self.subTest(grid=grid):
                self.assertEqual(longest_zigzag(grid), four_way)
                self.assertEqual(longest_zigzag_right_down(grid), right_down)

    def test_start_examples(self):
        grid = [[1, 2, 3], [6, 5, 4], [7, 8, 9]]
        self.assertEqual(longest_zigzag_from(grid, (0, 0)), 5)
        self.assertEqual(longest_zigzag_from(grid, (2, 0)), 6)

    def test_hand_trace_has_a_path_for_each_first_direction(self):
        grid = [[1, 2, 3], [6, 5, 4], [7, 8, 9]]
        self.assertEqual(longest_zigzag_from(grid, (2, 0)), 6)  # 7, 8, ... rises first
        self.assertEqual(longest_zigzag_from(grid, (0, 1)), 6)  # 2, 1, ... falls first

    def test_revisit_examples(self):
        self.assertIsNone(longest_zigzag_with_revisits([[1, 2]]))
        self.assertEqual(longest_zigzag_with_revisits([[2, 2], [2, 2]]), 1)
        self.assertEqual(longest_zigzag_with_revisits([]), 0)


class EdgeCaseTests(unittest.TestCase):
    def test_grids_without_cells(self):
        for grid in ([], [[]], [[], []]):
            self.assertEqual(longest_zigzag(grid), 0)
            self.assertEqual(longest_zigzag_path(grid), [])
            self.assertEqual(longest_zigzag_right_down(grid), 0)
            self.assertEqual(longest_zigzag_with_revisits(grid), 0)

    def test_equal_neighbours_cannot_be_joined(self):
        self.assertEqual(longest_zigzag([[1, 2, 2, 1]]), 2)
        self.assertEqual(longest_zigzag([[1, 1, 1]]), 1)
        self.assertEqual(longest_zigzag_right_down([[1, 2, 2, 1]]), 2)

    def test_two_rises_in_a_row_are_not_allowed(self):
        self.assertEqual(longest_zigzag([[1, 2, 3, 4]]), 2)

    def test_first_step_may_rise_or_fall(self):
        self.assertEqual(longest_zigzag([[1, 5, 2, 6]]), 4)
        self.assertEqual(longest_zigzag([[5, 1, 6, 2]]), 4)
        self.assertEqual(longest_zigzag_from([[1, 5, 2, 6]], (0, 0)), 4)
        self.assertEqual(longest_zigzag_from([[5, 1, 6, 2]], (0, 0)), 4)

    def test_no_diagonal_move_and_no_wrap_at_the_edges(self):
        self.assertEqual(longest_zigzag([[1, 1], [1, 9]]), 3)
        self.assertEqual(longest_zigzag([[1, 5], [5, 5], [5, 5]]), 3)
        self.assertEqual(longest_zigzag([[0, 0, 7], [9, 0, 0]]), 3)

    def test_negative_and_large_values(self):
        self.assertEqual(longest_zigzag([[-5, 10**30, -7]]), 3)

    def test_single_column(self):
        self.assertEqual(longest_zigzag([[1], [4], [2], [2]]), 3)
        self.assertEqual(longest_zigzag_right_down([[1], [4], [2], [2]]), 3)

    def test_input_is_not_changed(self):
        grid = [[1, 3], [4, 2]]
        longest_zigzag(grid)
        longest_zigzag_right_down(grid)
        self.assertEqual(grid, [[1, 3], [4, 2]])


class ValidationTests(unittest.TestCase):
    def test_bad_grids(self):
        bad_grids = ([[1, 2], [3]], [[], [1]], [[1, None]], [[1.0]], [[True]], [["1"]])
        for grid in bad_grids:
            for function in (
                longest_zigzag,
                longest_zigzag_path,
                longest_zigzag_right_down,
                longest_zigzag_with_revisits,
            ):
                with self.subTest(grid=grid, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(grid)

    def test_bad_starts(self):
        grid = [[1, 2, 3], [4, 5, 6]]
        for start in ((-1, 0), (0, -1), (2, 0), (0, 3), (0.0, 1), (True, 0)):
            with self.subTest(start=start):
                with self.assertRaises(ValueError):
                    longest_zigzag_from(grid, start)
        with self.assertRaises(ValueError):
            longest_zigzag_from([], (0, 0))


class RandomTests(unittest.TestCase):
    def check_path(self, grid, path):
        self.assertEqual(len(set(path)), len(path))
        for r, c in path:
            self.assertTrue(0 <= r < len(grid) and 0 <= c < len(grid[0]))
        steps = []
        for (r, c), (nr, nc) in zip(path, path[1:]):
            self.assertEqual(abs(r - nr) + abs(c - nc), 1)
            steps.append(grid[nr][nc] - grid[r][c])
        self.assertTrue(all(steps))
        for first, second in zip(steps, steps[1:]):
            self.assertLess(first * second, 0)

    def test_against_brute_force(self):
        for grid in random_grids(74, 500, 4, 4):
            with self.subTest(grid=grid):
                path = longest_zigzag_path(grid)
                self.check_path(grid, path)
                self.assertEqual(len(path), brute(grid))

    def test_dense_grids_with_a_few_changed_cells(self):
        rng = random.Random(740)
        for _ in range(60):  # Near-chessboards have many cycles and few trees.
            grid = [[(r + c) % 2 for c in range(4)] for r in range(4)]
            for _ in range(rng.randint(0, 4)):
                grid[rng.randrange(4)][rng.randrange(4)] = rng.randint(0, 1)
            with self.subTest(grid=grid):
                self.assertEqual(longest_zigzag(grid), brute(grid))

    def test_fixed_start_against_brute_force(self):
        for grid in random_grids(75, 120, 3, 4):
            for start in all_starts(grid):
                with self.subTest(grid=grid, start=start):
                    self.assertEqual(
                        longest_zigzag_from(grid, start), brute_from(grid, start)
                    )

    def test_right_down_against_brute_force(self):
        for grid in random_grids(76, 400, 5, 5):
            with self.subTest(grid=grid):
                self.assertEqual(
                    longest_zigzag_right_down(grid), brute(grid, RIGHT_DOWN)
                )

    def test_revisits_against_long_walks(self):
        for grid in random_grids(77, 200, 3, 3):
            answer = longest_zigzag_with_revisits(grid)
            with self.subTest(grid=grid):
                self.assertEqual(answer is None, walk_of_length_exists(grid, 50))
                if answer is not None:
                    self.assertEqual(answer, 1)


class SharedStateTests(unittest.TestCase):
    """The searches share one array of used cells, so each one must release its cells."""

    def test_every_grid_of_two_by_three_with_three_values(self):
        for cells in itertools.product(range(3), repeat=6):
            grid = [list(cells[:3]), list(cells[3:])]
            self.assertEqual(longest_zigzag(grid), brute(grid), grid)
            for start in all_starts(grid):
                self.assertEqual(
                    longest_zigzag_from(grid, start), brute_from(grid, start), (grid, start)
                )

    def test_start_cell_is_released_for_the_second_graph(self):
        # The first graph stops early at its limit. If its start cell stayed marked as
        # used, the second graph would find only 8 cells.
        grid = [[2, 0, 2, 1], [0, 0, 1, 2], [3, 2, 0, 4]]
        self.assertEqual(brute(grid), 9)
        self.assertEqual(longest_zigzag(grid), 9)

    def test_many_separate_components_with_cycles(self):
        # Each 9 by 9 tile has six bumps of 9 in a sea of 5. No path links two tiles, and
        # the best path of 11 cells stays below the colour limit, so every start is tried.
        def tiled(count):
            grid = [[5] * (9 * count) for _ in range(9 * count)]
            for top in range(0, 9 * count, 9):
                for left in range(0, 9 * count, 9):
                    for r, c in ((1, 3), (3, 1), (3, 3), (3, 5), (4, 4), (5, 3)):
                        grid[top + r][left + c] = 9
            return grid

        self.assertEqual(longest_zigzag(tiled(1)), 11)
        self.assertEqual(longest_zigzag(tiled(6)), 11)
        # Swap high and low, so the other graph holds the components.
        flipped = [[-value for value in row] for row in tiled(2)]
        self.assertEqual(longest_zigzag(flipped), 11)


class SizeTests(unittest.TestCase):
    def test_long_strip_needs_no_recursion(self):
        self.assertEqual(longest_zigzag([[c % 2 for c in range(5000)]]), 5000)
        self.assertEqual(longest_zigzag([[c % 2] for c in range(5000)]), 5000)

    def test_deep_search_in_a_grid_with_cycles(self):
        grid = [[(r + c) % 2 for c in range(600)] for r in range(2)]
        self.assertEqual(longest_zigzag(grid), 1200)

    def test_full_chessboards(self):
        for size in (5, 6, 7, 8):
            grid = [[(r + c) % 2 for c in range(size)] for r in range(size)]
            self.assertEqual(longest_zigzag(grid), size * size)

    def test_right_down_on_a_large_grid(self):
        grid = [[(r + c) % 2 for c in range(300)] for r in range(200)]
        self.assertEqual(longest_zigzag_right_down(grid), 499)


class AdversarialTests(unittest.TestCase):
    def test_every_three_by_three_grid_of_two_values(self):
        for cells in itertools.product((-1, 0), repeat=9):
            grid = [list(cells[:3]), list(cells[3:6]), list(cells[6:])]
            self.assertEqual(longest_zigzag(grid), brute(grid), grid)

    def test_tuple_grid_with_a_path_that_starts_on_the_smaller_colour(self):
        grid = ((5, 0, 5), (9, 5, 9))
        self.assertEqual(longest_zigzag(grid), brute(grid))
        self.assertEqual(longest_zigzag_right_down(grid), brute(grid, RIGHT_DOWN))


if __name__ == "__main__":
    unittest.main()
