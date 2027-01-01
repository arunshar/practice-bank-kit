"""Tests for b064. They import only from solution.

The brute force below stores every wall as an explicit pair of cells. It never marks a
region as sealed, so it checks the state encoding of the solution independently.
"""

import random
import unittest

from solution import (
    contain_virus,
    contain_virus_crews,
    contain_virus_fast,
    fewest_infected,
    infected_at_end,
    quarantine_log,
)

# (grid, total walls, infected cells at the end). All of these examples are our own.
EXAMPLES = [
    ([[0, 1, 0]], 2, 1),
    ([[1, 1, 1], [1, 0, 1], [1, 1, 1]], 4, 8),
    ([[1, 0, 0, 0, 0, 1, 0]], 3, 3),
    ([[0, 1], [1, 0]], 2, 4),
    ([[1, 1, 0, 0], [1, 0, 1, 0], [1, 1, 0, 0]], 6, 9),
    ([[0, 0, 1, 0], [1, 0, 0, 1]], 5, 7),
    ([[0, 0, 1, 0, 1, 0]], 2, 4),
    ([[0, 1, 0, 1, 0, 0]], 3, 4),
    ([[0, 0], [0, 0]], 0, 0),
    ([[1, 1], [1, 1]], 0, 4),
]


def wall_model_regions(infected, walls, rows, cols):
    """Return (first cell, cells, open edges to healthy cells) for each region."""
    def steps(cell):
        r, c = cell
        for other in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            inside = 0 <= other[0] < rows and 0 <= other[1] < cols
            if inside and frozenset((cell, other)) not in walls:
                yield other

    left = set(infected)
    regions = []
    while left:
        group = {min(left)}
        while True:
            more = {n for cell in group for n in steps(cell) if n in infected} - group
            if not more:
                break
            group |= more
        left -= group
        edges = {(cell, n) for cell in group for n in steps(cell) if n not in infected}
        if edges:
            regions.append((min(group), group, edges))
    return regions


def brute_simulate(grid, crews=1):
    """Return (log, walls, infected count) with explicit walls."""
    rows, cols = len(grid), len(grid[0])
    infected = {(r, c) for r in range(rows) for c in range(cols) if grid[r][c]}
    walls = set()
    log = []
    while True:
        regions = wall_model_regions(infected, walls, rows, cols)
        if not regions:
            return log, len(walls), len(infected)
        regions.sort(key=lambda x: (-len({b for _, b in x[2]}), x[0]))
        for first, _, edges in regions[:crews]:
            log.append((first, len({b for _, b in edges}), len(edges)))
            walls |= {frozenset(edge) for edge in edges}
        for _, _, edges in regions[crews:]:
            infected |= {b for _, b in edges}


def brute_fewest(infected, walls, rows, cols):
    """Try every daily choice with explicit walls and no memo."""
    regions = wall_model_regions(infected, walls, rows, cols)
    if not regions:
        return len(infected)
    results = []
    for i, (_, _, edges) in enumerate(regions):
        new_walls = walls | {frozenset(edge) for edge in edges}
        new_infected = set(infected)
        for j, (_, _, other) in enumerate(regions):
            if j != i:
                new_infected |= {b for _, b in other}
        results.append(brute_fewest(new_infected, new_walls, rows, cols))
    return min(results)


def random_grid(rng, max_side):
    rows, cols = rng.randint(1, max_side), rng.randint(1, max_side)
    density = rng.choice((0.1, 0.2, 0.3, 0.5, 0.8))
    return [[int(rng.random() < density) for _ in range(cols)] for _ in range(rows)]


