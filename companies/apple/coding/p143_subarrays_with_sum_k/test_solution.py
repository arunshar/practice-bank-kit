"""Tests for p143. The reference answers come from brute force in this file."""

import itertools
import random
import unittest

from solution import (
    SubarraySumCounter,
    count_divisible_subarrays,
    count_submatrices,
    count_subarrays,
    count_subarrays_guaranteed,
    count_subarrays_nonnegative,
    list_subarrays,
    longest_subarray,
)


def brute_pairs(nums, accept):
    """Return every inclusive (start, end) whose sum passes accept, by end then start."""
    return [
        (start, end)
        for end in range(len(nums))
        for start in range(end + 1)
        if accept(sum(nums[start:end + 1]))
    ]


def brute_submatrices(matrix, k):
    rows = len(matrix)
    cols = len(matrix[0]) if rows else 0
    count = 0
    for top in range(rows):
        for bottom in range(top, rows):
            for left in range(cols):
                for right in range(left, cols):
                    cells = [matrix[r][c] for r in range(top, bottom + 1)
                             for c in range(left, right + 1)]
                    count += sum(cells) == k
    return count


# The examples of question.md, as (nums, k, expected count).
EXAMPLES = [
    ([1, 1, 1], 2, 2),
    ([1, 2, 3], 3, 2),
    ([1, -1, 0], 0, 3),
    ([2, -1, 3, 1, -2, 2], 4, 3),
    ([0, 0, 0], 0, 6),
    ([4, -1], 3, 1),
    ([5], 5, 1),
    ([5], 0, 0),
    ([], 0, 0),
    ([-1, -1, -1], -2, 2),
]


