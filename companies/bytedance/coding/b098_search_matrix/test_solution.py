"""Tests for b098. They import only from the module named solution."""

import math
import random
import unittest

from solution import (
    count_target,
    find_position,
    kth_smallest,
    search_fully_sorted,
    search_long_matrix,
    search_matrix,
    search_matrix_by_rows,
)

GRID = [
    [1, 3, 6, 10],
    [2, 5, 8, 13],
    [4, 9, 11, 15],
]
REPEATS = [
    [1, 2, 2],
    [2, 2, 3],
    [2, 4, 5],
]
LONG = [
    [1, 4, 6, 9, 12, 20, 31],
    [2, 5, 7, 10, 14, 22, 40],
]
SEARCHES = (search_matrix, search_matrix_by_rows, search_long_matrix)


class CountingRow:
    """A read-only row that adds one to a shared counter for each cell read."""

    def __init__(self, values, counter):
        self._values = values
        self._counter = counter

    def __len__(self):
        return len(self._values)

    def __getitem__(self, index):
        if not 0 <= index < len(self._values):
            raise IndexError("read outside the row")
        self._counter[0] += 1
        return self._values[index]


def counted(matrix):
    counter = [0]
    return [CountingRow(row, counter) for row in matrix], counter


def random_sorted_matrix(rng, rows, cols, max_step):
    """Each cell is the larger of its two earlier neighbors plus a random step."""
    grid = [[0] * cols for _ in range(rows)]
    start = rng.randint(-8, 3)
    for r in range(rows):
        for c in range(cols):
            floor = start
            if r:
                floor = max(floor, grid[r - 1][c])
            if c:
                floor = max(floor, grid[r][c - 1])
            grid[r][c] = floor + rng.randint(0, max_step)
    return grid


def brute_cells(matrix, target):
    return [
        (r, c)
        for r, row in enumerate(matrix)
        for c, value in enumerate(row)
        if value == target
    ]


def transpose(matrix):
    return [list(column) for column in zip(*matrix)]


def hard_square(n):
    """All cells on two anti-diagonals must be read to rule out the target 2."""
    def value(r, c):
        gap = r + c - (n - 1)
        if gap < 0:
            return 0
        return {0: 1, 1: 3}.get(gap, 4)

    return [[value(r, c) for c in range(n)] for r in range(n)]


