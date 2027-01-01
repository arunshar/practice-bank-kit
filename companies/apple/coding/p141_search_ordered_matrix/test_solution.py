"""Tests for p141. The reference answers come from a full scan in this file."""

import random
import unittest

from solution import (
    count_in_range,
    find_cell,
    search_ordered_matrix,
    search_overlapping_rows,
    search_uneven_rows,
)

SOURCE = [[1, 3, 5, 7], [10, 11, 16, 20], [23, 30, 34, 60]]
REPEATS = [[1, 1, 2], [4, 4, 4], [6, 7, 7]]
# Every function that must answer the base question on a fully ordered matrix.
ALL_SEARCHES = (search_ordered_matrix, search_uneven_rows, search_overlapping_rows)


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


def ordered_rows(rng, lengths):
    """Rows that ascend with repeats, where each row starts above the last one."""
    value = rng.randint(-15, 0)
    rows = []
    for length in lengths:
        row = []
        for _ in range(length):
            row.append(value)
            value += rng.choice((0, 0, 1, 2))
        rows.append(row)
        value = row[-1] + rng.randint(1, 3)
    return rows


def rows_and_columns(rng, rows, cols):
    """Each cell is the larger of its two earlier neighbors plus a random step."""
    grid = [[0] * cols for _ in range(rows)]
    for r in range(rows):
        for c in range(cols):
            near = [-5]
            if r:
                near.append(grid[r - 1][c])
            if c:
                near.append(grid[r][c - 1])
            grid[r][c] = max(near) + rng.randint(0, 2)
    return grid


class BaseProblem(unittest.TestCase):
    def test_source_examples(self):
        self.assertIs(search_ordered_matrix(SOURCE, 3), True)
        self.assertIs(search_ordered_matrix(SOURCE, 13), False)

    def test_my_examples(self):
        for target, expected in [(8, False), (23, True), (60, True), (0, False), (61, False)]:
            self.assertIs(search_ordered_matrix(SOURCE, target), expected)
        self.assertIs(search_ordered_matrix([[5]], 5), True)
        self.assertIs(search_ordered_matrix([], 5), False)
        self.assertIs(search_ordered_matrix([[]], 5), False)

    def test_every_value_and_every_gap(self):
        for matrix in (SOURCE, REPEATS, [[-3, -1, 0]], [[-3], [-1], [0]]):
            flat = [value for row in matrix for value in row]
            for target in range(min(flat) - 2, max(flat) + 3):
                for search in ALL_SEARCHES:
                    with self.subTest(search=search.__name__, target=target):
                        self.assertIs(search(matrix, target), target in flat)

    def test_limits_of_the_source(self):
        # 10,000 distinct values from -10,000 in steps of 2.
        grid = [[-10_000 + 2 * (100 * r + c) for c in range(100)] for r in range(100)]
        for target in (-10_000, 0, 9_998):
            self.assertIs(search_ordered_matrix(grid, target), True)
        for target in (-9_999, 1, 9_999, 10_000):
            self.assertIs(search_ordered_matrix(grid, target), False)

    def test_number_of_cells_read(self):
        rng = random.Random(1411)
        for _ in range(300):
            rows, cols = rng.randint(1, 12), rng.randint(1, 12)
            grid = ordered_rows(rng, [cols] * rows)
            most = (rows * cols).bit_length()  # floor(log2(rows * cols)) + 1
            for target in range(grid[0][0] - 1, grid[-1][-1] + 2):
                wrapped, counter = counted(grid)
                search_ordered_matrix(wrapped, target)
                self.assertLessEqual(counter[0], most)

    def test_input_is_not_changed(self):
        copy = [row[:] for row in SOURCE]
        for search in ALL_SEARCHES:
            search(copy, 11)
        find_cell(copy, 11)
        count_in_range(copy, 3, 30)
        self.assertEqual(copy, SOURCE)

    def test_random_against_full_scan(self):
        rng = random.Random(141)
        for _ in range(600):
            grid = ordered_rows(rng, [rng.randint(1, 6)] * rng.randint(1, 6))
            flat = [value for row in grid for value in row]
            for target in range(flat[0] - 2, flat[-1] + 3):
                cells = [(r, c) for r, row in enumerate(grid)
                         for c, value in enumerate(row) if value == target]
                for search in ALL_SEARCHES:
                    self.assertIs(search(grid, target), bool(cells), (grid, target))
                self.assertEqual(find_cell(grid, target), cells[0] if cells else None,
                                 (grid, target))


