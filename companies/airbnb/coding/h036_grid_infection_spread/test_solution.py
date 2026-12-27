"""Tests for h036: grid infection spread with a diagonal follow-up."""

import copy
import random
import unittest

from solution import NEVER, infection_rounds, largest_outbreak, rounds_to_infect_all


def touching(a, b, diagonal):
    dr, dc = abs(a[0] - b[0]), abs(a[1] - b[1])
    return max(dr, dc) == 1 if diagonal else dr + dc == 1


def simulate(grid, diagonal):
    """Compare every healthy person with every infected one in each round."""
    cells = {(r, c): x for r, row in enumerate(grid) for c, x in enumerate(row)}
    infected = {p for p, x in cells.items() if x == 2}
    healthy = {p for p, x in cells.items() if x == 1}
    table = [[0 if x == 2 else -1 for x in row] for row in grid]
    rounds = 0
    while True:
        new = {p for p in healthy if any(touching(p, q, diagonal) for q in infected)}
        if not new:
            return (-1 if healthy else rounds), table
        rounds += 1
        for r, c in new:
            table[r][c] = rounds
        infected |= new
        healthy -= new


def brute_outbreak(grid, diagonal):
    """Try every person as the first patient."""
    best = 0
    for r, row in enumerate(grid):
        for c, x in enumerate(row):
            if x == 1:
                trial = [list(line) for line in grid]
                trial[r][c] = 2
                _, table = simulate(trial, diagonal)
                best = max(best, sum(v >= 0 for line in table for v in line))
    return best


def serpentine(rows, cols):
    """Full even rows, joined by one person at alternating ends. rows is odd."""
    grid = [[1] * cols if r % 2 == 0 else [0] * cols for r in range(rows)]
    for r in range(1, rows, 2):
        grid[r][cols - 1 if r % 4 == 1 else 0] = 1
    return grid


# (grid, answer for straight spread, answer with diagonal spread)
EXAMPLES = [
    ([[2, 1, 1], [1, 1, 1]], 3, 2),
    ([[2, 1, 0], [0, 1, 1], [1, 0, 1]], -1, 2),
    ([[2, 0], [0, 1]], -1, 1),
    ([[0, 2]], 0, 0),
    ([[0, 1]], -1, -1),
]


class RoundsTests(unittest.TestCase):
    def test_examples(self):
        for grid, straight, diagonal in EXAMPLES:
            with self.subTest(grid=grid):
                self.assertEqual(rounds_to_infect_all(grid), straight)
                self.assertEqual(rounds_to_infect_all(grid, False), straight)
                self.assertEqual(rounds_to_infect_all(grid, diagonal=True), diagonal)

    def test_infections_of_one_round_do_not_help_each_other(self):
        self.assertEqual(rounds_to_infect_all([[2] + [1] * 9]), 9)
        self.assertEqual(rounds_to_infect_all([[1] * 9 + [2]]), 9)

    def test_several_starting_patients_spread_together(self):
        self.assertEqual(rounds_to_infect_all([[2, 1, 1, 1, 1, 2]]), 2)
        self.assertEqual(rounds_to_infect_all([[2, 1, 1, 1, 2]]), 2)

    def test_every_corner_direction(self):
        for row, col in ((0, 0), (0, 2), (2, 0), (2, 2)):
            grid = [[0, 0, 0], [0, 2, 0], [0, 0, 0]]
            grid[row][col] = 1
            with self.subTest(row=row, col=col):
                self.assertEqual(rounds_to_infect_all(grid), -1)
                self.assertEqual(rounds_to_infect_all(grid, True), 1)

    def test_every_straight_direction(self):
        for row, col in ((0, 1), (1, 0), (1, 2), (2, 1)):
            grid = [[0, 0, 0], [0, 2, 0], [0, 0, 0]]
            grid[row][col] = 1
            for diagonal in (False, True):
                with self.subTest(row=row, col=col, diagonal=diagonal):
                    self.assertEqual(rounds_to_infect_all(grid, diagonal), 1)

    def test_borders_do_not_wrap(self):
        self.assertEqual(rounds_to_infect_all([[2, 0, 1]], True), -1)
        self.assertEqual(rounds_to_infect_all([[2], [0], [1]], True), -1)
        self.assertEqual(rounds_to_infect_all([[2, 1, 1, 1]]), 3)

    def test_empty_cells_block(self):
        self.assertEqual(rounds_to_infect_all([[2, 0, 1], [1, 1, 1]]), 4)
        self.assertEqual(rounds_to_infect_all([[2, 0, 1], [1, 1, 1]], True), 2)

    def test_small_grids(self):
        for grid, want in (([], 0), ([[]], 0), ([[0]], 0), ([[2]], 0), ([[1]], -1)):
            for diagonal in (False, True):
                with self.subTest(grid=grid, diagonal=diagonal):
                    self.assertEqual(rounds_to_infect_all(grid, diagonal), want)

    def test_full_grid_matches_distance_formulas(self):
        for row, col in ((0, 0), (2, 3), (4, 6)):
            grid = [[1] * 7 for _ in range(5)]
            grid[row][col] = 2
            down, across = max(row, 4 - row), max(col, 6 - col)
            self.assertEqual(rounds_to_infect_all(grid), down + across)
            self.assertEqual(rounds_to_infect_all(grid, True), max(down, across))

    def test_one_group_without_a_patient_decides_the_answer(self):
        # The left group finishes, but nobody can infect the last column.
        grid = [[2, 1, 0, 1], [1, 1, 0, 1]]
        for diagonal in (False, True):
            self.assertEqual(rounds_to_infect_all(grid, diagonal), -1)
        grid[1][3] = 2
        self.assertEqual(rounds_to_infect_all(grid), 2)
        self.assertEqual(rounds_to_infect_all(grid, True), 1)

    def test_the_slowest_group_sets_the_rounds(self):
        # The patient seen last finishes first, so the last cell is not the answer.
        grid = [[1, 1, 1, 1, 2], [0, 0, 0, 0, 0], [0, 0, 0, 2, 1]]
        for diagonal in (False, True):
            self.assertEqual(rounds_to_infect_all(grid, diagonal), 4)

    def test_long_path(self):
        # 100 full rows of 101 people and 99 joining people make 10,199 people.
        grid = serpentine(199, 101)
        grid[0][0] = 2
        self.assertEqual(rounds_to_infect_all(grid), 10198)


