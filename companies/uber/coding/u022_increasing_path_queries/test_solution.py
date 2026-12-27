import random
import unittest

from solution import IncreasingPathFinder, ReadyPathFinder, fewest_moves

SOURCE_GRID = [[1, 2, 3], [4, 5, 8], [7, 9, 6]]
FINDERS = (IncreasingPathFinder, ReadyPathFinder)


def all_paths(grid):
    """Brute force: list (end cell, values) for every legal path."""
    if not grid or not grid[0]:
        return []
    found = []

    def extend(row, col, path):
        found.append(((row, col), path))
        for r, c in ((row - 1, col), (row + 1, col), (row, col - 1), (row, col + 1)):
            if 0 <= r < len(grid) and 0 <= c < len(grid[0]):
                if grid[r][c] > grid[row][col]:
                    extend(r, c, path + [grid[r][c]])

    extend(0, 0, [grid[0][0]])
    return found


def corridor(rows, cols):
    """Build one long winding path (values 1, 2, ...) between walls of 0."""
    grid = [[0] * cols for _ in range(rows)]
    value = 0
    left_to_right = True
    for row in range(0, rows, 2):
        order = range(cols) if left_to_right else range(cols - 1, -1, -1)
        for col in order:
            value += 1
            grid[row][col] = value
        if row + 2 < rows:
            value += 1
            grid[row + 1][col] = value
        left_to_right = not left_to_right
    return grid, value


class FindTests(unittest.TestCase):
    def check(self, grid, target, allowed):
        for finder in FINDERS:
            with self.subTest(finder=finder.__name__, target=target):
                self.assertIn(finder(grid).find(target), allowed)

    def test_source_examples(self):
        self.check(SOURCE_GRID, 5, [[1, 2, 5], [1, 4, 5]])
        self.check(SOURCE_GRID, 6, [[]])

    def test_start_missing_and_far_targets(self):
        self.check(SOURCE_GRID, 1, [[1]])
        self.check(SOURCE_GRID, 42, [[]])
        self.check(SOURCE_GRID, 9, [[1, 2, 5, 9], [1, 4, 5, 9], [1, 4, 7, 9]])

    def test_direct_step_beats_long_spiral(self):
        grid = [[1, 2, 3], [9, 8, 4], [7, 6, 5]]
        self.check(grid, 9, [[1, 9]])
        self.check(grid, 8, [[1, 2, 8]])
        self.check([[1, 2], [3, 4], [6, 5]], 6, [[1, 3, 6]])

    def test_up_and_left_moves(self):
        self.check([[1, 0, 7], [2, 0, 6], [3, 4, 5]], 7, [[1, 2, 3, 4, 5, 6, 7]])
        self.check([[1, 2, 3], [0, 0, 4], [7, 6, 5]], 7, [[1, 2, 3, 4, 5, 6, 7]])

    def test_equal_values_block_a_step(self):
        self.check([[5, 5], [4, 6]], 6, [[]])
        self.check([[5, 5], [4, 6]], 5, [[5]])
        self.check([[3, 3], [3, 3]], 3, [[3]])

    def test_start_is_not_the_minimum(self):
        self.check([[5, 1], [6, 2]], 1, [[]])
        self.check([[5, 1], [6, 2]], 2, [[]])
        self.check([[5, 1], [6, 2]], 6, [[5, 6]])

    def test_duplicates_use_the_nearest_reachable_match(self):
        self.check([[1, 2, 3, 9], [9, 0, 0, 0]], 9, [[1, 9]])
        self.check([[1, 9, 0], [2, 3, 9]], 9, [[1, 9]])
        # The 4 in the top-right corner cannot be reached.
        self.check([[1, 0, 4], [2, 3, 0], [0, 4, 0]], 4, [[1, 2, 3, 4]])

    def test_negative_zero_and_32_bit_values(self):
        low, high = -2**31, 2**31 - 1
        self.check([[low, -1, 0, high]], high, [[low, -1, 0, high]])
        self.check([[low, -1, 0, high]], 0, [[low, -1, 0]])

    def test_empty_and_single_cell(self):
        for grid in ([], [[]], [[], []]):
            self.check(grid, 1, [[]])
        self.check([[7]], 7, [[7]])
        self.check([[7]], 8, [[]])

    def test_ragged_grid_is_rejected(self):
        for grid in ([[1, 2], [3]], [[1], [2, 3]], [[], [1]]):
            for build in FINDERS + (fewest_moves,):
                with self.subTest(grid=grid, build=build.__name__):
                    with self.assertRaises(ValueError):
                        build(grid)

    def test_repeated_calls_and_caller_edits_change_nothing(self):
        for build in FINDERS:
            with self.subTest(finder=build.__name__):
                grid = [[1, 2, 3], [0, 0, 4]]
                finder = build(grid)
                first = finder.find(4)
                first.append(99)
                grid[0][1] = 50
                self.assertEqual(finder.find(4), [1, 2, 3, 4])
                self.assertEqual(finder.find(50), [])
                self.assertEqual(finder.find(4), [1, 2, 3, 4])


