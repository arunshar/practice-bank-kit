import copy
import random
import unittest

from solution import (
    add_zero,
    nearest_zero_distances,
    nearest_zero_distances_diagonal,
    nearest_zero_distances_with_walls,
    nearest_zero_positions,
    overwrite_with_distances,
)

EXAMPLES = [
    ([[0, 0, 0], [0, 1, 0], [0, 0, 0]], [[0, 0, 0], [0, 1, 0], [0, 0, 0]]),
    ([[0, 0, 0], [0, 1, 0], [1, 1, 1]], [[0, 0, 0], [0, 1, 0], [1, 2, 1]]),
    ([[1, 1, 0], [1, 1, 1], [1, 1, 1]], [[2, 1, 0], [3, 2, 1], [4, 3, 2]]),
    ([[0, 1, 1, 1, 0]], [[0, 1, 2, 1, 0]]),
]

BAD_MATRICES = [
    [[0, 1], [1]],
    [[0], [1, 1]],
    [[0, 2]],
    [[0, -1]],
    [[0, None]],
    [[False, 1]],
    [[0, "1"]],
    [[0, 1.0]],
    [[1]],
    [[1, 1], [1, 1]],
]


def cells(mat):
    return [(r, c) for r in range(len(mat)) for c in range(len(mat[0]))]


def brute(mat, measure):
    """Compare every cell with every zero. Return (distance, zero) pairs."""
    zeros = [(r, c) for r, c in cells(mat) if mat[r][c] == 0]
    return [
        [
            min((measure(abs(r - a), abs(c - b)), (a, b)) for a, b in zeros)
            for c in range(len(mat[0]))
        ]
        for r in range(len(mat))
    ]


def side_distances(mat):
    return [[d for d, _ in row] for row in brute(mat, lambda x, y: x + y)]


def brute_walls(mat):
    """Repeat full sweeps until no distance gets smaller."""
    inf = float("inf")
    best = {(r, c): 0 if mat[r][c] == 0 else inf for r, c in cells(mat)}
    moved = True
    while moved:
        moved = False
        for r, c in best:
            if mat[r][c] == -1:
                continue
            for near in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if near in best and best[near] + 1 < best[r, c]:
                    best[r, c] = best[near] + 1
                    moved = True
    return [
        [
            -1 if v == -1 else (None if best[r, c] == inf else best[r, c])
            for c, v in enumerate(row)
        ]
        for r, row in enumerate(mat)
    ]


def random_matrix(rng, limit=7):
    """Return a random matrix with at least one zero."""
    rows, cols = rng.randint(1, limit), rng.randint(1, limit)
    share = rng.choice([0.0, 0.05, 0.3, 0.8])
    mat = [[int(rng.random() >= share) for _ in range(cols)] for _ in range(rows)]
    mat[rng.randrange(rows)][rng.randrange(cols)] = 0
    return mat