class Position(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(find_cell(SOURCE, 16), (1, 2))
        self.assertEqual(find_cell(SOURCE, 60), (2, 3))
        self.assertIsNone(find_cell(SOURCE, 13))
        self.assertIsNone(find_cell(SOURCE, 61))
        self.assertIsNone(find_cell([], 1))
        self.assertIsNone(find_cell([[]], 1))

    def test_leftmost_of_equal_values(self):
        self.assertEqual(find_cell(REPEATS, 1), (0, 0))
        self.assertEqual(find_cell(REPEATS, 4), (1, 0))
        self.assertEqual(find_cell(REPEATS, 7), (2, 1))


class CountInRange(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(count_in_range(REPEATS, 2, 6), 5)
        self.assertEqual(count_in_range(REPEATS, 4, 4), 3)
        self.assertEqual(count_in_range(REPEATS, 3, 3), 0)
        self.assertEqual(count_in_range(REPEATS, -9, 99), 9)
        self.assertEqual(count_in_range(REPEATS, 6, 2), 0)
        self.assertEqual(count_in_range([], 1, 2), 0)
        self.assertEqual(count_in_range([[]], 1, 2), 0)

    def test_random_against_full_scan(self):
        rng = random.Random(1412)
        for _ in range(800):
            grid = ordered_rows(rng, [rng.randint(1, 5)] * rng.randint(1, 5))
            a, b = rng.randint(-18, 15), rng.randint(-18, 15)
            expected = sum(a <= value <= b for row in grid for value in row)
            self.assertEqual(count_in_range(grid, a, b), expected, (grid, a, b))


class UnevenRows(unittest.TestCase):
    def test_examples(self):
        rows = [[1, 4], [6], [8, 8, 9, 15]]
        for target in range(-1, 18):
            self.assertIs(search_uneven_rows(rows, target), target in (1, 4, 6, 8, 9, 15))
        self.assertIs(search_uneven_rows([], 1), False)

    def test_random_against_full_scan(self):
        rng = random.Random(1413)
        for _ in range(500):
            rows = ordered_rows(rng, [rng.randint(1, 7) for _ in range(rng.randint(1, 7))])
            flat = {value for row in rows for value in row}
            for target in range(rows[0][0] - 2, rows[-1][-1] + 3):
                self.assertIs(search_uneven_rows(rows, target), target in flat, (rows, target))


class OverlappingRows(unittest.TestCase):
    def test_examples(self):
        grid = [[1, 4, 9], [2, 6, 12], [3, 7, 13]]
        for target in range(0, 15):
            self.assertIs(search_overlapping_rows(grid, target),
                          target in (1, 2, 3, 4, 6, 7, 9, 12, 13))
        self.assertIs(search_overlapping_rows([], 1), False)
        self.assertIs(search_overlapping_rows([[]], 1), False)

    def test_random_against_full_scan(self):
        rng = random.Random(1414)
        for _ in range(500):
            rows, cols = rng.randint(1, 6), rng.randint(1, 6)
            grid = rows_and_columns(rng, rows, cols)
            flat = {value for row in grid for value in row}
            for target in range(-7, grid[-1][-1] + 2):
                wrapped, counter = counted(grid)
                self.assertIs(search_overlapping_rows(wrapped, target), target in flat,
                              (grid, target))
                self.assertLessEqual(counter[0], rows + cols - 1)

class Adversarial(unittest.TestCase):
    def test_rows_of_one_repeated_value(self):
        # All copies are in one row, and a probe almost never lands on the first copy.
        grid = [[10 * r] * 100 for r in range(100)]
        for r in range(100):
            self.assertEqual(find_cell(grid, 10 * r), (r, 0))
            self.assertIsNone(find_cell(grid, 10 * r + 5))
            self.assertEqual(count_in_range(grid, 10 * r, 10 * r), 100)
            self.assertEqual(count_in_range(grid, 10 * r + 1, 10 * r + 9), 0)
            self.assertIs(search_ordered_matrix(grid, 10 * r), True)

    def test_the_variants_read_few_cells_too(self):
        rng = random.Random(1415)
        for _ in range(300):
            lengths = [rng.randint(1, 40) for _ in range(rng.randint(1, 40))]
            rows = ordered_rows(rng, lengths)
            wrapped, counter = counted(rows)
            search_uneven_rows(wrapped, rng.randint(-16, rows[-1][-1] + 1))
            self.assertLessEqual(
                counter[0], len(rows).bit_length() + max(lengths).bit_length() + 1)
            cols = rng.randint(1, 20)
            grid = ordered_rows(rng, [cols] * rng.randint(1, 20))
            most = (len(grid) * cols).bit_length()
            wrapped, counter = counted(grid)
            find_cell(wrapped, rng.randint(-16, grid[-1][-1] + 1))
            self.assertLessEqual(counter[0], most + 1)


if __name__ == "__main__":
    unittest.main()
