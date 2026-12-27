"""Tests for b090. Run: practicebank test b090 --target solution"""
import itertools
import random
import unittest

from solution import (
    frequent_elements,
    majority_element,
    majority_fixed_width,
    majority_from_chunks,
    majority_or_none,
)

EXAMPLES = [
    ([3, 2, 3], 3),
    ([2, 2, 1, 1, 1, 2, 2], 2),
    ([7], 7),
    ([-1, -1, -1, 5, 6], -1),
    ([4, 9, 9, 4, 4], 4),
]

NO_MAJORITY = [
    [],
    [1, 2],
    [1, 1, 2, 2],           # exactly half is not a majority
    [1, 2, 1, 2],
    [2, 2, 1, 3],           # 2 fills exactly half and stays the leading value
    [1, 2, 3],              # the last value is left over but occurs once
    [0, 0, 1, 1, 2],
    [5, 6, 5, 6, 0],
]


def brute_frequent(nums, k):
    """Count each value with a full scan and keep first-appearance order."""
    found = []
    for value in nums:
        if value not in found and nums.count(value) * k > len(nums):
            found.append(value)
    return found


def brute_majority(nums):
    found = brute_frequent(nums, 2)
    return found[0] if found else None


def split_randomly(rng, nums, pieces):
    """Cut nums into `pieces` consecutive chunks, some of which may be empty."""
    cuts = sorted(rng.randint(0, len(nums)) for _ in range(pieces - 1))
    return [nums[a:b] for a, b in zip([0] + cuts, cuts + [len(nums)])]


class TestBase(unittest.TestCase):
    def test_examples(self):
        for nums, expected in EXAMPLES:
            with self.subTest(nums=nums):
                self.assertEqual(majority_element(nums), expected)

    def test_smallest_possible_majority_in_every_order(self):
        for nums in ([1, 1, 2], [1, 1, 1, 2, 3], [1, 1, 1, 2, 2], [1, 1, 1, 2]):
            for order in set(itertools.permutations(nums)):
                with self.subTest(order=order):
                    self.assertEqual(majority_element(list(order)), 1)

    def test_zero_can_be_the_majority(self):
        self.assertEqual(majority_element([0]), 0)
        self.assertEqual(majority_element([5, 0, 0]), 0)

    def test_broken_promise_raises(self):
        for nums in NO_MAJORITY:
            with self.subTest(nums=nums), self.assertRaises(ValueError):
                majority_element(nums)

    def test_very_large_values(self):
        big = 10 ** 30
        self.assertEqual(majority_element([big, -big, big]), big)

    def test_input_is_not_changed(self):
        nums = [2, 1, 2, 3, 2]
        majority_element(nums)
        self.assertEqual(nums, [2, 1, 2, 3, 2])

    def test_large_input_with_many_distinct_values(self):
        half = 100_000
        nums = [value for i in range(half) for value in (i + 1, -7)] + [-7]
        self.assertEqual(majority_element(nums), -7)


class TestOrNone(unittest.TestCase):
    def test_examples(self):
        for nums, expected in EXAMPLES:
            with self.subTest(nums=nums):
                self.assertEqual(majority_or_none(nums), expected)

    def test_no_majority(self):
        for nums in NO_MAJORITY:
            with self.subTest(nums=nums):
                self.assertIsNone(majority_or_none(nums))

    def test_zero_is_not_confused_with_none(self):
        self.assertEqual(majority_or_none([0, 0, 1]), 0)

    def test_every_short_list(self):
        for length in range(8):
            for nums in itertools.product((0, 1, 2), repeat=length):
                self.assertEqual(majority_or_none(list(nums)), brute_majority(nums), nums)


class TestFrequent(unittest.TestCase):
    def test_small_cases(self):
        cases = [
            ([3, 2, 3], 3, [3]),
            ([1, 1, 1, 3, 3, 2, 2, 2], 3, [1, 2]),
            ([2, 1], 3, [2, 1]),                    # the order is first appearance
            ([1, 2, 3], 3, []),                     # exactly n / k is not enough
            ([1, 2, 3], 4, [1, 2, 3]),              # k - 1 answers is the most possible
            ([1, 2, 3, 1, 2, 1, 2, 4], 4, [1, 2]),
            ([5, 5], 100, [5]),
            ([], 3, []),
        ]
        for nums, k, expected in cases:
            with self.subTest(nums=nums, k=k):
                self.assertEqual(frequent_elements(nums, k), expected)

    def test_k_two_is_the_majority_question(self):
        for nums, expected in EXAMPLES:
            self.assertEqual(frequent_elements(nums, 2), [expected])
        for nums in NO_MAJORITY:
            self.assertEqual(frequent_elements(nums, 2), [])

    def test_bad_k_raises(self):
        for k in (1, 0, -3):
            with self.subTest(k=k), self.assertRaises(ValueError):
                frequent_elements([1, 1], k)

    def test_every_short_list(self):
        for length in range(7):
            for nums in itertools.product((-1, 0, 1, 2), repeat=length):
                for k in (2, 3, 4, 5):
                    self.assertEqual(
                        frequent_elements(nums, k), brute_frequent(nums, k), (nums, k))

    def test_random_against_brute_force(self):
        rng = random.Random(90)
        for _ in range(4000):
            nums = [rng.randint(-3, 3) for _ in range(rng.randint(0, 16))]
            k = rng.randint(2, 7)
            self.assertEqual(frequent_elements(nums, k), brute_frequent(nums, k), (nums, k))


