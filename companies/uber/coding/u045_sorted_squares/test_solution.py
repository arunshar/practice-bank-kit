"""Tests for u045. Run with: practicebank test u045 --target solution"""

import itertools
import random
import unittest

from solution import (
    k_smallest_squares,
    kth_smallest_square,
    sorted_squares,
    write_sorted_squares,
)


def brute_force(nums):
    """Square every element and sort the results."""
    return sorted(x**2 for x in nums)


def filled_buffer(nums):
    """Run write_sorted_squares on a fresh buffer and return the buffer."""
    out = [None] * len(nums)
    returned = write_sorted_squares(nums, out)
    if returned is not None:
        raise AssertionError("write_sorted_squares must return nothing")
    return out


class CountingSequence:
    """A non-decreasing sequence that counts how many elements are read."""

    def __init__(self, data):
        self._data = data
        self.reads = 0

    def __len__(self):
        return len(self._data)

    def __getitem__(self, index):
        self.reads += 1
        return self._data[index]


SOURCE_EXAMPLES = [
    ([-4, -1, 0, 3, 10], [0, 1, 9, 16, 100]),
    ([-7, -3, 2, 3, 11], [4, 9, 9, 49, 121]),
]
BANK_EXAMPLES = [
    ([-5, -3, -2], [4, 9, 25]),
    ([1, 2, 6], [1, 4, 36]),
    ([-2, -2, 2], [4, 4, 4]),
    ([0], [0]),
]
NOT_SORTED_OR_NOT_INTEGERS = [
    [2, 1],
    [1, 2, 3, 2],
    [-1, -2],
    [1, 2.0],
    [0.5],
    [True, 2],
    ["1"],
    [None],
]


class SortedSquaresTest(unittest.TestCase):
    def test_source_examples(self):
        for nums, expected in SOURCE_EXAMPLES:
            with self.subTest(nums=nums):
                self.assertEqual(sorted_squares(nums), expected)

    def test_bank_examples(self):
        for nums, expected in BANK_EXAMPLES:
            with self.subTest(nums=nums):
                self.assertEqual(sorted_squares(nums), expected)

    def test_empty_and_single(self):
        self.assertEqual(sorted_squares([]), [])
        self.assertEqual(sorted_squares([-3]), [9])

    def test_input_is_not_changed(self):
        nums = [-4, -1, 0, 3, 10]
        result = sorted_squares(nums)
        self.assertEqual(nums, [-4, -1, 0, 3, 10])
        self.assertIsNot(result, nums)

    def test_large_integers_stay_exact(self):
        big = 10**20
        self.assertEqual(sorted_squares([-big - 1, big]), [big**2, (big + 1) ** 2])

    def test_tuple_and_range_inputs(self):
        self.assertEqual(sorted_squares((-2, 1)), [1, 4])
        self.assertEqual(sorted_squares(range(-2, 3)), [0, 1, 1, 4, 4])

    def test_invalid_input(self):
        for nums in NOT_SORTED_OR_NOT_INTEGERS:
            with self.subTest(nums=nums):
                with self.assertRaises(ValueError):
                    sorted_squares(nums)

    def test_long_input(self):
        nums = list(range(-100_000, 100_001))
        # assertTrue avoids a very slow printed diff when this test fails.
        self.assertTrue(sorted_squares(nums) == brute_force(nums), "wrong result")


class WriteSortedSquaresTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(filled_buffer([-2, 1]), [1, 4])
        for nums, expected in SOURCE_EXAMPLES + BANK_EXAMPLES:
            with self.subTest(nums=nums):
                self.assertEqual(filled_buffer(nums), expected)

    def test_empty(self):
        self.assertEqual(filled_buffer([]), [])

    def test_old_buffer_values_are_replaced(self):
        out = [7, 7, 7]
        write_sorted_squares([-3, 0, 1], out)
        self.assertEqual(out, [0, 1, 9])

    def test_wrong_length(self):
        for out in ([], [0], [0, 0, 0]):
            with self.subTest(out=out):
                with self.assertRaises(ValueError):
                    write_sorted_squares([-1, 2], out)

    def test_same_object_is_rejected(self):
        nums = [-3, 1]
        with self.assertRaises(ValueError):
            write_sorted_squares(nums, nums)
        self.assertEqual(nums, [-3, 1])

    def test_buffer_is_unchanged_after_an_error(self):
        for nums in NOT_SORTED_OR_NOT_INTEGERS:
            with self.subTest(nums=nums):
                out = [-1] * len(nums)
                with self.assertRaises(ValueError):
                    write_sorted_squares(nums, out)
                self.assertEqual(out, [-1] * len(nums))