class CellTests(unittest.TestCase):
    def test_path_to_cell_tells_duplicates_apart(self):
        finder = IncreasingPathFinder([[1, 2, 3, 9], [9, 0, 0, 0]])
        self.assertEqual(finder.path_to_cell(0, 3), [1, 2, 3, 9])
        self.assertEqual(finder.path_to_cell(1, 0), [1, 9])
        self.assertEqual(finder.path_to_cell(0, 0), [1])
        self.assertEqual(finder.path_to_cell(1, 1), [])

    def test_bad_indices_are_rejected(self):
        finder = IncreasingPathFinder([[1, 2, 3], [4, 5, 6]])
        for row, col in ((-1, 0), (0, -1), (2, 0), (0, 3), (1, 3)):
            with self.subTest(row=row, col=col):
                with self.assertRaises(ValueError):
                    finder.path_to_cell(row, col)
        with self.assertRaises(ValueError):
            IncreasingPathFinder([]).path_to_cell(0, 0)


class MovesAndStorageTests(unittest.TestCase):
    def test_fewest_moves(self):
        self.assertEqual(fewest_moves(SOURCE_GRID), [[0, 1, 2], [1, 2, 3], [2, 3, None]])
        self.assertEqual(fewest_moves([[1, 2, 3], [9, 8, 4], [7, 6, 5]]),
                         [[0, 1, 2], [1, 2, 3], [6, 5, 4]])
        self.assertEqual(fewest_moves([[5, 5], [4, 6]]), [[0, None], [None, None]])

    def test_fewest_moves_empty(self):
        self.assertEqual(fewest_moves([]), [])
        self.assertEqual(fewest_moves([[], []]), [[], []])

    def test_stored_values(self):
        self.assertEqual(ReadyPathFinder([]).stored_values(), 0)
        self.assertEqual(ReadyPathFinder([[4, 4]]).stored_values(), 1)
        # A chain of 100 cells stores 1 + 2 + ... + 100 values.
        self.assertEqual(ReadyPathFinder([list(range(100))]).stored_values(), 5050)
        # Reachable path lengths in the source grid: 1+2+3+2+3+4+3+4.
        self.assertEqual(ReadyPathFinder(SOURCE_GRID).stored_values(), 22)


