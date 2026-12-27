import random
import unittest

from solution import (
    AlternatingCounter,
    count_alternating_at_least,
    count_alternating_in_ranges,
    count_alternating_subarrays,
    longest_alternating_length,
)


def brute_blocks(nums):
    """All (left, right) index pairs whose block alternates."""
    found = []
    for left in range(len(nums)):
        for right in range(left, len(nums)):
            block = nums[left:right + 1]
            if all((a - b) % 2 == 1 for a, b in zip(block, block[1:])):
                found.append((left, right))
    return found


class CountTests(unittest.TestCase):
    def test_examples(self):
        cases = [
            ([1, 2, 3, 4], 10),
            ([2, 4, 6], 3),
            ([1, 2, 2, 3, 4], 9),
            ([5, 0, -7, 7, 8], 9),
            ([0], 1),
            ([], 0),
        ]
        for nums, expected in cases:
            with self.subTest(nums=nums):
                self.assertEqual(count_alternating_subarrays(nums), expected)

    def test_negative_values(self):
        self.assertEqual(count_alternating_subarrays([-3, -2, -1]), 6)
        self.assertEqual(count_alternating_subarrays([-3, 3]), 2)
        self.assertEqual(count_alternating_subarrays([-1, 2]), 3)

    def test_break_and_restart(self):
        self.assertEqual(count_alternating_subarrays([1, 1]), 2)
        self.assertEqual(count_alternating_subarrays([1, 2, 2]), 4)
        self.assertEqual(count_alternating_subarrays([2, 2, 1]), 4)

    def test_answer_above_32_bits(self):
        n = 100_000
        nums = [i % 2 for i in range(n)]
        self.assertEqual(count_alternating_subarrays(nums), n * (n + 1) // 2)

    def test_input_unchanged(self):
        nums = [1, 2, 2]
        count_alternating_subarrays(nums)
        self.assertEqual(nums, [1, 2, 2])

    def test_bad_values(self):
        for bad in (True, 1.0, "1", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    count_alternating_subarrays([1, bad])
                with self.assertRaises(ValueError):
                    longest_alternating_length([bad])


class VariantTests(unittest.TestCase):
    def test_longest(self):
        self.assertEqual(longest_alternating_length([]), 0)
        self.assertEqual(longest_alternating_length([7]), 1)
        self.assertEqual(longest_alternating_length([1, 2, 2, 3, 4]), 3)
        self.assertEqual(longest_alternating_length([1, 2, 3, 3]), 3)

    def test_at_least(self):
        self.assertEqual(count_alternating_at_least([1, 2, 3, 4], 1), 10)
        self.assertEqual(count_alternating_at_least([1, 2, 3, 4], 3), 3)
        self.assertEqual(count_alternating_at_least([1, 2, 3, 4], 4), 1)
        self.assertEqual(count_alternating_at_least([1, 2, 3, 4], 5), 0)
        self.assertEqual(count_alternating_at_least([], 1), 0)

    def test_at_least_bad_k(self):
        for bad in (0, -1, 1.5, True):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    count_alternating_at_least([1, 2], bad)

    def test_online(self):
        counter = AlternatingCounter()
        self.assertEqual([counter.add(v) for v in (1, 2, 2)], [1, 3, 4])

    def test_online_bad_value_keeps_state(self):
        counter = AlternatingCounter()
        counter.add(1)
        with self.assertRaises(ValueError):
            counter.add("2")
        self.assertEqual(counter.add(2), 3)

    def test_ranges(self):
        nums = [1, 2, 3, 3, 4]
        self.assertEqual(
            count_alternating_in_ranges(nums, [(0, 4), (1, 3), (2, 2)]), [9, 4, 1]
        )
        self.assertEqual(count_alternating_in_ranges(nums, []), [])
        self.assertEqual(count_alternating_in_ranges([], []), [])

    def test_ranges_bad_query(self):
        for query in [(-1, 1), (0, -1), (0, 3), (2, 1), (True, 1), (0, 1.0)]:
            with self.subTest(query=query):
                with self.assertRaises(ValueError):
                    count_alternating_in_ranges([1, 2, 3], [query])
        with self.assertRaises(ValueError):
            count_alternating_in_ranges([], [(0, 0)])


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(130)
        for _ in range(600):
            nums = [rng.randint(-4, 4) for _ in range(rng.randint(0, 12))]
            blocks = brute_blocks(nums)
            sizes = [r - l + 1 for l, r in blocks]
            self.assertEqual(count_alternating_subarrays(nums), len(blocks), nums)
            self.assertEqual(
                longest_alternating_length(nums), max(sizes, default=0), nums
            )
            k = rng.randint(1, 6)
            self.assertEqual(
                count_alternating_at_least(nums, k),
                sum(1 for s in sizes if s >= k),
                (nums, k),
            )
            counter = AlternatingCounter()
            for i, value in enumerate(nums):
                self.assertEqual(counter.add(value), len(brute_blocks(nums[:i + 1])))
            queries = [(l, r) for l in range(len(nums)) for r in range(l, len(nums))]
            expected = [len(brute_blocks(nums[l:r + 1])) for l, r in queries]
            self.assertEqual(
                count_alternating_in_ranges(nums, queries), expected, nums
            )


class AdversarialTests(unittest.TestCase):
    def test_huge_ints_and_one_shot_input(self):
        values = [-(10**30) + 1, 10**30, -(10**30)]
        self.assertEqual(count_alternating_subarrays(iter(values)), 4)

    def test_first_total_above_signed_32_bits(self):
        nums = [i % 2 for i in range(65_536)]
        self.assertEqual(count_alternating_subarrays(nums), 2_147_516_416)

    def test_range_cut_inside_one_long_block(self):
        nums = [1, 2, 1, 2, 1]
        self.assertEqual(
            count_alternating_in_ranges(nums, [(2, 3), (4, 4), (1, 4)]), [3, 1, 10]
        )


if __name__ == "__main__":
    unittest.main()
