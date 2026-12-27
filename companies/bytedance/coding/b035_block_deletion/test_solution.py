"""Tests for b035. Run: practicebank test b035 --target solution"""

import itertools
import random
import unittest

from solution import (
    BalancedBlockStream,
    alternating_prefix,
    balanced_block_starts,
    count_balanced_blocks,
    shortest_balanced_block,
    smallest_balanced_block,
    smallest_balanced_block_constant_space,
)


def brute_starts(nums, k):
    """Delete each block literally and compare the two sums."""
    starts = []
    for start in range(len(nums) - k + 1):
        rest = nums[:start] + nums[start + k:]
        if sum(rest[0::2]) == sum(rest[1::2]):
            starts.append(start)
    return starts


def brute_smallest(nums, k):
    starts = brute_starts(nums, k)
    return starts[0] if starts else -1


def brute_shortest(nums):
    for length in range(1, len(nums) + 1):
        starts = brute_starts(nums, length)
        if starts:
            return (starts[0], length)
    return None


def stream_answer(nums, k):
    stream = BalancedBlockStream(k)
    for value in nums:
        stream.append(value)
    return stream.answer()


class RecordingArray:
    """A read-only array that remembers which indices were read."""

    def __init__(self, values):
        self._values = list(values)
        self.reads = set()

    def __len__(self):
        return len(self._values)

    def __getitem__(self, index):
        self.reads.add(index)
        return self._values[index]


# (nums, k, every valid start)
EXAMPLES = [
    ([3, 9, 8, 3], 2, [1]),
    ([2, 7, 1, 3, 6, 4], 3, [1]),
    ([1, 1, 1, 1, 1], 3, [0, 1, 2]),
    ([1, 2, 3, 4], 2, []),
    ([4, 4, 1], 1, [2]),
    ([5, 8], 2, [0]),
]

SOLVERS = [
    smallest_balanced_block,
    smallest_balanced_block_constant_space,
    stream_answer,
]


class TestExamples(unittest.TestCase):
    def test_examples_all_solvers(self):
        for nums, k, starts in EXAMPLES:
            expected = starts[0] if starts else -1
            for solver in SOLVERS:
                with self.subTest(nums=nums, k=k, solver=solver.__name__):
                    self.assertEqual(solver(nums, k), expected)

    def test_examples_all_starts_and_count(self):
        for nums, k, starts in EXAMPLES:
            with self.subTest(nums=nums, k=k):
                self.assertEqual(balanced_block_starts(nums, k), starts)
                self.assertEqual(count_balanced_blocks(nums, k), len(starts))


class TestEdges(unittest.TestCase):
    def check(self, nums, k, expected):
        self.assertEqual(brute_smallest(nums, k), expected)
        for solver in SOLVERS:
            with self.subTest(solver=solver.__name__):
                self.assertEqual(solver(nums, k), expected)

    def test_only_left_end_works(self):
        self.check([9, 2, 2], 1, 0)

    def test_only_right_end_works_even_k(self):
        self.check([2, 2, 5, 7], 2, 2)

    def test_several_valid_starts_returns_smallest(self):
        self.check([0, 0, 0, 0], 2, 0)

    def test_single_element(self):
        self.check([7], 1, 0)

    def test_one_element_left(self):
        self.check([5, 0], 1, 0)  # keeps [0]
        self.check([0, 5], 1, 1)  # keeps [0]
        self.check([5, 6], 1, -1)

    def test_negative_values(self):
        self.check([-3, 8, -3], 1, 1)
        self.check([4, 1, 1, -4], 2, -1)

    def test_large_values_are_exact(self):
        big = 10 ** 18
        self.check([big, 1, big], 1, 1)
        self.check([big, 1, big + 1], 1, -1)

    def test_full_deletion_rule(self):
        for nums in ([5, 8], [1, 2, 3]):
            self.check(nums, len(nums), 0)
            self.assertEqual(
                smallest_balanced_block(nums, len(nums), allow_full_deletion=False), -1
            )

    def test_flag_changes_only_full_deletion(self):
        self.assertEqual(
            smallest_balanced_block([3, 9, 8, 3], 2, allow_full_deletion=False), 1
        )
        # k = n - 1 keeps one element, so the flag must not block it.
        self.assertEqual(
            smallest_balanced_block([5, 0], 1, allow_full_deletion=False), 0
        )

    def test_input_is_not_changed(self):
        nums = [3, 9, 8, 3]
        for solver in SOLVERS:
            solver(nums, 2)
        shortest_balanced_block(nums)
        self.assertEqual(nums, [3, 9, 8, 3])

    def test_alternating_prefix(self):
        self.assertEqual(alternating_prefix([]), [0])
        self.assertEqual(alternating_prefix([3, 9, 8, 3]), [0, 3, -6, 2, -1])


