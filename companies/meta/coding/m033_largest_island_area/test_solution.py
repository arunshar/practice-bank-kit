"""Tests for m033: largest island area in a grid."""
import copy
import random
import unittest

from solution import (
    largest_island_cells,
    max_area_after_additions,
    max_area_after_one_flip,
    max_area_eight_way,
    max_area_from_rows,
    max_area_of_island,
)


def brute_islands(grid, corners=False):
    """Merge sets of cells until no two sets touch. Slow and simple."""
    groups = [
        {(r, c)} for r, row in enumerate(grid) for c, v in enumerate(row) if v == 1
    ]

    def touch(a, b):
        for r1, c1 in a:
            for r2, c2 in b:
                dr, dc = abs(r1 - r2), abs(c1 - c2)
                if dr + dc == 1 or (corners and max(dr, dc) == 1):
                    return True
        return False

    merged = True
    while merged:
        merged = False
        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                if touch(groups[i], groups[j]):
                    groups[i] |= groups.pop(j)
                    merged = True
                    break
            if merged:
                break
    return groups


def brute_area(grid, corners=False):
    return max((len(g) for g in brute_islands(grid, corners)), default=0)


def brute_flip(grid):
    best = brute_area(grid)
    for r, row in enumerate(grid):
        for c, value in enumerate(row):
            if value == 0:
                changed = copy.deepcopy(grid)
                changed[r][c] = 1
                best = max(best, brute_area(changed))
    return best


def random_grid(rng, max_side=5):
    rows, cols = rng.randint(1, max_side), rng.randint(1, max_side)
    density = rng.choice((0.2, 0.5, 0.7, 0.9))
    return [[int(rng.random() < density) for _ in range(cols)] for _ in range(rows)]


def snake(side):
    """One winding island: full even rows joined at alternating ends."""
    grid = [[1] * side if r % 2 == 0 else [0] * side for r in range(side)]
    for r in range(1, side, 2):
        grid[r][side - 1 if r % 4 == 1 else 0] = 1
    return grid


GRID_FUNCTIONS = (
    max_area_of_island,
    max_area_eight_way,
    largest_island_cells,
    max_area_after_one_flip,
    max_area_from_rows,
)


class TestBase(unittest.TestCase):
    def test_question_examples(self):
        cases = [
            ([[1, 1, 0], [0, 1, 0], [1, 0, 1]], 3),
            ([[1, 0], [0, 1]], 1),
            ([[1, 1, 1], [1, 0, 1], [1, 1, 1]], 8),
            ([[1, 1, 0, 1], [0, 0, 0, 1]], 2),
            ([[0, 0], [0, 0]], 0),
            ([[1]], 1),
            ([], 0),
        ]
        for grid, expected in cases:
            with self.subTest(grid=grid):
                self.assertEqual(max_area_of_island(grid), expected)

    def test_no_wrap_around(self):
        self.assertEqual(max_area_of_island([[1, 0, 1]]), 1)
        self.assertEqual(max_area_of_island([[1], [0], [1]]), 1)

    def test_single_row_and_column(self):
        self.assertEqual(max_area_of_island([[1, 1, 0, 1, 1, 1]]), 3)
        self.assertEqual(max_area_of_island([[1], [1], [0], [1]]), 2)

    def test_large_island(self):
        self.assertEqual(max_area_of_island([[1] * 300 for _ in range(300)]), 90000)
        grid = snake(201)
        self.assertEqual(max_area_of_island(grid), sum(map(sum, grid)))


class TestInputRules(unittest.TestCase):
    def test_empty_shapes(self):
        for function in GRID_FUNCTIONS:
            for grid in ([], [[]], [[], []]):
                with self.subTest(function=function.__name__, grid=grid):
                    result = function(grid)
                    self.assertEqual(result, [] if function is largest_island_cells else 0)

    def test_bad_input(self):
        bad = ([[1, 0], [1]], [[1], [1, 0]], [[], [1]], [[2]], [[0, -1]], [["1"]], [["0"]], [[None]])
        for function in GRID_FUNCTIONS:
            for grid in bad:
                with self.subTest(function=function.__name__, grid=grid):
                    with self.assertRaises(ValueError):
                        function(grid)

    def test_input_is_unchanged(self):
        grid = [[1, 1, 0], [0, 1, 0], [1, 0, 1]]
        before = copy.deepcopy(grid)
        for function in GRID_FUNCTIONS:
            with self.subTest(function=function.__name__):
                function(grid)
                self.assertEqual(grid, before)

    def test_tuples_are_accepted(self):
        self.assertEqual(max_area_of_island(((1, 1), (0, 1))), 3)


