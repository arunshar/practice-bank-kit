"""Tests for m044: subarray whose sum is a multiple of k."""
import random
import unittest

from solution import (
    find_multiple_subarray,
    has_multiple_subarray,
    has_multiple_subarray_of_length,
    shortest_multiple_subarray,
)

# (nums, k, expected) for the base problem, as in question.md.
EXAMPLES = [
    ([5, 3, 4, 1], 7, True),
    ([2, 3, 5], 10, True),
    ([7, 3], 7, False),
    ([3, 0], 3, True),
    ([0, 0], 5, True),
    ([1, 0], 2, False),
    ([4, -4], 9, True),
    ([6], 3, False),
    ([], 3, False),
]


def brute_matches(nums, k, min_length):
    """Return every qualifying (start, end), ordered by end, then start."""
    return [
        (start, end)
        for end in range(1, len(nums) + 1)
        for start in range(end)
        if end - start >= min_length and sum(nums[start:end]) % k == 0
    ]


class BaseTests(unittest.TestCase):
    def test_examples(self):
        for nums, k, expected in EXAMPLES:
            with self.subTest(nums=nums, k=k):
                self.assertIs(has_multiple_subarray(nums, k), expected)

    def test_single_multiples_never_count(self):
        self.assertIs(has_multiple_subarray([0], 1), False)
        self.assertIs(has_multiple_subarray([1, 5, 1], 5), False)

    def test_zero_next_to_multiple(self):
        self.assertIs(has_multiple_subarray([1, 5, 0], 5), True)

    def test_k_of_one(self):
        self.assertIs(has_multiple_subarray([8], 1), False)
        self.assertIs(has_multiple_subarray([8, 3], 1), True)

    def test_negative_multiple(self):
        self.assertIs(has_multiple_subarray([-1, -5], 3), True)
        self.assertIs(has_multiple_subarray([-1, -1], 3), False)

    def test_huge_values(self):
        big = 10 ** 30
        self.assertIs(has_multiple_subarray([big, 1, -1], big + 7), True)
        self.assertIs(has_multiple_subarray([big, 1], big), False)

    def test_length_threshold_is_exact(self):
        # 2k - 1 values can avoid every multiple, and 2k values cannot.
        for k in (1, 2, 3, 50_000):
            nums = [i % 2 for i in range(2 * k - 1)]
            with self.subTest(k=k):
                self.assertIs(has_multiple_subarray(nums, k), False)
                self.assertIs(has_multiple_subarray(nums + [1], k), True)


class VariantTests(unittest.TestCase):
    NUMS = [1, 2, 2, 1, 5]

    def test_find_examples(self):
        self.assertEqual(find_multiple_subarray(self.NUMS, 6), (0, 4))
        self.assertEqual(find_multiple_subarray([5, 3, 4, 1], 7), (1, 3))
        self.assertIsNone(find_multiple_subarray([7, 3], 7))
        self.assertIsNone(find_multiple_subarray([], 7))

    def test_find_tie_rule(self):
        # Both (0, 3) and (1, 3) end at 3, and no match ends earlier.
        self.assertEqual(find_multiple_subarray([5, 1, 4], 5), (0, 3))

    def test_minimum_length_examples(self):
        self.assertIs(has_multiple_subarray_of_length(self.NUMS, 6, 4), True)
        self.assertIs(has_multiple_subarray_of_length(self.NUMS, 6, 5), False)
        self.assertIs(has_multiple_subarray_of_length(self.NUMS, 6, 99), False)
        self.assertIs(has_multiple_subarray_of_length([6], 6, 1), True)
        self.assertIs(has_multiple_subarray_of_length([], 6, 1), False)

    def test_shortest_examples(self):
        self.assertEqual(shortest_multiple_subarray(self.NUMS, 6), 2)
        self.assertEqual(shortest_multiple_subarray([1, 2, 2, 1], 6), 4)
        self.assertEqual(shortest_multiple_subarray([2, 3, 5], 10), 3)
        self.assertEqual(shortest_multiple_subarray([7, 3], 7), 0)
        self.assertEqual(shortest_multiple_subarray([], 7), 0)


