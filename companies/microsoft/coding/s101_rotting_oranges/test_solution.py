"""Tests for s101: rotting oranges."""

import copy
import random
import unittest

from solution import (
    NEVER,
    NO_ORANGE,
    minutes_from_cells,
    minutes_until_all_rotten,
    rot_minutes,
)


def simulate(grid):
    """Rescan the whole grid every minute. Return (answer, minute table)."""
    now = [list(row) for row in grid]
    table = [[{0: -2, 1: -1, 2: 0}[cell] for cell in row] for row in grid]
    minute = 0
    while True:
        after = [row[:] for row in now]
        changed = False
        for r in range(len(now)):
            for c in range(len(now[0])):
                if now[r][c] != 1:
                    continue
                near = []
                if r > 0:
                    near.append(now[r - 1][c])
                if r + 1 < len(now):
                    near.append(now[r + 1][c])
                if c > 0:
                    near.append(now[r][c - 1])
                if c + 1 < len(now[0]):
                    near.append(now[r][c + 1])
                if 2 in near:
                    after[r][c] = 2
                    table[r][c] = minute + 1
                    changed = True
        if not changed:
            left = any(1 in row for row in now)
            return (-1 if left else minute), table
        minute += 1
        now = after


def cells_of(grid, value):
    return [
        (r, c) for r, row in enumerate(grid) for c, x in enumerate(row) if x == value
    ]


EXAMPLES = [
    ([[2, 1, 1, 0], [0, 1, 0, 1], [1, 1, 1, 1]], 6),
    ([[2, 1, 1, 1, 2]], 2),
    ([[2, 1], [1, 1]], 2),
    ([[2, 1, 0, 1]], -1),
    ([[0, 2]], 0),
    ([[1]], -1),
]

BAD_GRIDS = [
    [[2, 1], [1]],
    [[1], [1, 2]],
    [[3]],
    [[-1]],
    [["1"]],
    [[True]],
    [[1.0]],
    [[None]],
]


