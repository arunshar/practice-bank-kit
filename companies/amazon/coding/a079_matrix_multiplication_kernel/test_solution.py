"""Tests for a079. Run with: practicebank test a079 --target solution"""

import copy
import json
import random
import unittest
from fractions import Fraction

from solution import (
    coalesced_requests,
    multiply,
    multiply_tiled,
    run_block_kernel,
    solve_json,
    tile_ranges,
)

A1 = [[1, 2, 3], [4, 5, 6]]
B1 = [[7, 8], [9, 10], [11, 12]]
C1 = [[58, 64], [139, 154]]


def brute_force(a, b):
    """Exact product with fractions, straight from the definition."""
    columns = list(zip(*b))
    return [
        [sum((Fraction(x) * Fraction(y) for x, y in zip(row, col)), Fraction(0))
         for col in columns]
        for row in a
    ]


def random_matrix(rng, rows, cols, floats=False):
    if floats:
        return [[rng.uniform(-1000, 1000) for _ in range(cols)] for _ in range(rows)]
    return [[rng.randint(-1000, 1000) for _ in range(cols)] for _ in range(rows)]


def ceil_div(x, y):
    return -(-x // y)


def all_versions(a, b, tile):
    yield "multiply", multiply(a, b)
    yield "multiply_tiled", multiply_tiled(a, b, tile)
    yield "run_block_kernel", run_block_kernel(a, b, tile).product


class ExampleTests(unittest.TestCase):
    def test_source_example(self):
        for tile in (1, 2, 3, 4, 7):
            for name, got in all_versions(A1, B1, tile):
                with self.subTest(name=name, tile=tile):
                    self.assertEqual(got, C1)

    def test_source_example_json(self):
        text = '{"A": [[1, 2, 3], [4, 5, 6]], "B": [[7, 8], [9, 10], [11, 12]]}'
        self.assertEqual(json.loads(solve_json(text)), C1)

    def test_row_times_column(self):
        for name, got in all_versions([[1, 2, 3]], [[4], [5], [6]], 2):
            with self.subTest(name=name):
                self.assertEqual(got, [[32]])

    def test_column_times_row(self):
        for name, got in all_versions([[2], [-1]], [[3, 0.5]], 2):
            with self.subTest(name=name):
                self.assertEqual(got, [[6, 1.0], [-3, -0.5]])

    def test_tile_range_examples(self):
        self.assertEqual(tile_ranges(10, 4), [(0, 4), (4, 8), (8, 10)])
        self.assertEqual(tile_ranges(3, 8), [(0, 3)])


class EdgeTests(unittest.TestCase):
    def test_one_by_one(self):
        for name, got in all_versions([[-3]], [[5]], 4):
            with self.subTest(name=name):
                self.assertEqual(got, [[-15]])

    def test_order_of_operands_matters(self):
        a, b = [[1, 2], [3, 4]], [[0, 1], [1, 0]]
        self.assertEqual(multiply(a, b), [[2, 1], [4, 3]])
        self.assertEqual(multiply(b, a), [[3, 4], [1, 2]])

    def test_identity_and_zero(self):
        a = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
        eye = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
        zero = [[0] * 3 for _ in range(3)]
        for name, got in all_versions(a, eye, 2):
            self.assertEqual(got, a, name)
        for name, got in all_versions(a, zero, 2):
            self.assertEqual(got, zero, name)

    def test_sizes_around_the_tile(self):
        # The row, inner and column sizes sit on different sides of the tile.
        rng = random.Random(3)
        for m, k, n in ((3, 4, 5), (5, 3, 4), (4, 5, 3), (8, 9, 7)):
            a, b = random_matrix(rng, m, k), random_matrix(rng, k, n)
            for name, got in all_versions(a, b, 4):
                with self.subTest(name=name, shape=(m, k, n)):
                    self.assertEqual(got, brute_force(a, b))

    def test_terms_that_cancel(self):
        a, b = [[1000, -1000, 0.5]], [[1000], [1000], [-2]]
        for name, got in all_versions(a, b, 2):
            self.assertEqual(got, [[-1.0]], name)

    def test_output_rows_are_independent_lists(self):
        for name, got in all_versions(A1, B1, 2):
            got[0][0] = -1
            self.assertEqual(got[1], [139, 154], name)

    def test_integers_stay_exact_integers(self):
        big = 10 ** 20 + 1
        for name, got in all_versions([[big]], [[3]], 1):
            self.assertEqual(got, [[3 * big]], name)
            self.assertIsInstance(got[0][0], int)

    def test_inputs_are_not_modified(self):
        a, b = copy.deepcopy(A1), copy.deepcopy(B1)
        list(all_versions(a, b, 2))
        self.assertEqual((a, b), (A1, B1))

    def test_largest_practice_size(self):
        rng = random.Random(79)
        a = random_matrix(rng, 128, 128)
        b = random_matrix(rng, 128, 128)
        got = multiply_tiled(a, b)
        self.assertEqual(got, multiply(a, b))
        # Check a few entries against the definition.
        for i, j in ((0, 0), (0, 127), (127, 0), (127, 127), (31, 32), (64, 63)):
            self.assertEqual(got[i][j], sum(a[i][k] * b[k][j] for k in range(128)))

    def test_error_limit_on_worst_growth(self):
        # All products are positive and close to the largest allowed value.
        a = [[999.9] * 128]
        b = [[999.7] for _ in range(128)]
        exact = brute_force(a, b)[0][0]
        for name, got in all_versions(a, b, 32):
            self.assertLessEqual(abs(Fraction(got[0][0]) - exact), Fraction(1, 10 ** 6), name)


class TileRangeTests(unittest.TestCase):
    def test_exact_multiple_has_no_extra_piece(self):
        self.assertEqual(tile_ranges(8, 4), [(0, 4), (4, 8)])

    def test_one_past_and_one_short_of_a_multiple(self):
        self.assertEqual(tile_ranges(9, 4), [(0, 4), (4, 8), (8, 9)])
        self.assertEqual(tile_ranges(7, 4), [(0, 4), (4, 7)])

    def test_zero_length(self):
        self.assertEqual(tile_ranges(0, 5), [])

    def test_every_index_is_covered_once(self):
        for length in range(20):
            for tile in range(1, 23):
                flat = [i for s, e in tile_ranges(length, tile) for i in range(s, e)]
                self.assertEqual(flat, list(range(length)))

    def test_bad_arguments(self):
        for length, tile in ((-1, 2), (5, 0), (5, -1), (5, 1.5), (True, 2), (5, True)):
            with self.subTest(length=length, tile=tile), self.assertRaises(ValueError):
                tile_ranges(length, tile)


class ValidationTests(unittest.TestCase):
    BAD_PAIRS = [
        ([], [[1]]),
        ([[]], [[1]]),
        ([[1]], []),
        ([[1]], [[]]),
        ([[1, 2], [3]], [[1], [2]]),
        ([[1, 2]], [[1, 2], [3]]),
        ([[1, 2]], [[1, 2]]),
        ([[float("nan")]], [[1]]),
        ([[1]], [[float("inf")]]),
        ([["1"]], [[1]]),
        ([[None]], [[1]]),
        ([[True]], [[1]]),
        ([1, 2], [[1], [2]]),
        (None, [[1]]),
    ]

    def test_bad_matrices(self):
        for a, b in self.BAD_PAIRS:
            for call in (
                lambda: multiply(a, b),
                lambda: multiply_tiled(a, b, 2),
                lambda: run_block_kernel(a, b, 2),
            ):
                with self.subTest(a=a, b=b), self.assertRaises(ValueError):
                    call()

    def test_bad_tile(self):
        for tile in (0, -1, 2.0, True, None):
            with self.subTest(tile=tile):
                with self.assertRaises(ValueError):
                    multiply_tiled(A1, B1, tile)
                with self.assertRaises(ValueError):
                    run_block_kernel(A1, B1, tile)

    def test_bad_json(self):
        for text in ("", "[1]", '{"A": [[1]]}', '{"B": [[1]]}', "{",
                     '{"A": [[NaN]], "B": [[1]]}', '{"A": [[1, 2]], "B": [[1]]}'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve_json(text)

    def test_json_ignores_extra_keys(self):
        self.assertEqual(json.loads(solve_json('{"A": [[2]], "B": [[3]], "x": 1}')), [[6]])

    def test_deeply_nested_text(self):
        # Middle depths parse, but printing the value would overflow the stack.
        for depth in (1000, 60_000, 90_000, 1_000_000):
            nested = "[" * depth + "]" * depth
            for text in (nested, '{"A":[[' + nested + ']],"B":[[1]]}'):
                with self.subTest(depth=depth), self.assertRaises(ValueError):
                    solve_json(text)


class RandomTests(unittest.TestCase):
    def test_integers_match_brute_force(self):
        rng = random.Random(2026)
        for _ in range(150):
            m, k, n = (rng.randint(1, 9) for _ in range(3))
            tile = rng.randint(1, 6)
            a, b = random_matrix(rng, m, k), random_matrix(rng, k, n)
            expected = brute_force(a, b)
            for name, got in all_versions(a, b, tile):
                with self.subTest(name=name, shape=(m, k, n), tile=tile):
                    self.assertEqual(got, expected)

    def test_floats_are_close_and_identical_across_versions(self):
        rng = random.Random(7)
        for _ in range(60):
            m, k, n = (rng.randint(1, 9) for _ in range(3))
            tile = rng.randint(1, 6)
            a, b = random_matrix(rng, m, k, True), random_matrix(rng, k, n, True)
            expected = brute_force(a, b)
            base = multiply(a, b)
            for i in range(m):
                for j in range(n):
                    self.assertLessEqual(
                        abs(Fraction(base[i][j]) - expected[i][j]), Fraction(1, 10 ** 6))
            for name, got in all_versions(a, b, tile):
                self.assertEqual(got, base, name)


class BlockKernelTests(unittest.TestCase):
    def test_example_counts(self):
        run = run_block_kernel(A1, B1, 2)
        self.assertEqual((run.product, run.global_loads, run.global_stores), (C1, 12, 4))

    def test_counts_match_the_definition(self):
        rng = random.Random(5)
        for m, k, n in ((4, 4, 4), (5, 3, 7), (1, 9, 2), (8, 1, 8), (6, 7, 5)):
            a, b = random_matrix(rng, m, k), random_matrix(rng, k, n)
            for tile in (1, 2, 3, 4, 10):
                with self.subTest(shape=(m, k, n), tile=tile):
                    run = run_block_kernel(a, b, tile)
                    # A is read by each block column, B by each block row.
                    loads = m * k * ceil_div(n, tile) + k * n * ceil_div(m, tile)
                    self.assertEqual(run.global_loads, loads)
                    self.assertEqual(run.global_stores, m * n)

    def test_tile_of_one_reads_two_values_per_product(self):
        self.assertEqual(run_block_kernel(A1, B1, 1).global_loads, 2 * 2 * 3 * 2)


class CoalescingTests(unittest.TestCase):
    def test_consecutive_aligned_lanes_share_one_request(self):
        self.assertEqual(coalesced_requests([4 * i for i in range(32)]), 1)

    def test_shifted_start_needs_two_requests(self):
        self.assertEqual(coalesced_requests([4 + 4 * i for i in range(32)]), 2)

    def test_column_walk_needs_one_request_per_lane(self):
        self.assertEqual(coalesced_requests([512 * i for i in range(32)]), 32)

    def test_same_address_and_no_lanes(self):
        self.assertEqual(coalesced_requests([256] * 32), 1)
        self.assertEqual(coalesced_requests([]), 0)

    def test_lane_order_does_not_matter(self):
        self.assertEqual(coalesced_requests([4 * i for i in reversed(range(32))]), 1)

    def test_segment_boundary(self):
        self.assertEqual(coalesced_requests([124]), 1)
        self.assertEqual(coalesced_requests([125]), 2)
        self.assertEqual(coalesced_requests([124, 128]), 2)

    def test_access_wider_than_a_segment(self):
        self.assertEqual(coalesced_requests([0], access_bytes=64, segment_bytes=16), 4)

    def test_bad_arguments(self):
        for args in (([-4],), ([1.5],), ([True],), ([0], 0), ([0], 4, 0), ([0], 4, -128)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                coalesced_requests(*args)


if __name__ == "__main__":
    unittest.main()
