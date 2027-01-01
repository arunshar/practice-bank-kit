"""Tests for p138. Run with: practicebank test p138 --target solution"""

import random
import unittest

from solution import (
    grid_product_except_self,
    product_except_self,
    product_except_self_with_division,
    product_outside_windows,
)


def multiply(values):
    total = 1
    for value in values:
        total *= value
    return total


def brute_windows(nums, width):
    return [
        multiply(nums[:s] + nums[s + width:])
        for s in range(len(nums) - width + 1)
    ]


def brute_except_self(nums):
    return [
        multiply(v for j, v in enumerate(nums) if j != i)
        for i in range(len(nums))
    ]


def brute_grid(grid, modulus):
    cells = [
        (r, c, v) for r, row in enumerate(grid) for c, v in enumerate(row)
    ]
    return [
        [
            multiply(v for r2, c2, v in cells if (r2, c2) != (r, c)) % modulus
            for c in range(len(grid[0]))
        ]
        for r in range(len(grid))
    ]


EXAMPLES = [
    ([1, 2, 4, 6], [48, 24, 12, 8]),
    ([-1, 0, 1, 2, 3], [0, -6, 0, 0, 0]),
    ([2, 3, 5], [15, 10, 6]),
    ([7, 4], [4, 7]),
    ([4, 0, -2, 3], [0, -24, 0, 0]),
    ([0, 6, 0], [0, 0, 0]),
    ([-1, -2, -3, -4], [-24, -12, -8, -6]),
]

EDGE_CASES = [
    ([0, 0], [0, 0]),
    ([0, 9], [9, 0]),
    ([9, 0], [0, 9]),
    ([-3, 5], [5, -3]),
    ([4, 4, 4], [16, 16, 16]),
    ([1, 1, 1, 1], [1, 1, 1, 1]),
    ([0, 2, 3], [6, 0, 0]),
    ([2, 3, 0], [0, 0, 6]),
    ([-1, 1, -1], [-1, 1, -1]),
]

BAD_LISTS = [[], [5], [1, 2.0], [1, "2"], [True, 2], [3, None]]