class BaseSearch(unittest.TestCase):
    def check(self, matrix, target, expected):
        for search in SEARCHES:
            with self.subTest(search=search.__name__, target=target):
                self.assertIs(search(matrix, target), expected)

    def test_question_examples(self):
        self.check(GRID, 9, True)
        self.check(GRID, 7, False)
        self.check(GRID, 0, False)
        self.check(GRID, 16, False)
        self.check([], 1, False)
        self.check([[]], 1, False)
        self.check([[5]], 5, True)
        self.check([[5]], 4, False)
        self.check([[-3, -1, 0]], -1, True)
        self.check([[-3], [-1], [0]], 0, True)

    def test_every_cell_and_every_gap(self):
        present = {value for row in GRID for value in row}
        for target in range(-1, 18):
            self.check(GRID, target, target in present)

    def test_several_empty_rows(self):
        self.check([[], [], []], 0, False)

    def test_single_row_and_single_column(self):
        values = [2, 4, 4, 7, 9]
        for target in range(0, 12):
            self.check([values], target, target in values)
            self.check([[v] for v in values], target, target in values)

    def test_all_cells_equal(self):
        self.check([[4, 4], [4, 4], [4, 4]], 4, True)
        self.check([[4, 4], [4, 4], [4, 4]], 3, False)
        self.check([[4, 4], [4, 4], [4, 4]], 5, False)

    def test_ragged_rows_raise(self):
        for bad in ([[1, 2], [3]], [[1], [2, 3]], [[], [1]], [[1], []]):
            for call in SEARCHES + (find_position, count_target, search_fully_sorted):
                with self.subTest(call=call.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        call(bad, 1)
            with self.assertRaises(ValueError):
                kth_smallest(bad, 1)

    def test_input_is_not_changed(self):
        copy = [row[:] for row in GRID]
        for search in SEARCHES:
            search(copy, 9)
        count_target(copy, 9)
        kth_smallest(copy, 4)
        self.assertEqual(copy, GRID)

    def test_adversarial_zero_and_negative_with_repeats(self):
        grid = [[-3, -3, 0], [-3, 0, 0], [-1, 0, 2]]
        present = {-3, -1, 0, 2}
        for target in range(-5, 5):
            self.check(grid, target, target in present)
        self.assertEqual(find_position(grid, 0), (0, 2))
        self.assertEqual(count_target(grid, 0), 4)
        self.assertEqual(kth_smallest(grid, 4), -1)

    def test_adversarial_tall_matrix_needs_no_recursion(self):
        size = 20_000
        tall = [[2 * r] for r in range(size)]
        for target in (0, 2 * size - 2):
            self.check(tall, target, True)
        for target in (-1, 7, 2 * size):
            self.check(tall, target, False)

    def test_adversarial_values_beyond_64_bits(self):
        big = 2 ** 80
        grid = [[-big, 0], [1, big]]
        for target, expected in ((-big, True), (big, True), (big - 1, False)):
            self.check(grid, target, expected)
        self.assertEqual(kth_smallest(grid, 4), big)
        self.assertEqual(kth_smallest(grid, 1), -big)


class Position(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(find_position(GRID, 9), (2, 1))
        self.assertEqual(find_position(GRID, 1), (0, 0))
        self.assertEqual(find_position(GRID, 4), (2, 0))
        self.assertEqual(find_position(GRID, 10), (0, 3))
        self.assertEqual(find_position(GRID, 15), (2, 3))
        self.assertIsNone(find_position(GRID, 7))
        self.assertIsNone(find_position([], 7))

    def test_tie_rule_is_topmost_row_then_rightmost_column(self):
        self.assertEqual(find_position(REPEATS, 2), (0, 2))
        self.assertEqual(find_position([[1, 3], [2, 3], [2, 3]], 2), (1, 0))
        self.assertEqual(find_position([[1, 4, 4], [4, 4, 5]], 4), (0, 2))


class Count(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(count_target(REPEATS, 2), 5)
        self.assertEqual(count_target(REPEATS, 1), 1)
        self.assertEqual(count_target(REPEATS, 5), 1)
        self.assertEqual(count_target(REPEATS, 0), 0)
        self.assertEqual(count_target(REPEATS, 6), 0)
        self.assertEqual(count_target([], 6), 0)
        self.assertEqual(count_target([[]], 6), 0)
        self.assertEqual(count_target([[4, 4], [4, 4]], 4), 4)


class FullySorted(unittest.TestCase):
    def test_examples(self):
        grid = [[1, 3, 5], [7, 9, 11]]
        for target in range(0, 13):
            self.assertIs(search_fully_sorted(grid, target), target in (1, 3, 5, 7, 9, 11))
        self.assertIs(search_fully_sorted([], 1), False)
        self.assertIs(search_fully_sorted([[]], 1), False)

    def test_rows_may_touch(self):
        self.assertIs(search_fully_sorted([[1, 3], [3, 6]], 3), True)
        self.assertIs(search_fully_sorted([[1, 3], [3, 6]], 4), False)

    def test_random_against_brute_force(self):
        rng = random.Random(981)
        for _ in range(500):
            rows, cols = rng.randint(1, 5), rng.randint(1, 5)
            flat = sorted(rng.randint(-10, 20) for _ in range(rows * cols))
            grid = [flat[r * cols:(r + 1) * cols] for r in range(rows)]
            for target in range(-12, 23):
                self.assertIs(search_fully_sorted(grid, target), target in flat)

    def test_reads_are_logarithmic(self):
        grid = [list(range(r * 64, (r + 1) * 64)) for r in range(64)]
        for target in (-1, 0, 2047, 4095, 4096):
            wrapped, counter = counted(grid)
            search_fully_sorted(wrapped, target)
            self.assertLessEqual(counter[0], 13)  # floor(log2(4096)) + 1


class LongMatrix(unittest.TestCase):
    def test_examples(self):
        for grid in (LONG, transpose(LONG)):
            self.assertIs(search_long_matrix(grid, 14), True)
            self.assertIs(search_long_matrix(grid, 13), False)

    def test_every_value_in_long_rows(self):
        grid = [list(range(0, 200, 2)), list(range(2, 202, 2)), list(range(4, 204, 2))]
        for shape in (grid, transpose(grid)):
            for target in range(-2, 206):
                expected = target % 2 == 0 and 0 <= target <= 202
                self.assertIs(search_long_matrix(shape, target), expected)

    def test_read_bound(self):
        rng = random.Random(982)
        for rows, cols in ((1, 4096), (3, 4096), (8, 1000), (40, 40)):
            grid = random_sorted_matrix(rng, rows, cols, 3)
            bound = rows * (2 * math.log2(1 + cols / rows) + 3)
            low, high = grid[0][0], grid[-1][-1]
            targets = [low - 1, low, high, high + 1]
            targets += [rng.randint(low, high) for _ in range(40)]
            for shape in (grid, transpose(grid)):
                for target in targets:
                    wrapped, counter = counted(shape)
                    found = search_long_matrix(wrapped, target)
                    self.assertIs(found, bool(brute_cells(shape, target)))
                    self.assertLessEqual(counter[0], bound)


class KthSmallest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(kth_smallest(GRID, 1), 1)
        self.assertEqual(kth_smallest(GRID, 5), 5)
        self.assertEqual(kth_smallest(GRID, 12), 15)
        self.assertEqual(kth_smallest(REPEATS, 6), 2)
        self.assertEqual(kth_smallest(REPEATS, 7), 3)
        self.assertEqual(kth_smallest([[-5, -4], [-4, -1]], 3), -4)
        self.assertEqual(kth_smallest([[-5, -4], [-4, -1]], 1), -5)

    def test_bad_k_raises(self):
        for k in (0, -1, 13, True, 1.0, "1"):
            with self.subTest(k=k), self.assertRaises(ValueError):
                kth_smallest(GRID, k)
        for empty in ([], [[]]):
            with self.assertRaises(ValueError):
                kth_smallest(empty, 1)


class RandomAndCost(unittest.TestCase):
    def test_random_against_brute_force(self):
        rng = random.Random(98)
        for _ in range(1200):
            rows, cols = rng.randint(1, 7), rng.randint(1, 7)
            grid = random_sorted_matrix(rng, rows, cols, rng.choice((1, 2, 4)))
            flat = sorted(value for row in grid for value in row)
            for target in range(flat[0] - 1, flat[-1] + 2):
                cells = brute_cells(grid, target)
                for search in SEARCHES:
                    self.assertIs(search(grid, target), bool(cells), (grid, target))
                self.assertEqual(count_target(grid, target), len(cells), (grid, target))
                expected = None
                if cells:
                    top = min(r for r, _ in cells)
                    expected = (top, max(c for r, c in cells if r == top))
                self.assertEqual(find_position(grid, target), expected, (grid, target))
            k = rng.randint(1, len(flat))
            self.assertEqual(kth_smallest(grid, k), flat[k - 1], (grid, k))

    def test_walk_reads_at_most_rows_plus_cols_minus_one(self):
        rng = random.Random(983)
        for _ in range(300):
            rows, cols = rng.randint(1, 12), rng.randint(1, 12)
            grid = random_sorted_matrix(rng, rows, cols, 3)
            for target in range(grid[0][0] - 1, grid[-1][-1] + 2):
                wrapped, counter = counted(grid)
                search_matrix(wrapped, target)
                self.assertLessEqual(counter[0], rows + cols - 1)

    def test_lower_bound_construction(self):
        """Each of the 2n - 1 cells near the anti-diagonal can hide the target."""
        for n in (1, 2, 3, 6):
            grid = hard_square(n)
            wrapped, counter = counted(grid)
            self.assertIs(search_matrix(wrapped, 2), False)
            self.assertEqual(counter[0], 2 * n - 1)
            hiding = [(r, c) for r in range(n) for c in range(n) if r + c in (n - 1, n)]
            self.assertEqual(len(hiding), 2 * n - 1)
            for r, c in hiding:
                changed = [row[:] for row in grid]
                changed[r][c] = 2
                for line in changed + transpose(changed):
                    self.assertEqual(line, sorted(line))
                self.assertEqual(find_position(changed, 2), (r, c))


if __name__ == "__main__":
    unittest.main()