class TestValidation(unittest.TestCase):
    def test_bad_k_raises(self):
        functions = [
            smallest_balanced_block,
            smallest_balanced_block_constant_space,
            balanced_block_starts,
            count_balanced_blocks,
            stream_answer,
        ]
        for function in functions:
            for nums, k in [([1, 2], 0), ([1, 2], -1), ([1, 2], 3), ([], 1), ([], 0),
                            ([1, 2], 1.0), ([1, 2], True)]:
                with self.subTest(function=function.__name__, nums=nums, k=k):
                    with self.assertRaises(ValueError):
                        function(nums, k)

    def test_bad_k_raises_with_flag_off(self):
        with self.assertRaises(ValueError):
            smallest_balanced_block([], 0, allow_full_deletion=False)


class TestSingleDeletionVariant(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(count_balanced_blocks([1, 1, 1]), 3)
        self.assertEqual(count_balanced_blocks([4, 4, 1]), 1)
        self.assertEqual(count_balanced_blocks([1, 2, 4]), 0)


class TestShortestBlock(unittest.TestCase):
    def test_known(self):
        self.assertIsNone(shortest_balanced_block([]))
        self.assertEqual(shortest_balanced_block([7]), (0, 1))
        self.assertEqual(shortest_balanced_block([3, 9, 8, 3]), (1, 2))
        self.assertEqual(shortest_balanced_block([1, 2]), (0, 2))

    def test_tie_goes_to_smallest_start(self):
        self.assertEqual(shortest_balanced_block([1, 1, 1]), (0, 1))

    def test_random(self):
        rng = random.Random(3502)
        for _ in range(3000):
            nums = [rng.randint(-4, 6) for _ in range(rng.randint(0, 9))]
            self.assertEqual(shortest_balanced_block(nums), brute_shortest(nums), nums)


class TestStream(unittest.TestCase):
    def test_answer_after_every_append(self):
        rng = random.Random(3503)
        for _ in range(600):
            nums = [rng.randint(-3, 3) for _ in range(rng.randint(1, 12))]
            k = rng.randint(1, 5)
            stream = BalancedBlockStream(k)
            for count, value in enumerate(nums, start=1):
                stream.append(value)
                if count < k:
                    with self.assertRaises(ValueError):
                        stream.answer()
                else:
                    self.assertEqual(stream.answer(), brute_smallest(nums[:count], k))


class TestConstantSpaceReads(unittest.TestCase):
    def test_reads_only_elements_that_can_survive(self):
        # n = 10 and k = 8, so indices 2..7 are inside every block.
        array = RecordingArray([1, 0, 9, 9, 9, 9, 9, 9, 0, 5])
        self.assertEqual(smallest_balanced_block_constant_space(array, 8), -1)
        self.assertEqual(array.reads, {0, 1, 8, 9})


class TestRandomAgainstBruteForce(unittest.TestCase):
    def test_every_legal_k(self):
        rng = random.Random(35)
        found = missing = 0
        for _ in range(2500):
            low, high = rng.choice([(0, 1), (0, 4), (-5, 5), (1, 9)])
            nums = [rng.randint(low, high) for _ in range(rng.randint(1, 11))]
            for k in range(1, len(nums) + 1):
                starts = brute_starts(nums, k)
                expected = starts[0] if starts else -1
                found += bool(starts)
                missing += not starts
                self.assertEqual(balanced_block_starts(nums, k), starts, (nums, k))
                for solver in SOLVERS:
                    self.assertEqual(solver(nums, k), expected, (nums, k))
        # The sample must cover both outcomes.
        self.assertGreater(found, 1000)
        self.assertGreater(missing, 1000)

    def test_every_small_array(self):
        """Try every array over -1, 0 and 2 up to length 6, with every legal k."""
        for size in range(1, 7):
            for values in itertools.product((-1, 0, 2), repeat=size):
                nums = list(values)
                self.assertEqual(shortest_balanced_block(nums), brute_shortest(nums), nums)
                for k in range(1, size + 1):
                    expected = brute_smallest(nums, k)
                    for solver in SOLVERS:
                        self.assertEqual(solver(nums, k), expected, (nums, k))

    def test_only_the_last_start_works_on_a_long_array(self):
        """One huge value at the end hides a valid block from any scan that stops early."""
        for size in (5_000, 5_001):
            for k in (1, 2, 3, 2_500, 2_501):
                kept = size - k
                # The kept part is balanced: pairs of ones, then a zero if one place is left.
                nums = [1] * (kept - kept % 2) + [0] * (kept % 2) + [10 ** 9] * k
                nums[-1] += 10 ** 6  # keeps the huge values from cancelling each other
                for solver in SOLVERS:
                    with self.subTest(size=size, k=k, solver=solver.__name__):
                        self.assertEqual(solver(nums, k), kept)

    def test_large_input_runs_fast(self):
        nums = [1, 2] * 100_000
        for k in (1, 2, 100_001, len(nums) - 1):
            expected = smallest_balanced_block(nums, k)
            self.assertEqual(smallest_balanced_block_constant_space(nums, k), expected)
            self.assertEqual(stream_answer(nums, k), expected)


if __name__ == "__main__":
    unittest.main()