class ListFunctionChecks:
    """Checks shared by the two functions that return the same list."""

    def call(self, nums):
        raise NotImplementedError

    def test_examples(self):
        for nums, expected in EXAMPLES:
            with self.subTest(nums=nums):
                self.assertEqual(self.call(nums), expected)

    def test_edge_cases(self):
        for nums, expected in EDGE_CASES:
            with self.subTest(nums=nums):
                self.assertEqual(self.call(nums), expected)

    def test_values_beyond_64_bits_are_exact(self):
        a, b, c = 2**80 + 1, -(3**50), 7**40
        result = self.call([a, b, c])
        self.assertEqual(result, [b * c, a * c, a * b])
        self.assertTrue(all(type(value) is int for value in result))

    def test_input_is_unchanged_and_result_is_new(self):
        nums = [3, 0, -2]
        result = self.call(nums)
        self.assertEqual(nums, [3, 0, -2])
        self.assertIsNot(result, nums)

    def test_longest_list_of_the_source(self):
        # 1000 values with one zero. Only the zero's position avoids the zero.
        nums = [1] * 969 + [-2] * 30 + [0]
        random.Random(138).shuffle(nums)
        expected = [0] * 1000
        expected[nums.index(0)] = 2**30
        self.assertEqual(self.call(nums), expected)

    def test_smallest_32_bit_answer(self):
        self.assertEqual(self.call([-2] * 32), [-(2**31)] * 32)

    def test_long_list(self):
        # Each -1 at an odd position; the 2 sits in the middle.
        n = 100_001
        nums = [-1 if i % 2 else 1 for i in range(n)]
        nums[n // 2] = 2
        total = multiply(nums)
        expected = [total // v for v in nums]
        self.assertEqual(self.call(nums), expected)

    def test_bad_input(self):
        for nums in BAD_LISTS:
            with self.subTest(nums=nums):
                with self.assertRaises(ValueError):
                    self.call(nums)

    def test_random_against_brute_force(self):
        rng = random.Random(53)
        for _ in range(1500):
            n = rng.randint(2, 9)
            nums = [rng.randint(-4, 4) for _ in range(n)]
            self.assertEqual(self.call(nums), brute_except_self(nums), nums)


class TestProductExceptSelf(ListFunctionChecks, unittest.TestCase):
    def call(self, nums):
        return product_except_self(nums)


class TestWithDivision(ListFunctionChecks, unittest.TestCase):
    def call(self, nums):
        return product_except_self_with_division(nums)


class TestOutsideWindows(unittest.TestCase):
    def test_example(self):
        self.assertEqual(product_outside_windows([2, 3, 5, 7], 2), [35, 14, 6])

    def test_width_one_matches_base_problem(self):
        for nums, expected in EXAMPLES + EDGE_CASES:
            with self.subTest(nums=nums):
                self.assertEqual(product_outside_windows(nums, 1), expected)

    def test_window_covers_whole_list(self):
        self.assertEqual(product_outside_windows([4, 0, 6], 3), [1])

    def test_window_leaves_one_element(self):
        self.assertEqual(product_outside_windows([4, 0, 6], 2), [6, 4])

    def test_zero_inside_and_outside(self):
        self.assertEqual(product_outside_windows([2, 0, 3, 5], 2), [15, 10, 0])

    def test_input_is_unchanged(self):
        nums = [2, 3, 5]
        product_outside_windows(nums, 2)
        self.assertEqual(nums, [2, 3, 5])

    def test_bad_width(self):
        for width in (0, -1, 4, 1.0, True, None, "1"):
            with self.subTest(width=width):
                with self.assertRaises(ValueError):
                    product_outside_windows([1, 2, 3], width)

    def test_bad_list(self):
        for nums in BAD_LISTS:
            with self.subTest(nums=nums):
                with self.assertRaises(ValueError):
                    product_outside_windows(nums, 1)

    def test_random_against_brute_force(self):
        rng = random.Random(54)
        for _ in range(1500):
            n = rng.randint(2, 9)
            nums = [rng.randint(-4, 4) for _ in range(n)]
            width = rng.randint(1, n)
            self.assertEqual(
                product_outside_windows(nums, width),
                brute_windows(nums, width),
                (nums, width),
            )


class TestGrid(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            grid_product_except_self([[1, 2], [3, 4]], 5), [[4, 2], [3, 1]]
        )

    def test_value_shares_a_factor_with_modulus(self):
        self.assertEqual(grid_product_except_self([[10], [3]], 6), [[3], [4]])

    def test_single_row(self):
        self.assertEqual(
            grid_product_except_self([[2, 3, 5]], 100), [[15, 10, 6]]
        )

    def test_negative_product_is_reduced_to_non_negative(self):
        self.assertEqual(grid_product_except_self([[-1, 2]], 7), [[2, 6]])

    def test_modulus_one(self):
        self.assertEqual(
            grid_product_except_self([[1, 1], [1, 1]], 1), [[0, 0], [0, 0]]
        )

    def test_zeros(self):
        self.assertEqual(
            grid_product_except_self([[0, 2], [3, 4]], 10), [[4, 0], [0, 0]]
        )

    def test_input_is_unchanged(self):
        grid = [[1, 2], [3, 4]]
        grid_product_except_self(grid, 5)
        self.assertEqual(grid, [[1, 2], [3, 4]])

    def test_bad_grid(self):
        bad = ([], [[]], [[], []], [[5]], [[1, 2], [3]], [[1], [2, 3]],
               [[1, 2.0]], [[True, 2]], [[1, 2], [3, None]])
        for grid in bad:
            with self.subTest(grid=grid):
                with self.assertRaises(ValueError):
                    grid_product_except_self(grid, 5)

    def test_bad_modulus(self):
        for modulus in (0, -5, 2.0, True, None):
            with self.subTest(modulus=modulus):
                with self.assertRaises(ValueError):
                    grid_product_except_self([[1, 2]], modulus)

    def test_random_against_brute_force(self):
        rng = random.Random(55)
        for _ in range(800):
            rows, cols = rng.randint(1, 4), rng.randint(1, 4)
            if rows * cols < 2:
                continue
            grid = [
                [rng.randint(-9, 9) for _ in range(cols)] for _ in range(rows)
            ]
            modulus = rng.randint(1, 30)
            self.assertEqual(
                grid_product_except_self(grid, modulus),
                brute_grid(grid, modulus),
                (grid, modulus),
            )


class TestAdversarial(unittest.TestCase):
    def test_every_zero_pattern_of_length_five(self):
        for mask in range(32):
            nums = [0 if mask >> i & 1 else -(i + 2) for i in range(5)]
            with self.subTest(nums=nums):
                expected = brute_except_self(nums)
                self.assertEqual(product_except_self(nums), expected)
                self.assertEqual(
                    product_except_self_with_division(nums), expected
                )
                for width in range(1, 6):
                    self.assertEqual(
                        product_outside_windows(nums, width),
                        brute_windows(nums, width),
                    )

    def test_large_negative_quotients_are_exact(self):
        # A float quotient would round, because the answers exceed 2**53.
        nums = [-(2**53 + 1), 3, -7]
        self.assertEqual(
            product_except_self_with_division(nums),
            [-21, 7 * (2**53 + 1), -3 * (2**53 + 1)],
        )

    def test_grid_cell_equal_to_zero_modulo_the_modulus(self):
        # 6 is 0 modulo 6, but its own cell must not become 0.
        self.assertEqual(
            grid_product_except_self([[6, -5], [1, 1]], 6), [[1, 0], [0, 0]]
        )

class TestAdversarialShapes(unittest.TestCase):
    def test_every_pair_of_allowed_values_changes_places(self):
        for a in range(-20, 21):
            for b in range(-20, 21):
                self.assertEqual(product_except_self([a, b]), [b, a])
                self.assertEqual(product_except_self_with_division([a, b]), [b, a])
                self.assertEqual(product_outside_windows([a, b], 2), [1])

    def test_grid_agrees_with_the_list_in_any_shape(self):
        rng = random.Random(1380)
        for _ in range(300):
            rows, cols = rng.choice([(1, 12), (12, 1), (2, 6), (6, 2), (3, 4), (4, 3)])
            cells = [rng.randint(-20, 20) for _ in range(12)]
            grid = [cells[r * cols:(r + 1) * cols] for r in range(rows)]
            modulus = rng.choice((2, 400, 2**31 - 1))
            flat = [v for row in grid_product_except_self(grid, modulus) for v in row]
            self.assertEqual(flat, [v % modulus for v in product_except_self(cells)])


if __name__ == "__main__":
    unittest.main()