class InfectionRoundsTests(unittest.TestCase):
    def test_example(self):
        grid = [[2, 1, 0], [0, 1, 1], [1, 0, 1]]
        self.assertEqual(NEVER, -1)
        self.assertEqual(infection_rounds(grid), [[0, 1, -1], [-1, 2, 3], [-1, -1, 4]])
        self.assertEqual(
            infection_rounds(grid, True), [[0, 1, -1], [-1, 1, 2], [2, -1, 2]]
        )

    def test_empty(self):
        self.assertEqual(infection_rounds([]), [])
        self.assertEqual(infection_rounds([[], []]), [[], []])


class LargestOutbreakTests(unittest.TestCase):
    def test_example(self):
        grid = [[1, 1, 0], [0, 0, 1], [1, 0, 1]]
        self.assertEqual(largest_outbreak(grid), 2)
        self.assertEqual(largest_outbreak(grid, True), 4)

    def test_small_grids(self):
        for grid, want in (([], 0), ([[]], 0), ([[0, 0]], 0), ([[1]], 1), ([[1, 1]], 2)):
            with self.subTest(grid=grid):
                self.assertEqual(largest_outbreak(grid), want)

    def test_long_path(self):
        self.assertEqual(largest_outbreak(serpentine(199, 101)), 10199)


class InputTests(unittest.TestCase):
    def test_input_is_unchanged(self):
        sick, well = [[2, 1, 0], [1, 1, 1]], [[1, 1, 0], [1, 1, 1]]
        before = copy.deepcopy((sick, well))
        rounds_to_infect_all(sick)
        infection_rounds(sick, True)
        largest_outbreak(well)
        self.assertEqual((sick, well), before)

    def test_tuples_are_accepted(self):
        self.assertEqual(rounds_to_infect_all(((2, 1, 1),)), 2)

    def test_bad_grids(self):
        bad = ([[0, 1], [0]], [[3]], [[-1]], [["1"]], [[True]], [[1.0]], [[None]])
        for grid in bad:
            for function in (rounds_to_infect_all, infection_rounds, largest_outbreak):
                with self.subTest(grid=grid, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(grid)
        with self.assertRaises(ValueError):
            largest_outbreak([[1, 2]])

    def test_bad_diagonal(self):
        for diagonal in (1, 0, None, "yes"):
            for function in (rounds_to_infect_all, infection_rounds, largest_outbreak):
                with self.subTest(diagonal=diagonal, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function([[1]], diagonal)


class RandomizedTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(36)
        finished = unreachable = 0
        for _ in range(800):
            rows, cols = rng.randint(1, 6), rng.randint(1, 6)
            weights = rng.choice(((1, 6, 1), (4, 5, 1), (5, 4, 1), (0, 9, 1)))
            grid = [rng.choices((0, 1, 2), weights, k=cols) for _ in range(rows)]
            well = [[min(x, 1) for x in row] for row in grid]
            for diagonal in (False, True):
                want, table = simulate(grid, diagonal)
                finished += want > 0
                unreachable += want == -1
                message = (grid, diagonal)
                self.assertEqual(rounds_to_infect_all(grid, diagonal), want, message)
                self.assertEqual(infection_rounds(grid, diagonal), table, message)
                if rows * cols <= 16:
                    self.assertEqual(
                        largest_outbreak(well, diagonal),
                        brute_outbreak(well, diagonal),
                        (well, diagonal),
                    )
        # The sample must hold plenty of both outcomes.
        self.assertGreater(finished, 100)
        self.assertGreater(unreachable, 100)


if __name__ == "__main__":
    unittest.main()