class MinutesTests(unittest.TestCase):
    def test_examples(self):
        for grid, want in EXAMPLES:
            with self.subTest(grid=grid):
                self.assertEqual(minutes_until_all_rotten(grid), want)

    def test_changes_of_one_minute_do_not_chain(self):
        self.assertEqual(minutes_until_all_rotten([[2] + [1] * 9]), 9)
        self.assertEqual(minutes_until_all_rotten([[1] * 9 + [2]]), 9)
        self.assertEqual(minutes_until_all_rotten([[2]] + [[1]] * 9), 9)

    def test_corner_contact_does_not_spread(self):
        self.assertEqual(minutes_until_all_rotten([[2, 0], [0, 1]]), -1)

    def test_opposite_borders_do_not_touch(self):
        self.assertEqual(minutes_until_all_rotten([[2, 0, 1]]), -1)
        self.assertEqual(minutes_until_all_rotten([[1, 0, 2]]), -1)
        self.assertEqual(minutes_until_all_rotten([[2], [0], [1]]), -1)
        self.assertEqual(minutes_until_all_rotten([[1], [0], [2]]), -1)

    def test_nothing_fresh(self):
        for grid in ([], [[]], [[], []], [[0]], [[2]], [[0, 0], [0, 0]], [[2, 2]]):
            with self.subTest(grid=grid):
                self.assertEqual(minutes_until_all_rotten(grid), 0)

    def test_fresh_without_rotten(self):
        self.assertEqual(minutes_until_all_rotten([[1, 1], [0, 1]]), -1)

    def test_one_group_rots_and_another_survives(self):
        self.assertEqual(minutes_until_all_rotten([[2, 1, 1], [0, 0, 0], [1, 1, 1]]), -1)

    def test_input_is_unchanged(self):
        grid = [[2, 1, 1], [0, 1, 1]]
        before = copy.deepcopy(grid)
        minutes_until_all_rotten(grid)
        rot_minutes(grid)
        self.assertEqual(grid, before)

    def test_tuples_are_accepted(self):
        self.assertEqual(minutes_until_all_rotten(((2, 1, 1),)), 2)

    def test_bad_input(self):
        for grid in BAD_GRIDS:
            for function in (minutes_until_all_rotten, rot_minutes):
                with self.subTest(grid=grid, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(grid)

    def test_long_winding_path(self):
        # A single lane of fresh oranges snakes through 301 rows of 299 cells.
        side = 299
        grid = []
        for r in range(301):
            if r % 2 == 0:
                grid.append([1] * side)
            else:
                gap = side - 1 if r % 4 == 1 else 0
                grid.append([int(c == gap) for c in range(side)])
        oranges = sum(map(sum, grid))
        grid[0][0] = 2
        self.assertEqual(minutes_until_all_rotten(grid), oranges - 1)

    def test_wall_forces_a_detour(self):
        # The target is 2 columns from the source, but the walk around is 10.
        grid = [
            [2, 0, 1],
            [1, 0, 1],
            [1, 0, 1],
            [1, 0, 1],
            [1, 1, 1],
        ]
        self.assertEqual(minutes_until_all_rotten(grid), 10)
        self.assertEqual(rot_minutes(grid)[0][2], 10)

    def test_blocked_source_does_not_stop_the_others(self):
        grid = [[2, 0, 0, 0], [0, 0, 2, 1], [0, 0, 0, 1]]
        self.assertEqual(minutes_until_all_rotten(grid), 2)

    def test_empty_row_next_to_a_full_row_is_rejected(self):
        for grid in ([[], [1]], [[1], []]):
            with self.subTest(grid=grid):
                with self.assertRaises(ValueError):
                    minutes_until_all_rotten(grid)

    def test_open_grid_from_a_corner(self):
        grid = [[1] * 300 for _ in range(300)]
        grid[0][0] = 2
        self.assertEqual(minutes_until_all_rotten(grid), 598)


class RotMinutesTests(unittest.TestCase):
    def test_constants(self):
        self.assertEqual((NEVER, NO_ORANGE), (-1, -2))

    def test_examples(self):
        self.assertEqual(rot_minutes([[2, 1, 0, 1]]), [[0, 1, NO_ORANGE, NEVER]])
        self.assertEqual(
            rot_minutes([[2, 1, 1, 0], [0, 1, 0, 1], [1, 1, 1, 1]]),
            [[0, 1, 2, -2], [-2, 2, -2, 6], [4, 3, 4, 5]],
        )

    def test_empty(self):
        self.assertEqual(rot_minutes([]), [])
        self.assertEqual(rot_minutes([[]]), [[]])


class FromCellsTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(minutes_from_cells([(0, 1), (0, 2)], [(0, 0)]), 2)
        for grid, want in EXAMPLES:
            with self.subTest(grid=grid):
                got = minutes_from_cells(cells_of(grid, 1), cells_of(grid, 2))
                self.assertEqual(got, want)

    def test_huge_coordinates(self):
        far = 10**12
        fresh = [(far, far + 1), (far + 1, far + 1), (0, 0)]
        self.assertEqual(minutes_from_cells(fresh, [(far, far), (0, 1)]), 2)
        self.assertEqual(minutes_from_cells(fresh, [(far, far)]), -1)

    def test_no_oranges_and_repeats(self):
        self.assertEqual(minutes_from_cells([], []), 0)
        self.assertEqual(minutes_from_cells([], [(3, 3)]), 0)
        self.assertEqual(minutes_from_cells([(0, 1), (0, 1)], [(0, 0), (0, 0)]), 1)

    def test_accepts_generators(self):
        fresh = (cell for cell in [(0, 1)])
        rotten = (cell for cell in [(0, 0)])
        self.assertEqual(minutes_from_cells(fresh, rotten), 1)

    def test_bad_input(self):
        good = [(9, 9)]
        for bad in ((-1, 0), (0, -1), (0.0, 1), (0, True), ("0", 1), (1, 2, 3), 5):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    minutes_from_cells([bad], good)
                with self.assertRaises(ValueError):
                    minutes_from_cells(good, [bad])
        with self.assertRaises(ValueError):
            minutes_from_cells([(0, 0)], [(0, 0)])


class RandomizedTests(unittest.TestCase):
    def test_against_minute_by_minute_rescan(self):
        rng = random.Random(101)
        answers = set()
        for _ in range(2000):
            rows, cols = rng.randint(1, 7), rng.randint(1, 7)
            weights = rng.choice(((1, 8, 1), (3, 6, 1), (1, 1, 1), (0, 15, 1)))
            grid = [rng.choices((0, 1, 2), weights, k=cols) for _ in range(rows)]
            want, table = simulate(grid)
            answers.add(want)
            self.assertEqual(minutes_until_all_rotten(grid), want, grid)
            self.assertEqual(rot_minutes(grid), table, grid)
            fresh, rotten = cells_of(grid, 1), cells_of(grid, 2)
            rng.shuffle(fresh)
            rng.shuffle(rotten)
            self.assertEqual(minutes_from_cells(fresh, rotten), want, grid)
        # The sample holds failures, instant answers and long spreads.
        self.assertTrue({-1, 0, 1} <= answers and max(answers) >= 6)


if __name__ == "__main__":
    unittest.main()