class LargeTests(unittest.TestCase):
    def test_long_corridor(self):
        grid, last = corridor(101, 100)
        self.assertEqual(last, 5150)
        self.assertEqual(IncreasingPathFinder(grid).find(last), list(range(1, last + 1)))
        self.assertEqual(max(d for row in fewest_moves(grid) for d in row if d is not None),
                         last - 1)

    def test_largest_grid_with_many_calls(self):
        size = 500
        grid = [[r + c for c in range(size)] for r in range(size)]
        finder = IncreasingPathFinder(grid)
        for target in range(2 * size - 1):
            self.assertEqual(finder.find(target), list(range(target + 1)))
        # Missing targets are cheap only when a call does not scan the grid.
        for target in range(2 * size, 2 * size + 100_000):
            self.assertEqual(finder.find(target), [])


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(22)
        for _ in range(1200):
            rows, cols = rng.randint(1, 4), rng.randint(1, 4)
            top = rng.choice((3, 8, 30))
            grid = [[rng.randint(-2, top) for _ in range(cols)] for _ in range(rows)]
            if rng.random() < 0.7:
                grid[0][0] = -3  # A low start makes more cells reachable.
            legal = all_paths(grid)
            by_value, by_cell = {}, {}
            for cell, path in legal:
                by_value.setdefault(path[-1], []).append(path)
                by_cell.setdefault(cell, []).append(path)
            finders = [build(grid) for build in FINDERS]
            for target in range(-4, top + 2):
                options = by_value.get(target, [[]])
                shortest = min(map(len, options))
                for finder in finders:
                    answer = finder.find(target)
                    self.assertIn(answer, options, (grid, target))
                    self.assertEqual(len(answer), shortest, (grid, target))
            moves = fewest_moves(grid)
            total = 0
            for r in range(rows):
                for c in range(cols):
                    options = by_cell.get((r, c), [[]])
                    shortest = min(map(len, options))
                    total += shortest
                    answer = finders[0].path_to_cell(r, c)
                    self.assertIn(answer, options)
                    self.assertEqual(len(answer), shortest)
                    self.assertEqual(moves[r][c], shortest - 1 if shortest else None)
            self.assertEqual(finders[1].stored_values(), total)


class AdversarialTests(unittest.TestCase):
    def test_larger_random_grids_agree_with_the_distance_table(self):
        # The two methods are independent, and every returned path is replayed.
        rng = random.Random(500)
        for _ in range(60):
            rows, cols = rng.randint(1, 14), rng.randint(1, 14)
            grid = [[r + c + rng.randint(-2, 2) for c in range(cols)] for r in range(rows)]
            grid[0][0] = -5
            finder, moves = IncreasingPathFinder(grid), fewest_moves(grid)
            nearest = {}
            for r in range(rows):
                for c in range(cols):
                    if moves[r][c] is not None:
                        value = grid[r][c]
                        nearest[value] = min(nearest.get(value, moves[r][c]), moves[r][c])
            for target in range(-8, rows + cols + 4):
                path = finder.find(target)
                self.assertEqual(len(path) - 1, nearest.get(target, -1))
                self.assertTrue(self.walkable(grid, path))

    @staticmethod
    def walkable(grid, path):
        if not path:
            return True
        cells = {(0, 0)} if grid[0][0] == path[0] else set()
        for before, after in zip(path, path[1:]):
            if after <= before:
                return False
            cells = {(r + dr, c + dc) for r, c in cells
                     for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1))
                     if 0 <= r + dr < len(grid) and 0 <= c + dc < len(grid[0])
                     and grid[r + dr][c + dc] == after}
        return bool(cells)

    def test_row_end_does_not_touch_the_next_row_start(self):
        # In a flat array the 2 and the 3 are side by side, but not on the grid.
        for finder in FINDERS:
            self.assertEqual(finder([[1, 2], [3, 0], [4, 9]]).find(3), [1, 3])
            self.assertEqual(finder([[1, 2], [0, 0], [3, 0]]).find(3), [])
            self.assertEqual(finder([[1, 0, 2], [3, 0, 0]]).find(2), [])
            self.assertEqual(finder([[1, 5], [6, 0]]).find(6), [1, 6])

    def test_one_column(self):
        for finder in FINDERS:
            self.assertEqual(finder([[0], [1], [2], [2], [3]]).find(2), [0, 1, 2])
            self.assertEqual(finder([[0], [1], [2], [2], [3]]).find(3), [])
            self.assertEqual(finder([[0], [1]]).find(0), [0])


if __name__ == "__main__":
    unittest.main()
