"""Tests for w027. They import only from the module `solution`."""

import copy
import random
import time
import unittest

from solution import (
    CHANNEL_FIRST,
    CHANNEL_LAST,
    channel_first_to_last,
    channel_last_to_first,
    max_pool,
    max_pool_large_kernel,
    max_pool_tensor,
    max_pool_with_positions,
    pool_gradient,
    pool_output_shape,
)

GRID = [
    [1, 3, 2, 4],
    [5, 6, 1, 2],
    [7, 2, 9, 9],
    [0, 8, 9, 3],
]
NEGATIVE = [
    [-5, -2, -7],
    [-3, -4, -1],
    [-9, -8, -6],
]


def brute_starts(size, kernel, stride, padding, keep_partial):
    """List window starts by walking along the axis, without a formula."""
    end = size + padding
    starts = []
    start = -padding
    while start + kernel <= end:
        starts.append(start)
        start += stride
    if keep_partial:
        covered = starts[-1] + kernel if starts else -padding
        if covered < end and start < size:
            starts.append(start)
    return starts


def brute_pool(matrix, kernel, stride, padding, keep_partial):
    """Sort every real cell of each window by value, row and column."""
    height, width = len(matrix), len(matrix[0])
    rows = brute_starts(height, kernel[0], stride[0], padding[0], keep_partial)
    columns = brute_starts(width, kernel[1], stride[1], padding[1], keep_partial)
    values, positions = [], []
    for top in rows:
        ranked = [
            sorted(
                (-matrix[r][c], r, c)
                for r in range(height)
                for c in range(width)
                if top <= r < top + kernel[0] and left <= c < left + kernel[1]
            )[0]
            for left in columns
        ]
        values.append([-item[0] for item in ranked])
        positions.append([(item[1], item[2]) for item in ranked])
    return values, positions


class BothVersions(unittest.TestCase):
    """Run each check on the plain version and on the large-kernel version."""

    def check(self, expected, *args, **kwargs):
        self.assertEqual(max_pool_with_positions(*args, **kwargs), expected)
        self.assertEqual(max_pool_large_kernel(*args, **kwargs), expected)
        self.assertEqual(max_pool(*args, **kwargs), expected[0])


class TestExamples(BothVersions):
    def test_example_1_separate_windows(self):
        self.check(([[6, 4], [8, 9]], [[(1, 1), (0, 3)], [(3, 1), (2, 2)]]), GRID, 2)

    def test_example_2_overlapping_windows(self):
        self.check(
            (
                [[6, 6, 4], [7, 9, 9], [8, 9, 9]],
                [
                    [(1, 1), (1, 1), (0, 3)],
                    [(2, 0), (2, 2), (2, 2)],
                    [(3, 1), (2, 2), (2, 2)],
                ],
            ),
            GRID,
            2,
            stride=1,
        )

    def test_example_3_partial_windows(self):
        self.check(([[-2]], [[(0, 1)]]), NEGATIVE, 2)
        self.check(
            ([[-2, -1], [-8, -6]], [[(0, 1), (1, 2)], [(2, 1), (2, 2)]]),
            NEGATIVE,
            2,
            keep_partial=True,
        )

    def test_example_4_padding_never_wins(self):
        self.check(
            ([[-1, -2], [-3, -4]], [[(0, 0), (0, 1)], [(1, 0), (1, 1)]]),
            [[-1, -2], [-3, -4]],
            2,
            padding=1,
        )

    def test_example_5_layouts(self):
        first = [[[1, 2], [3, 4]], [[8, 7], [6, 5]]]
        last = [[[1, 8], [2, 7]], [[3, 6], [4, 5]]]
        self.assertEqual(
            max_pool_tensor(first, 2), ([[[4]], [[8]]], [[[(1, 1)]], [[(0, 0)]]])
        )
        self.assertEqual(
            max_pool_tensor(last, 2, layout=CHANNEL_LAST),
            ([[[4, 8]]], [[[(1, 1), (0, 0)]]]),
        )

    def test_example_6_gradient(self):
        values, positions = max_pool_with_positions([[1, 5, 2]], (1, 2), stride=1)
        self.assertEqual((values, positions), ([[5, 5]], [[(0, 1), (0, 1)]]))
        self.assertEqual(pool_gradient([[10, 20]], positions, (1, 3)), [[0, 30, 0]])