class BaseProblem(unittest.TestCase):
    def test_examples(self):
        for nums, k, expected in EXAMPLES:
            with self.subTest(nums=nums, k=k):
                self.assertEqual(count_subarrays(nums, k), expected)
                self.assertEqual(count_subarrays_guaranteed(nums, k), expected)

    def test_empty_subarray_never_counts(self):
        self.assertEqual(count_subarrays([1, 2], 0), 0)
        self.assertEqual(count_subarrays_guaranteed([1, 2], 0), 0)

    def test_input_is_unchanged(self):
        nums = [3, -3, 3]
        count_subarrays(nums, 3)
        self.assertEqual(nums, [3, -3, 3])

    def test_values_beyond_64_bits(self):
        big = 10 ** 30
        self.assertEqual(count_subarrays([big, -big, big], big), 3)
        self.assertEqual(count_subarrays([big, 1], big + 2), 0)

    def test_large_input(self):
        n = 100_000
        self.assertEqual(count_subarrays([0] * n, 0), n * (n + 1) // 2)
        self.assertEqual(count_subarrays([1] * n, 10), n - 9)

    def test_non_integers_are_rejected(self):
        with self.assertRaises(TypeError):
            count_subarrays([0.1, 0.2], 1)
        with self.assertRaises(TypeError):
            count_subarrays([1, 2], 1.5)
        with self.assertRaises(TypeError):
            count_subarrays(["1"], 1)
        with self.assertRaises(TypeError):
            count_subarrays([True, 1], 1)

    def test_largest_source_input(self):
        n = 20_000
        self.assertEqual(count_subarrays([0] * n, 0), 200_010_000)
        self.assertEqual(count_subarrays([1000] * n, 20_000_000), 1)
        self.assertEqual(count_subarrays([-1000] * n, -10_000_000), 10_001)

    def test_random_against_brute_force(self):
        rng = random.Random(84)
        for _ in range(1500):
            nums = [rng.randint(-4, 4) for _ in range(rng.randint(0, 12))]
            k = rng.randint(-6, 6)
            expected = len(brute_pairs(nums, lambda s: s == k))
            self.assertEqual(count_subarrays(nums, k), expected, (nums, k))
            self.assertEqual(count_subarrays_guaranteed(nums, k), expected, (nums, k))


class Streaming(unittest.TestCase):
    def test_counts_after_each_value(self):
        counter = SubarraySumCounter(3)
        self.assertEqual(counter.total, 0)
        self.assertEqual([counter.add(v) for v in [1, 2, 3, 0]], [0, 1, 1, 1])
        self.assertEqual(counter.total, 3)

    def test_random_against_brute_force(self):
        rng = random.Random(85)
        for _ in range(300):
            nums = [rng.randint(-3, 3) for _ in range(rng.randint(0, 12))]
            k = rng.randint(-4, 4)
            counter = SubarraySumCounter(k)
            for end, value in enumerate(nums):
                pairs = brute_pairs(nums[:end + 1], lambda s: s == k)
                ending_here = sum(1 for pair in pairs if pair[1] == end)
                self.assertEqual(counter.add(value), ending_here)
                self.assertEqual(counter.total, len(pairs))

    def test_rejects_float(self):
        with self.assertRaises(TypeError):
            SubarraySumCounter(1).add(1.0)


class NonNegative(unittest.TestCase):
    def test_zeros_and_small_targets(self):
        self.assertEqual(count_subarrays_nonnegative([0, 0, 0], 0), 6)
        self.assertEqual(count_subarrays_nonnegative([1, 0, 1, 0], 1), 6)
        self.assertEqual(count_subarrays_nonnegative([1, 2], 0), 0)
        self.assertEqual(count_subarrays_nonnegative([0, 1], -1), 0)
        self.assertEqual(count_subarrays_nonnegative([], 0), 0)

    def test_negative_value_is_rejected(self):
        with self.assertRaises(ValueError):
            count_subarrays_nonnegative([4, -1], 3)

    def test_random_against_brute_force(self):
        rng = random.Random(86)
        for _ in range(1000):
            nums = [rng.randint(0, 3) for _ in range(rng.randint(0, 12))]
            k = rng.randint(-1, 8)
            expected = len(brute_pairs(nums, lambda s: s == k))
            self.assertEqual(count_subarrays_nonnegative(nums, k), expected, (nums, k))


class ListAndLongest(unittest.TestCase):
    def test_list_order(self):
        self.assertEqual(list_subarrays([2, -1, 3, 1, -2, 2], 4), [(0, 2), (2, 3), (2, 5)])
        self.assertEqual(list_subarrays([0, 0], 0), [(0, 0), (0, 1), (1, 1)])
        self.assertEqual(list_subarrays([], 0), [])

    def test_longest(self):
        self.assertEqual(longest_subarray([2, -1, 3, 1, -2, 2], 4), 4)
        self.assertEqual(longest_subarray([1, 2, 3], 6), 3)
        self.assertEqual(longest_subarray([1, 2], 0), 0)
        self.assertEqual(longest_subarray([], 0), 0)

    def test_random_against_brute_force(self):
        rng = random.Random(87)
        for _ in range(1000):
            nums = [rng.randint(-3, 3) for _ in range(rng.randint(0, 12))]
            k = rng.randint(-5, 5)
            pairs = brute_pairs(nums, lambda s: s == k)
            self.assertEqual(list_subarrays(nums, k), pairs, (nums, k))
            longest = max((end - start + 1 for start, end in pairs), default=0)
            self.assertEqual(longest_subarray(nums, k), longest, (nums, k))


class Divisible(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(count_divisible_subarrays([3, 1, 2], 3), 3)
        self.assertEqual(count_divisible_subarrays([-1, 4], 3), 1)
        self.assertEqual(count_divisible_subarrays([7, 8], 1), 3)
        self.assertEqual(count_divisible_subarrays([], 5), 0)

    def test_bad_divisor(self):
        for divisor in (0, -3):
            with self.assertRaises(ValueError):
                count_divisible_subarrays([1], divisor)

    def test_random_against_brute_force(self):
        rng = random.Random(88)
        for _ in range(1000):
            nums = [rng.randint(-7, 7) for _ in range(rng.randint(0, 12))]
            divisor = rng.randint(1, 6)
            expected = len(brute_pairs(nums, lambda s: s % divisor == 0))
            self.assertEqual(count_divisible_subarrays(nums, divisor), expected)


class Submatrices(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(count_submatrices([[1, -1], [-1, 1]], 0), 5)
        self.assertEqual(count_submatrices([[5]], 5), 1)
        self.assertEqual(count_submatrices([[1, 2, 3]], 3), 2)
        self.assertEqual(count_submatrices([[1], [2], [3]], 3), 2)
        self.assertEqual(count_submatrices([], 0), 0)
        self.assertEqual(count_submatrices([[], []], 0), 0)

    def test_uneven_rows_are_rejected(self):
        with self.assertRaises(ValueError):
            count_submatrices([[1, 2], [3]], 3)

    def test_random_against_brute_force(self):
        rng = random.Random(89)
        for _ in range(300):
            rows, cols = rng.randint(1, 5), rng.randint(1, 5)
            matrix = [[rng.randint(-2, 2) for _ in range(cols)] for _ in range(rows)]
            k = rng.randint(-3, 3)
            self.assertEqual(count_submatrices(matrix, k), brute_submatrices(matrix, k))


class Adversarial(unittest.TestCase):
    def test_every_small_list(self):
        for size in range(6):
            for nums in itertools.product((-1, 0, 2), repeat=size):
                for k in range(-3, 5):
                    pairs = brute_pairs(nums, lambda s: s == k)
                    self.assertEqual(count_subarrays(nums, k), len(pairs), (nums, k))
                    self.assertEqual(count_subarrays_guaranteed(nums, k), len(pairs), (nums, k))
                    self.assertEqual(list_subarrays(nums, k), pairs, (nums, k))

    def test_longest_keeps_the_first_index_of_a_repeated_sum(self):
        # The prefix sum 0 comes back twice, and only its first index gives the full length.
        self.assertEqual(longest_subarray([1, -1, 1, -1, 5], 5), 5)
        self.assertEqual(longest_subarray([0, 0, 0], 0), 3)

    def test_zeros_around_a_match(self):
        # Two zeros on each side of the 7 give 3 starts and 3 ends.
        nums = [0, 0, 7, 0, 0]
        for count in (count_subarrays, count_subarrays_guaranteed, count_subarrays_nonnegative):
            self.assertEqual(count(nums, 7), 9)
            self.assertEqual(count(nums, 0), 6)

    def test_guaranteed_version_with_colliding_hashes(self):
        # Multiples of 2**61 - 1 all have the same hash in 64-bit CPython,
        # so a method that depends on good hashing is very slow here.
        n = 20_000
        step = 2 ** 61 - 1
        self.assertEqual(count_subarrays_guaranteed([step] * n, step), n)
        self.assertEqual(count_subarrays_guaranteed([step] * n, -step), 0)

    def test_divisor_larger_than_every_sum(self):
        self.assertEqual(count_divisible_subarrays([1, 2, 3], 100), 0)
        self.assertEqual(count_divisible_subarrays([1, -1, 0], 100), 3)

    def test_transposed_matrix_gives_the_same_count(self):
        rng = random.Random(90)
        for _ in range(100):
            rows, cols = rng.randint(1, 3), rng.randint(4, 7)
            matrix = [[rng.randint(-1, 1) for _ in range(cols)] for _ in range(rows)]
            flipped = [list(column) for column in zip(*matrix)]
            expected = brute_submatrices(matrix, 0)
            self.assertEqual(count_submatrices(matrix, 0), expected)
            self.assertEqual(count_submatrices(flipped, 0), expected)

class AdversarialShapes(unittest.TestCase):
    def test_one_row_and_one_column_match_the_list(self):
        rng = random.Random(1430)
        nums = [rng.randint(-2, 2) for _ in range(1500)]
        for k in (-3, 0, 5):
            expected = count_subarrays(nums, k)
            self.assertEqual(count_submatrices([nums], k), expected)
            self.assertEqual(count_submatrices([[value] for value in nums], k), expected)

    def test_all_functions_agree_when_sums_return_again_and_again(self):
        # The prefix sums are only 0 and 7, so each one has hundreds of equal partners.
        nums = [7, -7] * 300
        for k in (7, -7, 0, 14):
            pairs = list_subarrays(nums, k)
            counter = SubarraySumCounter(k)
            self.assertEqual(sum(counter.add(value) for value in nums), len(pairs))
            self.assertEqual(count_subarrays(nums, k), len(pairs))
            self.assertEqual(count_subarrays_guaranteed(nums, k), len(pairs))
            longest = max((end - start + 1 for start, end in pairs), default=0)
            self.assertEqual(longest_subarray(nums, k), longest)
        # 301 prefix sums are 0 and 300 are 7.
        self.assertEqual(count_subarrays(nums, 0), 301 * 300 // 2 + 300 * 299 // 2)


if __name__ == "__main__":
    unittest.main()