class SmallestSquaresTest(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(k_smallest_squares([-7, -3, 2, 3, 11], 3), [4, 9, 9])

    def test_bank_example_for_one_value(self):
        self.assertEqual(kth_smallest_square([-7, -3, 2, 3, 11], 4), 49)

    def test_every_k_on_the_examples(self):
        for nums, expected in SOURCE_EXAMPLES + BANK_EXAMPLES:
            for k in range(1, len(nums) + 1):
                with self.subTest(nums=nums, k=k):
                    self.assertEqual(k_smallest_squares(nums, k), expected[:k])
                    self.assertEqual(kth_smallest_square(nums, k), expected[k - 1])

    def test_k_outside_the_range(self):
        for nums, k in [([1, 2], 0), ([1, 2], -1), ([1, 2], 3), ([], 0), ([], 1)]:
            for function in (k_smallest_squares, kth_smallest_square):
                with self.subTest(nums=nums, k=k, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(nums, k)

    def test_values_that_are_not_integers(self):
        bad_calls = [
            ([1, 2], 1.0),
            ([1, 2], True),
            ([1, 2], "1"),
            ([1, 2], None),
            ([0.5], 1),
            ([-0.5], 1),
            ([True], 1),
            (["1"], 1),
        ]
        for nums, k in bad_calls:
            for function in (k_smallest_squares, kth_smallest_square):
                with self.subTest(nums=nums, k=k, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(nums, k)

    def test_few_reads_on_a_long_input(self):
        size = 2 * 10**5
        # The sign boundary is in the middle, outside the input on each side,
        # and close to each end.
        for start in (-(10**5), 5, -size - 5, -3, -size + 3):
            with self.subTest(start=start):
                nums = range(start, start + size)
                data = CountingSequence(nums)
                self.assertEqual(
                    k_smallest_squares(data, 10), brute_force(nums)[:10]
                )
                self.assertLess(data.reads, 60)

    def test_one_value_with_few_reads_for_a_large_k(self):
        # The input is every integer from -10**6 to 10**6 - 1, so the order of
        # absolute values is 0, 1, 1, 2, 2, and so on.
        data = CountingSequence(range(-(10**6), 10**6))
        self.assertEqual(kth_smallest_square(data, 1_000_001), 500_000**2)
        self.assertLess(data.reads, 100)

    def test_inputs_too_long_to_scan(self):
        far = 10**12
        middle = range(-far, far + 1)
        self.assertEqual(k_smallest_squares(middle, 4), [0, 1, 1, 4])
        self.assertEqual(kth_smallest_square(middle, 2 * far + 1), far**2)
        for one_sided in (range(far, 2 * far), range(-2 * far, -far + 1)):
            with self.subTest(nums=one_sided):
                self.assertEqual(
                    k_smallest_squares(one_sided, 2), [far**2, (far + 1) ** 2]
                )
                self.assertEqual(kth_smallest_square(one_sided, 2), (far + 1) ** 2)

    def test_input_is_not_changed(self):
        nums = [-7, -3, 2, 3, 11]
        k_smallest_squares(nums, 5)
        kth_smallest_square(nums, 5)
        self.assertEqual(nums, [-7, -3, 2, 3, 11])


class CompareWithBruteForceTest(unittest.TestCase):
    def check_everything(self, nums):
        expected = brute_force(nums)
        self.assertEqual(sorted_squares(nums), expected, nums)
        self.assertEqual(filled_buffer(nums), expected, nums)
        for k in range(1, len(nums) + 1):
            self.assertEqual(k_smallest_squares(nums, k), expected[:k], (nums, k))
            self.assertEqual(kth_smallest_square(nums, k), expected[k - 1], (nums, k))

    def test_every_short_input(self):
        for size in range(6):
            for values in itertools.combinations_with_replacement(range(-3, 4), size):
                self.check_everything(list(values))

    def test_random_inputs(self):
        rng = random.Random(45)
        for _ in range(2000):
            limit = rng.choice((3, 20, 10**4))
            shift = rng.choice((0, 0, limit, -limit))
            size = rng.randint(0, 14)
            self.check_everything(
                sorted(rng.randint(-limit, limit) + shift for _ in range(size))
            )


class AdversarialTest(unittest.TestCase):
    def check_all(self, nums):
        expected = brute_force(nums)
        self.assertEqual(sorted_squares(nums), expected)
        for k in range(1, len(nums) + 1):
            self.assertEqual(k_smallest_squares(nums, k), expected[:k], (nums, k))
            self.assertEqual(kth_smallest_square(nums, k), expected[k - 1], (nums, k))

    def test_heavy_ties_with_uneven_sides(self):
        for left in (0, 1, 2, 17):
            for zeros in (0, 1, 5):
                for right in (0, 1, 2, 17):
                    self.check_all([-4] * left + [0] * zeros + [4] * right)

    def test_one_side_interleaves_inside_a_gap(self):
        self.check_all([-100, -99, -5, -4, 1, 2, 3, 50, 101])
        self.check_all([-1, 10, 11, 12])
        self.check_all([-12, -11, -10, 1])

    def test_kth_value_takes_every_item_of_one_side(self):
        # The k smallest are exactly the negative side, or exactly the other side.
        self.assertEqual(kth_smallest_square([-3, -2, -1, 4, 5], 3), 9)
        self.assertEqual(kth_smallest_square([-9, -8, 0, 1, 2], 3), 4)


if __name__ == "__main__":
    unittest.main()