class TestEdgeCases(BothVersions):
    def test_ties_take_smallest_row_then_column(self):
        self.check(([[7]], [[(0, 0)]]), [[7, 7], [7, 7]], 2)
        # The smaller row wins even though its column is larger.
        self.check(([[7]], [[(0, 1)]]), [[1, 7], [7, 1]], 2)
        self.check(([[7]], [[(1, 0)]]), [[1, 2], [7, 7]], 2)

    def test_tie_after_first_winner_leaves_the_window(self):
        self.check(([[4, 4]], [[(0, 0), (0, 1)]]), [[4, 4, 4]], (1, 2), stride=1)

    def test_negative_infinity_keeps_a_real_position(self):
        low = float("-inf")
        self.check(([[low]], [[(0, 0)]]), [[low, low], [low, low]], 2)
        self.check(([[low]], [[(0, 0)]]), [[low]], 2, padding=1, stride=2)

    def test_one_cell_and_identity_kernel(self):
        self.check(([[5]], [[(0, 0)]]), [[5]], 1)
        grid = [[1, 2], [3, 4]]
        self.check((grid, [[(0, 0), (0, 1)], [(1, 0), (1, 1)]]), grid, 1)

    def test_stride_larger_than_kernel_skips_cells(self):
        self.check(([[1, 4]], [[(0, 0), (0, 3)]]), [[1, 9, 9, 4]], 1, stride=(1, 3))

    def test_rectangular_settings_keep_axis_order(self):
        grid = [[1, 2, 3, 4, 5, 6], [6, 5, 4, 3, 2, 1]]
        self.check(
            ([[2, 5], [6, 3]], [[(0, 1), (0, 4)], [(1, 0), (1, 3)]]),
            grid,
            (1, 2),
            stride=(1, 3),
        )

    def test_kernel_larger_than_input(self):
        self.check(([[4]], [[(1, 1)]]), [[1, 2], [3, 4]], 5, stride=1, keep_partial=True)
        for pool in (max_pool, max_pool_with_positions, max_pool_large_kernel):
            with self.assertRaises(ValueError):
                pool([[1, 2], [3, 4]], 3)

    def test_input_is_not_changed(self):
        grid = copy.deepcopy(GRID)
        max_pool_with_positions(grid, 3, stride=1, padding=1)
        max_pool_large_kernel(grid, 3, stride=1, padding=1)
        self.assertEqual(grid, GRID)

    def test_invalid_matrix(self):
        nan = float("nan")
        for bad in ([], [[]], [[1, 2], [3]], [[1], [2, 3]], [[1, nan]], [[nan]]):
            for pool in (max_pool, max_pool_with_positions, max_pool_large_kernel):
                with self.subTest(bad=bad, pool=pool.__name__):
                    with self.assertRaises(ValueError):
                        pool(bad, 1)