class DistanceTests(unittest.TestCase):
    """The new-matrix version and the in-place version share these tests."""

    def check(self, mat, expected):
        before = copy.deepcopy(mat)
        self.assertEqual(nearest_zero_distances(mat), expected)
        self.assertEqual(mat, before)
        self.assertIsNone(overwrite_with_distances(mat))
        self.assertEqual(mat, expected)

    def test_examples(self):
        for mat, expected in EXAMPLES:
            with self.subTest(mat=mat):
                self.check(copy.deepcopy(mat), expected)

    def test_single_zero_in_each_corner_of_a_wide_matrix(self):
        for r0, c0 in ((0, 0), (0, 4), (2, 0), (2, 4)):
            mat = [[1] * 5 for _ in range(3)]
            mat[r0][c0] = 0
            expected = [
                [abs(r - r0) + abs(c - c0) for c in range(5)] for r in range(3)
            ]
            with self.subTest(zero=(r0, c0)):
                self.check(mat, expected)

    def test_no_wrap_around_the_edges(self):
        self.check([[0, 1, 1, 1]], [[0, 1, 2, 3]])
        self.check([[1, 1, 1, 0]], [[3, 2, 1, 0]])
        self.check([[0], [1], [1], [1]], [[0], [1], [2], [3]])
        self.check([[1], [1], [1], [0]], [[3], [2], [1], [0]])

    def test_corner_touch_is_two_steps(self):
        self.check([[0, 1], [1, 1]], [[0, 1], [1, 2]])

    def test_empty_and_smallest(self):
        for mat in ([], [[]], [[], []], [[0]]):
            self.check(copy.deepcopy(mat), mat)

    def test_all_zeros(self):
        self.check([[0] * 30 for _ in range(20)], [[0] * 30 for _ in range(20)])

    def test_one_zero_in_a_large_matrix(self):
        rows, cols = 90, 140
        mat = [[1] * cols for _ in range(rows)]
        mat[61][17] = 0
        self.check(mat, [[abs(r - 61) + abs(c - 17) for c in range(cols)]
                         for r in range(rows)])

    def test_long_row(self):
        size = 50000
        self.check([[0] + [1] * (size - 1)], [list(range(size))])

    def test_result_rows_are_new(self):
        mat = [[0, 0]]
        result = nearest_zero_distances(mat)
        result[0][0] = 9
        self.assertEqual(mat, [[0, 0]])

    def test_rows_are_changed_in_place(self):
        mat = [[1, 1, 0]]
        row = mat[0]
        overwrite_with_distances(mat)
        self.assertIs(mat[0], row)
        self.assertEqual(row, [2, 1, 0])

    def test_bad_input_raises_and_changes_nothing(self):
        for bad in BAD_MATRICES:
            before = copy.deepcopy(bad)
            for function in (nearest_zero_distances, overwrite_with_distances):
                with self.subTest(bad=bad, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(bad)
                    self.assertEqual(bad, before)

    def test_random_against_brute_force(self):
        rng = random.Random(53)
        for _ in range(600):
            mat = random_matrix(rng)
            self.check(mat, side_distances(mat))


class PositionTests(unittest.TestCase):
    def test_example(self):
        mat = [[0, 0, 0], [0, 1, 0], [1, 1, 1]]
        self.assertEqual(
            nearest_zero_positions(mat),
            [
                [(0, 0), (0, 1), (0, 2)],
                [(1, 0), (0, 1), (1, 2)],
                [(1, 0), (0, 1), (1, 2)],
            ],
        )
        self.assertEqual(mat, [[0, 0, 0], [0, 1, 0], [1, 1, 1]])

    def test_ties(self):
        self.assertEqual(nearest_zero_positions([[0, 1, 0]])[0][1], (0, 0))
        # The smaller row wins even when its column is larger.
        result = nearest_zero_positions([[1, 0], [0, 1]])
        self.assertEqual(result, [[(0, 1), (0, 1)], [(1, 0), (0, 1)]])

    def test_empty_and_bad(self):
        self.assertEqual(nearest_zero_positions([]), [])
        self.assertEqual(nearest_zero_positions([[]]), [[]])
        for bad in BAD_MATRICES:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                nearest_zero_positions(bad)

    def test_random_against_brute_force(self):
        rng = random.Random(54)
        for _ in range(400):
            mat = random_matrix(rng)
            expected = [
                [zero for _, zero in row]
                for row in brute(mat, lambda x, y: x + y)
            ]
            self.assertEqual(nearest_zero_positions(mat), expected)


class DiagonalTests(unittest.TestCase):
    def test_example(self):
        mat = [[1, 1, 0], [1, 1, 1], [1, 1, 1]]
        self.assertEqual(
            nearest_zero_distances_diagonal(mat),
            [[2, 1, 0], [2, 1, 1], [2, 2, 2]],
        )
        self.assertEqual(mat, [[1, 1, 0], [1, 1, 1], [1, 1, 1]])

    def test_empty_and_bad(self):
        self.assertEqual(nearest_zero_distances_diagonal([]), [])
        self.assertEqual(nearest_zero_distances_diagonal([[]]), [[]])
        for bad in BAD_MATRICES:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                nearest_zero_distances_diagonal(bad)

    def test_random_against_brute_force(self):
        rng = random.Random(55)
        for _ in range(400):
            mat = random_matrix(rng)
            expected = [[d for d, _ in row] for row in brute(mat, max)]
            self.assertEqual(nearest_zero_distances_diagonal(mat), expected)


class WallTests(unittest.TestCase):
    def test_example(self):
        mat = [[0, -1, 1], [1, -1, 1], [1, 1, 1]]
        self.assertEqual(
            nearest_zero_distances_with_walls(mat),
            [[0, -1, 6], [1, -1, 5], [2, 3, 4]],
        )
        self.assertEqual(mat, [[0, -1, 1], [1, -1, 1], [1, 1, 1]])

    def test_unreachable_cells(self):
        walls = nearest_zero_distances_with_walls
        self.assertEqual(walls([[0, -1, 1]]), [[0, -1, None]])
        self.assertEqual(walls([[0, -1], [-1, 1]]), [[0, -1], [-1, None]])
        self.assertEqual(walls([[1, 1]]), [[None, None]])
        self.assertEqual(walls([[-1]]), [[-1]])

    def test_long_corridor(self):
        # Walls with one gap each force a path that turns many times.
        rows, cols = 41, 7
        mat = [[1] * cols for _ in range(rows)]
        for r in range(1, rows, 2):
            mat[r] = [-1] * cols
            mat[r][cols - 1 if r % 4 == 1 else 0] = 1
        mat[0][0] = 0
        result = nearest_zero_distances_with_walls(mat)
        # 21 open rows of 6 steps each, and 40 steps down.
        self.assertEqual(result[rows - 1][cols - 1], 21 * (cols - 1) + rows - 1)
        self.assertEqual(result, brute_walls(mat))

    def test_empty_and_bad(self):
        self.assertEqual(nearest_zero_distances_with_walls([]), [])
        self.assertEqual(nearest_zero_distances_with_walls([[]]), [[]])
        for bad in ([[0, 1], [1]], [[0, 2]], [[0, -2]], [[True, 0]], [[None]]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                nearest_zero_distances_with_walls(bad)

    def test_random_against_brute_force(self):
        rng = random.Random(56)
        for _ in range(500):
            rows, cols = rng.randint(1, 6), rng.randint(1, 6)
            weights = rng.choice([(3, 1, 6), (5, 1, 5), (1, 3, 6), (1, 0, 4)])
            mat = [rng.choices([-1, 0, 1], weights, k=cols) for _ in range(rows)]
            self.assertEqual(
                nearest_zero_distances_with_walls(mat), brute_walls(mat)
            )


class AddZeroTests(unittest.TestCase):
    def test_example(self):
        distances = [[0, 1, 2, 3]]
        self.assertEqual(add_zero(distances, 0, 3), 2)
        self.assertEqual(distances, [[0, 1, 1, 0]])

    def test_equal_distance_is_not_a_change(self):
        distances = [[0, 1, 2]]
        self.assertEqual(add_zero(distances, 0, 2), 1)
        self.assertEqual(distances, [[0, 1, 0]])

    def test_many_additions_in_a_row(self):
        rng = random.Random(58)
        for _ in range(40):
            mat = random_matrix(rng)
            distances = side_distances(mat)
            for row, col in rng.sample(cells(mat), len(cells(mat))):
                mat[row][col] = 0
                add_zero(distances, row, col)
                self.assertEqual(distances, side_distances(mat))

    def test_already_zero(self):
        distances = [[0, 1]]
        self.assertEqual(add_zero(distances, 0, 0), 0)
        self.assertEqual(distances, [[0, 1]])

    def test_bad_cells_change_nothing(self):
        distances = [[0, 1, 2], [1, 2, 3]]
        before = copy.deepcopy(distances)
        for cell in ((-1, 1), (0, -1), (2, 0), (0, 3)):
            with self.subTest(cell=cell), self.assertRaises(ValueError):
                add_zero(distances, *cell)
            self.assertEqual(distances, before)
        for empty in ([], [[]]):
            with self.assertRaises(ValueError):
                add_zero(empty, 0, 0)

    def test_random_against_brute_force(self):
        rng = random.Random(57)
        for _ in range(500):
            mat = random_matrix(rng)
            distances = side_distances(mat)
            before = copy.deepcopy(distances)
            row, col = rng.choice(cells(mat))
            mat[row][col] = 0
            expected = side_distances(mat)
            changes = sum(
                before[r][c] != expected[r][c] for r, c in cells(mat)
            )
            self.assertEqual(add_zero(distances, row, col), changes)
            self.assertEqual(distances, expected)


if __name__ == "__main__":
    unittest.main()