class TestBase(unittest.TestCase):
    def test_examples(self):
        for grid, walls, infected in EXAMPLES:
            with self.subTest(grid=grid):
                self.assertEqual(contain_virus(grid), walls)
                self.assertEqual(contain_virus_fast(grid), walls)
                self.assertEqual(infected_at_end(grid), infected)

    def test_single_cell(self):
        for solve in (contain_virus, contain_virus_fast):
            self.assertEqual(solve([[0]]), 0)
            self.assertEqual(solve([[1]]), 0)

    def test_border_needs_no_wall(self):
        self.assertEqual(contain_virus([[1, 0], [0, 0]]), 2)
        self.assertEqual(contain_virus([[0, 0, 0], [0, 1, 0], [0, 0, 0]]), 4)

    def test_threat_counts_cells_and_not_walls(self):
        # The left region has 5 walls around 3 cells. The single cell has 4 walls and 4 cells.
        grid = [[1, 1, 0, 0], [1, 0, 1, 0], [1, 1, 0, 0]]
        self.assertEqual(
            [tuple(x) for x in quarantine_log(grid)],
            [((1, 2), 4, 4), ((0, 0), 2, 2)],
        )

    def test_input_is_unchanged_and_tuples_work(self):
        grid = [[0, 0, 1, 0], [1, 0, 0, 1]]
        for solve in (contain_virus, contain_virus_fast, infected_at_end, fewest_infected):
            solve(grid)
            self.assertEqual(grid, [[0, 0, 1, 0], [1, 0, 0, 1]])
        self.assertEqual(contain_virus(((0, 1, 0),)), 2)

    def test_bad_grids(self):
        bad = [
            [], [[]], [[], []], [[0, 1], [0]], [[0], [0, 1]], [[2]], [[-1]], [[0, True]],
            [[1.0]], [["1"]], ["01"], "01", None, [None], [[None]],
        ]
        for solve in (contain_virus, contain_virus_fast, quarantine_log, infected_at_end,
                      fewest_infected, lambda g: contain_virus_crews(g, 1)):
            for grid in bad:
                with self.subTest(grid=grid), self.assertRaises(ValueError):
                    solve(grid)

    def test_random_against_explicit_walls(self):
        rng = random.Random(64)
        for _ in range(1500):
            grid = random_grid(rng, 6)
            log, walls, infected = brute_simulate(grid)
            self.assertEqual(contain_virus(grid), walls, grid)
            self.assertEqual(contain_virus_fast(grid), walls, grid)
            self.assertEqual([tuple(x) for x in quarantine_log(grid)], log, grid)
            self.assertEqual(infected_at_end(grid), infected, grid)

    def test_full_size_grids_and_day_bound(self):
        rng = random.Random(749)
        for density in (0.01, 0.03, 0.1, 0.4):
            grid = [[int(rng.random() < density) for _ in range(50)] for _ in range(50)]
            days = len(quarantine_log(grid))
            self.assertEqual(contain_virus(grid), contain_virus_fast(grid))
            self.assertLessEqual(days * (days - 1), 8 * 50 * 50)

    def test_shared_threat_is_still_infected_from_the_other_side(self):
        # The left region threatens 4 cells and is walled. The right region also
        # threatens the cell (0, 2) between them, so that cell is infected at night.
        grid = [[0, 1, 0, 1, 0], [0, 1, 0, 0, 0]]
        for case in (grid, [row[::-1] for row in grid], grid[::-1]):
            log, walls, infected = brute_simulate(case)
            self.assertEqual(contain_virus(case), walls)
            self.assertEqual(contain_virus_fast(case), walls)
            self.assertEqual(infected_at_end(case), infected)
        self.assertEqual(infected_at_end([[0, 1, 0, 1]]), 3)

    def test_dense_ties_on_larger_grids(self):
        # A checkerboard makes every region tie, so any drift in the tie rule shows.
        for size in (7, 12, 20):
            grid = [[(r + c) % 2 for c in range(size)] for r in range(size)]
            self.assertEqual(contain_virus(grid), brute_simulate(grid)[1])
            self.assertEqual(contain_virus_fast(grid), contain_virus(grid))
        dots = [[int(r % 4 == 0 and c % 4 == 0) for c in range(17)] for r in range(17)]
        self.assertEqual(contain_virus_fast(dots), contain_virus(dots))
        self.assertEqual(contain_virus(dots), brute_simulate(dots)[1])

    def test_long_region_does_not_recurse(self):
        grid = [[1] * 20000 + [0]]
        self.assertEqual(contain_virus(grid), 1)
        self.assertEqual(contain_virus_fast(grid), 1)