class TestOutputShape(unittest.TestCase):
    def test_known_shapes(self):
        cases = [
            # (shape, kernel, stride, padding, keep_partial), expected
            (((4, 4), 2, None, 0, False), (2, 2)),
            (((5, 5), 2, 2, 0, False), (2, 2)),
            (((5, 5), 2, 2, 0, True), (3, 3)),
            (((5, 5), 3, 1, 0, True), (3, 3)),  # Nothing is uncovered.
            (((7, 7), 3, 2, 1, False), (4, 4)),
            (((6, 9), (2, 3), (2, 3), (0, 1), False), (3, 3)),
            # The extra window would start at 3, just past the input 0..2.
            (((3, 3), 1, 3, 0, True), (1, 1)),
            # Padding: starts are -1, 1 and 3, and 3 is past the input 0..2.
            (((3, 3), 2, 2, 1, True), (2, 2)),
            # Size 4 has starts -1, 1 and 3, and 3 is the last real cell.
            (((4, 4), 2, 2, 1, True), (3, 3)),
        ]
        for arguments, expected in cases:
            with self.subTest(arguments=arguments):
                self.assertEqual(pool_output_shape(*arguments), expected)

    def test_invalid_settings(self):
        bad = [
            ((4, 4), 0),
            ((4, 4), -2),
            ((4, 4), (2, 0)),
            ((4, 4), (2, 2, 2)),
            ((4, 4), 2.0),
            ((4, 4), True),
            ((0, 4), 1),
            ((4, 4), 2, 0),
            ((4, 4), 2, -1),
            ((4, 4), 2, 1, -1),
            ((4, 4), 2, 1, 2),
            ((4, 4), 3, 1, 2),
            ((4, 4), 1, 1, 1),
            ((4, 4), 5),
        ]
        for arguments in bad:
            with self.subTest(arguments=arguments):
                with self.assertRaises(ValueError):
                    pool_output_shape(*arguments)

    def test_padding_of_exactly_half_the_kernel_is_allowed(self):
        self.assertEqual(pool_output_shape((4, 4), 4, 1, 2), (5, 5))


class TestLayouts(unittest.TestCase):
    def test_round_trip_and_same_result(self):
        rng = random.Random(27)
        first = [[[rng.randint(-5, 5) for _ in range(6)] for _ in range(5)] for _ in range(3)]
        last = channel_first_to_last(first)
        self.assertEqual((len(last), len(last[0]), len(last[0][0])), (5, 6, 3))
        self.assertEqual(last[4][1][2], first[2][4][1])
        self.assertEqual(channel_last_to_first(last), first)

        settings = {"kernel": 3, "stride": 2, "padding": 1, "keep_partial": True}
        values, positions = max_pool_tensor(first, layout=CHANNEL_FIRST, **settings)
        for k, plane in enumerate(first):
            self.assertEqual(
                (values[k], positions[k]), brute_pool(plane, (3, 3), (2, 2), (1, 1), True)
            )
        self.assertEqual(
            max_pool_tensor(last, layout=CHANNEL_LAST, **settings),
            (channel_first_to_last(values), channel_first_to_last(positions)),
        )

    def test_invalid_tensors(self):
        ragged = [[[1, 2], [3, 4]], [[1, 2]]]
        for bad in ([], [[]], [[[]]], ragged, [[[1, 2], [3]]]):
            with self.subTest(bad=bad):
                for call in (channel_first_to_last, channel_last_to_first):
                    with self.assertRaises(ValueError):
                        call(bad)
                for layout in (CHANNEL_FIRST, CHANNEL_LAST):
                    with self.assertRaises(ValueError):
                        max_pool_tensor(bad, 1, layout=layout)
        with self.assertRaises(ValueError):
            max_pool_tensor([[[1]]], 1, layout="WHC")


class TestGradient(unittest.TestCase):
    def test_matches_a_small_change_of_each_input(self):
        # Distinct integers far apart, so a change of 1 never moves a maximum.
        rng = random.Random(5)
        cells = rng.sample(range(0, 300, 10), 20)
        grid = [cells[r * 5 : r * 5 + 5] for r in range(4)]
        values, positions = max_pool_with_positions(grid, 3, 1, 1)
        weights = [[rng.randint(-4, 4) for _ in row] for row in values]

        def loss(matrix):
            pooled = brute_pool(matrix, (3, 3), (1, 1), (1, 1), False)[0]
            return sum(
                w * v for wr, vr in zip(weights, pooled) for w, v in zip(wr, vr)
            )

        expected = [[0] * 5 for _ in range(4)]
        for r in range(4):
            for c in range(5):
                bumped = copy.deepcopy(grid)
                bumped[r][c] += 1
                expected[r][c] = loss(bumped) - loss(grid)
        self.assertEqual(pool_gradient(weights, positions, (4, 5)), expected)

    def test_invalid_positions_and_shapes(self):
        for bad in ((-1, 0), (0, -1), (2, 0), (0, 3)):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    pool_gradient([[1]], [[bad]], (2, 3))
        with self.assertRaises(ValueError):
            pool_gradient([[1, 2]], [[(0, 0)]], (2, 3))
        with self.assertRaises(ValueError):
            pool_gradient([[1], [2]], [[(0, 0)]], (2, 3))
        with self.assertRaises(ValueError):
            pool_gradient([[1]], [[(0, 0)]], (0, 3))


