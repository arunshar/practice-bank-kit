"""Tests for m014. Any valid index is accepted, so most tests check the property."""
import itertools
import random
import unittest
from collections.abc import Sequence

from solution import (
    find_local_minimum,
    find_local_minimum_fewest_branches,
    find_peak,
    find_peak_grid,
    find_strict_local_minimum,
    solve_local_minimum,
)

INF = float("inf")
MINIMUM_FUNCTIONS = (find_local_minimum, find_local_minimum_fewest_branches)


def all_peaks(nums):
    padded = [-INF, *nums, -INF]
    return [i for i in range(len(nums)) if padded[i] < padded[i + 1] > padded[i + 2]]


def all_minima(nums):
    padded = [INF, *nums, INF]
    return [i for i in range(len(nums)) if padded[i] > padded[i + 1] < padded[i + 2]]


def all_grid_peaks(grid):
    rows, cols = len(grid), len(grid[0])
    found = []
    for r in range(rows):
        for c in range(cols):
            around = [(r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)]
            if all(
                grid[r][c] > grid[a][b]
                for a, b in around
                if 0 <= a < rows and 0 <= b < cols
            ):
                found.append((r, c))
    return found


def random_line(rng, n, spread):
    """Random values with no two adjacent values equal."""
    nums = []
    while len(nums) < n:
        value = rng.randint(-spread, spread)
        if not nums or nums[-1] != value:
            nums.append(value)
    return nums


def random_grid(rng, rows, cols, spread):
    """Random cells that differ from the cells above and to the left."""
    grid = [[0] * cols for _ in range(rows)]
    for r in range(rows):
        for c in range(cols):
            banned = set()
            if r:
                banned.add(grid[r - 1][c])
            if c:
                banned.add(grid[r][c - 1])
            grid[r][c] = rng.choice([v for v in range(spread) if v not in banned])
    return grid


class Counted(Sequence):
    """A read-only sequence that computes its values and counts the reads."""

    def __init__(self, size, value_at, counter):
        self.size, self.value_at, self.counter = size, value_at, counter

    def __len__(self):
        return self.size

    def __getitem__(self, i):
        if not 0 <= i < self.size:
            raise IndexError(i)
        self.counter[0] += 1
        return self.value_at(i)


class PeakTests(unittest.TestCase):
    def test_examples(self):
        for nums, accepted in [
            ([1, 6, 4], {1}),
            ([2, 5, 9], {2}),
            ([9, 5, 2], {0}),
            ([1, 3, 2, 7, 4], {1, 3}),
            ([-8], {0}),
        ]:
            with self.subTest(nums=nums):
                self.assertIn(find_peak(nums), accepted)

    def test_two_values(self):
        self.assertEqual(find_peak([1, 2]), 1)
        self.assertEqual(find_peak([2, 1]), 0)

    def test_empty(self):
        with self.assertRaises(ValueError):
            find_peak([])

    def test_single_peak_at_every_position(self):
        for n in range(1, 40):
            for p in range(n):
                self.assertEqual(find_peak([-abs(i - p) for i in range(n)]), p)

    def test_every_short_list(self):
        for n in range(1, 7):
            for nums in itertools.product(range(4), repeat=n):
                if all(a != b for a, b in zip(nums, nums[1:])):
                    self.assertIn(find_peak(nums), all_peaks(nums))

    def test_random(self):
        rng = random.Random(14)
        for _ in range(2000):
            nums = random_line(rng, rng.randint(1, 60), rng.choice([1, 3, 10**9]))
            before = list(nums)
            self.assertIn(find_peak(nums), all_peaks(nums))
            self.assertEqual(nums, before)

    def test_reads_few_values(self):
        n = 200_000
        for p in (0, 1, 77_777, n - 2, n - 1):
            counter = [0]
            self.assertEqual(find_peak(Counted(n, lambda i: -abs(i - p), counter)), p)
            self.assertLessEqual(counter[0], 100)


class ExactCostTests(unittest.TestCase):
    def test_comparison_count_meets_the_lower_bound(self):
        for n in range(1, 70):
            rounds = (n - 1).bit_length()  # the ceiling of log2(n)
            for p in range(n):
                for function, sign in ((find_peak, -1), (find_local_minimum, 1),
                                       (find_local_minimum_fewest_branches, 1)):
                    counter = [0]
                    line = Counted(n, lambda i: sign * abs(i - p), counter)
                    self.assertEqual(function(line), p)
                    self.assertLessEqual(counter[0], 2 * rounds)

    def test_values_too_close_for_floats(self):
        big = 10**30
        self.assertEqual(find_peak([big, big + 1, big]), 1)
        for function in MINIMUM_FUNCTIONS:
            self.assertEqual(function([-big, -big - 1, -big]), 1)


