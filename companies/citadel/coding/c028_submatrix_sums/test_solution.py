"""Tests for c028. Run: practicebank test c028 --target solution"""
import copy
import random
import unittest

from solution import (
    RectangleSums,
    apply_to_inner,
    block_sum_rows,
    block_sums,
    largest_block,
    replace_with_block_sums,
    tile_sums,
)

BAD_SIZES = (0, -1, 1.5, "2", None, True)
BAD_MATRICES = ([], [[]], [[1, 2], [3]], [[1], [2, 3]], [[1, 2], []])


def example():
    return [[2, -1, 0, 3], [4, 5, 1, -2], [7, 0, -3, 6]]


def brute_sum(matrix, top, left, bottom, right):
    """Add the cells one by one, with all four edges included."""
    total = 0
    for r in range(top, bottom + 1):
        for c in range(left, right + 1):
            total += matrix[r][c]
    return total


def brute_blocks(matrix, k):
    rows, cols = len(matrix), len(matrix[0])
    if k > rows or k > cols:
        return []
    return [[brute_sum(matrix, r, c, r + k - 1, c + k - 1)
             for c in range(cols - k + 1)] for r in range(rows - k + 1)]


def random_matrix(rng, low=-9, high=9):
    cols = rng.randint(1, 7)
    return [[rng.randint(low, high) for _ in range(cols)]
            for _ in range(rng.randint(1, 7))]


class ApplyToInnerTest(unittest.TestCase):
    def test_example(self):
        m = example()
        self.assertIsNone(apply_to_inner(m, lambda v: v * 2))
        self.assertEqual(m, [[2, -1, 0, 3], [4, 10, 2, -2], [7, 0, -3, 6]])

    def test_edits_the_same_row_objects(self):
        m = example()
        middle = m[1]
        apply_to_inner(m, lambda v: 0)
        self.assertIs(m[1], middle)
        self.assertEqual(middle, [4, 0, 0, -2])

    def test_thin_matrices_have_no_inside(self):
        for rows, cols in ((1, 1), (1, 5), (5, 1), (2, 5), (5, 2), (2, 2)):
            m = [[1] * cols for _ in range(rows)]
            apply_to_inner(m, lambda v: 99)
            self.assertEqual(m, [[1] * cols for _ in range(rows)])

    def test_three_by_three_has_one_inner_cell(self):
        m = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
        apply_to_inner(m, lambda v: -v)
        self.assertEqual(m, [[1, 2, 3], [4, -5, 6], [7, 8, 9]])

    def test_rule_runs_once_per_inner_cell_in_order(self):
        seen = []

        def rule(value):
            seen.append(value)
            return value

        apply_to_inner([[r * 10 + c for c in range(5)] for r in range(4)], rule)
        self.assertEqual(seen, [11, 12, 13, 21, 22, 23])

    def test_random(self):
        rng = random.Random(1)
        for _ in range(200):
            m = random_matrix(rng)
            rows, cols = len(m), len(m[0])
            want = [[v if r in (0, rows - 1) or c in (0, cols - 1) else 3 * v + 1
                     for c, v in enumerate(row)] for r, row in enumerate(m)]
            apply_to_inner(m, lambda v: 3 * v + 1)
            self.assertEqual(m, want)

    def test_bad_matrix(self):
        for bad in BAD_MATRICES:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                apply_to_inner(copy.deepcopy(bad), lambda v: v)


class BlockSumsTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(block_sums(example(), 1), example())
        self.assertEqual(block_sums(example(), 2), [[10, 5, 2], [16, 3, 2]])
        self.assertEqual(block_sums(example(), 3), [[15, 9]])
        self.assertEqual(block_sums(example(), 4), [])

    def test_whole_matrix_is_one_block(self):
        self.assertEqual(block_sums([[1, 2], [3, 4]], 2), [[10]])
        self.assertEqual(block_sums([[-7]], 1), [[-7]])

    def test_too_large_in_only_one_direction(self):
        self.assertEqual(block_sums([[1, 2, 3]], 2), [])
        self.assertEqual(block_sums([[1], [2], [3]], 2), [])

    def test_input_unchanged_and_result_is_new(self):
        m = example()
        result = block_sums(m, 1)
        self.assertEqual(m, example())
        result[0][0] = 100
        self.assertEqual(m, example())

    def test_accepts_tuples_and_very_large_values(self):
        big = 2 ** 62
        self.assertEqual(block_sums(((big, big), (big, big)), 2), [[2 ** 64]])

    def test_random_against_brute_force(self):
        rng = random.Random(28)
        for _ in range(500):
            m = random_matrix(rng)
            k = rng.randint(1, 8)
            self.assertEqual(block_sums(m, k), brute_blocks(m, k))

    def test_each_cell_counts_in_exactly_its_own_blocks(self):
        # Only one cell is not zero, so the answer shows every edge of every block.
        for rows, cols, k in ((4, 6, 3), (5, 3, 2), (3, 3, 3)):
            for r in range(rows):
                for c in range(cols):
                    m = [[0] * cols for _ in range(rows)]
                    m[r][c] = -1
                    want = [[-1 if a <= r < a + k and b <= c < b + k else 0
                             for b in range(cols - k + 1)] for a in range(rows - k + 1)]
                    self.assertEqual(block_sums(m, k), want)
                    self.assertEqual(list(block_sum_rows(m, k)), want)

    def test_large_block_is_fast(self):
        n, k = 400, 200
        result = block_sums([[1] * n for _ in range(n)], k)
        self.assertEqual(result, [[k * k] * (n - k + 1)] * (n - k + 1))


class SharedValidationTest(unittest.TestCase):
    FUNCTIONS = (block_sums, replace_with_block_sums, tile_sums, largest_block)

    def test_bad_size(self):
        for function in self.FUNCTIONS:
            for bad in BAD_SIZES:
                with self.subTest(f=function.__name__, k=bad), self.assertRaises(ValueError):
                    function(example(), bad)

    def test_bad_matrix(self):
        for function in self.FUNCTIONS:
            for bad in BAD_MATRICES:
                with self.subTest(f=function.__name__, m=bad), self.assertRaises(ValueError):
                    function(copy.deepcopy(bad), 1)


class ReplaceWithBlockSumsTest(unittest.TestCase):
    def test_example(self):
        m = example()
        self.assertIsNone(replace_with_block_sums(m, 3))
        self.assertEqual(m, [[2, -1, 0, 3], [4, 15, 9, -2], [7, 0, -3, 6]])

    def test_size_one_and_too_large_change_nothing(self):
        for k in (1, 5):
            m = example()
            replace_with_block_sums(m, k)
            self.assertEqual(m, example())

    def test_even_size(self):
        for k in (2, 4, 100):
            with self.assertRaises(ValueError):
                replace_with_block_sums(example(), k)

    def test_random(self):
        rng = random.Random(2)
        for _ in range(300):
            m = random_matrix(rng)
            k = rng.choice((1, 3, 5, 7))
            h, rows, cols = k // 2, len(m), len(m[0])
            want = copy.deepcopy(m)
            for r in range(h, rows - h):
                for c in range(h, cols - h):
                    want[r][c] = brute_sum(m, r - h, c - h, r + h, c + h)
            replace_with_block_sums(m, k)
            self.assertEqual(m, want)


class TileSumsTest(unittest.TestCase):
    def test_example_ignores_leftovers(self):
        self.assertEqual(tile_sums(example(), 2), [[10, 2]])
        self.assertEqual(tile_sums(example(), 3), [[15]])
        self.assertEqual(tile_sums(example(), 4), [])

    def test_too_large_in_only_one_direction(self):
        self.assertEqual(tile_sums([[1, 2, 3]], 2), [])
        self.assertEqual(tile_sums([[1], [2], [3]], 2), [])

    def test_random(self):
        rng = random.Random(3)
        for _ in range(300):
            m = random_matrix(rng)
            k = rng.randint(1, 8)
            want = [row[::k] for row in brute_blocks(m, k)[::k]]
            self.assertEqual(tile_sums(m, k), want)