class TestFixedWidth(unittest.TestCase):
    def test_examples(self):
        for nums, expected in EXAMPLES:
            with self.subTest(nums=nums):
                self.assertEqual(majority_fixed_width(nums), expected)

    def test_ends_of_the_32_bit_range(self):
        low, high = -(2 ** 31), 2 ** 31 - 1
        self.assertEqual(majority_fixed_width([low, high, low]), low)
        self.assertEqual(majority_fixed_width([high, low, high]), high)

    def test_values_outside_the_range_raise(self):
        for value in (2 ** 31, -(2 ** 31) - 1):
            with self.subTest(value=value), self.assertRaises(ValueError):
                majority_fixed_width([value])
            # A valid majority must not hide the bad value.
            with self.subTest(minority=value), self.assertRaises(ValueError):
                majority_fixed_width([1, value, 1])
        with self.assertRaises(ValueError):
            majority_fixed_width([1], bits=1)  # one signed bit holds only -1 and 0

    def test_bad_width_raises(self):
        for bits in (0, -1):
            with self.subTest(bits=bits), self.assertRaises(ValueError):
                majority_fixed_width([0], bits=bits)

    def test_no_single_item_pattern_is_trusted(self):
        # Bit by bit, 1, 2 and 4 vote for 0, which is not in the list at all.
        with self.assertRaises(ValueError):
            majority_fixed_width([1, 2, 4])
        self.assertEqual(majority_fixed_width([1, 2, 4, 0, 0, 0, 0]), 0)

    def test_one_bit(self):
        self.assertEqual(majority_fixed_width([-1, 0, -1], bits=1), -1)
        self.assertEqual(majority_fixed_width([-1, 0, 0], bits=1), 0)

    def test_broken_promise_raises(self):
        # In [1, 2, 3] each low bit wins its own vote, but 3 occurs only once.
        for nums in NO_MAJORITY:
            with self.subTest(nums=nums), self.assertRaises(ValueError):
                majority_fixed_width(nums)

    def test_random_against_brute_force(self):
        rng = random.Random(91)
        for _ in range(2000):
            nums = [rng.randint(-8, 7) for _ in range(rng.randint(0, 5))]
            nums += [rng.randint(-8, 7)] * rng.randint(0, 6)
            rng.shuffle(nums)
            expected = brute_majority(nums)
            if expected is None:
                with self.assertRaises(ValueError):
                    majority_fixed_width(nums, bits=4)
            else:
                self.assertEqual(majority_fixed_width(nums, bits=4), expected, nums)


class TestChunks(unittest.TestCase):
    def test_small_cases(self):
        cases = [
            ([], None),
            ([[], []], None),
            ([[], [4], []], 4),
            ([[1, 1], [2, 2]], None),               # a tie between two chunks
            ([[1, 1], [2, 2], [2]], 2),
            ([[1, 1, 2], [3, 3, 2], [2, 2, 2]], 2),  # 2 leads only in the last chunk
            ([[1, 2], [0, 0, 3], [0]], None),       # 0 fills exactly half
            ([[1, 2], [0, 0], [0]], 0),
        ]
        for chunks, expected in cases:
            with self.subTest(chunks=chunks):
                self.assertEqual(majority_from_chunks(chunks), expected)

    def test_local_winners_can_all_be_wrong(self):
        # 9 is the majority of no chunk except the last, yet 9 wins overall (7 of 13).
        chunks = [[1, 1, 1, 9, 9], [2, 2, 9], [9, 9, 9, 9, 3]]
        self.assertEqual(majority_from_chunks(chunks), 9)

    def test_every_way_to_cut_a_short_list(self):
        for length in range(7):
            for nums in itertools.product((-1, 0, 1), repeat=length):
                expected = brute_majority(nums)
                for a, b in itertools.combinations_with_replacement(range(length + 1), 2):
                    chunks = [nums[:a], nums[a:b], nums[b:]]
                    self.assertEqual(majority_from_chunks(chunks), expected, chunks)

    def test_random_against_brute_force(self):
        rng = random.Random(92)
        found = 0
        for _ in range(4000):
            nums = [rng.randint(0, 2) for _ in range(rng.randint(0, 15))]
            chunks = split_randomly(rng, nums, rng.randint(1, 5))
            expected = brute_majority(nums)
            found += expected is not None
            self.assertEqual(majority_from_chunks(chunks), expected, chunks)
        self.assertGreater(found, 500)          # both outcomes are really exercised
        self.assertGreater(4000 - found, 500)


class TestRandomMajority(unittest.TestCase):
    def test_random_against_brute_force(self):
        rng = random.Random(93)
        for _ in range(4000):
            n = rng.randint(1, 25)
            winner = rng.randint(-4, 4)
            nums = [winner] * (n // 2 + 1)      # the smallest count that is a majority
            nums += [rng.randint(-4, 4) for _ in range(n - len(nums))]
            rng.shuffle(nums)
            self.assertEqual(majority_element(nums), winner, nums)
            self.assertEqual(brute_majority(nums), winner, nums)


if __name__ == "__main__":
    unittest.main()