class LocalMinimumTests(unittest.TestCase):
    def test_source_example(self):
        for function in MINIMUM_FUNCTIONS:
            self.assertEqual(function([9, 7, 3, 5, 8]), 2)
        self.assertEqual(solve_local_minimum("5\n9 7 3 5 8\n"), "2")

    def test_examples_and_edges(self):
        for function in MINIMUM_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertIn(function([4, 1, 3, 0, 2]), {1, 3})
                self.assertEqual(function([5]), 0)
                self.assertEqual(function([1, 2]), 0)
                self.assertEqual(function([2, 1]), 1)
                self.assertEqual(function([1, 2, 3, 4]), 0)
                self.assertEqual(function([4, 3, 2, 1]), 3)
                with self.assertRaises(ValueError):
                    function([])

    def test_single_minimum_at_every_position(self):
        for function in MINIMUM_FUNCTIONS:
            for n in range(1, 40):
                for p in range(n):
                    self.assertEqual(function([abs(i - p) for i in range(n)]), p)

    def test_every_short_list(self):
        for n in range(1, 7):
            for nums in itertools.product(range(4), repeat=n):
                if all(a != b for a, b in zip(nums, nums[1:])):
                    for function in MINIMUM_FUNCTIONS:
                        self.assertIn(function(nums), all_minima(nums))

    def test_random(self):
        rng = random.Random(162)
        for _ in range(2000):
            nums = random_line(rng, rng.randint(1, 60), rng.choice([1, 3, 10**9]))
            before = list(nums)
            for function in MINIMUM_FUNCTIONS:
                self.assertIn(function(nums), all_minima(nums))
            self.assertEqual(nums, before)

    def test_reads_few_values(self):
        n = 200_000
        for function in MINIMUM_FUNCTIONS:
            for p in (0, 1, 77_777, n - 2, n - 1):
                counter = [0]
                self.assertEqual(function(Counted(n, lambda i: abs(i - p), counter)), p)
                self.assertLessEqual(counter[0], 100)


class TextFormatTests(unittest.TestCase):
    def test_signs_and_spacing(self):
        self.assertEqual(solve_local_minimum(" 3 \n 4  -2\n +7 "), "1")
        self.assertEqual(solve_local_minimum("1\n0"), "0")

    def test_bad_text(self):
        for text in ("", "0", "0\n", "-1\n5", "2\n1", "2\n1 2 3", "2\n1 x",
                     "2\n1 2.5", "2\n1 1_0", "2\n1 \u0663"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve_local_minimum(text)


class StrictMinimumWithTiesTests(unittest.TestCase):
    def test_examples_and_edges(self):
        for nums, expected in [
            ([2, 2, 1, 3], 2),
            ([5, 5, 5], None),
            ([5], 0),
            ([5, 5], None),
            ([1, 1, 2], None),
            ([2, 1, 1], None),
            ([2, 1, 1, 2], None),
            ([1, 1, 0], 2),
            ([0, 1, 1], 0),
            ([3, 1, 2, 0], 1),
        ]:
            with self.subTest(nums=nums):
                self.assertEqual(find_strict_local_minimum(nums), expected)

    def test_empty(self):
        with self.assertRaises(ValueError):
            find_strict_local_minimum([])

    def test_every_short_list(self):
        for n in range(1, 8):
            for nums in itertools.product(range(3), repeat=n):
                expected = next(iter(all_minima(nums)), None)
                self.assertEqual(find_strict_local_minimum(nums), expected)


class GridTests(unittest.TestCase):
    def test_example(self):
        self.assertIn(find_peak_grid([[1, 4], [3, 2]]), {(0, 1), (1, 0)})

    def test_thin_grids(self):
        self.assertEqual(find_peak_grid([[7]]), (0, 0))
        self.assertEqual(find_peak_grid([[1, 2, 3]]), (0, 2))
        self.assertEqual(find_peak_grid([[3, 2, 1]]), (0, 0))
        self.assertEqual(find_peak_grid([[1], [5], [2]]), (1, 0))

    def test_bad_shapes(self):
        for grid in ([], [[]], [[], []], [[1, 2], [3]], [[1], [2, 3]], [[], [1]]):
            with self.subTest(grid=grid), self.assertRaises(ValueError):
                find_peak_grid(grid)

    def test_single_peak_at_every_cell(self):
        for rows, cols in ((1, 6), (6, 1), (4, 5), (5, 4)):
            for p in range(rows):
                for q in range(cols):
                    grid = [[-abs(r - p) - abs(c - q) for c in range(cols)]
                            for r in range(rows)]
                    self.assertEqual(find_peak_grid(grid), (p, q))

    def test_random(self):
        rng = random.Random(1901)
        for _ in range(3000):
            grid = random_grid(rng, rng.randint(1, 7), rng.randint(1, 9),
                               rng.choice([3, 5, 100]))
            before = [list(row) for row in grid]
            self.assertIn(find_peak_grid(grid), all_grid_peaks(grid))
            self.assertEqual(grid, before)

    def test_column_maximum_in_several_rows(self):
        # Only the first and last rows of the middle column hold its maximum, and
        # their right neighbors point in different directions.
        for grid in (
            [[1, 9, 8], [0, 2, 3], [1, 9, 10]],
            [[1, 9, 10], [0, 2, 3], [1, 9, 8]],
            [[8, 9, 1], [3, 2, 0], [10, 9, 1]],
        ):
            with self.subTest(grid=grid):
                self.assertIn(find_peak_grid(grid), all_grid_peaks(grid))

    def test_reads_few_cells(self):
        rows, cols = 8, 100_000
        for p, q in ((0, 0), (3, 33_333), (7, cols - 1)):
            counter = [0]
            grid = [Counted(cols, lambda c, r=r: -abs(r - p) - abs(c - q), counter)
                    for r in range(rows)]
            self.assertEqual(find_peak_grid(grid), (p, q))
            self.assertLessEqual(counter[0], 1000)


if __name__ == "__main__":
    unittest.main()