class LargestBlockTest(unittest.TestCase):
    def test_example(self):
        self.assertEqual(largest_block(example(), 2), (16, 1, 0))
        self.assertIsNone(largest_block(example(), 4))

    def test_all_negative(self):
        self.assertEqual(largest_block([[-5, -2], [-3, -4]], 1), (-2, 0, 1))

    def test_ties_go_to_smallest_row_then_column(self):
        self.assertEqual(largest_block([[0, 0], [0, 0]], 1), (0, 0, 0))
        self.assertEqual(largest_block([[1, 1, 9], [9, 1, 1]], 1), (9, 0, 2))

    def test_random(self):
        rng = random.Random(4)
        for _ in range(300):
            m = random_matrix(rng, -2, 2)
            k = rng.randint(1, 8)
            cells = [(-v, r, c) for r, row in enumerate(brute_blocks(m, k))
                     for c, v in enumerate(row)]
            want = None
            if cells:
                negated, r, c = min(cells)
                want = (-negated, r, c)
            self.assertEqual(largest_block(m, k), want)


class BlockSumRowsTest(unittest.TestCase):
    def test_example(self):
        self.assertEqual(list(block_sum_rows(iter(example()), 2)), [[10, 5, 2], [16, 3, 2]])

    def test_no_rows_and_no_fit(self):
        self.assertEqual(list(block_sum_rows([], 2)), [])
        self.assertEqual(list(block_sum_rows(example(), 4)), [])
        self.assertEqual(list(block_sum_rows([[1], [2], [3]], 2)), [])

    def test_yields_without_reading_ahead(self):
        read = []

        def source():
            for i, row in enumerate(example()):
                read.append(i)
                yield row

        stream = block_sum_rows(source(), 2)
        self.assertEqual(next(stream), [10, 5, 2])
        self.assertEqual(read, [0, 1])

    def test_source_may_reuse_one_buffer(self):
        def source():
            buffer = [0] * 4
            for row in example():
                buffer[:] = row
                yield buffer

        self.assertEqual(list(block_sum_rows(source(), 2)), [[10, 5, 2], [16, 3, 2]])

    def test_endless_source_with_a_huge_cell_that_leaves(self):
        def source():
            yield [10 ** 30, 0, 0]
            while True:
                yield [1, 2, 3]

        stream = block_sum_rows(source(), 2)
        self.assertEqual(next(stream), [10 ** 30 + 3, 5])
        for _ in range(100):
            self.assertEqual(next(stream), [6, 10])

    def test_bad_size_raises_at_the_call(self):
        for bad in BAD_SIZES:
            with self.subTest(k=bad), self.assertRaises(ValueError):
                block_sum_rows(example(), bad)

    def test_bad_rows(self):
        for bad in ([[]], [[1, 2], [3]], [[1], [2, 3]], [[1, 2], []]):
            for k in (1, 3):
                with self.subTest(rows=bad, k=k), self.assertRaises(ValueError):
                    list(block_sum_rows(bad, k))

    def test_random(self):
        rng = random.Random(5)
        for _ in range(300):
            m = random_matrix(rng)
            k = rng.randint(1, 8)
            self.assertEqual(list(block_sum_rows(iter(m), k)), brute_blocks(m, k))


class RectangleSumsTest(unittest.TestCase):
    def test_example(self):
        sums = RectangleSums(example())
        self.assertEqual(sums.total(0, 1, 1, 3), 6)
        self.assertEqual(sums.total(0, 0, 2, 3), 22)
        self.assertEqual(sums.total(2, 2, 2, 2), -3)

    def test_later_changes_do_not_matter(self):
        m = example()
        sums = RectangleSums(m)
        m[0][0] = 1000
        self.assertEqual(sums.total(0, 0, 0, 0), 2)

    def test_bad_rectangles(self):
        sums = RectangleSums(example())
        for bad in ((-1, 0, 0, 0), (0, -1, 0, 0), (0, 0, 3, 0), (0, 0, 0, 4),
                    (2, 0, 1, 0), (0, 2, 0, 1), (0, 0, 1.0, 1), (0, 0, True, 1)):
            with self.subTest(rect=bad), self.assertRaises(ValueError):
                sums.total(*bad)

    def test_bad_matrix(self):
        for bad in BAD_MATRICES:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                RectangleSums(bad)

    def test_every_rectangle_of_random_matrices(self):
        rng = random.Random(6)
        for _ in range(25):
            m = random_matrix(rng)
            sums = RectangleSums(m)
            for top in range(len(m)):
                for bottom in range(top, len(m)):
                    for left in range(len(m[0])):
                        for right in range(left, len(m[0])):
                            self.assertEqual(sums.total(top, left, bottom, right),
                                             brute_sum(m, top, left, bottom, right))


if __name__ == "__main__":
    unittest.main()