class TestVariants(unittest.TestCase):
    def test_eight_way(self):
        self.assertEqual(max_area_eight_way([[1, 0], [0, 1]]), 2)
        self.assertEqual(max_area_eight_way([[0, 1], [1, 0]]), 2)
        self.assertEqual(max_area_eight_way([[1, 0, 1]]), 1)

    def test_cells(self):
        self.assertEqual(largest_island_cells([[0, 1], [1, 1]]), [(0, 1), (1, 0), (1, 1)])
        self.assertEqual(largest_island_cells([[0]]), [])

    def test_cells_tie_takes_first_island(self):
        self.assertEqual(
            largest_island_cells([[0, 0, 1], [1, 0, 1], [1, 0, 0]]), [(0, 2), (1, 2)]
        )

    def test_flip_examples(self):
        cases = [
            ([[1, 0], [0, 1]], 3),
            ([[1, 1], [1, 1]], 4),
            ([[0, 0]], 1),
            ([[1]], 1),
            ([[1, 0, 1]], 3),
            # One island touches the water cell on three sides and counts once.
            ([[1, 1, 1], [1, 0, 1]], 6),
            ([[1, 0, 0, 1]], 2),
        ]
        for grid, expected in cases:
            with self.subTest(grid=grid):
                self.assertEqual(max_area_after_one_flip(grid), expected)

    def test_rows_read_once(self):
        self.assertEqual(max_area_from_rows(iter([[1, 0, 1], [1, 1, 1]])), 5)
        self.assertEqual(max_area_from_rows(iter([])), 0)

    def test_rows_groups_that_join_late(self):
        grid = [[1, 0, 1, 0, 1], [1, 0, 1, 0, 1], [1, 1, 1, 0, 1], [0, 0, 1, 1, 1]]
        self.assertEqual(max_area_from_rows(iter(grid)), 13)

    def test_rows_closed_island_is_remembered(self):
        self.assertEqual(max_area_from_rows(iter([[1, 1, 1], [0, 0, 0], [0, 1, 0]])), 3)

    def test_rows_are_not_kept(self):
        class Row(list):
            alive = 0
            peak = 0

            def __init__(self, values):
                super().__init__(values)
                Row.alive += 1
                Row.peak = max(Row.peak, Row.alive)

            def __del__(self):
                Row.alive -= 1

        result = max_area_from_rows(Row([1, 0, 1]) for _ in range(500))
        self.assertEqual(result, 500)
        self.assertLessEqual(Row.peak, 10)


class TestAdditions(unittest.TestCase):
    def test_sequence(self):
        positions = [(0, 0), (0, 2), (0, 0), (1, 1), (0, 1), (2, 2)]
        self.assertEqual(max_area_after_additions(3, 3, positions), [1, 1, 1, 1, 4, 4])

    def test_no_positions(self):
        self.assertEqual(max_area_after_additions(0, 0, []), [])

    def test_bad_positions(self):
        for position in ((-1, 0), (0, -1), (2, 0), (0, 3)):
            with self.subTest(position=position):
                with self.assertRaises(ValueError):
                    max_area_after_additions(2, 3, [position])
        with self.assertRaises(ValueError):
            max_area_after_additions(0, 0, [(0, 0)])

    def test_bad_size(self):
        for size in ((-1, 2), (2, -1)):
            with self.assertRaises(ValueError):
                max_area_after_additions(size[0], size[1], [])


class TestRandom(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(33)
        for _ in range(400):
            grid = random_grid(rng)
            with self.subTest(grid=grid):
                groups = brute_islands(grid)
                area = max(map(len, groups), default=0)
                self.assertEqual(max_area_of_island(grid), area)
                self.assertEqual(max_area_from_rows(iter(grid)), area)
                self.assertEqual(max_area_eight_way(grid), brute_area(grid, True))
                ties = [sorted(g) for g in groups if len(g) == area]
                self.assertEqual(largest_island_cells(grid), min(ties, default=[]))

    def test_flip_against_brute_force(self):
        rng = random.Random(34)
        for _ in range(150):
            grid = random_grid(rng, 4)
            with self.subTest(grid=grid):
                self.assertEqual(max_area_after_one_flip(grid), brute_flip(grid))

    def test_additions_against_brute_force(self):
        rng = random.Random(35)
        for _ in range(60):
            rows, cols = rng.randint(1, 4), rng.randint(1, 4)
            grid = [[0] * cols for _ in range(rows)]
            positions = [
                (rng.randrange(rows), rng.randrange(cols)) for _ in range(rows * cols)
            ]
            expected = []
            for row, col in positions:
                grid[row][col] = 1
                expected.append(brute_area(grid))
            self.assertEqual(max_area_after_additions(rows, cols, positions), expected)

    def test_rows_match_base_on_wider_grids(self):
        rng = random.Random(36)
        for _ in range(40):
            grid = [[int(rng.random() < 0.6) for _ in range(25)] for _ in range(25)]
            self.assertEqual(max_area_from_rows(iter(grid)), max_area_of_island(grid))


class TestAdversarial(unittest.TestCase):
    def test_flip_joins_four_islands(self):
        grid = [[0, 0, 1, 0, 0], [0, 0, 1, 0, 0], [1, 1, 0, 1, 1], [0, 0, 1, 0, 0]]
        self.assertEqual(max_area_of_island(grid), 2)
        self.assertEqual(max_area_after_one_flip(grid), 8)

    def test_flip_at_the_edge_does_not_wrap(self):
        self.assertEqual(max_area_after_one_flip([[0, 0, 1, 1]]), 3)
        self.assertEqual(max_area_after_one_flip([[0], [0], [1], [1]]), 3)

    def test_rows_comb_joins_only_at_the_end(self):
        width = 101
        teeth = [1 if c % 2 == 0 else 0 for c in range(width)]
        rows = [teeth] * 50 + [[1] * width]
        self.assertEqual(max_area_from_rows(iter(rows)), 50 * 51 + width)

    def test_addition_joins_four_groups(self):
        positions = [(0, 1), (1, 0), (1, 2), (2, 1), (1, 1), (1, 1)]
        self.assertEqual(
            max_area_after_additions(3, 3, positions), [1, 1, 1, 1, 5, 5]
        )


if __name__ == "__main__":
    unittest.main()