class CountingList(list):
    """A list that counts how many values a loop takes from it."""

    reads = 0

    def __iter__(self):
        for value in super().__iter__():
            self.reads += 1
            yield value


class AdversarialTests(unittest.TestCase):
    def test_separated_zeros_do_not_count(self):
        self.assertIs(has_multiple_subarray([0, 1, 0], 5), False)
        self.assertEqual(shortest_multiple_subarray([0, 1, 0], 5), 0)

    def test_shortest_uses_the_latest_match(self):
        # Every match in the first list has length 3 or 6. In the second list,
        # the first match (0, 4) has length 4, but (4, 6) has length 2.
        self.assertEqual(shortest_multiple_subarray([1, 1, 3, 1, 1, 3], 5), 3)
        self.assertEqual(shortest_multiple_subarray([1, 1, 1, 2, 4, 1], 5), 2)

    def test_scan_stops_within_the_stated_bound(self):
        for k in (1, 2, 7):
            nums = CountingList([i % 2 for i in range(2 * k - 1)] + [0] * 1000)
            self.assertIs(has_multiple_subarray(nums, k), True)
            self.assertLessEqual(nums.reads, 2 * k)
            for min_length in (1, 3, 5):
                nums = CountingList([1] + [0] * 1000)
                self.assertIs(
                    has_multiple_subarray_of_length(nums, k, min_length), True)
                self.assertLessEqual(nums.reads, k * min_length)


class GeneralTests(unittest.TestCase):
    def test_invalid_arguments(self):
        functions = (
            has_multiple_subarray,
            find_multiple_subarray,
            shortest_multiple_subarray,
            lambda nums, k: has_multiple_subarray_of_length(nums, k, 2),
            lambda nums, n: has_multiple_subarray_of_length(nums, 3, n),
        )
        for index, function in enumerate(functions):
            for bad in (0, -1, True, 2.0, "2", None):
                with self.subTest(function=index, bad=bad):
                    with self.assertRaises(ValueError):
                        function([1, 2, 3], bad)

    def test_input_unchanged_and_tuple_accepted(self):
        nums = [1, 2, 2, 1, 5]
        for function in (
            has_multiple_subarray,
            find_multiple_subarray,
            shortest_multiple_subarray,
        ):
            self.assertEqual(function(nums, 6), function(tuple(nums), 6))
        has_multiple_subarray_of_length(nums, 6, 3)
        self.assertEqual(nums, [1, 2, 2, 1, 5])

    def test_random_against_brute_force(self):
        rng = random.Random(44)
        for _ in range(4000):
            nums = [rng.randint(-12, 12) for _ in range(rng.randint(0, 10))]
            k = rng.randint(1, 25)
            min_length = rng.randint(1, 6)
            matches = brute_matches(nums, k, 2)
            shortest = min((e - s for s, e in matches), default=0)
            with self.subTest(nums=nums, k=k, min_length=min_length):
                self.assertIs(has_multiple_subarray(nums, k), bool(matches))
                self.assertEqual(
                    find_multiple_subarray(nums, k),
                    matches[0] if matches else None,
                )
                self.assertEqual(shortest_multiple_subarray(nums, k), shortest)
                self.assertIs(
                    has_multiple_subarray_of_length(nums, k, min_length),
                    bool(brute_matches(nums, k, min_length)),
                )

    def test_large_input_without_match(self):
        # Every sum lies between 1 and 100000, so it stays below k.
        nums = [1] * 100_000
        k = 100_001
        self.assertIs(has_multiple_subarray(nums, k), False)
        self.assertIsNone(find_multiple_subarray(nums, k))
        self.assertEqual(shortest_multiple_subarray(nums, k), 0)
        self.assertIs(has_multiple_subarray_of_length(nums, k, 3), False)


if __name__ == "__main__":
    unittest.main()
