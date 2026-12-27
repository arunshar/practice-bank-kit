"""Tests for p014: plant infection spread, days until stable."""

import copy
import random
import unittest

from solution import (
    NEVER,
    days_until_stable,
    days_until_stable_from_cells,
    infection_days,
)


def simulate(grid, k):
    """Rescan the whole grid every day. Return (days, day table)."""
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    now = [row[:] for row in grid]
    table = [[0 if cell else -1 for cell in row] for row in grid]
    days = 0
    while True:
        after = [row[:] for row in now]
        changed = False
        for r in range(rows):
            for c in range(cols):
                if now[r][c]:
                    continue
                near = 0
                for dr in (-1, 0, 1):
                    for dc in (-1, 0, 1):
                        if (dr or dc) and 0 <= r + dr < rows and 0 <= c + dc < cols:
                            near += now[r + dr][c + dc]
                if near >= k:
                    after[r][c] = 1
                    table[r][c] = days + 1
                    changed = True
        if not changed:
            return days, table
        days += 1
        now = after


def cells_of(grid):
    return [(r, c) for r, row in enumerate(grid) for c, x in enumerate(row) if x]


EXAMPLES = [
    ([[1, 0, 0, 0]], 1, 3),
    ([[1, 1, 0], [0, 0, 0], [0, 0, 0]], 2, 3),
    ([[1, 0, 1], [0, 0, 0], [1, 0, 1]], 3, 2),
    ([[1, 1, 0], [1, 1, 0], [0, 0, 0]], 3, 0),
    ([[0, 0], [0, 0]], 1, 0),
    ([[0, 1], [0, 0]], 0, 1),
]