class TestLog(unittest.TestCase):
    def test_merge_after_a_spread(self):
        self.assertEqual(
            [tuple(x) for x in quarantine_log([[0, 0, 1, 0], [1, 0, 0, 1]])],
            [((0, 2), 3, 3), ((0, 0), 1, 2)],
        )

    def test_two_regions_for_two_days(self):
        self.assertEqual(
            [tuple(x) for x in quarantine_log([[1, 0, 0, 0, 0, 1, 0]])],
            [((0, 5), 2, 2), ((0, 0), 1, 1)],
        )

    def test_tie_goes_to_the_smallest_first_cell(self):
        self.assertEqual(quarantine_log([[0, 1], [1, 0]])[0].first_cell, (0, 1))
        # The same row read from the other side gives a different total.
        self.assertEqual(contain_virus([[0, 0, 1, 0, 1, 0]]), 2)
        self.assertEqual(contain_virus([[0, 1, 0, 1, 0, 0]]), 3)

    def test_no_threat_means_no_entry(self):
        self.assertEqual(quarantine_log([[0, 0]]), [])
        self.assertEqual(quarantine_log([[1, 1]]), [])


class TestCrews(unittest.TestCase):
    def test_examples(self):
        grid = [[1, 0, 1, 0, 1, 0]]
        self.assertEqual([contain_virus_crews(grid, k) for k in (1, 2, 3, 9)], [2, 4, 5, 5])

    def test_random(self):
        rng = random.Random(65)
        for _ in range(500):
            grid, crews = random_grid(rng, 6), rng.randint(1, 4)
            self.assertEqual(contain_virus_crews(grid, crews), brute_simulate(grid, crews)[1])

    def test_bad_crews(self):
        for crews in (0, -1, True, 1.0, "1", None):
            with self.subTest(crews=crews), self.assertRaises(ValueError):
                contain_virus_crews([[0, 1]], crews)


class TestFewest(unittest.TestCase):
    def test_greedy_is_not_best(self):
        grid = [[0, 0, 1, 0], [1, 0, 0, 1]]
        self.assertEqual(infected_at_end(grid), 7)
        self.assertEqual(fewest_infected(grid), 6)

    def test_random(self):
        rng = random.Random(66)
        for _ in range(300):
            grid = random_grid(rng, 4)
            rows, cols = len(grid), len(grid[0])
            infected = {(r, c) for r in range(rows) for c in range(cols) if grid[r][c]}
            expected = brute_fewest(infected, frozenset(), rows, cols)
            self.assertEqual(fewest_infected(grid), expected, grid)
            self.assertLessEqual(expected, infected_at_end(grid))

    def test_region_limit(self):
        self.assertEqual(fewest_infected([[1, 0] * 8]), 15)
        with self.assertRaises(ValueError):
            fewest_infected([[1, 0] * 9])


class TestReview(unittest.TestCase):
    def test_rotations_keep_the_total_when_no_day_has_a_tie(self):
        # Turning or flipping the grid may change the answer only through the tie rule.
        rng = random.Random(67)
        checked = 0
        while checked < 150:
            grid = random_grid(rng, 6)
            rows, cols = len(grid), len(grid[0])
            infected, walls, tie = {(r, c) for r in range(rows) for c in range(cols)
                                    if grid[r][c]}, set(), False
            while regions := wall_model_regions(infected, walls, rows, cols):
                regions.sort(key=lambda x: -len({b for _, b in x[2]}))
                sizes = [len({b for _, b in x[2]}) for x in regions]
                tie = tie or sizes.count(sizes[0]) > 1
                walls |= {frozenset(edge) for edge in regions[0][2]}
                infected |= {b for x in regions[1:] for _, b in x[2]}
            if tie:
                continue
            checked += 1
            turned = [list(row) for row in zip(*grid[::-1])]
            for other in (turned, [row[::-1] for row in grid], grid[::-1]):
                self.assertEqual(contain_virus(other), len(walls), grid)
                self.assertEqual(contain_virus_fast(other), len(walls), grid)

    def test_a_region_arrives_beside_an_old_wall(self):
        # The cell (0, 2) is walled on day 1. The other region infects (0, 3) that night, on the
        # far side of that wall. It must not merge with (0, 2), and the old wall is not paid again.
        grid = [[0, 0, 1, 0, 1], [0, 0, 0, 0, 0]]
        self.assertEqual(
            [tuple(x) for x in quarantine_log(grid)], [((0, 2), 3, 3), ((0, 3), 1, 2)]
        )
        for solve in (contain_virus, contain_virus_fast):
            self.assertEqual(solve(grid), 5)
        self.assertEqual(infected_at_end(grid), 4)
        self.assertEqual(brute_simulate(grid)[1:], (5, 4))


if __name__ == "__main__":
    unittest.main()