class TestRandomized(BothVersions):
    def test_against_brute_force(self):
        rng = random.Random(2027)
        checked = 0
        for _ in range(4000):
            height, width = rng.randint(1, 7), rng.randint(1, 7)
            top_value = rng.choice([1, 3, 50])  # Small ranges create many ties.
            matrix = [
                [rng.randint(-top_value, 0) for _ in range(width)] for _ in range(height)
            ]
            kernel = (rng.randint(1, 5), rng.randint(1, 5))
            stride = (rng.randint(1, 4), rng.randint(1, 4))
            padding = (rng.randint(0, kernel[0] // 2), rng.randint(0, kernel[1] // 2))
            partial = rng.random() < 0.5
            args = (matrix, kernel, stride, padding, partial)
            expected = brute_pool(*args)
            if not expected[0] or not expected[0][0]:
                with self.assertRaises(ValueError):
                    max_pool_with_positions(*args)
                continue
            checked += 1
            self.check(expected, *args)
            self.assertEqual(
                pool_output_shape((height, width), *args[1:]),
                (len(expected[0]), len(expected[0][0])),
            )
        self.assertGreater(checked, 2000)


class TestAdversarial(BothVersions):
    def test_every_output_shape_on_short_axes(self):
        for size in range(1, 8):
            for kernel in range(1, 9):
                for stride in range(1, 10):
                    for padding in range(kernel // 2 + 1):
                        for partial in (False, True):
                            starts = brute_starts(size, kernel, stride, padding, partial)
                            args = ((size, 1), (kernel, 1), (stride, 1), (padding, 0), partial)
                            if starts:
                                self.assertEqual(pool_output_shape(*args), (len(starts), 1), args)
                            else:
                                with self.assertRaises(ValueError, msg=args):
                                    pool_output_shape(*args)

    def test_equal_int_and_float_and_signed_zero_are_ties(self):
        self.check(([[2]], [[(0, 1)]]), [[1, 2.0], [2, 2]], 2)
        self.check(([[0]], [[(0, 0)]]), [[-0.0, 0], [0.0, -0.0]], 2)

    def test_infinities_and_very_large_integers(self):
        top = float("inf")
        self.check(([[top, top]], [[(0, 1), (0, 1)]]), [[1, top, top]], (1, 2), stride=1)
        # These two integers become equal as floats, so they must not be converted.
        self.check(([[2**53 + 1]], [[(0, 1)]]), [[2**53, 2**53 + 1]], (1, 2))


class TestLargeKernel(unittest.TestCase):
    def test_large_overlapping_windows_finish_quickly(self):
        size, kernel = 200, 100
        matrix = [[(r * 7919 + c * 104729) % 10007 for c in range(size)] for r in range(size)]
        begin = time.perf_counter()
        values, positions = max_pool_large_kernel(matrix, kernel, stride=1)
        elapsed = time.perf_counter() - begin
        self.assertEqual((len(values), len(values[0])), (101, 101))
        for i, j in ((0, 0), (0, 100), (100, 0), (57, 31), (100, 100)):
            best = min(
                (-matrix[r][c], r, c)
                for r in range(i, i + kernel)
                for c in range(j, j + kernel)
            )
            self.assertEqual((values[i][j], positions[i][j]), (-best[0], best[1:]))
        self.assertLess(elapsed, 2.0)


if __name__ == "__main__":
    unittest.main()