class DaysUntilStableTests(unittest.TestCase):
    def test_examples(self):
        for grid, k, want in EXAMPLES:
            with self.subTest(grid=grid, k=k):
                self.assertEqual(days_until_stable(grid, k), want)

    def test_infections_of_one_day_do_not_help_each_other(self):
        # Reading order would otherwise finish a whole row in one day.
        self.assertEqual(days_until_stable([[1] + [0] * 9], 1), 9)
        self.assertEqual(days_until_stable([[0] * 9 + [1]], 1), 9)

    def test_diagonal_neighbors_count(self):
        self.assertEqual(days_until_stable([[1, 0], [0, 0]], 1), 1)
        self.assertEqual(infection_days([[1, 1], [1, 0]], 3), [[0, 0], [0, 1]])

    def test_opposite_borders_do_not_touch(self):
        self.assertEqual(days_until_stable([[1, 0, 0, 1]], 2), 0)
        self.assertEqual(days_until_stable([[1, 0, 0], [0, 0, 0], [0, 0, 0]], 1), 2)

    def test_threshold_exactly_met_and_missed_by_one(self):
        ring = [[1, 1, 1], [1, 0, 1], [1, 1, 1]]
        self.assertEqual(days_until_stable(ring, 8), 1)
        self.assertEqual(days_until_stable(ring, 9), 0)
        broken = [[0, 1, 1], [1, 0, 1], [1, 1, 1]]
        self.assertEqual(days_until_stable(broken, 7), 1)
        self.assertEqual(days_until_stable(broken, 8), 0)

    def test_zero_threshold(self):
        self.assertEqual(days_until_stable([[0, 0], [0, 0]], 0), 1)
        self.assertEqual(days_until_stable([[1, 1]], 0), 0)

    def test_small_and_empty_grids(self):
        for grid in ([], [[]], [[0]], [[1]]):
            with self.subTest(grid=grid):
                self.assertEqual(days_until_stable(grid, 1), 0)
        self.assertEqual(days_until_stable([], 0), 0)

    def test_input_is_unchanged(self):
        grid = [[1, 0, 0], [0, 0, 0]]
        before = copy.deepcopy(grid)
        days_until_stable(grid, 1)
        infection_days(grid, 1)
        self.assertEqual(grid, before)

    def test_tuples_are_accepted(self):
        self.assertEqual(days_until_stable(((1, 0, 0),), 1), 2)

    def test_bad_input(self):
        for grid in ([[0, 1], [0]], [[2]], [[-1]], [["1"]], [[True]], [[1.0]], [[None]]):
            for function in (days_until_stable, infection_days):
                with self.subTest(grid=grid, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(grid, 1)
        for k in (-1, 1.5, "1", None, True):
            for function in (days_until_stable, infection_days):
                with self.subTest(k=k, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function([[0, 1]], k)

    def test_long_row(self):
        # Three thousand days: code that repeats too much work takes seconds here.
        self.assertEqual(days_until_stable([[1] + [0] * 3000], 1), 3000)


class InfectionDaysTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            infection_days([[1, 1, 0], [0, 0, 0], [0, 0, 0]], 2),
            [[0, 0, 2], [1, 1, 2], [2, 2, 3]],
        )

    def test_plants_that_stay_healthy(self):
        self.assertEqual(NEVER, -1)
        self.assertEqual(infection_days([[1, 0, 0]], 2), [[0, NEVER, NEVER]])

    def test_zero_threshold(self):
        self.assertEqual(infection_days([[1, 0], [0, 0]], 0), [[0, 1], [1, 1]])

    def test_empty(self):
        self.assertEqual(infection_days([], 1), [])
        self.assertEqual(infection_days([[]], 1), [[]])


class FromCellsTests(unittest.TestCase):
    def test_examples(self):
        for grid, k, want in EXAMPLES:
            with self.subTest(grid=grid, k=k):
                got = days_until_stable_from_cells(
                    len(grid), len(grid[0]), cells_of(grid), k
                )
                self.assertEqual(got, want)

    def test_huge_field(self):
        size = 10**9
        cells = [(5, 5), (5, 7), (7, 5), (7, 7), (size - 1, size - 1)]
        self.assertEqual(days_until_stable_from_cells(size, size, cells, 4), 1)
        self.assertEqual(days_until_stable_from_cells(size, size, cells, 0), 1)
        self.assertEqual(days_until_stable_from_cells(size, size, [], 1), 0)

    def test_repeated_cell_counts_once(self):
        self.assertEqual(days_until_stable_from_cells(1, 2, [(0, 0), (0, 0)], 2), 0)
        self.assertEqual(days_until_stable_from_cells(1, 2, [(0, 0), (0, 0)], 0), 1)

    def test_accepts_a_generator(self):
        cells = (cell for cell in [(0, 0)])
        self.assertEqual(days_until_stable_from_cells(1, 4, cells, 1), 3)

    def test_bad_input(self):
        bad = [
            (0, 3, [], 1),
            (3, 0, [], 1),
            (-1, 3, [], 1),
            (True, 3, [], 1),
            (3, 3.0, [], 1),
            (3, 3, [(-1, 0)], 1),
            (3, 3, [(0, -1)], 1),
            (3, 3, [(3, 0)], 1),
            (3, 3, [(0, 3)], 1),
            (3, 3, [(0.0, 1)], 1),
            (3, 3, [(0, True)], 1),
            (3, 3, [5], 1),
            (3, 3, [(0, 1, 2)], 1),
            (3, 3, [(0, 0)], -1),
            (3, 3, [(0, 0)], True),
        ]
        for args in bad:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    days_until_stable_from_cells(*args)


class SpreadShapeTests(unittest.TestCase):
    def test_no_spread_past_the_bounding_box_for_four_or_more(self):
        # The infected cells touch all four sides of the box in rows and columns 3 to 6.
        cells = [(r, c) for r in range(3, 7) for c in range(3, 7) if (r + c) % 2 == 0]
        grid = [[int((r, c) in cells) for c in range(10)] for r in range(10)]
        table = infection_days(grid, 4)
        reached = {(r, c) for r in range(10) for c in range(10) if table[r][c] != NEVER}
        self.assertGreater(len(reached), len(cells))
        self.assertTrue(all(3 <= r <= 6 and 3 <= c <= 6 for r, c in reached))

    def test_threshold_three_on_full_squares(self):
        for side, k, spreads in ((2, 3, False), (3, 3, True), (3, 4, False)):
            grid = [[int(5 <= r < 5 + side and 5 <= c < 5 + side) for c in range(13)]
                    for r in range(13)]
            with self.subTest(side=side, k=k):
                full = all(day != NEVER for row in infection_days(grid, k) for day in row)
                self.assertEqual(full, spreads)


class RandomizedTests(unittest.TestCase):
    def test_against_daily_rescan(self):
        rng = random.Random(14)
        longest = 0
        for _ in range(1500):
            rows, cols = rng.randint(1, 7), rng.randint(1, 7)
            density = rng.choice((0.05, 0.2, 0.4, 0.7))
            grid = [
                [int(rng.random() < density) for _ in range(cols)] for _ in range(rows)
            ]
            k = rng.choice((0, 1, 2, 2, 3, 3, 4, 5, 8, 9))
            days, table = simulate(grid, k)
            longest = max(longest, days)
            self.assertEqual(days_until_stable(grid, k), days, (grid, k))
            self.assertEqual(infection_days(grid, k), table, (grid, k))
            cells = cells_of(grid)
            rng.shuffle(cells)
            self.assertEqual(
                days_until_stable_from_cells(rows, cols, cells, k), days, (grid, k)
            )
        self.assertGreaterEqual(longest, 5)  # the sample holds long spreads too


if __name__ == "__main__":
    unittest.main()
